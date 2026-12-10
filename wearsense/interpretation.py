"""T32 (Member 2): grouped RF sensor-channel permutation importance (REQ-031, SPEC 8.7).

Post-selection and descriptive only. For each of the 8 selected random forests
(one per fold) and each of the 18 channels, the channel's four RF feature columns
(mean, std, min, max) are shuffled together with one shared row permutation of
the held-out participant's windows; the other 68 columns are left unchanged.
This is repeated 5 times. Each repeat records the drop in that participant's
supported-class macro-F1: ``delta = baseline - permuted`` (negative values kept).

Nothing is refitted. The forests, fold scalers and test windows are those of the
frozen primary run: the baseline predictions must equal the saved OOF predictions
window by window, or the analysis refuses.

Permutation for (participant s, channel c, repeat r):
``numpy.random.default_rng([42, s, c, r]).permutation(n_windows)``. Its SHA-256
is saved with each repeat so any row can be re-derived and checked.

Writes into ``--out-dir`` (PLAN default ``results/interpretability``):

- ``rf_permutation_repeats.csv``: 720 rows (8 x 18 x 5), signed deltas;
- ``rf_permutation_baselines.csv``: 8 unpermuted participant scores vs OOF;
- ``rf_permutation_by_subject_channel.csv``: 144 rows, five-repeat mean/SD/range;
- ``rf_permutation_channel_summary.csv``: 18 rows, each participant weighted equally;
- ``rf_permutation_location_summary.csv``: 3 rows, mean of six channel scores
  (a summary of channel scores, not a whole-location ablation);
- ``rf_permutation_manifest.json``: settings, caveats, input/output fingerprints.

Usage: ``python -m wearsense.interpretation --out results --out-dir results/interpretability``
"""

from __future__ import annotations  # allow modern type hints on Python 3.11

import argparse  # command-line options
import csv  # reading the OOF table and writing outputs
import hashlib  # SHA-256 fingerprints
import json  # manifests and protocol
import math  # square root for standard deviations
import sys  # error messages to stderr
from datetime import datetime, timezone  # timestamp for the manifest
from pathlib import Path  # file paths

import numpy as np  # feature matrices and permutations

from wearsense import evaluation  # supported-class macro-F1 (T15)

CAVEATS = [  # wording that must accompany every use of these numbers (SPEC 8.7, 9 item 7)
    "Descriptive, post-selection analysis on held-out participants; it did not and cannot influence any model, "
    "feature or selection choice.",  # no feedback
    "A drop measures how much this fitted forest's score relied on that channel's four features in this "
    "participant's windows; it is not a causal effect of the sensor and not a retrained ablation.",  # noncausal
    "Correlated channels can stand in for each other, so a small, zero or negative drop does not show a channel "
    "carries no information.",  # correlation caveat
    "Permuting one channel's features can create feature combinations that never occur in real movement.",  # off-distribution
    "Location rows average the six channel scores of that location; no location's channels were permuted "
    "together.",  # location label
]


class InterpretationError(Exception):
    """The inputs cannot support the analysis as they are (analysis refuses)."""


# ---------------------------------------------------------------- core (pure, testable)

def derive_permutation(seed: int, subject: int, channel: int, repeat: int, n: int) -> np.ndarray:
    """The fixed row permutation for one (participant, channel, repeat)."""
    return np.random.default_rng([seed, subject, channel, repeat]).permutation(n)  # documented derivation


def permutation_sha256(perm: np.ndarray) -> str:
    """Fingerprint of a permutation (int64 bytes) so it can be re-derived and checked."""
    return hashlib.sha256(np.asarray(perm, dtype=np.int64).tobytes()).hexdigest()  # 64 hex characters


def permute_group(x: np.ndarray, columns: tuple[int, ...], perm: np.ndarray) -> np.ndarray:
    """Copy of x where only ``columns`` are reordered, all by the same row permutation."""
    out = x.copy()  # never change the caller's matrix
    cols = list(columns)  # index list for fancy indexing
    out[:, cols] = x[perm][:, cols]  # one shared permutation for all four columns
    return out  # other columns identical to x


