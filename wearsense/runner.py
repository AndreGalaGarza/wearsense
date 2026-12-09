"""Primary runner, freeze check and OOF writers (T25; rehearsal for T23).

Order per fold: one training-only scaler, then RF, CNN, LSTM. Three candidates
per family, validation-only selection, the selected artifact reloaded from disk,
then one prediction pass on the held-out subject. Test windows never reach a fit.

Resumption: a neural candidate (and a fold's RF search) is the unit. Finished
units are verified by hash and skipped. An interrupted candidate restarts from
epoch 1 with the same seed. A FAILED fit stays failed within a run (REQ-037).

Layout under ``OUT/primary/<run_id>/`` (synthetic: ``OUT/run/``). The combined
CSVs and ``manifest.json`` are written to OUT only after every unit finished.
"""

from __future__ import annotations

import csv
import fcntl
import json
import logging
import os
import platform
import shutil
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from wearsense import storage
from wearsense.config import Protocol, load_protocol
from wearsense.data import RowSchema
from wearsense.features import extract_rf_features
from wearsense.models import make_cnn, make_lstm, model_inputs
from wearsense.normalization import (apply_normalizer, fit_normalizer, load_normalizer,
                                     save_normalizer, scaler_path)
from wearsense.preflight import load_cohort, run_preflight, signal_digest
from wearsense.rf import fit_and_select, load_model, save_model
from wearsense.selection import (SELECTION_COLUMNS, TRAINING_RUN_COLUMNS, fit_key_problems,
                                 rf_results, select_family, train_candidate,
                                 training_run_row, write_log_csv)
from wearsense.splits import class_support, resolve_from_support
from wearsense.training import (EPOCH_COLUMNS, class_weights, make_loader, make_optimizer,
                                predict, seed_everything)

LOGGER = logging.getLogger("wearsense.runner")
REPO_ROOT = Path(__file__).resolve().parents[1]
FREEZE_FILE = "freeze.json"
FACTORIES = {"cnn": make_cnn, "lstm": make_lstm}
OOF_COLUMNS = ("model", "fold", "test_subject", "window_id", "true_class", "pred_class",
               "original_true_id", "original_pred_id", "selected_config")


