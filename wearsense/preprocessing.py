"""Segmentation (REQ-006, T06) and candidate windows (REQ-007, T07).

:func:`build_candidate_windows` cuts each segment into raw, nonoverlapping
candidate windows; missingness screening and cleaning are later stages.

:func:`segment_recording` splits one parsed :class:`~wearsense.data.Recording`
into contiguous runs of rows with one allowed activity. Rows are taken in
source order and never reordered, deleted, repaired or bridged. Two adjacent
rows belong to the same segment only if both have an allowed (11-class)
activity, the activity ID is the same, and the timestamp step ``dt`` satisfies
``0 < dt <= max_timestamp_step_s + timestamp_tolerance_s``. Each recording is
one subject and one source file, so segments never cross either. Nonfinite
timestamps cannot reach this stage: the T05 parser rejects them.

The audit records every adjacent pair with a label change, a nonpositive step
or a step above the threshold, plus a per-recording step histogram. The
threshold is applied as configured; whether it is feasible for the real data is
a human G2 decision, never adjusted here.

Usage: ``python -m wearsense.preprocessing --data-root data/PAMAP2_Dataset --out-dir results/data_audit/segmentation``
"""

from __future__ import annotations

import argparse
import csv
import os
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from wearsense.config import Protocol, load_protocol
from wearsense.data import EXCLUDED_CLASS_ID, Recording, load_cohort_recording

# Break reasons, in the order they are joined in the audit.
SOURCE_FILE = "source_file"
ACTIVITY_CHANGE = "activity_change"
EXCLUDED_ACTIVITY = "excluded_activity"
NONINCREASING = "nonincreasing_timestamp"
TIMESTAMP_GAP = "timestamp_gap"

SEGMENT_COLUMNS = ("segment_id", "subject_id", "source_file", "start_row", "end_row",
                   "n_rows", "activity_id", "class_id", "start_timestamp",
                   "end_timestamp", "start_reason", "end_reason")
DISCONTINUITY_COLUMNS = ("subject_id", "source_file", "before_row", "after_row",
                         "before_timestamp", "after_timestamp", "step_s",
                         "before_activity_id", "after_activity_id", "reasons",
                         "bounds_segment")
HISTOGRAM_COLUMNS = ("subject_id", "scope", "bin", "count")
SUMMARY_COLUMNS = ("subject_id", "source_file", "n_rows", "n_allowed_rows",
                   "n_excluded_rows", "n_segments", "n_activity_change_steps",
                   "n_nonincreasing_steps", "n_gap_steps", "n_time_only_breaks",
                   "rows_in_short_segments_at_time_breaks", "n_segments_lt_window",
                   "rows_in_segments_lt_window", "min_step_s", "median_step_s",
                   "max_step_s")
SCOPES = ("all_adjacent_rows", "same_allowed_activity")


@dataclass(frozen=True)
class Segment:
    """Rows ``start_row`` (inclusive) to ``end_row`` (exclusive) of one source file."""

    segment_id: str
    subject_id: int
    source_file: str
    start_row: int
    end_row: int
    activity_id: int
    class_id: int
    start_timestamp: float
    end_timestamp: float
    start_reason: str
    end_reason: str

    @property
    def n_rows(self) -> int:
        return self.end_row - self.start_row


@dataclass(frozen=True)
class Discontinuity:
    """An adjacent row pair with a label change or an out-of-range timestamp step."""

    before_row: int
    after_row: int
    before_timestamp: float
    after_timestamp: float
    step_s: float
    before_activity_id: int
    after_activity_id: int
    reasons: tuple[str, ...]
    bounds_segment: bool


@dataclass(frozen=True)
class Segmentation:
    subject_id: int
    source_file: str
    n_rows: int
    segments: tuple[Segment, ...]
    discontinuities: tuple[Discontinuity, ...]
    steps: np.ndarray          # float64 [N-1], t[i] - t[i-1]
    same_activity: np.ndarray  # bool [N-1], both rows allowed with one activity ID
    threshold_s: float


