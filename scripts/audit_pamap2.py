#!/usr/bin/env python3
"""Read-only PAMAP2 protocol data audit for WearSense (BIOSTAT 664).

Run from the project root:
    python scripts/audit_pamap2.py

Only protocol recordings are analyzed. No cleaning, imputation, normalization,
model training, or subject splitting occurs in this script.

The window counts are FEASIBILITY ESTIMATES, not finalized training data.
Windows never cross a recording, activity transition, or timestamp gap.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # Works in WSL, including headless terminals.
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


SAMPLE_RATE_HZ = 100  # Nominal frequency in PAMAP2 readme.pdf.
EXPECTED_COLUMNS = 54
ACTIVITIES = {
    0: "other/transition",
    1: "lying", 2: "sitting", 3: "standing", 4: "walking",
    5: "running", 6: "cycling", 7: "Nordic walking",
    9: "watching TV", 10: "computer work", 11: "car driving",
    12: "ascending stairs", 13: "descending stairs",
    16: "vacuum cleaning", 17: "ironing", 18: "folding laundry",
    19: "house cleaning", 20: "playing soccer", 24: "rope jumping",
}
PROTOCOL_IDS = (1, 2, 3, 4, 5, 6, 7, 12, 13, 16, 17, 24)
OPTIONAL_IDS = set(ACTIVITIES) - set(PROTOCOL_IDS) - {0}

# Zero-based indices derived from the readme's 1-based 54-column layout.
# For each IMU: temperature, 3 x +/-16g acceleration, 3 x +/-6g
# acceleration, 3 x gyroscope, 3 x magnetometer, 4 x invalid orientation.
CHANNELS = {}
for location, imu_start in (("hand", 3), ("chest", 20), ("ankle", 37)):
    for offset, axis in enumerate("xyz"):
        CHANNELS[imu_start + 1 + offset] = f"{location}_acc16_{axis}"
    for offset, axis in enumerate("xyz"):
        CHANNELS[imu_start + 7 + offset] = f"{location}_gyro_{axis}"
SENSOR_COLS = sorted(CHANNELS)
assert len(SENSOR_COLS) == 18


def get_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--data-dir", type=Path,
        default=Path("data/PAMAP2_Dataset/Protocol"),
        help="Directory containing the original protocol subject*.dat files",
    )
    parser.add_argument(
        "--output-dir", type=Path, default=Path("results/data_audit"),
        help="Directory for CSV/PNG/JSON audit outputs",
    )
    parser.add_argument(
        "--window-seconds", type=float, default=2.0,
        help="Candidate window duration (default: 2 seconds)",
    )
    parser.add_argument(
        "--stride-seconds", type=float, default=2.0,
        help="Candidate stride (default: 2 seconds, no overlap)",
    )
    parser.add_argument(
        "--gap-threshold-seconds", type=float, default=0.03,
        help="Split runs when adjacent timestamps differ by more than this",
    )
    parser.add_argument(
        "--max-missing-fraction", type=float, default=0.0,
        help="Max fraction of nonfinite sensor cells per candidate window; "
             "nonzero thresholds DO NOT impute missing data",
    )
    args = parser.parse_args()
    if args.window_seconds <= 0 or args.stride_seconds <= 0:
        parser.error("Window duration and stride must be positive")
    if args.gap_threshold_seconds <= 0:
        parser.error("Gap threshold must be positive")
    if not 0 <= args.max_missing_fraction <= 1:
        parser.error("--max-missing-fraction must be between 0 and 1")
    return args


def sample_count(seconds: float, label: str) -> int:
    n = round(seconds * SAMPLE_RATE_HZ)
    if n < 1 or not np.isclose(n / SAMPLE_RATE_HZ, seconds, atol=1e-9, rtol=0):
        raise ValueError(f"{label} must be a positive multiple of 0.01 seconds")
    return n


def load_protocol_file(path: Path) -> pd.DataFrame:
    # Validate schema before selecting the 20 columns needed for this audit.
    with path.open("r", encoding="utf-8") as handle:
        first = next((line for line in handle if line.strip()), "")
    ncols = len(first.split())
    if ncols != EXPECTED_COLUMNS:
        raise ValueError(
            f"{path}: expected {EXPECTED_COLUMNS} columns, found {ncols}. "
            "Verify the original PAMAP2 format."
        )
    usecols = [0, 1, *SENSOR_COLS]
    dtypes = {0: "float64", 1: "float64"}
    dtypes.update({column: "float32" for column in SENSOR_COLS})
    return pd.read_csv(
        path, sep=r"\s+", header=None, usecols=usecols,
        dtype=dtypes, engine="c", on_bad_lines="error",
    ).loc[:, usecols]


def inspect_file(
    path: Path, window_size: int, stride: int, max_gap: float,
    max_missing: float,
) -> tuple[dict, list[dict], list[dict], list[dict]]:
    match = re.fullmatch(r"subject(\d+)", path.stem, flags=re.IGNORECASE)
    if match is None:
        raise ValueError(f"Unexpected file name {path.name}; expected subject101.dat")
    subject = int(match.group(1))
    df = load_protocol_file(path)
    timestamps = df[0].to_numpy(dtype=np.float64)
    labels = df[1].to_numpy(dtype=np.float64)
    sensors = df[SENSOR_COLS].to_numpy(dtype=np.float32, copy=False)
    bad_sensor = ~np.isfinite(sensors)
    bad_cells_per_row = bad_sensor.sum(axis=1).astype(np.int32)
    any_bad_sensor = bad_cells_per_row > 0
    n = len(df)

    # Identify noninteger or undocumented labels instead of silently remapping.
    finite_labels = np.isfinite(labels)
    integer_labels = finite_labels & (labels == np.floor(labels))
    known_labels = integer_labels & np.isin(labels, list(ACTIVITIES))
    unknown_count = int((~known_labels).sum())

    delta = np.diff(timestamps)
    valid_delta = np.isfinite(delta)
    backwards_or_duplicate = valid_delta & (delta <= 0)
    large_gap = valid_delta & (delta > max_gap)
    bad_delta = (~valid_delta) | backwards_or_duplicate | large_gap
    positive_deltas = delta[valid_delta & (delta > 0)]

    manifest = {
        "file": path.name, "subject": subject, "rows": n,
        "nominal_total_seconds": round(n / SAMPLE_RATE_HZ, 2),
        "first_timestamp_s": float(timestamps[0]) if n else None,
        "last_timestamp_s": float(timestamps[-1]) if n else None,
        "median_positive_step_s": float(np.median(positive_deltas)) if len(positive_deltas) else None,
        "p99_positive_step_s": float(np.percentile(positive_deltas, 99)) if len(positive_deltas) else None,
        "large_timestamp_gaps": int(large_gap.sum()),
        "nonincreasing_timestamp_steps": int(backwards_or_duplicate.sum()),
        "nonfinite_timestamp_steps": int((~valid_delta).sum()),
        "unknown_or_invalid_label_rows": unknown_count,
        "transition_rows": int((labels == 0).sum()),
        "optional_activity_rows": int(np.isin(labels, list(OPTIONAL_IDS)).sum()),
        "protocol_activity_rows": int(np.isin(labels, PROTOCOL_IDS).sum()),
        "rows_with_missing_selected_sensor": int(any_bad_sensor.sum()),
        "missing_selected_sensor_cells": int(bad_sensor.sum()),
    }

    # Raw coverage includes label 0 and optional labels for transparency.
    raw_records: list[dict] = []
    for activity_id in sorted(ACTIVITIES):
        mask = labels == activity_id
        rows = int(mask.sum())
        raw_records.append({
            "subject": subject, "activity_id": activity_id,
            "activity": ACTIVITIES[activity_id],
            "activity_type": (
                "protocol" if activity_id in PROTOCOL_IDS else
                "transition" if activity_id == 0 else "optional"
            ),
            "raw_rows": rows,
            "nominal_seconds": rows / SAMPLE_RATE_HZ,
            "rows_with_missing_sensor": int(any_bad_sensor[mask].sum()),
            "missing_sensor_cells": int(bad_sensor[mask].sum()),
            "sensor_cells": rows * len(SENSOR_COLS),
        })

    channel_records = [
        {"subject": subject, "channel": name, "column_1_based": column + 1,
         "rows": n, "nonfinite_values": int(bad_sensor[:, j].sum())}
        for j, (column, name) in enumerate((c, CHANNELS[c]) for c in SENSOR_COLS)
    ]

    # A run ends at every activity transition, nonmonotone timestamp, or gap.
    # In particular, removing activity 0 BEFORE this step would incorrectly
    # stitch two different activity segments together.
    windows: list[dict] = []
    if n:
        run_starts = np.flatnonzero(
            np.r_[True, (labels[1:] != labels[:-1]) | bad_delta]
        )
        run_ends = np.r_[run_starts[1:], n]
        cumulative_bad_cells = np.r_[0, np.cumsum(bad_cells_per_row, dtype=np.int64)]

        for start, end in zip(run_starts, run_ends):
            label = labels[start]
            if not np.isfinite(label) or label not in PROTOCOL_IDS:
                continue
            if end - start < window_size:
                continue
            starts = np.arange(start, end - window_size + 1, stride, dtype=np.int64)
            ends = starts + window_size
            missing_cells = cumulative_bad_cells[ends] - cumulative_bad_cells[starts]
            missing_fraction = missing_cells / (window_size * len(SENSOR_COLS))
            eligible = missing_fraction <= max_missing + 1e-12

            for a, b, missing, ok in zip(starts, ends, missing_fraction, eligible):
                windows.append({
                    "file": path.name, "subject": subject,
                    "activity_id": int(label), "activity": ACTIVITIES[int(label)],
                    "start_row_0_based": int(a),
                    "end_row_exclusive_0_based": int(b),
                    "start_timestamp_s": float(timestamps[a]),
                    "end_timestamp_s": float(timestamps[b - 1]),
                    "observed_timestamp_span_s": round(float(timestamps[b - 1] - timestamps[a]), 5),
                    "timestamp_span_deviation_s": round(
                        float(timestamps[b - 1] - timestamps[a] - (window_size - 1) / SAMPLE_RATE_HZ), 5
                    ),
                    "missing_sensor_fraction": round(float(missing), 8),
                    "eligible_by_missingness": bool(ok),
                })
    return manifest, raw_records, channel_records, windows


def heatmap(table: pd.DataFrame, path: Path, title: str, fmt: str) -> None:
    fig, ax = plt.subplots(figsize=(14, max(4.5, len(table) * 0.65 + 1.5)))
    data = table.to_numpy(dtype=float)
    im = ax.imshow(data, aspect="auto", cmap="viridis")
    ax.set_xticks(np.arange(len(table.columns)))
    ax.set_xticklabels(
        [ACTIVITIES[int(c)] for c in table.columns], rotation=45, ha="right"
    )
    ax.set_yticks(np.arange(len(table.index)))
    ax.set_yticklabels([f"Subject {s}" for s in table.index])
    ax.set_title(title)
    for i in range(len(table.index)):
        for j in range(len(table.columns)):
            value = data[i, j]
            ax.text(j, i, format(value, fmt), ha="center", va="center",
                    fontsize=7, color="white" if value < data.max() * 0.55 else "black")
    fig.colorbar(im, ax=ax, shrink=0.8)
    fig.tight_layout()
    fig.savefig(path, dpi=180)
    plt.close(fig)


def main() -> None:
    args = get_args()
    window_size = sample_count(args.window_seconds, "--window-seconds")
    stride = sample_count(args.stride_seconds, "--stride-seconds")
    if not args.data_dir.is_dir():
        raise SystemExit(f"Data directory not found: {args.data_dir.resolve()}")
    files = sorted(args.data_dir.glob("subject*.dat"))
    if not files:
        raise SystemExit(
            f"No subject*.dat files found in {args.data_dir.resolve()}. "
            "Check that PAMAP2_Dataset/Protocol was extracted correctly."
        )
    args.output_dir.mkdir(parents=True, exist_ok=True)

    manifests, raw_records, channel_records, window_records = [], [], [], []
    for path in files:
        print(f"Reading {path.name} ...", flush=True)
        manifest, raw, channels, windows = inspect_file(
            path, window_size, stride, args.gap_threshold_seconds,
            args.max_missing_fraction,
        )
        manifests.append(manifest)
        raw_records.extend(raw)
        channel_records.extend(channels)
        window_records.extend(windows)

    manifest_df = pd.DataFrame(manifests)
    raw_df = pd.DataFrame(raw_records)
    channel_df = pd.DataFrame(channel_records)
    window_columns = [
        "file", "subject", "activity_id", "activity", "start_row_0_based",
        "end_row_exclusive_0_based", "start_timestamp_s", "end_timestamp_s",
        "observed_timestamp_span_s", "timestamp_span_deviation_s",
        "missing_sensor_fraction", "eligible_by_missingness",
    ]
    windows_df = pd.DataFrame(window_records, columns=window_columns)

    # If a subject has multiple files, combine counts (never merge time series).
    coverage = raw_df.groupby(["subject", "activity_id", "activity", "activity_type"],
                              as_index=False)[
        ["raw_rows", "nominal_seconds", "rows_with_missing_sensor",
         "missing_sensor_cells", "sensor_cells"]
    ].sum()
    coverage["missing_sensor_pct"] = np.where(
        coverage.sensor_cells > 0,
        100 * coverage.missing_sensor_cells / coverage.sensor_cells, np.nan,
    )
    if len(windows_df):
        grouped_windows = windows_df.groupby(["subject", "activity_id"]).agg(
            candidate_windows=("eligible_by_missingness", "size"),
            eligible_windows=("eligible_by_missingness", "sum"),
        ).reset_index()
    else:
        grouped_windows = pd.DataFrame(columns=[
            "subject", "activity_id", "candidate_windows", "eligible_windows"
        ])
    coverage = coverage.merge(grouped_windows, on=["subject", "activity_id"], how="left")
    for col in ("candidate_windows", "eligible_windows"):
        coverage[col] = coverage[col].fillna(0).astype(int)
    coverage["rejected_windows"] = coverage.candidate_windows - coverage.eligible_windows

    channel_summary = channel_df.groupby(
        ["subject", "channel", "column_1_based"], as_index=False
    )[["rows", "nonfinite_values"]].sum()
    channel_summary["nonfinite_pct"] = np.where(
        channel_summary.rows > 0,
        100 * channel_summary.nonfinite_values / channel_summary.rows, np.nan,
    )

    subjects = sorted(manifest_df.subject.unique().tolist())
    protocol_coverage = coverage[coverage.activity_id.isin(PROTOCOL_IDS)]
    raw_matrix = protocol_coverage.pivot(
        index="subject", columns="activity_id", values="nominal_seconds"
    ).reindex(index=subjects, columns=PROTOCOL_IDS, fill_value=0).fillna(0)
    usable_matrix = protocol_coverage.pivot(
        index="subject", columns="activity_id", values="eligible_windows"
    ).reindex(index=subjects, columns=PROTOCOL_IDS, fill_value=0).fillna(0).astype(int)
    raw_matrix.index.name = "subject"
    usable_matrix.index.name = "subject"

    # Missingness-by-subject and activity is recorded in coverage; no imputation.
    manifest_df.to_csv(args.output_dir / "recording_manifest.csv", index=False)
    coverage.to_csv(args.output_dir / "activity_coverage_long.csv", index=False)
    channel_summary.to_csv(args.output_dir / "channel_missingness.csv", index=False)
    windows_df.to_csv(args.output_dir / "candidate_windows.csv", index=False)
    raw_matrix.to_csv(args.output_dir / "raw_protocol_seconds_matrix.csv")
    usable_matrix.to_csv(args.output_dir / "eligible_windows_matrix.csv")
    heatmap(raw_matrix, args.output_dir / "raw_protocol_seconds_heatmap.png",
            "PAMAP2: nominal protocol activity seconds by subject", ".0f")
    heatmap(usable_matrix, args.output_dir / "eligible_windows_heatmap.png",
            "PAMAP2: candidate windows passing missingness threshold", ".0f")

    absent_raw = [
        {"subject": int(s), "activity_id": int(a), "activity": ACTIVITIES[int(a)]}
        for s in subjects for a in PROTOCOL_IDS if raw_matrix.loc[s, a] == 0
    ]
    absent_windows = [
        {"subject": int(s), "activity_id": int(a), "activity": ACTIVITIES[int(a)]}
        for s in subjects for a in PROTOCOL_IDS if usable_matrix.loc[s, a] == 0
    ]
    optional_dir = args.data_dir.parent / "Optional"
    summary = {
        "scope": "Protocol only; Optional recordings excluded from all counts",
        "input_dir": str(args.data_dir.resolve()),
        "protocol_files": [p.name for p in files],
        "optional_dat_files_present_not_analyzed": (
            len(list(optional_dir.glob("*.dat"))) if optional_dir.is_dir() else None
        ),
        "subjects_found": subjects,
        "expected_subject_ids_not_found": sorted(set(range(101, 110)) - set(subjects)),
        "nominal_sampling_hz": SAMPLE_RATE_HZ,
        "selected_channel_mapping_0_based": {str(k): v for k, v in CHANNELS.items()},
        "window_seconds": args.window_seconds,
        "stride_seconds": args.stride_seconds,
        "gap_threshold_seconds": args.gap_threshold_seconds,
        "max_missing_fraction": args.max_missing_fraction,
        "window_rule": "Same label, same file, monotonically increasing timestamps, no step above gap threshold",
        "important_note": (
            "Eligible windows are audit-only feasibility counts. "
            "If max_missing_fraction > 0, eligible windows still contain NaNs "
            "and require a separate, predeclared cleaning/imputation policy."
        ),
        "raw_seconds_are_nominal": "raw_rows / 100, not continuous elapsed wall-clock time",
        "raw_absent_subject_activities": absent_raw,
        "no_eligible_window_subject_activities": absent_windows,
        "total_candidate_windows": int(len(windows_df)),
        "total_eligible_windows": int(windows_df.eligible_by_missingness.sum()) if len(windows_df) else 0,
        "files_with_invalid_labels": manifest_df.loc[
            manifest_df.unknown_or_invalid_label_rows > 0, "file"
        ].tolist(),
    }
    (args.output_dir / "audit_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )

    print("\nRaw protocol activity coverage (nominal seconds; 0 = absent):")
    print(raw_matrix.round(1).to_string())
    print("\nCandidate eligible windows by subject/activity:")
    print(usable_matrix.to_string())
    print("\nSubjects lacking raw protocol activities:")
    if absent_raw:
        for item in absent_raw:
            print(f"  Subject {item['subject']}: {item['activity']}")
    else:
        print("  None among discovered subjects")
    print(f"\nTotal candidate windows: {summary['total_candidate_windows']:,}")
    print(f"Eligible by missingness: {summary['total_eligible_windows']:,}")
    print(f"Output saved to: {args.output_dir.resolve()}")
    if args.max_missing_fraction > 0:
        print("WARNING: Nonzero missingness tolerance does NOT impute data.")
    print("Do not finalize the 12-class cohort or LOSO folds until these results are reviewed.")


if __name__ == "__main__":
    main()
