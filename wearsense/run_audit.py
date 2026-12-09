"""T29 (Member 1 part): read-only audit of a finished primary run.

Checks, without refitting or changing any run file: 72 fit keys and statuses,
one selection per fold and family, eight scalers equal to fresh training-only
fits, 24 selected artifacts (hash, reload on CPU, and reproduction of the saved
held-out predictions), identical OOF window sets across families, labels
against the cohort, table hashes against the manifest. Writes ``audit/``.
Member 2 audits independently; this does not replace that.

Usage: ``python -m wearsense.run_audit --out <results dir of the run>``
"""

from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np
import torch

from wearsense import storage
from wearsense.config import load_protocol
from wearsense.features import extract_rf_features
from wearsense.models import make_cnn, make_lstm, model_inputs
from wearsense.normalization import apply_normalizer, fit_normalizer, load_normalizer, scaler_path
from wearsense.preflight import load_cohort
from wearsense.rf import load_model
from wearsense.runner import check_oof
from wearsense.selection import fit_key_problems
from wearsense.splits import class_support, resolve_from_support
from wearsense.training import predict

FACTORIES = {"cnn": make_cnn, "lstm": make_lstm}


def _csv(path: Path) -> list[dict[str, str]]:
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def audit_tables(runs, selection, oof, expected_keys, expected_ids, labels, families) -> list[str]:
    """Pure checks on the three tables. Returns problem strings (empty = pass)."""
    problems = fit_key_problems([{"fold": int(r["fold"]), "family": r["family"],
                                  "candidate_id": r["candidate_id"]} for r in runs], expected_keys)
    for r in runs:
        seconds, score = float(r["fit_seconds"]), float(r["best_validation_macro_f1"] or "nan")
        if r["status"] != "COMPLETE" or not math.isfinite(seconds) or seconds < 0 \
                or not math.isfinite(score):
            problems.append(f"fit {r['fold']}/{r['candidate_id']}: status/runtime/score invalid")
    chosen: dict[tuple[str, str], int] = {}
    for r in selection:
        if r["selected"] == "True":
            key = (r["fold"], r["family"])
            chosen[key] = chosen.get(key, 0) + 1
    problems += [f"fold {f} {m}: {chosen.get((str(f), m), 0)} selected"
                 for f in range(1, 9) for m in families if chosen.get((str(f), m), 0) != 1]
    problems += check_oof(oof, expected_ids, families)
    problems += [f"label mismatch {r['model']} {r['window_id']}" for r in oof
                 if labels.get(r["window_id"]) != int(r["true_class"])]
    for m in families:   # one configuration per fold, matching the selection table
        picked = {(r["fold"], r["candidate_id"]) for r in selection
                  if r["family"] == m and r["selected"] == "True"}
        used = {(r["fold"], r["selected_config"]) for r in oof if r["model"] == m}
        if picked != used:
            problems.append(f"{m}: OOF configuration differs from selection.csv")
    return problems


def audit_run(data_root: Path, out_dir: Path, protocol_path: Path) -> dict:
    out = Path(out_dir)
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    run_dir = out / manifest["run_directory"]
    protocol = load_protocol(protocol_path)
    families = tuple(protocol["fit_budget"]["model_families"])
    cohort = load_cohort(data_root, protocol)
    folds = resolve_from_support(class_support(cohort.index, protocol), protocol)
    tables = {n: _csv(out / n) for n in ("training_runs.csv", "selection.csv",
                                          "oof_predictions.csv")}
    problems, checks = [], []
    if manifest["status"] != "COMPLETE" or manifest["problems"]:
        problems.append("manifest is not COMPLETE")
    for name, digest in manifest["tables_sha256"].items():
        if storage.file_sha256(out / name) != digest:
            problems.append(f"{name} differs from manifest hash")
    labels = {w.window_id: w.class_id for w in cohort.windows}
    ids = {w.window_id for w in cohort.windows}
    problems += audit_tables(tables["training_runs.csv"], tables["selection.csv"],
                             tables["oof_predictions.csv"], storage.expected_fit_keys(protocol),
                             ids, labels, families)
    ledger = storage.FitLedger(run_dir / "fits", manifest["run_id"])
    for key in storage.expected_fit_keys(protocol):
        try:
            if not ledger.is_complete(key):
                problems.append(f"ledger {key} not COMPLETE")
        except Exception as error:  # noqa: BLE001 - report, never stop the audit
            problems.append(f"ledger {key}: {error}")
    torch.set_num_threads(1)
    torch.set_flush_denormal(True)
    by_unit = {(u["fold"], u["family"]): u for u in manifest["models"]}
    for fold in folds:
        windows = {r: [w for w in cohort.windows if w.subject_id in fold.subjects(r)]
                   for r in ("train", "validation", "test")}
        path = scaler_path(run_dir / "normalization", fold)
        saved = load_normalizer(path, fold)
        if saved != fit_normalizer(windows["train"], fold, protocol):
            problems.append(f"fold {fold.fold}: scaler differs from a fresh training-only fit")
        test = apply_normalizer(windows["test"], saved)
        for family in families:
            unit = by_unit[(fold.fold, family)]
            artifact = run_dir / unit["model_path"]
            row = {"fold": fold.fold, "family": family, "candidate": unit["selected"],
                   "hash_ok": storage.file_sha256(artifact) == unit["model_sha256"]}
            if family == "rf":
                predicted = load_model(artifact, fold).predict(extract_rf_features(test))
            else:
                model, _ = storage.load_checkpoint(
                    artifact, lambda c, f=family: FACTORIES[f](c, protocol), fold,
                    storage.file_sha256(path))
                predicted = predict(model, model_inputs(test, family))
            recorded = {r["window_id"]: int(r["pred_class"]) for r in tables["oof_predictions.csv"]
                        if r["model"] == family and int(r["fold"]) == fold.fold}
            row["n_windows"] = len(windows["test"])
            row["reproduces_saved_predictions"] = bool(
                len(recorded) == len(windows["test"]) and all(
                    recorded[w.window_id] == int(p) for w, p in zip(windows["test"], predicted)))
            checks.append(row)
            if not (row["hash_ok"] and row["reproduces_saved_predictions"]):
                problems.append(f"fold {fold.fold} {family}: artifact check failed")
    (out / "audit").mkdir(exist_ok=True)
    with open(out / "audit" / "artifact_checks.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(checks[0]))
        writer.writeheader()
        writer.writerows(checks)
    result = {"run_id": manifest["run_id"], "status": "PASS" if not problems else "FAIL",
              "problems": problems, "n_fit_rows": len(tables["training_runs.csv"]),
              "n_artifacts_checked": len(checks), "n_oof_rows": len(tables["oof_predictions.csv"]),
              "n_eligible_windows": len(ids), "auditor": "Member 1 side (Claude Code); "
              "independent Member 2 audit still required"}
    storage.write_json_atomic(out / "audit" / "audit_member1.json", result)
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m wearsense.run_audit")
    parser.add_argument("--data-root", type=Path, default=Path("data/PAMAP2_Dataset"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--protocol", type=Path, default=Path("configs/protocol.json"))
    args = parser.parse_args(argv)
    result = audit_run(args.data_root, args.out, args.protocol)
    print(result["status"], result["problems"][:10])
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
