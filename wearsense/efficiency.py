"""T33: training cost, CPU inference latency, size and complexity (REQ-034).

Inference: each selected model, reloaded from disk, predicts its own held-out
windows on CPU: one warm-up pass, then five timed passes; median milliseconds
per window. RF timing includes the 72-feature extraction. Shared preprocessing
and normalization are excluded. Descriptive only; one laptop.

Usage (after a COMPLETE run, from the run directory):
``python -m wearsense.efficiency --out results``
"""

from __future__ import annotations

import argparse
import json
import statistics
import time
from collections.abc import Callable
from pathlib import Path

import numpy as np
import torch

from wearsense import storage
from wearsense.config import Protocol, load_protocol
from wearsense.features import extract_rf_features
from wearsense.models import make_cnn, make_lstm, model_inputs
from wearsense.normalization import apply_normalizer, load_normalizer, scaler_path
from wearsense.preflight import load_cohort
from wearsense.rf import load_model
from wearsense.selection import write_log_csv
from wearsense.splits import class_support, resolve_from_support
from wearsense.training import predict

COLUMNS = ("fold", "family", "candidate_id", "n_windows", "median_ms_per_window",
           "timed_pass_seconds", "size_mb", "n_parameters", "n_trees", "n_nodes",
           "selected_fit_seconds", "search_fit_seconds", "scientific_status")


def time_passes(one_pass: Callable[[], object], protocol: Protocol,
                clock: Callable[[], float] = time.perf_counter) -> list[float]:
    """Warm-up passes (not timed), then the timed passes."""
    settings = protocol["efficiency"]
    for _ in range(settings["warmup_passes"]):
        one_pass()
    seconds = []
    for _ in range(settings["timed_passes"]):
        started = clock()
        one_pass()
        seconds.append(clock() - started)
    return seconds


def measure_run(data_root: Path, out_dir: Path, protocol_path: Path) -> list[dict]:
    out = Path(out_dir)
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    if manifest["status"] != "COMPLETE":
        raise RuntimeError("efficiency needs a COMPLETE run")
    run_dir = out / manifest["run_directory"]
    protocol = load_protocol(protocol_path)
    cohort = load_cohort(data_root, protocol)
    folds = resolve_from_support(class_support(cohort.index, protocol), protocol)
    batch = protocol["efficiency"]["max_inference_batch_size"]
    torch.set_num_threads(1)
    torch.set_flush_denormal(True)
    rows = []
    for fold in folds:
        test = [w for w in cohort.windows if w.subject_id == fold.test_subject]
        path = scaler_path(run_dir / "normalization", fold)
        scaled = apply_normalizer(test, load_normalizer(path, fold))
        for family in protocol["fit_budget"]["model_families"]:
            unit = json.loads((run_dir / "units" / f"fold{fold.fold}_{family}.json").read_text())
            artifact = run_dir / unit["model_path"]
            if storage.file_sha256(artifact) != unit["model_sha256"]:
                raise RuntimeError(f"{artifact} changed since the run")
            parameters = trees = nodes = ""
            if family == "rf":
                forest = load_model(artifact, fold)
                trees = len(forest.estimators_)
                nodes = sum(t.tree_.node_count for t in forest.estimators_)

                def one_pass(forest=forest):
                    for start in range(0, len(scaled), batch):
                        forest.predict(extract_rf_features(scaled[start:start + batch]))
            else:
                make = {"cnn": make_cnn, "lstm": make_lstm}[family]
                model, record = storage.load_checkpoint(
                    artifact, lambda c: make(c, protocol), fold, storage.file_sha256(path))
                parameters = record["n_parameters"]
                inputs = model_inputs(scaled, family)

                def one_pass(model=model, inputs=inputs):
                    predict(model, inputs, batch)
            seconds = time_passes(one_pass, protocol)
            fits = {r["candidate_id"]: float(r["fit_seconds"]) for r in unit["training_runs"]}
            rows.append({
                "fold": fold.fold, "family": family, "candidate_id": unit["selected"],
                "n_windows": len(test),
                "median_ms_per_window": 1000 * statistics.median(seconds) / len(test),
                "timed_pass_seconds": ";".join(f"{s:.6f}" for s in seconds),
                "size_mb": artifact.stat().st_size
                           / protocol["efficiency"]["model_size_bytes_per_mb"],
                "n_parameters": parameters, "n_trees": trees, "n_nodes": nodes,
                "selected_fit_seconds": fits[unit["selected"]],
                "search_fit_seconds": float(np.sum(list(fits.values()))),
                "scientific_status": "primary"})
    write_log_csv(out / "efficiency" / "efficiency.csv", COLUMNS, rows)
    storage.write_json_atomic(out / "efficiency" / "context.json", {
        "hardware": manifest.get("hardware"), "torch_threads": 1,
        "inference_batch_size": batch, "run_id": manifest["run_id"]})
    return rows


SUMMARY_COLUMNS = ("family", "n_folds", "median_ms_per_window", "min_ms_per_window",
                   "max_ms_per_window", "median_pass_max_over_min", "median_size_mb",
                   "total_selected_fit_seconds", "total_search_fit_seconds")


def summarize(out_dir: Path) -> list[dict]:
    """Per-family descriptive summary of results/efficiency/efficiency.csv (no re-measurement).

    ``median_pass_max_over_min`` is the within-model spread of the five timed passes: a noise
    indicator for this one shared laptop, not a result.
    """
    import csv
    path = Path(out_dir) / "efficiency" / "efficiency.csv"
    with path.open(encoding="utf-8") as handle:
        table = list(csv.DictReader(handle))
    rows = []
    for family in ("rf", "cnn", "lstm"):
        part = [r for r in table if r["family"] == family]
        ms = [float(r["median_ms_per_window"]) for r in part]
        spread = [max(map(float, r["timed_pass_seconds"].split(";")))
                  / min(map(float, r["timed_pass_seconds"].split(";"))) for r in part]
        rows.append({
            "family": family, "n_folds": len(part),
            "median_ms_per_window": statistics.median(ms), "min_ms_per_window": min(ms),
            "max_ms_per_window": max(ms), "median_pass_max_over_min": statistics.median(spread),
            "median_size_mb": statistics.median(float(r["size_mb"]) for r in part),
            "total_selected_fit_seconds": sum(float(r["selected_fit_seconds"]) for r in part),
            "total_search_fit_seconds": sum(float(r["search_fit_seconds"]) for r in part)})
    write_log_csv(Path(out_dir) / "efficiency" / "summary_by_family.csv", SUMMARY_COLUMNS, rows)
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m wearsense.efficiency")
    parser.add_argument("--data-root", type=Path, default=Path("data/PAMAP2_Dataset"))
    parser.add_argument("--out", type=Path, default=Path("results"))
    parser.add_argument("--protocol", type=Path, default=Path("configs/protocol.json"))
    parser.add_argument("--summarize-only", action="store_true",
                        help="write summary_by_family.csv from the existing efficiency.csv")
    args = parser.parse_args(argv)
    if args.summarize_only:
        print(f"summarized {len(summarize(args.out))} families -> {args.out / 'efficiency'}")
        return 0
    rows = measure_run(args.data_root, args.out, args.protocol)
    print(f"measured {len(rows)} selected models -> {args.out / 'efficiency'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
