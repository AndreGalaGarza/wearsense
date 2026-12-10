"""T29 (Member 2): independent, read-only audit of a finished primary run.

Written separately from Member 1's ``run_audit.py``; it does not import that
module or the runner, selection or storage helpers. Where it can, it checks the
run against different sources:

- fold roster: ``configs/loso_folds.csv`` (frozen, hashed in the freeze);
- eligible windows and labels: the frozen window audit
  ``results/preprocessing/window_index.csv``, cross-checked with a fresh parse of
  the raw files (``load_cohort``, reviewed at G3/G4);
- fit keys, tie rules and scaler settings: ``configs/protocol.json`` read as JSON;
- best epochs, configuration choices, fold scalers and RF features: recomputed
  here with plain Python and numpy;
- RF models: loaded with ``joblib`` directly and asked to reproduce the saved
  held-out predictions.

Writes only ``audit/audit_member2.json``, ``audit/oof_reconciliation.csv`` and
``audit/artifact_checks_member2.csv`` under the results folder (with ``--write``).

Usage: ``python -m wearsense.audit_member2 --out results [--write]``
"""

from __future__ import annotations  # allow modern type hints on Python 3.11

import argparse  # command-line options
import csv  # reading and writing the CSV tables
import hashlib  # SHA-256 file fingerprints
import json  # reading manifests, records and the protocol
import math  # finite-number checks
from collections import Counter, defaultdict  # counting keys and grouping rows
from pathlib import Path  # file paths

import numpy as np  # scaler and feature recomputation

STATUS_PASS = "PASS"  # every check ran and none found a problem
STATUS_LIMITED = "PASS_WITH_LIMITATIONS"  # no problem found, but some checks could not run here
STATUS_FAIL = "FAIL"  # at least one missing or inconsistent piece


# ---------------------------------------------------------------- small helpers

def read_csv(path: Path) -> list[dict[str, str]]:
    """All rows of a CSV file as dictionaries of strings."""
    with open(path, newline="", encoding="utf-8") as handle:  # open the table as text
        return list(csv.DictReader(handle))  # one dictionary per row


def sha256(path: Path) -> str:
    """SHA-256 fingerprint of a file, read in 1 MiB pieces."""
    digest = hashlib.sha256()  # start an empty fingerprint
    with open(path, "rb") as handle:  # read the file as raw bytes
        for block in iter(lambda: handle.read(1 << 20), b""):  # one 1 MiB piece at a time
            digest.update(block)  # add the piece to the fingerprint
    return digest.hexdigest()  # 64 hexadecimal characters


def canonical_sha256(payload) -> str:
    """Fingerprint of JSON content independent of key order and spacing."""
    text = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False)  # fixed text form
    return hashlib.sha256(text.encode("utf-8")).hexdigest()  # fingerprint of that text


def artifact_hash_status(path: Path, expected: str) -> str:
    """MATCH, MISMATCH (changed or corrupted file) or MISSING (not on this machine)."""
    if not Path(path).is_file():  # the file is not here
        return "MISSING"  # cannot be checked
    return "MATCH" if sha256(path) == expected else "MISMATCH"  # compare fingerprints


def _finite(text: str) -> bool:
    """True when a table cell holds a finite number."""
    try:  # the cell may be empty or not a number
        return math.isfinite(float(text))  # rejects nan and inf
    except (TypeError, ValueError):  # empty or malformed cell
        return False  # not a finite number


def _subjects(text: str) -> tuple[int, ...]:
    """'102;103' -> (102, 103), sorted."""
    return tuple(sorted(int(s) for s in text.split(";") if s))  # split, convert, sort


# ---------------------------------------------------------------- expected structure

def fold_roster(rows: list[dict[str, str]]) -> dict[int, dict]:
    """configs/loso_folds.csv rows -> {fold: subjects and window counts}."""
    roster = {}  # result keyed by fold number
    for r in rows:  # one row per fold
        roster[int(r["fold"])] = {  # this fold's entry
            "test": int(r["test_subject"]),  # held-out participant
            "validation": int(r["validation_subject"]),  # selection participant
            "train": _subjects(r["train_subjects"]),  # six training participants
            "n_train": int(r["n_train_windows"]),  # training windows
            "n_validation": int(r["n_validation_windows"]),  # validation windows
            "n_test": int(r["n_test_windows"]),  # test windows
        }
    return roster  # all eight folds


def expected_keys(folds, families, tie_order) -> list[tuple[int, str, str]]:
    """Every planned (fold, family, candidate) fit key, in a fixed order."""
    return [(f, m, c) for f in sorted(folds) for m in families for c in tie_order[m]]  # folds x families x configs


def _key(row: dict[str, str]) -> tuple[int, str, str]:
    """(fold, family, candidate) key of a table row."""
    return int(row["fold"]), row["family"], row["candidate_id"]  # fold as integer


# ---------------------------------------------------------------- table checks

