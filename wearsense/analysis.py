"""T30 (Member 2): metrics recomputed from saved out-of-fold (OOF) predictions only.

Reads ``<out>/oof_predictions.csv`` and ``<out>/manifest.json`` plus the class
mapping in ``configs/protocol.json``. It never refits a model and never reads
raw data. Scores come from ``wearsense.evaluation`` (T15): fixed labels 0..10,
any zero denominator counts as 0 (SPEC 8.5).

Writes into ``<out>/metrics/`` (or ``--metrics-dir``):

- ``pooled.csv``: per model, the primary pooled fixed-11 macro-F1 and accuracy
  (REQ-026), computed after concatenating all eight held-out sets;
- ``by_subject.csv``: per model and participant, accuracy and macro-F1 over the
  classes present in that participant's ground truth, with presence flags and
  counts (REQ-027);
- ``by_class.csv``: per model and class, TP/FP/FN, precision, recall, F1 and
  support on the pooled predictions (REQ-027);
- ``confusion_<model>_raw.csv`` and ``confusion_<model>_normalized.csv``: 11x11
  matrices, rows true class, columns predicted class, original activity order,
  zero-support rows flagged and all zero (REQ-028);
- ``analysis_manifest.json``: input and output fingerprints.

Usage: ``python -m wearsense.analysis --out results [--metrics-dir DIR]``
"""

from __future__ import annotations  # allow modern type hints on Python 3.11

import argparse  # command-line options
import csv  # reading the OOF table and writing outputs
import hashlib  # SHA-256 fingerprints
import json  # manifest and protocol files
import sys  # error messages to stderr
from collections import Counter, defaultdict  # counting and grouping rows
from datetime import datetime, timezone  # timestamp for the analysis manifest
from pathlib import Path  # file paths

import numpy as np  # matrix arithmetic

from wearsense import evaluation  # T15 scoring primitives (fixed 11 labels, zero division -> 0)

OOF_COLUMNS = ["model", "fold", "test_subject", "window_id", "true_class", "pred_class",  # required OOF columns
               "original_true_id", "original_pred_id", "selected_config"]  # as written by the runner


class AnalysisError(Exception):
    """The saved predictions cannot be scored as they are (analysis refuses)."""


# ---------------------------------------------------------------- inputs

def sha256(path: Path) -> str:
    """SHA-256 fingerprint of a file, read in 1 MiB pieces."""
    digest = hashlib.sha256()  # empty fingerprint
    with open(path, "rb") as handle:  # raw bytes
        for block in iter(lambda: handle.read(1 << 20), b""):  # one piece at a time
            digest.update(block)  # add the piece
    return digest.hexdigest()  # 64 hexadecimal characters


def load_classes(protocol_path: Path) -> list[dict]:
    """The 11 classes in class-ID order: class_id, activity_id and name."""
    protocol = json.loads(Path(protocol_path).read_text(encoding="utf-8"))  # protocol as JSON
    classes = sorted(protocol["classes"]["mapping"], key=lambda c: c["class_id"])  # order by encoded ID
    if [c["class_id"] for c in classes] != list(range(evaluation.N_CLASSES)):  # must be exactly 0..10
        raise AnalysisError("protocol class mapping is not exactly class IDs 0..10")  # refuse
    if [c["activity_id"] for c in classes] != sorted(c["activity_id"] for c in classes):  # original activity order
        raise AnalysisError("class IDs do not follow the original activity order")  # refuse
    return classes  # 11 entries


def load_families(protocol_path: Path) -> list[str]:
    """Model families in protocol order (rf, cnn, lstm)."""
    protocol = json.loads(Path(protocol_path).read_text(encoding="utf-8"))  # protocol as JSON
    return list(protocol["fit_budget"]["model_families"])  # planned families


def check_provenance(out_dir: Path) -> dict:
    """The OOF table must be the one a COMPLETE, non-synthetic run recorded."""
    manifest_path, oof_path = Path(out_dir) / "manifest.json", Path(out_dir) / "oof_predictions.csv"  # inputs
    for path in (manifest_path, oof_path):  # both are required
        if not path.is_file():  # absent
            raise AnalysisError(f"{path} not found; analyze needs a finished run")  # refuse
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))  # run manifest
    if manifest.get("status") != "COMPLETE" or manifest.get("synthetic") or manifest.get("problems"):  # clean real run only
        raise AnalysisError(f"run is not a clean primary run: status {manifest.get('status')!r}, "
                            f"synthetic {manifest.get('synthetic')!r}, problems {manifest.get('problems')!r}")  # refuse
    oof_sha = sha256(oof_path)  # fingerprint of the predictions to score
    if oof_sha != manifest.get("tables_sha256", {}).get("oof_predictions.csv"):  # must be the recorded table
        raise AnalysisError("oof_predictions.csv differs from the hash recorded in manifest.json")  # refuse
    return {"run_id": manifest.get("run_id"), "oof_sha256": oof_sha,  # provenance for outputs
            "manifest_sha256": sha256(manifest_path), "selected": {  # manifest fingerprint
                (int(m["fold"]), m["family"]): m["selected"] for m in manifest.get("models", [])}}  # chosen configs


