#!/usr/bin/env python3
"""Conservative missing-run feasibility audit for WearSense/PAMAP2.

Run from project root (WSL):
    python scripts/audit_missing_runs.py

Uses the candidate_windows.csv from audit_pamap2.py and original Protocol .dat files.
Does not modify raw data, interpolate, fit models, or finalize a cleaning rule.

The diagnostic's 'recoverable' flag means: a window COULD be filled by linear
interpolation within that window, because all nonfinite runs are internal and
no longer than --max-gap-samples, and overall missing fraction is within the
chosen cap. It does NOT claim that interpolation preserves movement features.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

# Zero-based indices: +/-16g acceleration and gyroscope at hand, chest, ankle.
SENSOR_COLS = [
    c for start in (3, 20, 37)
    for c in (*range(start + 1, start + 4), *range(start + 7, start + 10))
]


def arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path,
                        default=Path("data/PAMAP2_Dataset/Protocol"))
    parser.add_argument("--candidate-csv", type=Path,
                        default=Path("results/data_audit/candidate_windows.csv"))
    parser.add_argument("--output-dir", type=Path,
                        default=Path("results/data_audit_missing_runs"))
    parser.add_argument("--max-gap-samples", type=int, default=5,
                        help="Trial maximum consecutive missing samples per channel (default 5 = 50 ms)")
    parser.add_argument("--max-missing-fraction", type=float, default=0.01,
                        help="Trial maximum fraction of missing sensor cells (default 1%%)")
    parser.add_argument("--subjects", type=int, nargs="+", default=list(range(101, 109)))
    args = parser.parse_args()
    if args.max_gap_samples < 1:
        parser.error("--max-gap-samples must be at least 1")
    if not 0 <= args.max_missing_fraction <= 1:
        parser.error("--max-missing-fraction must be between 0 and 1")
    return args


def describe_window(window: np.ndarray, max_gap: int, max_fraction: float) -> dict:
    bad = ~np.isfinite(window)
    missing_cells = int(bad.sum())
    missing_fraction = missing_cells / bad.size
    edge_missing = bool(bad[0].any() or bad[-1].any())
    max_run = 0
    n_runs = 0
    # Per-channel runs: never treat missing readings in different IMUs as one gap.
    for channel in range(bad.shape[1]):
        flags = np.r_[False, bad[:, channel], False].astype(np.int8)
        transitions = np.diff(flags)
        starts = np.flatnonzero(transitions == 1)
        ends = np.flatnonzero(transitions == -1)
        n_runs += len(starts)
        if len(starts):
            max_run = max(max_run, int((ends - starts).max()))
    could_interpolate = (
        missing_fraction <= max_fraction + 1e-12
        and max_run <= max_gap
        and not edge_missing
    )
    return {
        "missing_cells": missing_cells,
        "missing_fraction_checked": missing_fraction,
        "longest_missing_run_samples": max_run,
        "number_of_channel_missing_runs": n_runs,
        "missing_at_window_edge": edge_missing,
        "strictly_complete": missing_cells == 0,
        "potentially_recoverable": bool(could_interpolate),
    }


def summarize(df: pd.DataFrame, key: str) -> pd.DataFrame:
    summary = df.groupby(key, sort=True).agg(
        candidate_windows=("potentially_recoverable", "size"),
        strictly_complete=("strictly_complete", "sum"),
        potentially_recoverable=("potentially_recoverable", "sum"),
        windows_with_edge_missing=("missing_at_window_edge", "sum"),
        longest_missing_run_observed=("longest_missing_run_samples", "max"),
    ).reset_index()
    summary["potential_recovery_over_strict"] = (
        summary["potentially_recoverable"] - summary["strictly_complete"]
    )
    return summary


def main() -> None:
    args = arguments()
    if not args.candidate_csv.is_file():
        raise SystemExit(f"Candidate CSV not found: {args.candidate_csv}")
    if not args.data_dir.is_dir():
        raise SystemExit(f"Protocol directory not found: {args.data_dir}")

    candidates = pd.read_csv(args.candidate_csv)
    required = {"file", "subject", "activity_id", "start_row_0_based",
                "end_row_exclusive_0_based", "missing_sensor_fraction"}
    if not required.issubset(candidates.columns):
        raise ValueError(f"Candidate CSV missing: {sorted(required - set(candidates.columns))}")
    candidates = candidates[candidates["subject"].isin(args.subjects)].copy()
    if candidates.empty:
        raise ValueError("No candidate windows for selected subjects")

    records = []
    for filename, subset in candidates.groupby("file", sort=True):
        path = args.data_dir / filename
        if not path.is_file():
            raise FileNotFoundError(f"Missing raw recording: {path}")
        print(f"Checking {filename}: {len(subset):,} candidate windows ...")
        signals = pd.read_csv(path, sep=r"\s+", header=None, usecols=SENSOR_COLS,
                              dtype=np.float32).to_numpy(copy=False)
        for item in subset.itertuples(index=False):
            start = int(item.start_row_0_based)
            end = int(item.end_row_exclusive_0_based)
            if start < 0 or end > len(signals) or start >= end:
                raise ValueError(f"Invalid window bounds in {filename}: {start}:{end}")
            diag = describe_window(signals[start:end], args.max_gap_samples,
                                   args.max_missing_fraction)
            if not np.isclose(diag["missing_fraction_checked"],
                              item.missing_sensor_fraction, atol=1e-7, rtol=0):
                raise ValueError(
                    f"CSV/raw mismatch in {filename} rows {start}:{end}. "
                    "Verify that candidate_windows.csv and raw .dat files match."
                )
            records.append({
                "file": filename,
                "subject": int(item.subject),
                "activity_id": int(item.activity_id),
                "start_row_0_based": start,
                "end_row_exclusive_0_based": end,
                **diag,
            })

    out = pd.DataFrame.from_records(records)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    out.to_csv(args.output_dir / "window_gap_diagnostics.csv", index=False)
    summarize(out, "activity_id").to_csv(args.output_dir / "summary_by_activity.csv", index=False)
    summarize(out, "subject").to_csv(args.output_dir / "summary_by_subject.csv", index=False)
    print("\nConservative, within-window interpolation feasibility:")
    print(f"  Candidate windows: {len(out):,}")
    print(f"  Fully observed: {out['strictly_complete'].sum():,}")
    print(f"  Potentially recoverable (including fully observed): "
          f"{out['potentially_recoverable'].sum():,}")
    print(f"  Rejected windows with missing at window edges: "
          f"{out['missing_at_window_edge'].sum():,}")
    print(f"  Trial: max {args.max_gap_samples} consecutive missing samples/channel, "
          f"max {args.max_missing_fraction:.1%} missing cells/window")
    print(f"Saved to: {args.output_dir.resolve()}")
    print("These are eligibility estimates, not interpolated data or final protocol decisions.")


if __name__ == "__main__":
    main()