def step_threshold(protocol: Protocol) -> float:
    """Largest accepted adjacent step: 0.02 s plus the 1e-6 s comparison tolerance."""
    window = protocol["windowing"]
    return window["max_timestamp_step_s"] + window["timestamp_tolerance_s"]


def segment_recording(recording: Recording, protocol: Protocol) -> Segmentation:
    """Partition ``recording`` into contiguous same-activity runs of allowed rows."""
    threshold = step_threshold(protocol)
    t, activity = recording.timestamp, recording.activity_id
    allowed = recording.class_id != EXCLUDED_CLASS_ID
    steps = np.diff(t)
    label_change = activity[1:] != activity[:-1]
    excluded = ~(allowed[1:] & allowed[:-1])
    nonincreasing = ~(steps > 0)
    gap = steps > threshold
    link = ~(label_change | excluded | nonincreasing | gap)
    same_activity = ~excluded & ~label_change

    def reasons(pair: int) -> tuple[str, ...]:
        flags = ((ACTIVITY_CHANGE, label_change[pair]),
                 (EXCLUDED_ACTIVITY, excluded[pair]),
                 (NONINCREASING, nonincreasing[pair]), (TIMESTAMP_GAP, gap[pair]))
        return tuple(name for name, flag in flags if flag)

    n = len(recording)
    starts = np.flatnonzero(allowed & ~np.concatenate(([False], link)))
    ends = np.flatnonzero(allowed & ~np.concatenate((link, [False]))) + 1
    assert len(starts) == len(ends)
    segments = []
    for start, end in zip(starts.tolist(), ends.tolist()):
        start_row = int(recording.row_index[start])
        end_row = int(recording.row_index[end - 1]) + 1
        segments.append(Segment(
            segment_id=f"s{recording.subject_id}_r{start_row}-{end_row}",
            subject_id=recording.subject_id,
            source_file=recording.source_file,
            start_row=start_row,
            end_row=end_row,
            activity_id=int(activity[start]),
            class_id=int(recording.class_id[start]),
            start_timestamp=float(t[start]),
            end_timestamp=float(t[end - 1]),
            start_reason=SOURCE_FILE if start == 0 else _join(reasons(start - 1)),
            end_reason=SOURCE_FILE if end == n else _join(reasons(end - 1)),
        ))

    flagged = np.flatnonzero(label_change | nonincreasing | gap)
    discontinuities = tuple(
        Discontinuity(
            before_row=int(recording.row_index[i]),
            after_row=int(recording.row_index[i + 1]),
            before_timestamp=float(t[i]),
            after_timestamp=float(t[i + 1]),
            step_s=float(steps[i]),
            before_activity_id=int(activity[i]),
            after_activity_id=int(activity[i + 1]),
            reasons=reasons(i),
            bounds_segment=bool(allowed[i] or allowed[i + 1]),
        ) for i in flagged.tolist())
    return Segmentation(
        subject_id=recording.subject_id, source_file=recording.source_file, n_rows=n,
        segments=tuple(segments), discontinuities=discontinuities, steps=steps,
        same_activity=same_activity, threshold_s=threshold)


def _join(reasons: tuple[str, ...]) -> str:
    # An unlinked pair always has a reason: an excluded neighbour has a
    # different activity ID, because inclusion depends only on the ID.
    if not reasons:
        raise AssertionError("segment boundary without a recorded reason")
    return "+".join(reasons)


# --- Audit -------------------------------------------------------------------

def histogram_bins(threshold: float) -> tuple[tuple[str, float, float], ...]:
    """(label, low, high] step bins; the first bin is ``step <= 0``."""
    edges = [("(0,0.009]", 0.0, 0.009), ("(0.009,0.011]", 0.009, 0.011),
             (f"(0.011,{threshold:g}]", 0.011, threshold),
             (f"({threshold:g},0.1]", threshold, 0.1), ("(0.1,1]", 0.1, 1.0),
             ("(1,inf)", 1.0, np.inf)]
    return (("<=0", -np.inf, 0.0),) + tuple(edges)