def load_oof(oof_path: Path, classes: list[dict], families: list[str], selected: dict) -> dict[str, list[dict]]:
    """Read and validate the OOF table; returns rows grouped by model."""
    with open(oof_path, newline="", encoding="utf-8") as handle:  # open the table
        reader = csv.DictReader(handle)  # one dictionary per row
        if reader.fieldnames != OOF_COLUMNS:  # schema must be the runner's
            raise AnalysisError(f"unexpected OOF columns {reader.fieldnames}")  # refuse
        raw = list(reader)  # all rows
    activity = {c["class_id"]: c["activity_id"] for c in classes}  # class ID -> original activity ID
    problems = []  # collected problems
    rows = defaultdict(list)  # model -> rows
    for r in raw:  # each prediction
        if r["model"] not in families:  # unknown model family
            problems.append(f"unknown model {r['model']!r}")  # record it
            continue  # skip the row
        try:  # numeric fields must parse
            row = {"model": r["model"], "fold": int(r["fold"]), "subject": int(r["test_subject"]),  # identity
                   "window_id": r["window_id"], "true": int(r["true_class"]), "pred": int(r["pred_class"]),  # labels
                   "config": r["selected_config"]}  # chosen configuration
            true_id, pred_id = int(r["original_true_id"]), int(r["original_pred_id"])  # original activity IDs
        except ValueError:  # a field is not an integer
            problems.append(f"non-integer field in row {r}")  # record it
            continue  # skip the row
        for label, original, name in ((row["true"], true_id, "true"), (row["pred"], pred_id, "predicted")):  # both labels
            if activity.get(label) != original:  # outside 0..10 or mapped to the wrong activity
                problems.append(f"{row['model']} {row['window_id']}: {name} class {label} / activity {original} "
                                f"inconsistent with the 11-class mapping")  # record it
        rows[row["model"]].append(row)  # keep the row
    missing = [m for m in families if m not in rows]  # families with no predictions
    problems += [f"no predictions for model {m}" for m in missing]  # record them
    for m, group in rows.items():  # per model
        keys = Counter(r["window_id"] for r in group)  # windows per model
        problems += [f"{m} {w}: {n} predictions (duplicate)" for w, n in keys.items() if n > 1]  # duplicates
        folds = defaultdict(set)  # subject -> folds seen
        configs = defaultdict(set)  # fold -> configurations seen
        for r in group:  # each row
            folds[r["subject"]].add(r["fold"])  # record its fold
            configs[r["fold"]].add(r["config"])  # record its configuration
        problems += [f"{m} subject {s}: in folds {sorted(f)}" for s, f in folds.items() if len(f) != 1]  # one fold each
        for fold, seen in configs.items():  # each fold
            expected = selected.get((fold, m))  # manifest choice
            if seen != {expected}:  # must be exactly the selected configuration
                problems.append(f"{m} fold {fold}: configurations {sorted(seen)}, manifest selected {expected!r}")  # record it
    if not problems and len(families) > 1:  # compare models only when each is clean
        reference = {r["window_id"]: (r["fold"], r["subject"], r["true"]) for r in rows[families[0]]}  # first model
        for m in families[1:]:  # every other model
            other = {r["window_id"]: (r["fold"], r["subject"], r["true"]) for r in rows[m]}  # its windows
            if set(other) != set(reference):  # different test windows
                problems.append(f"{m} and {families[0]} were scored on different windows")  # record it
            elif other != reference:  # same windows, different fold/subject/label
                problems.append(f"{m} and {families[0]} disagree on fold, subject or true label")  # record it
    if problems:  # anything wrong
        raise AnalysisError(f"{len(problems)} OOF problem(s); first: {problems[0]}")  # refuse
    return {m: rows[m] for m in families}  # rows in protocol model order


# ---------------------------------------------------------------- metrics

def confusion_counts(matrix: np.ndarray) -> dict[str, np.ndarray]:
    """TP, FP, FN, support and predicted totals per class from a raw matrix."""
    tp = np.diag(matrix)  # correct predictions per class
    support = matrix.sum(axis=1)  # true windows per class (row totals)
    predicted = matrix.sum(axis=0)  # predictions per class (column totals)
    return {"tp": tp, "fp": predicted - tp, "fn": support - tp, "support": support, "predicted": predicted}  # counts