def check_groups(groups: dict[str, tuple[int, ...]], channels: list[str], n_stats: int) -> None:
    """Independent check of the feature grouping: channel c owns columns n*c .. n*c+n-1."""
    if list(groups) != channels:  # same channels, same order
        raise InterpretationError("feature groups do not list the 18 protocol channels in order")  # refuse
    for c, name in enumerate(channels):  # each channel
        if tuple(groups[name]) != tuple(range(n_stats * c, n_stats * (c + 1))):  # contiguous block
            raise InterpretationError(f"channel {name}: feature columns {groups[name]} are not {n_stats * c}..")  # refuse


def channel_importance(model, x: np.ndarray, y: np.ndarray, groups: list[tuple[int, str, tuple[int, ...]]],
                       subject: int, seed: int, n_repeats: int) -> tuple[float, np.ndarray, list[dict]]:
    """Baseline score, baseline predictions and one row per (channel, repeat) for one participant."""
    base_pred = np.asarray(model.predict(x)).astype(np.int64)  # unpermuted predictions
    baseline = evaluation.subject_scores(y, base_pred)["macro_f1_supported"]  # supported-class macro-F1
    rows = []  # repeat records
    identity = np.arange(len(x))  # unshuffled order, to count rows that moved
    for channel_id, name, columns in groups:  # each channel
        for repeat in range(n_repeats):  # each repeat
            perm = derive_permutation(seed, subject, channel_id, repeat, len(x))  # fixed permutation
            pred = np.asarray(model.predict(permute_group(x, columns, perm))).astype(np.int64)  # permuted predictions
            score = evaluation.subject_scores(y, pred)["macro_f1_supported"]  # permuted score
            rows.append({"channel_id": channel_id, "channel": name, "feature_columns": ";".join(map(str, columns)),  # identity
                         "repeat": repeat, "rng_entropy": f"{seed};{subject};{channel_id};{repeat}",  # derivation
                         "permutation_sha256": permutation_sha256(perm),  # fingerprint
                         "n_rows_moved": int((perm != identity).sum()),  # 0 would mean an identity permutation
                         "baseline_macro_f1": baseline, "permuted_macro_f1": score,  # scores
                         "delta": baseline - score})  # signed drop, never clipped
    return baseline, base_pred, rows  # results for this participant


def _sd(values: list[float]) -> float:
    """Sample standard deviation (n - 1); 0 for a single value."""
    if len(values) < 2:  # not defined
        return 0.0  # report no spread
    mean = sum(values) / len(values)  # center
    return math.sqrt(sum((v - mean) ** 2 for v in values) / (len(values) - 1))  # spread


def summarize(repeats: list[dict], location_of: dict[str, str]) -> tuple[list[dict], list[dict], list[dict]]:
    """Per participant/channel, per channel (equal participants) and per location (mean of six channels)."""
    cells = {}  # (fold, subject, channel_id) -> deltas
    names = {}  # channel_id -> name
    for r in repeats:  # each repeat
        cells.setdefault((r["fold"], r["test_subject"], r["channel_id"]), []).append(r["delta"])  # group
        names[r["channel_id"]] = r["channel"]  # remember the name
    by_cell = []  # participant x channel rows
    for (fold, subject, cid), deltas in sorted(cells.items()):  # stable order
        by_cell.append({"fold": fold, "test_subject": subject, "channel_id": cid, "channel": names[cid],  # identity
                        "location": location_of[names[cid]], "n_repeats": len(deltas),  # context
                        "mean_delta": sum(deltas) / len(deltas), "sd_delta": _sd(deltas),  # center and spread
                        "min_delta": min(deltas), "max_delta": max(deltas)})  # range
    by_channel = []  # one row per channel
    for cid in sorted(names):  # each channel
        means = [c["mean_delta"] for c in by_cell if c["channel_id"] == cid]  # one value per participant
        by_channel.append({"channel_id": cid, "channel": names[cid], "location": location_of[names[cid]],  # identity
                           "n_subjects": len(means), "mean_of_subject_means": sum(means) / len(means),  # equal weights
                           "sd_across_subjects": _sd(means), "min_subject_mean": min(means),  # spread
                           "max_subject_mean": max(means),  # range
                           "n_subjects_positive": sum(m > 0 for m in means),  # drops
                           "n_subjects_zero_or_negative": sum(m <= 0 for m in means)})  # no drop or a gain
    by_location = []  # one row per location
    for location in dict.fromkeys(location_of.values()):  # hand, chest, ankle in protocol order
        per_subject = []  # mean of six channel means per participant
        for fold, subject in sorted({(c["fold"], c["test_subject"]) for c in by_cell}):  # each participant
            six = [c["mean_delta"] for c in by_cell if c["test_subject"] == subject and c["location"] == location]  # its channels
            per_subject.append(sum(six) / len(six))  # within-participant average
        by_location.append({"location": location,  # identity
                            "summary_type": "mean of six channel scores per participant, then mean across "
                                            "participants (NOT a whole-location permutation or ablation)",  # label
                            "n_channels": sum(v == location for v in location_of.values()),  # six
                            "n_subjects": len(per_subject),  # eight
                            "mean_across_subjects": sum(per_subject) / len(per_subject),  # equal weights
                            "sd_across_subjects": _sd(per_subject), "min_subject_value": min(per_subject),  # spread
                            "max_subject_value": max(per_subject)})  # range
    return by_cell, by_channel, by_location  # three summary tables