def check_fits(runs, keys, roster, protocol_sha, seed, neural) -> list[str]:
    """training_runs.csv: exactly the planned keys, all COMPLETE and plausible."""
    problems = []  # collected problem messages
    counts = Counter(_key(r) for r in runs)  # how often each key occurs
    problems += [f"fit {k}: duplicated ({n} rows)" for k, n in counts.items() if n > 1]  # repeated keys
    problems += [f"fit {k}: missing" for k in keys if k not in counts]  # planned but absent
    problems += [f"fit {k}: not planned" for k in counts if k not in set(keys)]  # present but unplanned
    for r in runs:  # check every recorded fit
        k = _key(r)  # its key
        fold = roster.get(k[0])  # its fold's roster entry
        if r["status"] != "COMPLETE":  # failed or unknown status
            problems.append(f"fit {k}: status {r['status']}")  # report the status
        if not _finite(r["fit_seconds"]) or float(r["fit_seconds"]) < 0:  # runtime must be finite and >= 0
            problems.append(f"fit {k}: invalid runtime {r['fit_seconds']!r}")  # report the runtime
        if not _finite(r["best_validation_macro_f1"]) or not 0 <= float(r["best_validation_macro_f1"]) <= 1:  # score must be a valid F1
            problems.append(f"fit {k}: invalid validation macro-F1 {r['best_validation_macro_f1']!r}")  # report the score
        if fold is None:  # fold not in the roster
            problems.append(f"fit {k}: fold not in roster")  # cannot check subjects
            continue  # skip the subject checks
        if _subjects(r["train_subjects"]) != fold["train"]:  # wrong training people
            problems.append(f"fit {k}: training subjects {r['train_subjects']} differ from roster")  # report them
        if int(r["validation_subject"]) != fold["validation"]:  # wrong validation person
            problems.append(f"fit {k}: validation subject {r['validation_subject']} differs from roster")  # report it
        if (int(r["n_train"]), int(r["n_validation"])) != (fold["n_train"], fold["n_validation"]):  # wrong window counts
            problems.append(f"fit {k}: window counts {r['n_train']}/{r['n_validation']} differ from roster")  # report them
        if int(r["seed"]) != seed:  # seed must be the frozen one
            problems.append(f"fit {k}: seed {r['seed']}")  # report the seed
        if r["protocol_sha256"] != protocol_sha:  # fitted under another protocol
            problems.append(f"fit {k}: protocol hash differs")  # report it
        if r["scientific_status"] != "primary" or r["error"]:  # synthetic or errored fit
            problems.append(f"fit {k}: scientific_status {r['scientific_status']!r}, error {r['error']!r}")  # report both
        if k[1] in neural and not r["checkpoint_sha256"]:  # neural fits must name their checkpoint
            problems.append(f"fit {k}: no checkpoint hash")  # report it
        if k[1] not in neural and r["epochs_run"] != "1":  # RF is a single fit
            problems.append(f"fit {k}: RF epochs_run {r['epochs_run']}")  # report it
    return problems  # empty means the fit table passed


def best_epoch(history: list[tuple[int, float]]) -> tuple[int, float]:
    """Strict-best rule: highest validation F1, earliest epoch on ties."""
    best = (0, -math.inf)  # (epoch, score) before any epoch
    for epoch, score in sorted(history):  # epochs in order
        if score > best[1]:  # only a strictly greater score replaces the best
            best = (epoch, score)  # new best epoch
    return best  # earliest epoch with the maximum score


def check_histories(epochs, runs, neural) -> list[str]:
    """neural_epochs.csv: one consecutive history per neural fit, agreeing with its best epoch."""
    problems = []  # collected problem messages
    grouped = defaultdict(list)  # key -> [(epoch, validation F1)]
    for e in epochs:  # every epoch row
        if not _finite(e["validation_macro_f1"]):  # every epoch needs a finite score
            problems.append(f"history {_key(e)} epoch {e['epoch']}: nonfinite validation F1")  # report it
            continue  # cannot use this epoch
        grouped[_key(e)].append((int(e["epoch"]), float(e["validation_macro_f1"])))  # store epoch and score
    fits = {_key(r): r for r in runs if r["family"] in neural}  # neural fits from the fit table
    problems += [f"history {k}: no matching neural fit" for k in grouped if k not in fits]  # orphan history
    for k, r in sorted(fits.items()):  # each neural fit
        history = grouped.get(k)  # its epochs
        if not history:  # nothing recorded
            problems.append(f"history {k}: missing")  # report the gap
            continue  # nothing else to check
        numbers = sorted(n for n, _ in history)  # epoch numbers in order
        if numbers != list(range(1, len(numbers) + 1)):  # must be 1, 2, ..., n with no gaps or repeats
            problems.append(f"history {k}: epochs not consecutive from 1")  # report it
        if str(len(numbers)) != r["epochs_run"]:  # history length must equal epochs_run
            problems.append(f"history {k}: {len(numbers)} epochs, fit table says {r['epochs_run']}")  # report both
        epoch, score = best_epoch(history)  # recompute the kept epoch
        if str(epoch) != r["best_epoch"] or score != float(r["best_validation_macro_f1"] or "nan"):  # must match the fit table
            problems.append(f"history {k}: best epoch {epoch} ({score}) differs from fit table "
                            f"{r['best_epoch']} ({r['best_validation_macro_f1']})")  # report both
    return problems  # empty means all 48 histories passed


def select_independently(runs, tie_order) -> dict[tuple[int, str], str]:
    """Recompute each (fold, family) choice: highest validation F1, earlier configuration on ties."""
    score = {_key(r): float(r["best_validation_macro_f1"]) for r in runs if r["status"] == "COMPLETE"}  # completed scores
    chosen = {}  # (fold, family) -> candidate
    for fold, family in sorted({(k[0], k[1]) for k in score}):  # each fold and family with results
        best, best_score = None, -math.inf  # nothing chosen yet
        for candidate in tie_order[family]:  # configurations in tie-break order
            s = score.get((fold, family, candidate))  # its score, if it completed
            if s is not None and s > best_score:  # strictly better replaces; ties keep the earlier one
                best, best_score = candidate, s  # new choice
        chosen[(fold, family)] = best  # record the choice
    return chosen  # 24 choices in a complete run