class RunError(RuntimeError):
    """A gate, provenance or completeness check failed."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def hardware() -> dict[str, object]:
    cpu = ""
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                cpu = line.split(":", 1)[1].strip()
                break
    except OSError:
        pass
    return {"cpu": cpu, "logical_cpus": os.cpu_count(), "platform": platform.platform()}


def _git_commit(root: Path) -> str:
    result = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True,
                            text=True, check=False)
    return result.stdout.strip()


# --- Freeze (REQ-036) ----------------------------------------------------------

def create_freeze(data_root: Path, out_dir: Path, protocol_path: Path,
                  approvals: dict[str, str], evidence: dict[str, str]) -> str:
    """Write ``OUT/primary/freeze.json``. Pass only approvals actually given."""
    manifest = storage.require_passed_preflight(out_dir)
    protocol = load_protocol(protocol_path)
    snapshot = storage.build_snapshot(REPO_ROOT, data_root,
                                      tuple(protocol["cohort"]["subjects"]))
    if manifest["protocol_sha256"] != protocol.sha256 or any(
            snapshot["sources"][f"subject{k}.dat"] != v
            for k, v in manifest["source_sha256"].items()):
        raise RunError("preflight does not match the current protocol or data")
    if set(evidence) != set(approvals) or not all(str(v).strip() for v in evidence.values()):
        raise RunError("each approval needs a reference to where it was given")
    snapshot.update(git_commit=_git_commit(REPO_ROOT), hardware=hardware(),
                    approval_evidence=dict(evidence),
                    preflight_signal_sha256=manifest["signal_sha256"])
    return storage.write_freeze(Path(out_dir) / "primary" / FREEZE_FILE, snapshot,
                                approvals, _now())


def verify_freeze(data_root: Path, out_dir: Path, protocol: Protocol) -> dict:
    path = Path(out_dir) / "primary" / FREEZE_FILE
    if not path.is_file():
        raise RunError(f"no protocol freeze at {path}; both students must approve G5 first")
    freeze = json.loads(path.read_text(encoding="utf-8"))
    current = storage.build_snapshot(REPO_ROOT, data_root,
                                     tuple(protocol["cohort"]["subjects"]))
    problems = storage.snapshot_mismatches(freeze["snapshot"], current)
    if problems:
        raise RunError(f"changed since the freeze: {problems}")
    return freeze


# --- Helpers -------------------------------------------------------------------

def _keep_aside(path: Path) -> None:
    """Rename leftovers of an interrupted attempt instead of overwriting them."""
    if path.exists():
        path.rename(path.with_name(f"{path.name}.interrupted-{time.time_ns()}"))


def _mirror(run_dir: Path, mirror: Path | None) -> None:
    """Copy new or changed run files to a backup folder; keep older versions."""
    if mirror is None:
        return
    for source in run_dir.rglob("*"):
        if not source.is_file() or source.name.startswith(".") or source.name == "lock":
            continue
        target = Path(mirror) / source.relative_to(run_dir)
        if target.exists():
            if target.stat().st_size == source.stat().st_size and \
                    storage.file_sha256(target) == storage.file_sha256(source):
                continue
            if source.suffix != ".log":
                target.rename(target.with_name(f"{target.name}.prev-{time.time_ns()}"))
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)


def _read_csv(path: Path) -> list[dict[str, str]]:
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


class _Run:
    def __init__(self, run_dir: Path, run_id: str, protocol: Protocol, synthetic: bool,
                 smoke_trees: int | None, mirror: Path | None) -> None:
        self.dir, self.run_id, self.protocol = run_dir, run_id, protocol
        self.synthetic, self.smoke_trees, self.mirror = synthetic, smoke_trees, mirror
        self.ledger = storage.FitLedger(run_dir / "fits", run_id)
        self.seed = protocol["reproducibility"]["seed"]
        self.schema = RowSchema.from_protocol(protocol)

    def result_path(self, key) -> Path:
        return self.dir / "results" / f"fold{key[0]}_{key[1]}_{key[2]}.json"

    def _row(self, result, fold, y_train, y_val, seconds) -> dict:
        return training_run_row(
            result, train_subjects=fold.train_subjects,
            validation_subject=fold.validation_subject, n_train=len(y_train),
            n_validation=len(y_val), seed=self.seed, device="cpu", fit_seconds=seconds,
            protocol=self.protocol, synthetic=self.synthetic)

    # -- random forest: the three candidates are one unit ----------------------
    def rf_family(self, fold, windows, scaler):
        x = {r: extract_rf_features(apply_normalizer(w, scaler))
             for r, w in windows.items() if r != "test"}
        y = {r: np.array([w.class_id for w in windows[r]]) for r in x}
        model, records, winner, _ = fit_and_select(
            x["train"], y["train"], x["validation"], y["validation"], self.protocol,
            smoke_trees=self.smoke_trees)
        path = self.dir / "models" / f"fold{fold.fold}_rf_selected.joblib"
        saved = save_model(model, path, fold, winner, synthetic=self.synthetic)
        results = rf_results(fold.fold, records)
        rows = []
        for record, result in zip(records, results):
            key = (fold.fold, "rf", record["candidate_id"])
            row = self._row(result, fold, y["train"], y["validation"], record["fit_seconds"])
            rows.append(row)
            if not self.ledger.is_complete(key):
                storage.write_json_atomic(self.result_path(key),
                                          {"row": row, "record": record})
                self.ledger.record(key, "COMPLETE", (self.result_path(key),))
        selection = select_family(results, "rf", self.protocol)
        if [r["candidate_id"] for r in selection if r["selected"]] != [winner]:
            raise RunError("RF selection disagrees between modules")
        reloaded = load_model(path, fold)
        test = extract_rf_features(apply_normalizer(windows["test"], scaler))
        return selection, rows, reloaded.predict(test), winner, saved["sha256"], path

    # -- neural: one candidate is one unit -------------------------------------
    def nn_candidate(self, fold, family, candidate, windows, scaler, scaler_sha, weights):
        key = (fold.fold, family, candidate)
        record = self.ledger.read(key)
        if record is not None and record["status"] in ("COMPLETE", "FAILED"):
            if record["status"] == "COMPLETE":
                self.ledger.is_complete(key)  # raises if an artifact changed
            saved = json.loads(self.result_path(key).read_text(encoding="utf-8"))
            LOGGER.info("skip finished fit %s (%s)", key, record["status"])
            return saved["result"], saved["row"], saved["epochs"]
        self.ledger.record(key, "INCOMPLETE")
        path = self.dir / "models" / f"fold{fold.fold}_{candidate}.pt"
        _keep_aside(path)
        _keep_aside(path.with_suffix(".json"))
        determinism = seed_everything(self.seed)
        model = FACTORIES[family](candidate, self.protocol)
        y = {r: np.array([w.class_id for w in windows[r]]) for r in ("train", "validation")}
        x = {r: model_inputs(apply_normalizer(windows[r], scaler), family) for r in y}
        loaders = {r: make_loader(x[r], y[r], self.protocol, train=r == "train",
                                  seed=self.seed) for r in y}

        def checkpoint(current, epoch):
            saved = storage.save_checkpoint(
                path, current, family=family, candidate_id=candidate, fold=fold,
                epoch=epoch, seed=self.seed, scaler_sha256=scaler_sha,
                synthetic=self.synthetic)
            return {"path": str(path), "sha256": saved["sha256"]}

        LOGGER.info("start fit %s", key)
        result = train_candidate(
            model, loaders["train"], loaders["validation"],
            make_optimizer(model, self.protocol), weights, self.protocol,
            fold=fold.fold, family=family, candidate_id=candidate,
            save_checkpoint=checkpoint)
        row = self._row(result, fold, y["train"], y["validation"], result.fit_seconds)
        summary = {k: v for k, v in result.__dict__.items() if k != "epoch_rows"}
        summary["checkpoint"] = dict(result.checkpoint) if result.checkpoint else None
        epochs = list(result.epoch_rows)
        epoch_path = self.dir / "epochs" / f"fold{fold.fold}_{candidate}.csv"
        write_log_csv(epoch_path, EPOCH_COLUMNS, epochs, synthetic=self.synthetic)
        storage.write_json_atomic(self.result_path(key), {
            "result": summary, "row": row, "epochs": epochs, "determinism": determinism})
        artifacts = [self.result_path(key), epoch_path]
        if result.status == "COMPLETE":
            artifacts += [path, path.with_suffix(".json")]
        self.ledger.record(key, result.status, tuple(artifacts), error=result.error)
        LOGGER.info("end fit %s %s best_epoch=%s f1=%s %.0fs", key, result.status,
                    result.best_epoch, result.best_validation_macro_f1, result.fit_seconds)
        _mirror(self.dir, self.mirror)
        return summary, row, epochs

    def nn_family(self, fold, family, windows, scaler, scaler_sha, weights):
        done = [self.nn_candidate(fold, family, c["id"], windows, scaler, scaler_sha, weights)
                for c in self.protocol["models"][family]["candidates"]]
        selection = select_family([d[0] for d in done], family, self.protocol)
        rows = [d[1] for d in done]
        winner = next((r["candidate_id"] for r in selection if r["selected"]), None)
        if winner is None:
            return selection, rows, None, None, "", None
        path = self.dir / "models" / f"fold{fold.fold}_{winner}.pt"
        factory = lambda c: FACTORIES[family](c, self.protocol)
        seed_everything(self.seed)
        model, record = storage.load_checkpoint(path, factory, fold, scaler_sha)
        inputs = model_inputs(apply_normalizer(windows["test"], scaler), family)
        return selection, rows, predict(model, inputs), winner, record["sha256"], path

    # -- one fold-family, finished atomically ----------------------------------
    def unit(self, fold, family, windows, scaler, scaler_sha, weights) -> None:
        marker = self.dir / "units" / f"fold{fold.fold}_{family}.json"
        predictions = self.dir / "predictions" / f"fold{fold.fold}_{family}.csv"
        if marker.is_file():
            saved = json.loads(marker.read_text(encoding="utf-8"))
            if saved["run_id"] != self.run_id or (
                    saved["predictions_sha256"]
                    and storage.file_sha256(predictions) != saved["predictions_sha256"]):
                raise RunError(f"finished unit changed: {marker}")
            return
        if family == "rf":
            out = self.rf_family(fold, windows, scaler)
        else:
            out = self.nn_family(fold, family, windows, scaler, scaler_sha, weights)
        selection, rows, predicted, winner, model_sha, model_path = out
        digest = ""
        if predicted is not None:
            write_log_csv(predictions, OOF_COLUMNS, [{
                "model": family, "fold": fold.fold, "test_subject": fold.test_subject,
                "window_id": w.window_id, "true_class": w.class_id, "pred_class": int(p),
                "original_true_id": w.activity_id,
                "original_pred_id": self.schema.activity_for(int(p)).activity_id,
                "selected_config": winner,
            } for w, p in zip(windows["test"], predicted)], synthetic=self.synthetic)
            digest = storage.file_sha256(predictions)
        storage.write_json_atomic(marker, {
            "run_id": self.run_id, "fold": fold.fold, "family": family,
            "selected": winner, "selection": selection, "training_runs": rows,
            "predictions_sha256": digest, "model_sha256": model_sha,
            "model_path": str(model_path.relative_to(self.dir)) if model_path else "",
            "model_bytes": model_path.stat().st_size if model_path else 0,
            "finished_utc": _now()})
        LOGGER.info("unit done fold %d %s selected %s", fold.fold, family, winner)
        _mirror(self.dir, self.mirror)


def check_oof(rows: list[dict], expected_ids: set[str], families) -> list[str]:
    """Every family has exactly one prediction for every eligible window."""
    problems = []
    for family in families:
        ids = [r["window_id"] for r in rows if r["model"] == family]
        if len(ids) != len(set(ids)):
            problems.append(f"{family}: duplicate OOF window IDs")
        if set(ids) != expected_ids:
            problems.append(f"{family}: OOF window IDs differ from the eligible set")
    return problems


def assemble(run: _Run, out_dir: Path, folds, cohort, extra: dict) -> dict:
    """Combine finished units and write the SPEC 12.3 tables and manifest."""
    protocol = run.protocol
    families = tuple(protocol["fit_budget"]["model_families"])
    units = [json.loads((run.dir / "units" / f"fold{f.fold}_{m}.json").read_text())
             for f in folds for m in families]
    runs = [r for u in units for r in u["training_runs"]]
    selection = [r for u in units for r in u["selection"]]
    oof = [r for f in folds for m in families
           if (p := run.dir / "predictions" / f"fold{f.fold}_{m}.csv").is_file()
           for r in _read_csv(p)]
    epochs = [e for f in folds for m in ("cnn", "lstm") for c in protocol["models"][m]["candidates"]
              for e in json.loads(run.result_path((f.fold, m, c["id"])).read_text())["epochs"]]
    keys = [k for k in storage.expected_fit_keys(protocol)
            if k[0] in {f.fold for f in folds}]
    tested = {f.test_subject for f in folds}
    problems = fit_key_problems(runs, keys)
    problems += check_oof(oof, {w.window_id for w in cohort.windows
                                if w.subject_id in tested}, families)
    problems += [f"fit {r['fold']}/{r['candidate_id']} FAILED" for r in runs
                 if r["status"] != "COMPLETE"]
    out = Path(out_dir)
    tables = {"training_runs.csv": (TRAINING_RUN_COLUMNS, runs),
              "selection.csv": (SELECTION_COLUMNS, selection),
              "oof_predictions.csv": (OOF_COLUMNS, oof),
              "neural_epochs.csv": (EPOCH_COLUMNS, epochs)}
    hashes = {}
    for name, (columns, rows) in tables.items():
        write_log_csv(run.dir / "tables" / name, columns, rows, synthetic=run.synthetic)
        hashes[name] = storage.file_sha256(run.dir / "tables" / name)
        target = out / name
        if target.exists() and storage.file_sha256(target) != hashes[name]:
            raise RunError(f"{target} holds another run's results; move it aside first")
        shutil.copy2(run.dir / "tables" / name, target)
    manifest = dict(
        extra, run_id=run.run_id, status="INCOMPLETE" if problems else "COMPLETE",
        synthetic=run.synthetic, problems=problems, tables_sha256=hashes,
        n_fits=len(runs), n_selected=sum(1 for u in units if u["selected"]),
        models=[{k: u[k] for k in ("fold", "family", "selected", "model_path",
                                   "model_sha256", "model_bytes")} for u in units],
        run_directory=str(run.dir.relative_to(out)), assembled_utc=_now())
    storage.write_json_atomic(out / "manifest.json", manifest)
    _mirror(run.dir, run.mirror)
    return manifest


def run_study(data_root: Path, out_dir: Path, protocol_path: Path, *,
              mirror: Path | None = None, smoke_protocol: Protocol | None = None,
              smoke_trees: int | None = None, folds_to_run: tuple[int, ...] | None = None
              ) -> dict:
    """The frozen primary run, or (with ``smoke_protocol``) a synthetic rehearsal."""
    out = Path(out_dir)
    synthetic = smoke_protocol is not None
    if synthetic:
        if storage.SMOKE_DIR_NAME not in out.resolve().parts:
            raise RunError("a rehearsal must write under a smoke directory")
        cohort, folds, manifest = run_preflight(data_root, out, protocol_path)
        if not manifest["synthetic"]:
            raise RunError("a rehearsal accepts synthetic data only")
        protocol, run_id, run_dir, extra = smoke_protocol, "smoke", out / "run", {}
    else:
        if smoke_trees is not None or folds_to_run is not None:
            raise RunError("abbreviated settings are for synthetic rehearsals only")
        manifest = storage.require_passed_preflight(out)
        protocol = load_protocol(protocol_path)
        freeze = verify_freeze(data_root, out, protocol)
        cohort = load_cohort(data_root, protocol)
        if signal_digest(cohort.windows) != freeze["snapshot"]["preflight_signal_sha256"] \
                or manifest["protocol_sha256"] != protocol.sha256:
            raise RunError("windows or protocol differ from the frozen preflight")
        folds = resolve_from_support(class_support(cohort.index, protocol), protocol)
        run_id = freeze["run_id"]
        run_dir = out / "primary" / run_id
        extra = {"freeze": freeze, "hardware": hardware(),
                 "protocol_sha256": protocol.sha256}
    if folds_to_run is not None:
        folds = tuple(f for f in folds if f.fold in folds_to_run)
    run_dir.mkdir(parents=True, exist_ok=True)
    with open(run_dir / "lock", "w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            raise RunError(f"another runner is already using {run_dir}") from error
        run = _Run(run_dir, run_id, protocol, synthetic, smoke_trees, mirror)
        families = tuple(protocol["fit_budget"]["model_families"])
        done = 0
        for fold in folds:
            windows = {role: [w for w in cohort.windows if w.subject_id in fold.subjects(role)]
                       for role in ("train", "validation", "test")}
            path = scaler_path(run_dir / "normalization", fold)
            fitted = fit_normalizer(windows["train"], fold, protocol)
            if not path.is_file():
                save_normalizer(path, fitted, synthetic=synthetic)
            scaler = load_normalizer(path, fold)
            if scaler != fitted:
                raise RunError(f"fold {fold.fold}: saved scaler differs from a fresh fit")
            weights = class_weights(np.array([w.class_id for w in windows["train"]]))
            for family in families:
                run.unit(fold, family, windows, scaler, storage.file_sha256(path), weights)
                done += 1
                storage.write_json_atomic(run_dir / "progress.json", {
                    "units_done": done, "units_total": len(folds) * len(families),
                    "fits_recorded": len(list((run_dir / "results").glob("*.json"))),
                    "fits_total": len(folds) * 9, "updated_utc": _now()})
        return assemble(run, out, folds, cohort, extra)