def row_normalize(matrix: np.ndarray) -> np.ndarray:
    """Divide each row by its total; a zero-support row stays all zero (never NaN)."""
    totals = matrix.sum(axis=1, keepdims=True)  # row totals
    return np.divide(matrix, totals, out=np.zeros(matrix.shape), where=totals > 0)  # safe division


def model_metrics(rows: list[dict]) -> dict:
    """All T30 numbers for one model from its concatenated OOF rows."""
    y_true = np.array([r["true"] for r in rows], dtype=np.int64)  # pooled true classes
    y_pred = np.array([r["pred"] for r in rows], dtype=np.int64)  # pooled predictions
    matrix = evaluation.confusion_matrix(y_true, y_pred)  # 11x11 raw counts
    table = evaluation.per_class(y_true, y_pred)  # per-class precision, recall, F1, support
    subjects = []  # per-participant results
    for subject in sorted({r["subject"] for r in rows}):  # each held-out participant
        mine = [r for r in rows if r["subject"] == subject]  # that participant's windows
        t = np.array([r["true"] for r in mine], dtype=np.int64)  # true classes
        p = np.array([r["pred"] for r in mine], dtype=np.int64)  # predictions
        scores = evaluation.subject_scores(t, p)  # supported-class macro-F1 and accuracy
        subjects.append({"fold": mine[0]["fold"], "subject": subject, **scores,  # identity and scores
                         "support": np.bincount(t, minlength=evaluation.N_CLASSES)})  # true windows per class
    return {"n": len(rows), "matrix": matrix, "per_class": table, "counts": confusion_counts(matrix),  # pooled pieces
            "macro_f1": evaluation.macro_f1(y_true, y_pred), "accuracy": evaluation.accuracy(y_true, y_pred),  # REQ-026
            "subjects": subjects}  # REQ-027


# ---------------------------------------------------------------- outputs

def _write(path: Path, header: list[str], rows: list[list]) -> None:
    """Write one CSV with Unix line endings; floats keep full precision."""
    with open(path, "w", newline="", encoding="utf-8") as handle:  # overwrite the file
        writer = csv.writer(handle, lineterminator="\n")  # CSV writer
        writer.writerow(header)  # column names
        writer.writerows([[repr(v) if isinstance(v, float) else v for v in row] for row in rows])  # data rows