def step_histogram(segmentation: Segmentation) -> list[dict[str, object]]:
    rows = []
    for scope, mask in zip(SCOPES, (np.ones_like(segmentation.same_activity),
                                    segmentation.same_activity)):
        steps = segmentation.steps[mask]
        for label, low, high in histogram_bins(segmentation.threshold_s):
            count = int(np.count_nonzero((steps > low) & (steps <= high)))
            rows.append({"subject_id": segmentation.subject_id, "scope": scope,
                         "bin": label, "count": count})
    return rows


def summarize(segmentation: Segmentation, window_length: int) -> dict[str, object]:
    seg, steps = segmentation, segmentation.steps
    breaks = [d for d in seg.discontinuities if ACTIVITY_CHANGE not in d.reasons
              and d.bounds_segment]
    short = [s for s in seg.segments if s.n_rows < window_length]
    n_allowed = sum(s.n_rows for s in seg.segments)
    # Rows in segments shorter than one window that end or start at a time-only break.
    time_split = {(d.before_row, d.after_row) for d in breaks}
    at_time_breaks = sum(
        s.n_rows for s in short
        if (s.start_row - 1, s.start_row) in time_split
        or (s.end_row - 1, s.end_row) in time_split)
    return {
        "subject_id": seg.subject_id, "source_file": seg.source_file,
        "n_rows": seg.n_rows, "n_allowed_rows": n_allowed,
        "n_excluded_rows": seg.n_rows - n_allowed, "n_segments": len(seg.segments),
        "n_activity_change_steps": sum(ACTIVITY_CHANGE in d.reasons
                                       for d in seg.discontinuities),
        "n_nonincreasing_steps": int(np.count_nonzero(~(steps > 0))),
        "n_gap_steps": int(np.count_nonzero(steps > seg.threshold_s)),
        "n_time_only_breaks": len(breaks),
        "rows_in_short_segments_at_time_breaks": at_time_breaks,
        "n_segments_lt_window": len(short),
        "rows_in_segments_lt_window": sum(s.n_rows for s in short),
        "min_step_s": _fmt(float(steps.min())) if len(steps) else "",
        "median_step_s": _fmt(float(np.median(steps))) if len(steps) else "",
        "max_step_s": _fmt(float(steps.max())) if len(steps) else "",
    }


def _fmt(value: float) -> str:
    return f"{value:.9f}"


def _segment_row(s: Segment) -> dict[str, object]:
    return {"segment_id": s.segment_id, "subject_id": s.subject_id,
            "source_file": s.source_file, "start_row": s.start_row,
            "end_row": s.end_row, "n_rows": s.n_rows, "activity_id": s.activity_id,
            "class_id": s.class_id, "start_timestamp": _fmt(s.start_timestamp),
            "end_timestamp": _fmt(s.end_timestamp), "start_reason": s.start_reason,
            "end_reason": s.end_reason}


def _discontinuity_row(seg: Segmentation, d: Discontinuity) -> dict[str, object]:
    return {"subject_id": seg.subject_id, "source_file": seg.source_file,
            "before_row": d.before_row, "after_row": d.after_row,
            "before_timestamp": _fmt(d.before_timestamp),
            "after_timestamp": _fmt(d.after_timestamp), "step_s": _fmt(d.step_s),
            "before_activity_id": d.before_activity_id,
            "after_activity_id": d.after_activity_id, "reasons": "+".join(d.reasons),
            "bounds_segment": int(d.bounds_segment)}


def write_csv_atomic(path: Path, columns: tuple[str, ...],
                     rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.",
                                     suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=columns, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, path)
    except BaseException:
        Path(temp_name).unlink(missing_ok=True)
        raise