def check_selection(selection, runs, tie_order) -> tuple[list[str], dict[tuple[int, str], str]]:
    """selection.csv: one chosen candidate per fold and family, equal to the recomputed choice."""
    problems = []  # collected problem messages
    run_scores = {_key(r): r["best_validation_macro_f1"] for r in runs}  # scores from the fit table
    if Counter(_key(s) for s in selection) != Counter(_key(r) for r in runs):  # same keys, same number of times
        problems.append("selection.csv keys differ from training_runs.csv keys")  # report the mismatch
    for s in selection:  # each selection row
        if run_scores.get(_key(s)) is not None and float(s["best_validation_macro_f1"]) != float(run_scores[_key(s)]):  # scores must agree
            problems.append(f"selection {_key(s)}: score differs from training_runs.csv")  # report it
    picked = defaultdict(list)  # (fold, family) -> selected candidates
    for s in selection:  # each selection row
        if s["selected"] == "True":  # marked as chosen
            picked[(int(s["fold"]), s["family"])].append(s["candidate_id"])  # record it
    chosen = select_independently(runs, tie_order)  # the choice the rules require
    for unit, candidate in sorted(chosen.items()):  # each fold and family
        marked = picked.get(unit, [])  # what selection.csv marked
        if len(marked) != 1:  # exactly one must be marked
            problems.append(f"selection {unit}: {len(marked)} candidates marked selected")  # report the count
        elif marked[0] != candidate:  # marked the wrong one
            problems.append(f"selection {unit}: marked {marked[0]}, rules choose {candidate}")  # report both
    problems += [f"selection {u}: marked but no completed fit" for u in picked if u not in chosen]  # stray marks
    return problems, chosen  # problems and the recomputed choices


def check_normalizer(record, fold, entry, channels, settings) -> list[str]:
    """One saved fold scaler: right fold and people, 18 finite parameters, scale rule applied."""
    problems = []  # collected problem messages
    tag = f"scaler fold {fold}"  # prefix for messages
    if (record["fold"], record["test_subject"]) != (fold, entry["test"]):  # belongs to another fold
        problems.append(f"{tag}: records fold {record['fold']} / test subject {record['test_subject']}")  # report it
    if tuple(sorted(record["fitted_subjects"])) != entry["train"]:  # fitted on the wrong people
        problems.append(f"{tag}: fitted on {record['fitted_subjects']}, training subjects are {list(entry['train'])}")  # report them
    if record["n_windows"] != entry["n_train"]:  # wrong number of training windows
        problems.append(f"{tag}: {record['n_windows']} windows, roster has {entry['n_train']}")  # report both
    if list(record["channels"]) != list(channels):  # channels missing or reordered
        problems.append(f"{tag}: channel list differs from protocol")  # report it
    mean, std, scale = (np.asarray(record[k], dtype=np.float64) for k in ("mean", "std", "scale"))  # the parameters
    if not (mean.shape == std.shape == scale.shape == (len(channels),)):  # 18 of each
        problems.append(f"{tag}: parameter count is not {len(channels)}")  # report it
        return problems  # cannot check values of the wrong shape
    if not (np.isfinite(mean).all() and np.isfinite(std).all() and np.isfinite(scale).all()):  # all finite
        problems.append(f"{tag}: nonfinite parameter")  # report it
    constant = std < settings["zero_variance_threshold"]  # channels that do not vary
    expected_scale = np.where(constant, settings["zero_variance_scale"], std)  # scale rule from the protocol
    if not np.array_equal(scale, expected_scale) or list(record["zero_variance"]) != constant.tolist():  # rule applied
        problems.append(f"{tag}: scale does not follow the zero-variance rule")  # report it
    if (scale <= 0).any():  # division by zero or a sign flip
        problems.append(f"{tag}: nonpositive scale")  # report it
    return problems  # empty means this scaler passed


def recompute_scaler(train_signals: np.ndarray, settings) -> tuple[np.ndarray, np.ndarray]:
    """Per-channel mean and population SD over every time step of every training window."""
    values = np.asarray(train_signals, dtype=np.float64).reshape(-1, train_signals.shape[-1])  # [windows*200, 18]
    mean = values.sum(axis=0) / len(values)  # channel means
    std = np.sqrt(((values - mean) ** 2).sum(axis=0) / (len(values) - settings["std_ddof"]))  # channel SDs (ddof from protocol)
    return mean, std  # 18 means and 18 SDs


def rf_features(normalized: np.ndarray) -> np.ndarray:
    """Independent version of the 72 RF features: per channel mean, SD, min, max."""
    values = np.asarray(normalized, dtype=np.float64)  # [N, 200, 18] in float64
    columns = []  # feature columns in channel-then-statistic order
    for c in range(values.shape[2]):  # each channel in protocol order
        x = values[:, :, c]  # [N, 200] samples of this channel
        m = x.sum(axis=1) / x.shape[1]  # mean over time
        columns += [m, np.sqrt(((x - m[:, None]) ** 2).sum(axis=1) / x.shape[1]),  # mean, population SD
                    x.min(axis=1), x.max(axis=1)]  # minimum, maximum
    return np.stack(columns, axis=1).astype(np.float32)  # [N, 72] float32