def write_outputs(results: dict, classes: list[dict], folder: Path, provenance: dict) -> dict[str, str]:
    """Write all metric files; returns {file name: sha256}."""
    folder.mkdir(parents=True, exist_ok=True)  # create the metrics folder
    written = []  # names of files written
    pooled = [[m, r["n"], len(r["subjects"]), evaluation.N_CLASSES, r["macro_f1"], r["accuracy"],  # one row per model
               provenance["run_id"]] for m, r in results.items()]  # with the run ID
    _write(folder / "pooled.csv", ["model", "n_windows", "n_subjects", "n_classes_scored",  # header
                                   "macro_f1_fixed11", "accuracy", "run_id"], pooled)  # REQ-026
    written.append("pooled.csv")  # remember it
    ids = [c["class_id"] for c in classes]  # 0..10
    subject_rows = []  # by_subject.csv rows
    for m, r in results.items():  # each model
        for s in r["subjects"]:  # each participant
            present = [c for c in ids if s["support"][c] > 0]  # classes in this participant's ground truth
            subject_rows.append([m, s["fold"], s["subject"], s["n_windows"], s["accuracy"],  # identity, accuracy
                                 s["macro_f1_supported"], len(present),  # supported macro-F1 and class count
                                 ";".join(str(c) for c in present),  # present class IDs
                                 ";".join(str(int(s["support"][c])) for c in present),  # their window counts
                                 *[int(s["support"][c] > 0) for c in ids]])  # 11 presence flags
    _write(folder / "by_subject.csv", ["model", "fold", "subject_id", "n_windows", "accuracy",  # header
                                       "macro_f1_supported", "n_present_classes", "present_class_ids",
                                       "present_class_counts", *[f"present_c{c}" for c in ids]], subject_rows)  # REQ-027
    written.append("by_subject.csv")  # remember it
    class_rows = []  # by_class.csv rows
    for m, r in results.items():  # each model
        k, t = r["counts"], r["per_class"]  # counts and scores
        for c in classes:  # each class in original activity order
            i = c["class_id"]  # row index
            class_rows.append([m, i, c["activity_id"], c["name"], int(k["support"][i]), int(k["predicted"][i]),  # identity, totals
                               int(k["tp"][i]), int(k["fp"][i]), int(k["fn"][i]),  # confusion counts
                               float(t["precision"][i]), float(t["recall"][i]), float(t["f1"][i]),  # scores
                               int(k["support"][i] == 0)])  # zero-support flag
    _write(folder / "by_class.csv", ["model", "class_id", "activity_id", "activity_name", "support", "predicted",  # header
                                     "tp", "fp", "fn", "precision", "recall", "f1", "zero_support"], class_rows)  # REQ-027
    written.append("by_class.csv")  # remember it
    columns = [f"pred_{c['activity_id']}" for c in classes]  # predicted-class columns by original activity ID
    for m, r in results.items():  # each model
        raw, norm = r["matrix"], row_normalize(r["matrix"])  # counts and row proportions
        for kind, values in (("raw", raw), ("normalized", norm)):  # both versions
            body = [[c["class_id"], c["activity_id"], c["name"], int(raw[c["class_id"]].sum()),  # row identity and total
                     int(raw[c["class_id"]].sum() == 0),  # zero-support row flag
                     *[int(v) if kind == "raw" else float(v) for v in values[c["class_id"]]]]  # 11 cells
                    for c in classes]  # one row per true class
            name = f"confusion_{m}_{kind}.csv"  # file name
            _write(folder / name, ["true_class_id", "true_activity_id", "true_activity_name", "row_total",  # header
                                   "zero_support_row", *columns], body)  # REQ-028
            written.append(name)  # remember it
    hashes = {name: sha256(folder / name) for name in written}  # output fingerprints
    meta = {"task": "T30", "source": "saved OOF predictions only; no refit, no raw data",  # what this is
            "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),  # when
            "run_id": provenance["run_id"], "inputs_sha256": {"oof_predictions.csv": provenance["oof_sha256"],  # inputs
                                                             "manifest.json": provenance["manifest_sha256"]},
            "code_sha256": {"wearsense/analysis.py": sha256(Path(__file__)),  # this module
                            "wearsense/evaluation.py": sha256(Path(evaluation.__file__))},  # scoring module
            "policy": {"labels": list(range(evaluation.N_CLASSES)), "average": "macro", "zero_division": 0,  # SPEC 8.5
                       "pooled": "concatenate all held-out windows, then score",  # not a mean of subjects
                       "subject_macro_f1": "mean over classes present in that subject's ground truth"},  # REQ-027
            "counts": {m: r["n"] for m, r in results.items()}, "outputs_sha256": hashes}  # sizes and fingerprints
    (folder / "analysis_manifest.json").write_text(json.dumps(meta, indent=2, sort_keys=True) + "\n", encoding="utf-8")  # write
    return hashes  # fingerprints of the CSVs


def analyze(out_dir: Path, protocol_path: Path, metrics_dir: Path | None = None) -> dict:
    """Validate, score and write; returns the pooled scores and output hashes."""
    classes = load_classes(protocol_path)  # 11-class mapping
    families = load_families(protocol_path)  # rf, cnn, lstm
    provenance = check_provenance(out_dir)  # COMPLETE run and matching OOF hash
    rows = load_oof(Path(out_dir) / "oof_predictions.csv", classes, families, provenance["selected"])  # validated rows
    results = {m: model_metrics(rows[m]) for m in families}  # all metrics per model
    folder = Path(metrics_dir) if metrics_dir is not None else Path(out_dir) / "metrics"  # where to write
    hashes = write_outputs(results, classes, folder, provenance)  # write the files
    return {"run_id": provenance["run_id"], "metrics_dir": str(folder),  # summary for the caller
            "pooled": {m: {"n_windows": r["n"], "macro_f1_fixed11": r["macro_f1"], "accuracy": r["accuracy"]}  # REQ-026
                       for m, r in results.items()}, "outputs_sha256": hashes}  # fingerprints


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m wearsense.analysis",  # command-line options
                                     description="T30 metrics from saved OOF predictions (no refit, no raw data).")
    parser.add_argument("--out", type=Path, default=Path("results"), help="results folder of the run")  # inputs
    parser.add_argument("--protocol", type=Path, default=Path("configs/protocol.json"))  # class mapping
    parser.add_argument("--metrics-dir", type=Path, default=None, help="output folder (default: <out>/metrics)")  # outputs
    args = parser.parse_args(argv)  # read the options
    try:  # refusals become a clear message and exit code 1
        summary = analyze(args.out, args.protocol, args.metrics_dir)  # do the work
    except (AnalysisError, OSError, KeyError, json.JSONDecodeError) as error:  # bad or missing inputs
        print(f"error: analyze refused: {error}", file=sys.stderr)  # explain
        return 1  # failure
    print(json.dumps(summary, indent=2))  # show scores and fingerprints
    return 0  # success


if __name__ == "__main__":  # run as a script
    raise SystemExit(main())  # exit with the command's code
