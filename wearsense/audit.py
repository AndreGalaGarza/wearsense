"""Reconciled source-to-clean audit of the actual preprocessing (REQ-010, T10).

Runs :func:`~wearsense.preprocessing.build_windows` on every cohort recording,
accounts for every source row by recording and original activity, checks that
the totals reconcile and writes the tables, the window index and raw-versus-
filled waveform plots. Nothing is written if any check fails, if a raw file does
not match the source manifest, or if it changes during the run. Counts describe
what was measured; no expected count and no model result is used.

Row identities, per recording and activity and overall:

* ``raw_rows = excluded_rows + segment_rows``
* ``segment_rows = accepted_rows + rejected_rows + tail_rows``
* ``candidate_windows = accepted_windows + rejected_windows``
* ``rejected_windows`` = sum of the ``primary_*`` columns (mutually exclusive)

``tail_rows`` includes all rows of segments shorter than one window
(``short_segment_rows``). The ``flag_*`` columns count every failed rule, so
they overlap and do not add up to ``rejected_windows``.

Usage: ``python -m wearsense.audit --data-root data/PAMAP2_Dataset``
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import tempfile
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from matplotlib.figure import Figure

from wearsense.config import Protocol, load_protocol
from wearsense.data import (PROTOCOL_DIR, SOURCE_PATTERN, Recording, RowSchema,
                            load_cohort_recording, sha256_file)
from wearsense.preprocessing import (SCREENING_COLUMNS, SCREENING_REASONS,
                                     BuiltWindows, build_windows, screening_row,
                                     summarize, write_csv_atomic)

# Dynamic activities shown in the waveform figure, chosen before looking at data:
# walking, running, cycling, Nordic walking, both stair classes, vacuuming.
ACTIVE_ACTIVITY_IDS = (4, 5, 6, 7, 12, 13, 16)
ZOOM_MARGIN_ROWS = 12
# Earlier exploratory estimate (SPEC 6.4). Recorded for contrast only.
EXPLORATORY_RECOVERABLE_ESTIMATE = 8437

PRIMARY_COLUMNS = tuple(f"primary_{r}" for r in SCREENING_REASONS)
FLAG_COLUMNS = tuple(f"flag_{r}" for r in SCREENING_REASONS)
COUNT_COLUMNS = (
    "raw_rows", "excluded_rows", "excluded_runs", "segment_rows", "segments",
    "short_segments", "short_segment_rows", "candidate_windows", "accepted_windows",
    "rejected_windows", "accepted_rows", "rejected_rows", "tail_rows",
    *PRIMARY_COLUMNS, *FLAG_COLUMNS, "segment_nan_cells", "candidate_nan_cells",
    "accepted_filled_cells", "accepted_windows_with_filled_cells",
    "rejected_nan_cells", "candidate_inf_cells")
ACTIVITY_COLUMNS = ("subject_id", "source_file", "activity_id", "activity_name",
                    "included", *COUNT_COLUMNS)
TIMESTAMP_COLUMNS = ("n_gap_steps", "n_nonincreasing_steps", "min_step_s",
                     "median_step_s", "max_step_s")
SOURCE_COLUMNS = ("subject_id", "source_file", "sha256", *COUNT_COLUMNS,
                  *TIMESTAMP_COLUMNS)
CHANNEL_COLUMNS = ("subject_id", "source_file", "channel_id", "channel_name",
                   "segment_nan_cells", "candidate_nan_cells",
                   "accepted_filled_cells", "candidate_max_nan_run",
                   "segment_inf_cells")
INDEX_COLUMNS = (*SCREENING_COLUMNS[:6], "start_time_s", "end_time_s",
                 *SCREENING_COLUMNS[6:])
WAVEFORM_COLUMNS = ("activity_id", "window_id", "channel_id", "channel_name", "unit",
                    "source_row", "time_s", "raw_value", "clean_value", "filled")

ACCOUNTING_FILE = "subject_activity_accounting.csv"
SOURCE_FILE_TABLE = "source_accounting.csv"
SUPPORT_FILE = "class_support_matrix.csv"
CHANNEL_FILE = "missingness_by_channel.csv"
WAVEFORM_FILE = "waveform_values.csv"
FIGURE_FILE = "raw_vs_filled_waveforms.png"
SUMMARY_FILE = "audit_summary.json"
TABLE_FILES = (ACCOUNTING_FILE, SOURCE_FILE_TABLE, SUPPORT_FILE, CHANNEL_FILE,
               WAVEFORM_FILE)

RAW_COLOR, FILLED_COLOR = "#2a78d6", "#eb6834"


class AuditError(RuntimeError):
    """The audit does not reconcile or a source file is not the recorded one."""


@dataclass(frozen=True, eq=False)
class Waveform:
    """One channel of one retained window that had missing readings."""

    activity_id: int
    window_id: str
    channel_id: int
    channel_name: str
    unit: str
    rank: tuple[int, float, int, int]  # lower sorts first; see :func:`_rank`
    start_row: int
    time_s: np.ndarray   # [200] seconds since the first row of the window
    raw: np.ndarray      # [200] source values, NaN where missing
    clean: np.ndarray    # [200] float32 retained values


@dataclass(frozen=True)
class RecordingAudit:
    activity_rows: tuple[dict[str, object], ...]
    source_row: dict[str, object]
    channel_rows: tuple[dict[str, object], ...]
    index_rows: tuple[dict[str, object], ...]
    waveforms: dict[int, Waveform]  # best candidate per active activity ID


def _rank(max_run: int, spread: float, subject_id: int, start_row: int):
    """Longest gap, then most varying plotted channel, subject and source row.

    ``spread`` is the standard deviation of the observed readings, so that equally
    long gaps are illustrated on a moving signal rather than a near-still one.
    """
    return (-max_run, -spread, subject_id, start_row)


def _gap_channel(runs_by_channel: tuple[int, ...]) -> int:
    """Index of the first channel holding the longest gap."""
    return runs_by_channel.index(max(runs_by_channel))


def _pick_waveforms(recording: Recording, built: BuiltWindows,
                    schema: RowSchema) -> dict[int, Waveform]:
    first_row = int(recording.row_index[0])
    runs = {a.window.window_id: a.screening.nan_runs_by_channel for a in built.audit}
    best: dict[int, tuple] = {}
    for window in built.windows:
        if window.activity_id not in ACTIVE_ACTIVITY_IDS or not window.missing_count_before:
            continue
        index = _gap_channel(runs[window.window_id])
        rows = slice(window.start_row - first_row, window.stop_row - first_row)
        values = recording.signals[rows, schema.channels[index].channel_id]
        rank = _rank(window.max_missing_run_before, float(np.nanstd(values)),
                     window.subject_id, window.start_row)
        if window.activity_id not in best or rank < best[window.activity_id][0]:
            best[window.activity_id] = (rank, window, index, rows)
    picked = {}
    for activity_id, (rank, window, index, rows) in best.items():
        channel = schema.channels[index]
        times = recording.timestamp[rows]
        picked[activity_id] = Waveform(
            activity_id, window.window_id, channel.channel_id, channel.name,
            channel.unit, rank, window.start_row, times - times[0],
            np.array(recording.signals[rows, channel.channel_id]),
            np.array(window.signal[:, channel.channel_id]))
    return picked


def audit_recording(recording: Recording, protocol: Protocol,
                    sha256: str) -> RecordingAudit:
    """Account for every row of one recording after the actual preprocessing."""
    schema = RowSchema.from_protocol(protocol)
    built = build_windows(recording, protocol)
    segmentation = built.candidates.segmentation
    length = protocol["windowing"]["window_length"]
    included = {c.activity_id: c.name for c in schema.classes}
    activity = recording.activity_id
    counts: dict[int, Counter] = {a: Counter() for a in included}
    for activity_id, n in zip(*np.unique(activity, return_counts=True)):
        counts.setdefault(int(activity_id), Counter())["raw_rows"] += int(n)
    # Excluded runs: maximal runs of one excluded activity ID, by label only.
    run_starts = np.flatnonzero(np.concatenate(([True], activity[1:] != activity[:-1])))
    run_ends = np.append(run_starts[1:], len(activity))
    for start, end in zip(run_starts.tolist(), run_ends.tolist()):
        activity_id = int(activity[start])
        if activity_id not in included:
            counts[activity_id]["excluded_runs"] += 1
            counts[activity_id]["excluded_rows"] += end - start

    n_channels = len(schema.channels)
    segment_nan = np.zeros(n_channels, dtype=np.int64)
    segment_inf = np.zeros(n_channels, dtype=np.int64)
    first_row = int(recording.row_index[0])
    for tail in built.candidates.tails:
        segment = tail.segment
        c = counts[segment.activity_id]
        block = recording.signals[segment.start_row - first_row:
                                  segment.end_row - first_row]
        segment_nan += np.isnan(block).sum(axis=0)
        segment_inf += np.isinf(block).sum(axis=0)
        c.update(segments=1, segment_rows=segment.n_rows, tail_rows=tail.tail_rows,
                 segment_nan_cells=int(np.isnan(block).sum()))
        if segment.n_rows < length:
            c.update(short_segments=1, short_segment_rows=segment.n_rows)

    candidate_nan = np.zeros(n_channels, dtype=np.int64)
    filled = np.zeros(n_channels, dtype=np.int64)
    max_run = np.zeros(n_channels, dtype=np.int64)
    index_rows = []
    for item in built.audit:
        window, screening = item.window, item.screening
        c = counts[window.activity_id]
        nan_by_channel = np.isnan(window.signal).sum(axis=0)
        candidate_nan += nan_by_channel
        max_run = np.maximum(max_run, screening.nan_runs_by_channel)
        c.update(candidate_windows=1, candidate_nan_cells=screening.nan_cells,
                 candidate_inf_cells=screening.inf_cells)
        c.update({f"flag_{reason}": 1 for reason in screening.reasons})
        if screening.eligible:
            filled += nan_by_channel
            c.update(accepted_windows=1, accepted_rows=len(window.signal),
                     accepted_filled_cells=screening.nan_cells,
                     accepted_windows_with_filled_cells=int(screening.nan_cells > 0))
        else:
            c.update({"rejected_windows": 1, "rejected_rows": len(window.signal),
                      "rejected_nan_cells": screening.nan_cells,
                      f"primary_{screening.primary_reason}": 1})
        row = screening_row(item)
        row.update(start_time_s=f"{window.start_time_s:.9f}",
                   end_time_s=f"{window.end_time_s:.9f}")
        index_rows.append(row)

    identity = {"subject_id": recording.subject_id,
                "source_file": recording.source_file}
    activity_rows = tuple(
        {**identity, "activity_id": a, "activity_name": included.get(a, ""),
         "included": int(a in included),
         **{name: counts[a][name] for name in COUNT_COLUMNS}}
        for a in sorted(counts))
    steps = summarize(segmentation, length)
    source_row = {**identity, "sha256": sha256,
                  **{name: sum(r[name] for r in activity_rows) for name in COUNT_COLUMNS},
                  **{name: steps[name] for name in TIMESTAMP_COLUMNS}}
    # Compare with the recording itself, not with the per-activity sums.
    if source_row["raw_rows"] != len(recording):
        raise AuditError(f"{recording.source_file}: activity rows do not sum to the file")
    channel_rows = tuple(
        {**identity, "channel_id": c.channel_id, "channel_name": c.name,
         "segment_nan_cells": int(segment_nan[i]),
         "candidate_nan_cells": int(candidate_nan[i]),
         "accepted_filled_cells": int(filled[i]),
         "candidate_max_nan_run": int(max_run[i]),
         "segment_inf_cells": int(segment_inf[i])}
        for i, c in enumerate(schema.channels))
    return RecordingAudit(activity_rows, source_row, channel_rows, tuple(index_rows),
                          _pick_waveforms(recording, built, schema))


def reconcile(audits: list[RecordingAudit], window_length: int) -> None:
    """Raise :class:`AuditError` unless rows, windows and the index all agree."""
    problems = []

    def check(ok: bool, where: str, what: str) -> None:
        if not ok:
            problems.append(f"{where}: {what}")

    for audit in audits:
        name = str(audit.source_row["source_file"])
        for r in (*audit.activity_rows, audit.source_row):
            where = f"{name} activity {r.get('activity_id', 'all')}"
            check(r["raw_rows"] == r["excluded_rows"] + r["segment_rows"],
                  where, "raw != excluded + segment rows")
            check(r["segment_rows"] == r["accepted_rows"] + r["rejected_rows"]
                  + r["tail_rows"], where, "segment rows != accepted + rejected + tail")
            check(r["candidate_windows"] == r["accepted_windows"] + r["rejected_windows"],
                  where, "candidates != accepted + rejected")
            check(r["rejected_windows"] == sum(r[c] for c in PRIMARY_COLUMNS),
                  where, "rejected != sum of primary reasons")
            for kind in ("accepted", "rejected"):
                check(r[f"{kind}_rows"] == window_length * r[f"{kind}_windows"],
                      where, f"{kind} rows != windows * length")
            check(r["candidate_nan_cells"] == r["accepted_filled_cells"]
                  + r["rejected_nan_cells"], where, "missing cells do not reconcile")
            check(r["short_segment_rows"] <= r["tail_rows"], where,
                  "short segments exceed tails")
        index = audit.index_rows
        source = audit.source_row
        check(len(index) == source["candidate_windows"], name,
              "index rows != candidates")
        check(sum(r["eligible"] for r in index) == source["accepted_windows"], name,
              "eligible index rows != accepted")
        for column in ("candidate_nan_cells", "accepted_filled_cells",
                       "segment_nan_cells"):
            check(sum(c[column] for c in audit.channel_rows) == source[column], name,
                  f"channel {column} != recording total")
    ids = [r["window_id"] for a in audits for r in a.index_rows]
    check(len(ids) == len(set(ids)), "index", "duplicate window_id")
    if problems:
        raise AuditError("audit does not reconcile: " + "; ".join(problems[:5]))


def support_rows(audits: list[RecordingAudit], protocol: Protocol) -> list[dict]:
    """Retained windows per subject and class; classes without any show zero."""
    activity_ids = [m["activity_id"] for m in protocol["classes"]["mapping"]]
    rows = []
    for audit in audits:
        accepted = {r["activity_id"]: r["accepted_windows"] for r in audit.activity_rows}
        counts = [accepted.get(a, 0) for a in activity_ids]
        rows.append({"subject_id": audit.source_row["subject_id"],
                     **{f"activity_{a}": n for a, n in zip(activity_ids, counts)},
                     "total": sum(counts),
                     "n_classes_present": sum(n > 0 for n in counts)})
    return rows


def waveform_rows(waveforms: list[Waveform]) -> list[dict[str, object]]:
    rows = []
    for w in waveforms:
        for i in range(len(w.raw)):
            missing = bool(np.isnan(w.raw[i]))
            rows.append({
                "activity_id": w.activity_id, "window_id": w.window_id,
                "channel_id": w.channel_id, "channel_name": w.channel_name,
                "unit": w.unit, "source_row": w.start_row + i,
                "time_s": f"{w.time_s[i]:.9f}",
                "raw_value": "" if missing else repr(float(w.raw[i])),
                "clean_value": f"{float(w.clean[i]):.9g}", "filled": int(missing)})
    return rows


def waveform_figure(waveforms: list[Waveform], names: dict[int, str]) -> Figure:
    """One row per window: the whole window, then a zoom on its longest gap.

    The blue line is the raw channel (broken where missing); orange points are
    filled values, joined to their observed neighbours by a dashed line.
    """
    n = max(len(waveforms), 1)
    figure = Figure(figsize=(11, 2.1 * n + 0.8), layout="constrained")
    axes = figure.subplots(n, 2, squeeze=False,
                           gridspec_kw={"width_ratios": (2.4, 1)})
    if not waveforms:
        for axis in axes[0]:
            axis.set_axis_off()
        axes[0][0].text(0.0, 0.5, "No retained active-activity window had a filled value.")
        return figure
    for (full, zoom), w in zip(axes, waveforms):
        missing = np.isnan(w.raw)
        # Longest run of missing rows, for the zoom panel.
        edges = np.flatnonzero(np.diff(np.concatenate(([False], missing, [False]))))
        starts, ends = edges[::2], edges[1::2]
        longest = int(np.argmax(ends - starts))
        low = max(int(starts[longest]) - ZOOM_MARGIN_ROWS, 0)
        high = min(int(ends[longest]) + ZOOM_MARGIN_ROWS, len(w.raw))
        for axis, view in ((full, slice(None)), (zoom, slice(low, high))):
            t = w.time_s[view]
            bridge = missing.copy()
            bridge[1:] |= missing[:-1]
            bridge[:-1] |= missing[1:]
            axis.plot(t, np.where(bridge, w.clean, np.nan)[view], color=FILLED_COLOR,
                      linewidth=1.4, linestyle="--", gid="bridge")
            axis.plot(t, w.raw[view], color=RAW_COLOR, linewidth=1.2, gid="raw",
                      label="raw observed", marker="." if axis is zoom else None,
                      markersize=4)
            axis.plot(t, np.where(missing, w.clean, np.nan)[view], linestyle="none",
                      marker="o", markersize=4 if axis is zoom else 3,
                      markerfacecolor="none", color=FILLED_COLOR, gid="filled",
                      label="filled by interpolation")
            axis.grid(True, linewidth=0.4, alpha=0.3)
            axis.spines[["top", "right"]].set_visible(False)
            axis.tick_params(labelsize=8)
        full.set_title(f"{names[w.activity_id]}: {w.channel_name}, {w.window_id}",
                       fontsize=9, loc="left")
        zoom.set_title(f"longest gap ({int((ends - starts).max())} rows)",
                       fontsize=9, loc="left")
        full.set_ylabel(w.unit, fontsize=8)
    for axis in axes[-1]:
        axis.set_xlabel("seconds from window start", fontsize=8)
    figure.legend(*axes[0][0].get_legend_handles_labels(), loc="outside upper right",
                  ncols=2, fontsize=8, frameon=False)
    return figure


def _write_atomic(path: Path, write) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.",
                                     suffix=".tmp")
    os.close(fd)
    try:
        write(Path(temp_name))
        os.replace(temp_name, path)
    except BaseException:
        Path(temp_name).unlink(missing_ok=True)
        raise


def read_source_hashes(manifest: Path) -> dict[int, str]:
    with open(manifest, newline="", encoding="utf-8") as handle:
        return {int(r["subject_id"]): r["sha256"] for r in csv.DictReader(handle)
                if r["record_type"] == "source"}


def run_audit(data_root: Path, out_dir: Path, index_path: Path, manifest: Path,
              protocol_path: Path) -> dict[str, object]:
    """Audit the whole cohort and write all outputs; return the summary."""
    protocol = load_protocol(protocol_path)
    recorded = read_source_hashes(manifest)
    subjects = tuple(protocol["cohort"]["subjects"])
    if sorted(recorded) != sorted(subjects):
        raise AuditError("source manifest subjects differ from the protocol cohort")
    paths = {s: Path(data_root) / PROTOCOL_DIR / SOURCE_PATTERN.format(subject_id=s)
             for s in subjects}
    audits, waveforms = [], {}
    for subject_id in subjects:
        recording = load_cohort_recording(data_root, subject_id, protocol)
        digest = sha256_file(paths[subject_id])
        if digest != recorded[subject_id]:
            raise AuditError(f"subject {subject_id}: raw file differs from the manifest")
        audit = audit_recording(recording, protocol, digest)
        for activity_id, w in audit.waveforms.items():
            if activity_id not in waveforms or w.rank < waveforms[activity_id].rank:
                waveforms[activity_id] = w
        audits.append(audit)
    length = protocol["windowing"]["window_length"]
    reconcile(audits, length)
    changed = [s for s in subjects if sha256_file(paths[s]) != recorded[s]]
    if changed:
        raise AuditError(f"raw files changed during the audit: {changed}")

    names = {m["activity_id"]: m["name"] for m in protocol["classes"]["mapping"]}
    chosen = [waveforms[a] for a in ACTIVE_ACTIVITY_IDS if a in waveforms]
    support = support_rows(audits, protocol)
    out_dir, index_path = Path(out_dir), Path(index_path)
    tables = (
        (ACTIVITY_COLUMNS, [r for a in audits for r in a.activity_rows]),
        (SOURCE_COLUMNS, [a.source_row for a in audits]),
        (tuple(support[0]), support),
        (CHANNEL_COLUMNS, [r for a in audits for r in a.channel_rows]),
        (WAVEFORM_COLUMNS, waveform_rows(chosen)),
    )
    for name, (columns, rows) in zip(TABLE_FILES, tables):
        write_csv_atomic(out_dir / name, columns, rows)
    write_csv_atomic(index_path, INDEX_COLUMNS,
                     [r for a in audits for r in a.index_rows])
    figure = waveform_figure(chosen, names)
    _write_atomic(out_dir / FIGURE_FILE,
                  lambda p: figure.savefig(p, format="png", dpi=130,
                                           metadata={"Software": None}))
    summary = {
        "status": "RECONCILED",
        "review": "G2 human review required; this file is not an approval",
        "protocol_sha256": sha256_file(Path(protocol_path)),
        "source_manifest_sha256": sha256_file(Path(manifest)),
        "raw_hashes_match_manifest_before_and_after": True,
        "totals": {c: sum(a.source_row[c] for a in audits) for c in COUNT_COLUMNS},
        "classes_without_retained_windows": {
            str(r["subject_id"]): [a for a in names if r[f"activity_{a}"] == 0]
            for r in support if r["n_classes_present"] < len(names)},
        "active_activities_without_filled_example": [
            a for a in ACTIVE_ACTIVITY_IDS if a not in waveforms],
        "exploratory_estimate_not_a_measurement": {
            "potentially_recoverable_windows": EXPLORATORY_RECOVERABLE_ESTIMATE},
        "output_sha256": {
            **{name: sha256_file(out_dir / name) for name in TABLE_FILES},
            index_path.name: sha256_file(index_path)},
    }
    text = json.dumps(summary, indent=2, sort_keys=True) + "\n"
    _write_atomic(out_dir / SUMMARY_FILE,
                  lambda p: p.write_text(text, encoding="utf-8"))
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m wearsense.audit",
        description="Reconcile the source-to-clean preprocessing of subjects 101-108.")
    parser.add_argument("--data-root", type=Path, default=Path("data/PAMAP2_Dataset"))
    parser.add_argument("--out-dir", type=Path,
                        default=Path("results/data_audit/preprocessing"))
    parser.add_argument("--index-out", type=Path,
                        default=Path("results/preprocessing/window_index.csv"))
    parser.add_argument("--manifest", type=Path,
                        default=Path("results/data_audit/source_manifest.csv"))
    parser.add_argument("--protocol", type=Path, default=Path("configs/protocol.json"))
    args = parser.parse_args(argv)
    try:
        summary = run_audit(args.data_root, args.out_dir, args.index_out,
                            args.manifest, args.protocol)
    except Exception as error:  # noqa: BLE001 - reported to the user, exits nonzero
        print(f"AUDIT FAILED: {error}", file=sys.stderr)
        return 1
    totals = summary["totals"]
    print(f"audit reconciled: {totals['candidate_windows']} candidates = "
          f"{totals['accepted_windows']} accepted + {totals['rejected_windows']} "
          f"rejected; wrote {args.out_dir} and {args.index_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