AUDIT_FILES = ("segments.csv", "timestamp_discontinuities.csv",
               "timestamp_step_histogram.csv", "segmentation_summary.csv")


def write_segmentation_audit(out_dir: Path, segmentations: list[Segmentation],
                             window_length: int) -> None:
    """Write the four audit CSVs (see :data:`AUDIT_FILES`) to ``out_dir``."""
    out_dir = Path(out_dir)
    tables = (
        (SEGMENT_COLUMNS, [_segment_row(s) for g in segmentations for s in g.segments]),
        (DISCONTINUITY_COLUMNS, [_discontinuity_row(g, d) for g in segmentations
                                 for d in g.discontinuities]),
        (HISTOGRAM_COLUMNS, [r for g in segmentations for r in step_histogram(g)]),
        (SUMMARY_COLUMNS, [summarize(g, window_length) for g in segmentations]),
    )
    for name, (columns, rows) in zip(AUDIT_FILES, tables):
        write_csv_atomic(out_dir / name, columns, rows)


def audit_cohort(data_root: Path, out_dir: Path, protocol: Protocol) -> list[Segmentation]:
    """Segment every cohort recording and write the audit."""
    segmentations = [segment_recording(load_cohort_recording(data_root, s, protocol),
                                       protocol)
                     for s in protocol["cohort"]["subjects"]]
    write_segmentation_audit(out_dir, segmentations,
                             protocol["windowing"]["window_length"])
    return segmentations


# --- Canonical candidate windows (REQ-007, T07) ------------------------------

WINDOW_COLUMNS = ("window_id", "subject_id", "source_file", "segment_id",
                  "segment_offset", "start_row", "stop_row", "start_time_s",
                  "end_time_s", "activity_id", "class_id")
TAIL_COLUMNS = ("subject_id", "source_file", "segment_id", "activity_id", "class_id",
                "n_rows", "n_windows", "tail_start_row", "tail_stop_row", "tail_rows")
INDEX_FILES = ("candidate_window_index.csv", "window_tail_counts.csv")


@dataclass(frozen=True, eq=False)
class CandidateWindow:
    """One block of consecutive source rows from one segment, before any cleaning.

    ``signal`` is a read-only view of the raw selected channels: missing and
    infinite readings are still present and eligibility has not been judged.
    Rows ``start_row`` (inclusive) to ``stop_row`` (exclusive) are 0-based source
    rows; ``segment_offset`` is ``start_row`` minus the segment's first row.
    """

    window_id: str
    subject_id: int
    source_file: str
    segment_id: str
    segment_offset: int
    start_row: int
    stop_row: int
    start_time_s: float
    end_time_s: float
    activity_id: int
    class_id: int
    signal: np.ndarray  # float64 [window_length, 18], protocol channel order


@dataclass(frozen=True)
class SegmentTail:
    """Window count of one segment and its unfilled tail ``[tail_start_row, end_row)``.

    A segment shorter than one window has no window and is all tail.
    """

    segment: Segment
    n_windows: int
    tail_start_row: int

    @property
    def tail_rows(self) -> int:
        return self.segment.end_row - self.tail_start_row


@dataclass(frozen=True)
class RecordingWindows:
    """Candidate windows of one recording, in source order, with per-segment tails."""

    segmentation: Segmentation
    windows: tuple[CandidateWindow, ...]
    tails: tuple[SegmentTail, ...]  # one per segment, including zero-length tails


def make_window_id(source_file: str, start_row: int, stop_row: int) -> str:
    """ID from the source file and original row span only (no fold or model input)."""
    return f"{source_file}:{start_row}-{stop_row}"