def reconcile_oof(oof, expected, roster, chosen, families, activity_of_class):
    """Check every OOF row against the frozen window audit.

    ``expected``: window_id -> {"subject", "activity_id", "class_id"}. Returns
    (problems, one reconciliation row per eligible window, support per family).
    """
    problems = []  # collected problem messages
    fold_of = {e["test"]: f for f, e in roster.items()}  # test subject -> fold
    rows_of = defaultdict(list)  # (model, window_id) -> its OOF rows
    for r in oof:  # each prediction
        if r["model"] not in families:  # unknown family
            problems.append(f"OOF row for unknown model {r['model']!r}")  # report it
            continue  # cannot place it
        rows_of[(r["model"], r["window_id"])].append(r)  # group by key
    problems += [f"OOF {k}: {len(v)} rows (duplicate)" for k, v in rows_of.items() if len(v) > 1]  # duplicated keys
    problems += [f"OOF {k}: window not in the frozen eligible set" for k in rows_of if k[1] not in expected]  # extra windows
    support = {m: Counter() for m in families}  # predictions per true class, per family
    labels = {m: {} for m in families}  # window -> (class, activity) seen by each family
    for (model, wid), group in rows_of.items():  # each key once
        w = expected.get(wid)  # what the frozen audit says
        if w is None:  # extra window, already reported
            continue  # nothing to compare with
        r = group[0]  # first row (duplicates already reported)
        tag = f"OOF {model} {wid}"  # prefix for messages
        if int(r["test_subject"]) != w["subject"] or int(r["fold"]) != fold_of.get(w["subject"]):  # wrong person or fold
            problems.append(f"{tag}: fold/subject {r['fold']}/{r['test_subject']} expected {fold_of.get(w['subject'])}/{w['subject']}")  # report both
        if int(r["true_class"]) != w["class_id"] or int(r["original_true_id"]) != w["activity_id"]:  # wrong label
            problems.append(f"{tag}: label {r['true_class']}/{r['original_true_id']} expected {w['class_id']}/{w['activity_id']}")  # report both
        pred = int(r["pred_class"])  # predicted class code
        if pred not in activity_of_class or int(r["original_pred_id"]) != activity_of_class[pred]:  # invalid or inconsistent prediction
            problems.append(f"{tag}: prediction {r['pred_class']}/{r['original_pred_id']} invalid or inconsistent")  # report it
        if r["selected_config"] != chosen.get((int(r["fold"]), model)):  # not from the chosen configuration
            problems.append(f"{tag}: configuration {r['selected_config']} is not the chosen one")  # report it
        support[model][int(r["true_class"])] += 1  # count this prediction's true class
        labels[model][wid] = (int(r["true_class"]), int(r["original_true_id"]))  # label this family saw
    for m in families:  # every family must cover every eligible window
        missing = sorted(set(expected) - set(labels[m]))  # eligible windows with no prediction
        if missing:  # some are absent
            problems.append(f"OOF {m}: {len(missing)} eligible windows missing (first: {missing[0]})")  # report the count
    for m in families[1:]:  # families must agree exactly with the first family
        if set(labels[m]) != set(labels[families[0]]):  # different window sets
            problems.append(f"OOF window sets differ between {families[0]} and {m}")  # report it
        elif labels[m] != labels[families[0]]:  # same windows, different labels
            problems.append(f"OOF labels differ between {families[0]} and {m}")  # report it
    expected_support = Counter(w["class_id"] for w in expected.values())  # class support from the frozen audit
    for m in families:  # each family's support must equal it
        if support[m] != expected_support:  # different counts
            problems.append(f"OOF {m}: class support differs from the frozen window audit")  # report it
    recon = []  # one row per eligible window
    for wid, w in sorted(expected.items(), key=lambda kv: (kv[1]["subject"], kv[0])):  # stable order
        counts = {m: len(rows_of.get((m, wid), [])) for m in families}  # rows per family
        agree = all(labels[m].get(wid) == (w["class_id"], w["activity_id"]) for m in families)  # labels match audit
        recon.append({"window_id": wid, "subject_id": w["subject"], "fold": fold_of.get(w["subject"]),  # identity
                      "activity_id": w["activity_id"], "class_id": w["class_id"],  # frozen label
                      **{f"{m}_rows": counts[m] for m in families},  # how many predictions each family has
                      "labels_agree": agree,  # all families carry the frozen label
                      "status": "OK" if agree and all(c == 1 for c in counts.values()) else "PROBLEM"})  # verdict
    return problems, recon, {m: dict(sorted(support[m].items())) for m in families}  # results


def neural_reload(artifact: Path, family: str, fold: int, entry: dict, scaler_file: Path, protocol_path: Path,
                  normalized: np.ndarray, saved: np.ndarray, expected: dict) -> tuple[dict, list[str]]:
    """Reload one selected CNN/LSTM checkpoint and compare its predictions with the saved OOF ones.

    Uses the run's own loader (``storage.load_checkpoint``: hash, fold and scaler checks) and
    architecture factories, on CPU with the run's settings (``seed_everything``: one thread).
    ``expected`` holds what the checkpoint record must say: candidate, seed and the strict-best
    epoch recomputed by this audit. Exact agreement is required; mismatches are counted, not hidden.
    """
    from types import SimpleNamespace  # minimal fold object for the loader

    from wearsense import storage  # checkpoint loader (REQ-035)
    from wearsense.config import load_protocol  # protocol for the model factories
    from wearsense.models import make_cnn, make_lstm, model_inputs  # architectures and input layout
    from wearsense.training import predict, seed_everything  # CPU inference as in the run

    problems = []  # collected problem messages
    tag = f"fold {fold} {family}"  # prefix for messages
    protocol = load_protocol(protocol_path)  # validated protocol object
    factory = {"cnn": make_cnn, "lstm": make_lstm}[family]  # architecture for this family
    spec = SimpleNamespace(fold=fold, test_subject=entry["test"], train_subjects=entry["train"])  # what the loader checks
    try:  # the loader refuses changed files, other folds and other scalers
        model, record = storage.load_checkpoint(artifact, lambda c: factory(c, protocol), spec, sha256(scaler_file))
    except storage.StorageError as error:  # refused
        return {"status": "FAIL", "reload": f"refused: {error}"}, [f"{tag}: checkpoint reload refused: {error}"]
    for field, want in (("family", family), ("candidate_id", expected["candidate"]), ("seed", expected["seed"]),  # identity
                        ("epoch", expected["best_epoch"]), ("scientific_status", "primary")):  # kept epoch, status
        if record.get(field) != want:  # record disagrees with the audit
            problems.append(f"{tag}: checkpoint record {field} {record.get(field)!r}, expected {want!r}")  # report it
    seed_everything(expected["seed"])  # same CPU settings as the run's prediction pass
    predicted = np.asarray(predict(model, model_inputs(normalized, family)), dtype=np.int64)  # reload predictions
    reproduced = int((predicted == np.asarray(saved, dtype=np.int64)).sum())  # windows that agree
    if reproduced != len(saved):  # any disagreement fails the check
        problems.append(f"{tag}: reload reproduces {reproduced}/{len(saved)} saved predictions")  # report the count
    return {"status": "PASS" if not problems else "FAIL", "reload": "ok", "checkpoint_epoch": record.get("epoch"),  # result
            "reproduced_saved_predictions": reproduced}, problems  # count and problems