# ---------------------------------------------------------------- the primary run

def _sha(path: Path) -> str:
    """SHA-256 fingerprint of a file, read in 1 MiB pieces."""
    digest = hashlib.sha256()  # empty fingerprint
    with open(path, "rb") as handle:  # raw bytes
        for block in iter(lambda: handle.read(1 << 20), b""):  # one piece at a time
            digest.update(block)  # add it
    return digest.hexdigest()  # hex string


def _write(path: Path, rows: list[dict]) -> None:
    """Write dictionaries as CSV; floats keep full precision."""
    with open(path, "w", newline="", encoding="utf-8") as handle:  # overwrite
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")  # columns from first row
        writer.writeheader()  # header
        writer.writerows([{k: repr(v) if isinstance(v, float) else v for k, v in r.items()} for r in rows])  # data


def run_importance(out: Path, data_root: Path, protocol_path: Path, roster_path: Path, out_dir: Path) -> dict:
    """Compute and write the T32 tables for the frozen primary run."""
    from wearsense.config import load_protocol  # validated protocol object
    from wearsense.features import STATISTICS, channel_groups, feature_names, extract_rf_features  # T14 features
    from wearsense.normalization import apply_normalizer, load_normalizer  # fold scalers
    from wearsense.preflight import load_cohort  # raw-data parsing (read-only)
    from wearsense.rf import load_model  # hash- and fold-checked RF loader
    from wearsense.splits import FoldSpec  # fold description

    out = Path(out)  # results folder
    protocol = load_protocol(Path(protocol_path))  # frozen protocol
    settings = protocol["importance"]  # REQ-031 settings
    if (settings["model_family"], settings["refit"], settings["clip_negative_deltas"],  # fixed method
            settings["delta"], settings["subject_weighting"]) != ("rf", False, False, "baseline_minus_permuted", "equal"):
        raise InterpretationError(f"protocol importance settings differ from the implemented method: {settings}")  # refuse
    seed, n_repeats = int(settings["rng_seed"]), int(settings["n_repeats"])  # 42 and 5
    channels = [c["name"] for c in protocol["sensors"]["channels"]]  # 18 names in order
    location_of = {name: name.split("_")[0] for name in channels}  # hand / chest / ankle prefix
    if sorted(set(location_of.values())) != sorted(protocol["sensors"]["locations"]):  # prefixes must be the locations
        raise InterpretationError("channel names do not start with the protocol sensor locations")  # refuse
    groups = channel_groups(protocol)  # Member 1's grouping (T14)
    check_groups(groups, channels, int(settings["features_per_channel"]))  # independent check
    names = feature_names(protocol)  # 72 feature names
    for name, cols in groups.items():  # names must agree with the grouping
        if [names[i] for i in cols] != [f"{name}__{s}" for s in STATISTICS]:  # mean, std, min, max of this channel
            raise InterpretationError(f"feature names for {name} do not match its columns")  # refuse
    group_list = [(i, name, tuple(groups[name])) for i, name in enumerate(channels)]  # (id, name, columns)

    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))  # run manifest
    if manifest["status"] != "COMPLETE" or manifest["synthetic"] or manifest["problems"]:  # clean real run only
        raise InterpretationError("run is not a clean COMPLETE primary run")  # refuse
    oof_path = out / "oof_predictions.csv"  # saved predictions
    if _sha(oof_path) != manifest["tables_sha256"]["oof_predictions.csv"]:  # must be the recorded table
        raise InterpretationError("oof_predictions.csv differs from the manifest hash")  # refuse
    run_dir = out / manifest["run_directory"]  # run folder
    rf_units = {int(m["fold"]): m for m in manifest["models"] if m["family"] == "rf"}  # selected forests
    with open(oof_path, newline="", encoding="utf-8") as handle:  # read RF predictions
        saved = {r["window_id"]: int(r["pred_class"]) for r in csv.DictReader(handle) if r["model"] == "rf"}  # window -> prediction
    with open(roster_path, newline="", encoding="utf-8") as handle:  # frozen fold roster
        roster = list(csv.DictReader(handle))  # eight rows
    folds = [FoldSpec(fold=int(r["fold"]), test_subject=int(r["test_subject"]),  # rebuild each fold
                      initial_validation_subject=int(r["initial_validation_subject"]),
                      validation_subject=int(r["validation_subject"]),
                      train_subjects=tuple(int(s) for s in r["train_subjects"].split(";")), reason=r["reason"])
             for r in roster]
    if sorted(f.fold for f in folds) != sorted(rf_units) or len(folds) != 8:  # one forest per fold
        raise InterpretationError("roster folds and selected RF models differ")  # refuse

    cohort = load_cohort(Path(data_root), protocol)  # read-only parse of the raw files
    for name, digest in manifest["freeze"]["snapshot"]["sources"].items():  # raw files must be the frozen ones
        if _sha(Path(data_root) / "Protocol" / name) != digest:  # changed
            raise InterpretationError(f"raw file {name} differs from the freeze")  # refuse
    repeats, baselines, inputs = [], [], {"oof_predictions.csv": _sha(oof_path), "manifest.json": _sha(out / "manifest.json")}  # outputs
    for fold in sorted(folds, key=lambda f: f.fold):  # each fold in order
        unit = rf_units[fold.fold]  # its selected forest
        model_path = run_dir / unit["model_path"]  # artifact location
        if _sha(model_path) != unit["model_sha256"]:  # must be the recorded forest
            raise InterpretationError(f"fold {fold.fold}: RF model hash differs from the manifest")  # refuse
        model = load_model(model_path, fold)  # also checks its own record and fold
        scaler_file = run_dir / "normalization" / f"fold_{fold.test_subject}.json"  # saved training-only scaler
        scaler = load_normalizer(scaler_file, fold)  # checked against the fold
        windows = [w for w in cohort.windows if w.subject_id == fold.test_subject]  # held-out windows in cohort order
        x = extract_rf_features(apply_normalizer(windows, scaler))  # [n, 72], exactly as in the run
        y = np.array([w.class_id for w in windows], dtype=np.int64)  # true classes
        baseline, base_pred, rows = channel_importance(model, x, y, group_list, fold.test_subject, seed, n_repeats)  # 90 repeats
        expected = np.array([saved[w.window_id] for w in windows], dtype=np.int64)  # saved OOF predictions
        if not np.array_equal(base_pred, expected):  # the forest must reproduce the run
            raise InterpretationError(f"fold {fold.fold}: baseline predictions differ from saved OOF "
                                      f"({int((base_pred != expected).sum())} windows)")  # refuse
        oof_f1 = evaluation.subject_scores(y, expected)["macro_f1_supported"]  # participant RF OOF score
        baselines.append({"fold": fold.fold, "test_subject": fold.test_subject, "selected": unit["selected"],  # identity
                          "n_windows": len(y), "n_present_classes": int((np.bincount(y, minlength=11) > 0).sum()),  # context
                          "baseline_macro_f1": baseline, "oof_macro_f1": oof_f1,  # both scores
                          "matches_oof": baseline == oof_f1, "model_sha256": unit["model_sha256"]})  # check and provenance
        for r in rows:  # tag every repeat with its fold
            repeats.append({"fold": fold.fold, "test_subject": fold.test_subject, **r,  # identity
                            "location": location_of[r["channel"]], "n_windows": len(y)})  # context
        inputs[f"normalization/fold_{fold.test_subject}.json"] = _sha(scaler_file)  # scaler fingerprint
        inputs[unit["model_path"]] = unit["model_sha256"]  # model fingerprint
    keys = {(r["test_subject"], r["channel_id"], r["repeat"]) for r in repeats}  # unique records
    if len(repeats) != settings["total_repeat_scores"] or len(keys) != len(repeats):  # 720 unique
        raise InterpretationError(f"{len(repeats)} repeat rows ({len(keys)} unique), expected {settings['total_repeat_scores']}")  # refuse
    if any(r["n_rows_moved"] == 0 for r in repeats):  # an identity permutation would measure nothing
        raise InterpretationError("an identity permutation was drawn")  # refuse
    by_cell, by_channel, by_location = summarize(repeats, location_of)  # summaries

    folder = Path(out_dir)  # output folder
    folder.mkdir(parents=True, exist_ok=True)  # create it
    tables = {"rf_permutation_repeats.csv": repeats, "rf_permutation_baselines.csv": baselines,  # detailed
              "rf_permutation_by_subject_channel.csv": by_cell, "rf_permutation_channel_summary.csv": by_channel,  # summaries
              "rf_permutation_location_summary.csv": by_location}  # location summary
    for name, rows in tables.items():  # each table
        _write(folder / name, rows)  # write it
    hashes = {n: _sha(folder / n) for n in tables}  # output fingerprints
    meta = {"task": "T32", "run_id": manifest["run_id"],  # identity
            "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),  # when
            "method": {**settings, "permutation_rng": "numpy.random.default_rng([rng_seed, test_subject, channel_id, "
                                                      "repeat]).permutation(n_windows)",  # derivation
                       "score": "supported-class macro-F1 of the held-out participant (wearsense.evaluation)",  # metric
                       "sd": "sample SD (n-1)"},  # spread convention
            "caveats": CAVEATS,  # noncausal wording
            "counts": {"repeats": len(repeats), "baselines": len(baselines), "negative_deltas":  # sizes
                       sum(r["delta"] < 0 for r in repeats), "zero_deltas": sum(r["delta"] == 0 for r in repeats)},
            "code_sha256": {"wearsense/interpretation.py": _sha(Path(__file__))},  # this module
            "inputs_sha256": inputs, "outputs_sha256": hashes}  # provenance
    (folder / "rf_permutation_manifest.json").write_text(json.dumps(meta, indent=2, sort_keys=True) + "\n", encoding="utf-8")  # write
    return {"run_id": manifest["run_id"], "out_dir": str(folder), "counts": meta["counts"],  # summary
            "baselines": {b["test_subject"]: (b["baseline_macro_f1"], b["matches_oof"]) for b in baselines},
            "outputs_sha256": hashes}  # fingerprints


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m wearsense.interpretation",  # command-line options
                                     description="T32 grouped RF channel permutation importance (descriptive only).")
    parser.add_argument("--out", type=Path, default=Path("results"), help="results folder of the run")  # inputs
    parser.add_argument("--data-root", type=Path, default=Path("data/PAMAP2_Dataset"))  # raw data (read-only)
    parser.add_argument("--protocol", type=Path, default=Path("configs/protocol.json"))  # frozen protocol
    parser.add_argument("--folds", type=Path, default=Path("configs/loso_folds.csv"))  # frozen roster
    parser.add_argument("--out-dir", type=Path, default=Path("results/interpretability"))  # outputs
    args = parser.parse_args(argv)  # read the options
    try:  # refusals become a clear message and exit code 1
        summary = run_importance(args.out, args.data_root, args.protocol, args.folds, args.out_dir)  # do the work
    except (InterpretationError, OSError, KeyError, ValueError) as error:  # bad or missing inputs
        print(f"error: importance refused: {error}", file=sys.stderr)  # explain
        return 1  # failure
    print(json.dumps(summary, indent=2))  # show counts and fingerprints
    return 0  # success


if __name__ == "__main__":  # run as a script
    raise SystemExit(main())  # exit with the command's code