def build_candidate_windows(recording: Recording, protocol: Protocol) -> RecordingWindows:
    """Cut each segment of ``recording`` at offsets ``0, stride, 2*stride, ...``.

    Segments come from :func:`segment_recording`. Nothing is padded, filled,
    filtered or normalized, and no window extends past its segment.
    """
    if np.any(np.diff(recording.row_index) != 1):
        raise ValueError(f"{recording.source_file}: row_index is not consecutive")
    length = protocol["windowing"]["window_length"]
    stride = protocol["windowing"]["stride"]
    segmentation = segment_recording(recording, protocol)
    first_row = int(recording.row_index[0]) if len(recording) else 0
    windows: list[CandidateWindow] = []
    tails = []
    for segment in segmentation.segments:
        offsets = range(0, segment.n_rows - length + 1, stride)
        tail_start = segment.start_row
        for offset in offsets:
            start_row = segment.start_row + offset
            stop_row = start_row + length
            a, b = start_row - first_row, stop_row - first_row
            signal = recording.signals[a:b]
            signal.setflags(write=False)
            windows.append(CandidateWindow(
                window_id=make_window_id(segment.source_file, start_row, stop_row),
                subject_id=segment.subject_id,
                source_file=segment.source_file,
                segment_id=segment.segment_id,
                segment_offset=offset,
                start_row=start_row,
                stop_row=stop_row,
                start_time_s=float(recording.timestamp[a]),
                end_time_s=float(recording.timestamp[b - 1]),
                activity_id=segment.activity_id,
                class_id=segment.class_id,
                signal=signal,
            ))
            tail_start = stop_row
        tails.append(SegmentTail(segment, len(offsets), tail_start))
    return RecordingWindows(segmentation, tuple(windows), tuple(tails))


def _window_row(w: CandidateWindow) -> dict[str, object]:
    row = {name: getattr(w, name) for name in WINDOW_COLUMNS}
    row["start_time_s"] = _fmt(w.start_time_s)
    row["end_time_s"] = _fmt(w.end_time_s)
    return row


def _tail_row(t: SegmentTail) -> dict[str, object]:
    s = t.segment
    return {"subject_id": s.subject_id, "source_file": s.source_file,
            "segment_id": s.segment_id, "activity_id": s.activity_id,
            "class_id": s.class_id, "n_rows": s.n_rows, "n_windows": t.n_windows,
            "tail_start_row": t.tail_start_row, "tail_stop_row": s.end_row,
            "tail_rows": t.tail_rows}


def write_window_index(out_dir: Path, results: list[RecordingWindows]) -> None:
    """Write the window index and tail counts (:data:`INDEX_FILES`); no signals.

    Raises ``ValueError``, writing nothing, if any ``window_id`` occurs twice.
    """
    windows = [w for r in results for w in r.windows]
    if len({w.window_id for w in windows}) != len(windows):
        raise ValueError("duplicate window_id")
    index_name, tail_name = INDEX_FILES
    write_csv_atomic(Path(out_dir) / index_name, WINDOW_COLUMNS,
                     [_window_row(w) for w in windows])
    write_csv_atomic(Path(out_dir) / tail_name, TAIL_COLUMNS,
                     [_tail_row(t) for r in results for t in r.tails])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m wearsense.preprocessing",
        description="Segment Protocol subjects 101-108 and write the timestamp audit.")
    parser.add_argument("--data-root", type=Path, default=Path("data/PAMAP2_Dataset"))
    parser.add_argument("--out-dir", type=Path,
                        default=Path("results/data_audit/segmentation"))
    parser.add_argument("--protocol", type=Path, default=Path("configs/protocol.json"))
    args = parser.parse_args(argv)
    try:
        segmentations = audit_cohort(args.data_root, args.out_dir,
                                     load_protocol(args.protocol))
    except Exception as error:  # noqa: BLE001 - reported to the user, exits nonzero
        print(f"SEGMENTATION FAILED: {error}", file=sys.stderr)
        return 1
    n_segments = sum(len(g.segments) for g in segmentations)
    print(f"segmented {len(segmentations)} recordings into {n_segments} segments; "
          f"wrote {args.out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