# ---------------------------------------------------------------- full audit

def _local(run_dir: Path, run_id: str, recorded: str) -> Path:
    """Map an absolute path from Member 1's machine to this copy of the run folder."""
    marker = f"/results/primary/{run_id}/"  # part of the path common to both machines
    return run_dir / recorded.split(marker, 1)[1] if marker in recorded else Path(recorded)  # local equivalent


def audit_run(out_dir: Path, data_root: Path, protocol_path: Path, roster_path: Path,
              window_index_path: Path, repo_root: Path = Path(".")) -> dict:
    """Run every check. Returns the report; writes nothing."""
    from wearsense.config import load_protocol  # protocol object for load_cohort only
    from wearsense.features import extract_rf_features  # the run's own feature code, for comparison
    from wearsense.preflight import load_cohort  # raw-data parsing and windowing (G3/G4 reviewed)
    import joblib  # loading the RF artifacts

    out, problems, limitations, artifact_rows, counts = Path(out_dir), [], [], [], {}  # outputs and tallies
    protocol = json.loads(Path(protocol_path).read_text(encoding="utf-8"))  # protocol as plain JSON
    protocol_sha = canonical_sha256(protocol)  # the protocol fingerprint the run records
    families = list(protocol["fit_budget"]["model_families"])  # rf, cnn, lstm
    neural = [m for m in families if m != "rf"]  # cnn, lstm
    tie_order = protocol["selection"]["config_tie_order"]  # configuration order for ties
    budget = protocol["fit_budget"]  # planned counts (72, 48, 8, 24)
    activity_of_class = {c["class_id"]: c["activity_id"] for c in protocol["classes"]["mapping"]}  # 0..10 -> original IDs
    channels = [c["name"] for c in protocol["sensors"]["channels"]]  # 18 channel names in order

    # 1. Run manifest and freeze
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))  # run manifest
    run_id = manifest["run_id"]  # run identifier
    run_dir = out / manifest["run_directory"]  # folder with the run's files
    if manifest["status"] != "COMPLETE" or manifest["problems"] or manifest["synthetic"]:  # must be a clean real run
        problems.append(f"manifest: status {manifest['status']}, problems {manifest['problems']}, synthetic {manifest['synthetic']}")  # report it
    if (manifest["n_fits"], manifest["n_selected"]) != (budget["total_primary_fits"], budget["selected_models"]):  # planned counts
        problems.append(f"manifest: {manifest['n_fits']} fits / {manifest['n_selected']} selected")  # report them
    if manifest["protocol_sha256"] != protocol_sha:  # run used a different protocol
        problems.append("manifest: protocol hash differs from configs/protocol.json")  # report it
    if run_dir.name != run_id:  # folder must be named after the run
        problems.append(f"manifest: run directory {run_dir.name} is not run {run_id}")  # report it
    freeze_path = run_dir.parent / "freeze.json"  # freeze record written before training
    freeze = json.loads(freeze_path.read_text(encoding="utf-8")) if freeze_path.is_file() else None  # load it if present
    if freeze != manifest["freeze"]:  # manifest must carry the same freeze
        problems.append("freeze.json missing or differs from the manifest's freeze")  # report it
    snapshot = manifest["freeze"]["snapshot"]  # frozen fingerprints
    for name in ("configs/protocol.json", "configs/loso_folds.csv"):  # frozen configuration files
        if sha256(Path(repo_root) / name) != snapshot["files"][name]:  # changed since the freeze
            problems.append(f"{name} differs from the frozen copy")  # report it
    for name, digest in snapshot["sources"].items():  # frozen raw data files
        status = artifact_hash_status(Path(data_root) / "Protocol" / name, digest)  # compare with this copy
        if status != "MATCH":  # changed or absent
            problems.append(f"raw file {name}: {status}")  # report it
    counts["raw_files_matching_freeze"] = len(snapshot["sources"])  # number checked

    # 2. Result tables: fingerprints and the run-folder copies
    for name, digest in manifest["tables_sha256"].items():  # four tables
        for where in (out / name, run_dir / "tables" / name):  # top-level copy and run-folder copy
            if artifact_hash_status(where, digest) != "MATCH":  # must equal the manifest
                problems.append(f"{where}: differs from the manifest hash")  # report it
    roster = fold_roster(read_csv(Path(roster_path)))  # frozen fold roster
    runs = read_csv(out / "training_runs.csv")  # 72 fit rows
    selection = read_csv(out / "selection.csv")  # 72 selection rows
    epochs = read_csv(out / "neural_epochs.csv")  # all neural epochs
    oof = read_csv(out / "oof_predictions.csv")  # 25,311 predictions
    keys = expected_keys(roster, families, tie_order)  # 72 planned keys
    if len(keys) != budget["total_primary_fits"]:  # roster and protocol must give 72
        problems.append(f"{len(keys)} planned keys, protocol budget is {budget['total_primary_fits']}")  # report it

    # 3. Fits, histories and selection
    seed = protocol["reproducibility"]["seed"]  # frozen seed (42)
    problems += check_fits(runs, keys, roster, protocol_sha, seed, neural)  # fit table
    problems += check_histories(epochs, runs, neural)  # epoch histories
    selection_problems, chosen = check_selection(selection, runs, tie_order)  # configuration choices
    problems += selection_problems  # add them
    run_row = {_key(r): r for r in runs}  # fit rows by key
    histories = {(int(e["fold"]), e["candidate_id"]) for e in epochs}  # distinct neural histories
    counts["fit_keys"] = len(set(run_row) & set(keys))  # planned keys found
    counts["nn_histories"] = len(histories)  # histories found
    if counts["nn_histories"] != budget["neural_histories"]:  # must be 48
        problems.append(f"{counts['nn_histories']} neural histories, expected {budget['neural_histories']}")  # report it
    verified, unavailable = Counter(), Counter()  # fit-record artifacts checked or not present here
    for f, m, c in keys:  # each planned fit
        record_path = run_dir / "fits" / f"fold{f}_{m}_{c}.json"  # its fit record
        result_path = run_dir / "results" / f"fold{f}_{m}_{c}.json"  # its result record
        if not record_path.is_file() or not result_path.is_file():  # both must exist
            problems.append(f"fit ({f}, {m}, {c}): fit or result record missing")  # report it
            continue  # nothing more to check
        record = json.loads(record_path.read_text(encoding="utf-8"))  # fit record
        if (record["fold"], record["family"], record["candidate_id"], record["status"], record["run_id"]) != (f, m, c, "COMPLETE", run_id):  # identity and status
            problems.append(f"fit record ({f}, {m}, {c}): identity or status differs")  # report it
        for recorded, digest in record["artifacts"].items():  # files the fit wrote
            local = _local(run_dir, run_id, recorded)  # this machine's copy
            status = artifact_hash_status(local, digest)  # compare
            kind = local.suffix  # .csv, .json or .pt
            if status == "MATCH":  # verified
                verified[kind] += 1  # count it
            elif status == "MISSING" and local.parent.name == "models":  # model files are not in git
                unavailable[kind] += 1  # count it
            else:  # changed, or a non-model file absent
                problems.append(f"fit ({f}, {m}, {c}): {local.relative_to(run_dir)} {status}")  # report it
        row = json.loads(result_path.read_text(encoding="utf-8"))["row"]  # fit row as written at the time
        table = run_row.get((f, m, c), {})  # the same fit in training_runs.csv
        for field in ("status", "best_validation_macro_f1", "best_epoch", "epochs_run", "checkpoint_sha256", "fit_seconds"):  # fields that must agree
            a, b = row.get(field), table.get(field)  # record value, table value
            same = (a is None and b == "") or (str(a) == b) or (_finite(b) and a is not None and float(a) == float(b))  # equal as text or number
            if not same:  # disagreement
                problems.append(f"fit ({f}, {m}, {c}): {field} record {a!r} vs table {b!r}")  # report it
    counts["fit_record_artifacts_verified"] = dict(verified)  # e.g. epoch CSVs and result JSONs
    counts["fit_record_artifacts_not_present"] = dict(unavailable)  # model files not on this machine
    epoch_files = sorted((run_dir / "epochs").glob("fold*_*.csv"))  # per-fit history files
    if len(epoch_files) != budget["neural_histories"]:  # must be 48
        problems.append(f"{len(epoch_files)} epoch files, expected {budget['neural_histories']}")  # report it
    if sum(len(read_csv(p)) for p in epoch_files) != len(epochs):  # same rows as the combined table
        problems.append("epoch files and neural_epochs.csv have different row counts")  # report it

    # 4. Eligible windows: frozen audit vs a fresh parse of the raw data
    frozen = {r["window_id"]: {"subject": int(r["subject_id"]), "activity_id": int(r["activity_id"]),  # eligible windows
                               "class_id": int(r["class_id"])}  # with their labels
              for r in read_csv(Path(window_index_path)) if r["eligible"] == "1"}  # eligible only
    cohort = load_cohort(Path(data_root), load_protocol(Path(protocol_path)))  # fresh parse of the raw files
    fresh = {w.window_id: {"subject": w.subject_id, "activity_id": w.activity_id, "class_id": w.class_id}  # same fields
             for w in cohort.windows}  # from the raw data
    if fresh != frozen:  # must be identical
        problems.append(f"eligible windows: fresh parse ({len(fresh)}) differs from frozen audit ({len(frozen)})")  # report it
    per_subject = Counter(w["subject"] for w in frozen.values())  # windows per participant
    for f, e in roster.items():  # roster counts must follow from the windows
        if (per_subject[e["test"]], per_subject[e["validation"]], sum(per_subject[s] for s in e["train"])) != (e["n_test"], e["n_validation"], e["n_train"]):  # counts per split
            problems.append(f"roster fold {f}: window counts differ from the frozen audit")  # report it
    counts["eligible_windows"] = len(frozen)  # 8,437 expected

    # 5. OOF reconciliation
    oof_problems, recon, support = reconcile_oof(oof, frozen, roster, chosen, families, activity_of_class)  # check every prediction
    problems += oof_problems  # add them
    counts["oof_rows"] = len(oof)  # 3 x eligible windows expected
    counts["class_support"] = support  # per family, per class

    # 6. Fold scalers, units and selected artifacts
    by_subject = defaultdict(list)  # participant -> windows in subject and row order
    for w in cohort.windows:  # every eligible window
        by_subject[w.subject_id].append(w)  # group by participant
    units = {(u["fold"], u["family"]): u for u in manifest["models"]}  # manifest entries for selected models
    if len(units) != budget["selected_models"]:  # must be 24
        problems.append(f"manifest lists {len(units)} selected models, expected {budget['selected_models']}")  # report it
    scaler_files = sorted((run_dir / "normalization").glob("fold_*.json"))  # saved scalers
    if len(scaler_files) != budget["fold_scalers"]:  # must be 8
        problems.append(f"{len(scaler_files)} scaler files, expected {budget['fold_scalers']}")  # report it
    max_scaler_diff = 0.0  # largest difference from the recomputed scalers
    oof_pred = {(r["model"], r["window_id"]): int(r["pred_class"]) for r in oof}  # saved predictions by key
    for f, e in sorted(roster.items()):  # each fold
        path = run_dir / "normalization" / f"fold_{e['test']}.json"  # its scaler file
        record = json.loads(path.read_text(encoding="utf-8"))  # saved scaler
        problems += check_normalizer(record, f, e, channels, protocol["normalization"])  # structural checks
        train = np.stack([w.signal for s in e["train"] for w in by_subject[s]])  # training windows only
        mean, std = recompute_scaler(train, protocol["normalization"])  # recomputed here
        diff = max(np.abs(mean - record["mean"]).max(), np.abs(std - record["std"]).max())  # largest difference
        max_scaler_diff = max(max_scaler_diff, float(diff))  # keep the largest over folds
        if not (np.allclose(mean, record["mean"], rtol=1e-10, atol=1e-12) and np.allclose(std, record["std"], rtol=1e-10, atol=1e-12)):  # must agree
            problems.append(f"scaler fold {f}: differs from a training-only recomputation (max {diff:.3g})")  # report it
        test_windows = by_subject[e["test"]]  # held-out windows, in OOF order
        normalized = ((np.stack([w.signal for w in test_windows]).astype(np.float64)  # test signals in float64
                       - np.array(record["mean"])) / np.array(record["scale"])).astype(np.float32)  # fold scaling, as in the run
        for m in families:  # each family's selected model in this fold
            unit = units.get((f, m))  # manifest entry
            unit_file = run_dir / "units" / f"fold{f}_{m}.json"  # unit record
            row = {"fold": f, "family": m, "candidate": unit["selected"] if unit else "", "n_test_windows": len(test_windows)}  # report row
            if unit is None or not unit_file.is_file():  # entry or record missing
                problems.append(f"fold {f} {m}: selected-model entry or unit record missing")  # report it
                artifact_rows.append({**row, "status": "MISSING_RECORD"})  # record it
                continue  # nothing more to check
            unit_record = json.loads(unit_file.read_text(encoding="utf-8"))  # unit record
            if (unit_record["selected"], unit_record["model_sha256"], unit_record["model_path"]) != (unit["selected"], unit["model_sha256"], unit["model_path"]):  # record must equal manifest
                problems.append(f"fold {f} {m}: unit record differs from manifest")  # report it
            if unit["selected"] != chosen.get((f, m)):  # manifest must hold the rule-based choice
                problems.append(f"fold {f} {m}: manifest selected {unit['selected']}, rules choose {chosen.get((f, m))}")  # report it
            if m in neural and unit["model_sha256"] != run_row.get((f, m, unit["selected"]), {}).get("checkpoint_sha256"):  # checkpoint named in the fit table
                problems.append(f"fold {f} {m}: manifest model hash differs from the fit table checkpoint hash")  # report it
            pred_path = run_dir / "predictions" / f"fold{f}_{m}.csv"  # per-fold prediction file
            if artifact_hash_status(pred_path, unit_record.get("predictions_sha256", "")) != "MATCH":  # must equal the unit record
                problems.append(f"fold {f} {m}: prediction file differs from the unit record hash")  # report it
            elif read_csv(pred_path) != [r for r in oof if r["model"] == m and int(r["fold"]) == f]:  # must equal the OOF rows
                problems.append(f"fold {f} {m}: prediction file differs from oof_predictions.csv rows")  # report it
            artifact = run_dir / unit["model_path"]  # the selected model file
            status = artifact_hash_status(artifact, unit["model_sha256"])  # fingerprint check
            row["hash"] = status  # record it
            if status == "MISSING":  # not on this machine
                limitations.append(f"fold {f} {m}: {unit['model_path']} not available to Member 2; hash and reload not checked")  # note it
                artifact_rows.append({**row, "status": "NOT_AVAILABLE"})  # record it
                continue  # cannot reload
            if status == "MISMATCH":  # changed or corrupted
                problems.append(f"fold {f} {m}: {unit['model_path']} hash MISMATCH")  # report it
                artifact_rows.append({**row, "status": "FAIL"})  # record it
                continue  # do not load a changed file
            if m != "rf":  # neural: reload the checkpoint and reproduce the saved predictions
                history = [(int(x["epoch"]), float(x["validation_macro_f1"])) for x in epochs  # this fit's epochs
                           if _key(x) == (f, m, unit["selected"])]
                saved_pred = np.array([oof_pred[(m, w.window_id)] for w in test_windows])  # saved OOF predictions
                result, found = neural_reload(artifact, m, f, e, path, protocol_path, normalized, saved_pred,  # reload
                                              {"candidate": unit["selected"], "seed": seed,  # expected identity
                                               "best_epoch": best_epoch(history)[0]})  # strict-best epoch, recomputed
                problems += found  # add any problems
                artifact_rows.append({**row, **result})  # record the outcome
                continue  # next family
            side = json.loads(artifact.with_suffix(".json").read_text(encoding="utf-8"))  # RF provenance record
            if (side["fold"], side["test_subject"], side["validation_subject"], tuple(sorted(side["train_subjects"])),  # fold and people
                    side["candidate_id"], side["sha256"], side["seed"]) != (f, e["test"], e["validation"], e["train"],  # against the roster
                                                                            unit["selected"], unit["model_sha256"], seed):  # choice, hash, seed
                problems.append(f"fold {f} rf: provenance record differs from roster/manifest")  # report it
            model = joblib.load(artifact)  # load the fitted forest
            mine = rf_features(normalized)  # features computed here
            theirs = extract_rf_features(normalized)  # features from the run's code
            saved = np.array([oof_pred[("rf", w.window_id)] for w in test_windows])  # predictions saved by the run
            pred_theirs = model.predict(theirs).astype(int)  # reload prediction, run's features
            pred_mine = model.predict(mine).astype(int)  # reload prediction, independent features
            row.update({"feature_max_abs_diff": float(np.abs(mine - theirs).max()),  # agreement of the two feature codes
                        "reproduced_run_features": int((pred_theirs == saved).sum()),  # windows reproduced
                        "reproduced_member2_features": int((pred_mine == saved).sum())})  # windows reproduced
            ok = row["reproduced_run_features"] == len(test_windows)  # every saved prediction reproduced
            if not ok:  # some differ
                problems.append(f"fold {f} rf: reload reproduces {row['reproduced_run_features']}/{len(test_windows)} saved predictions")  # report it
            artifact_rows.append({**row, "status": "PASS" if ok else "FAIL"})  # record it
    counts["max_scaler_abs_diff"] = max_scaler_diff  # largest scaler difference
    counts["artifacts"] = dict(Counter(r["status"] for r in artifact_rows))  # artifact outcomes

    status = STATUS_FAIL if problems else (STATUS_LIMITED if limitations else STATUS_PASS)  # overall verdict
    return {"run_id": run_id, "status": status, "auditor": "Member 2 (independent; Claude Code under Member 2's direction)",  # identity
            "problems": problems, "limitations": limitations, "counts": counts,  # findings
            "inputs_sha256": {n: sha256(out / n) for n in ("manifest.json", "training_runs.csv", "selection.csv",  # what was audited
                                                           "neural_epochs.csv", "oof_predictions.csv")},  # main tables
            "_reconciliation": recon, "_artifacts": artifact_rows}  # rows for the CSV outputs


def write_outputs(report: dict, out_dir: Path) -> dict[str, str]:
    """Write the three audit files; returns their fingerprints."""
    folder = Path(out_dir) / "audit"  # audit folder
    folder.mkdir(exist_ok=True)  # create if needed
    paths = {}  # name -> path
    for name, rows in (("oof_reconciliation.csv", report["_reconciliation"]), ("artifact_checks_member2.csv", report["_artifacts"])):  # two tables
        fields = list(dict.fromkeys(k for r in rows for k in r))  # every column, first-seen order
        with open(folder / name, "w", newline="", encoding="utf-8") as handle:  # write the table
            writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")  # CSV writer
            writer.writeheader()  # column names
            writer.writerows(rows)  # data rows
        paths[name] = folder / name  # remember the path
    summary = {k: v for k, v in report.items() if not k.startswith("_")}  # report without the row lists
    summary["outputs_sha256"] = {n: sha256(p) for n, p in paths.items()}  # fingerprints of the CSVs
    (folder / "audit_member2.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")  # write the summary
    return {**summary["outputs_sha256"], "audit_member2.json": sha256(folder / "audit_member2.json")}  # all fingerprints


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m wearsense.audit_member2")  # command-line options
    parser.add_argument("--out", type=Path, required=True, help="results folder of the run")  # results folder
    parser.add_argument("--data-root", type=Path, default=Path("data/PAMAP2_Dataset"))  # raw data
    parser.add_argument("--protocol", type=Path, default=Path("configs/protocol.json"))  # frozen protocol
    parser.add_argument("--folds", type=Path, default=Path("configs/loso_folds.csv"))  # frozen roster
    parser.add_argument("--window-index", type=Path, default=Path("results/preprocessing/window_index.csv"))  # frozen window audit
    parser.add_argument("--write", action="store_true", help="write the audit files (default: print only)")  # opt-in writing
    args = parser.parse_args(argv)  # read the options
    report = audit_run(args.out, args.data_root, args.protocol, args.folds, args.window_index)  # run the audit
    print(json.dumps({k: v for k, v in report.items() if not k.startswith("_")}, indent=2))  # show the summary
    if args.write:  # only when asked
        print(json.dumps(write_outputs(report, args.out), indent=2))  # write and show fingerprints
    return 1 if report["status"] == STATUS_FAIL else 0  # nonzero exit on failure


if __name__ == "__main__":  # run as a script
    raise SystemExit(main())  # exit with the audit's code
