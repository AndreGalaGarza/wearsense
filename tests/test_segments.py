"""T06 segmentation tests (REQ-006; T-DATA-02 run splitting).

Synthetic recordings are written as 54-field rows and parsed with the T05
parser. Expected segments come from hand-worked cases and from an independent
row-by-row reference loop, not from the module. Real-data tests read the eight
cohort files and are skipped when they are absent.
"""

from __future__ import annotations

import csv
import random
from pathlib import Path

import numpy as np
import pytest

from wearsense import preprocessing
from wearsense.config import load_protocol
from wearsense.data import load_cohort_recording, parse_recording
from wearsense.preprocessing import segment_recording, step_threshold

REPO_ROOT = Path(__file__).resolve().parents[1]
REAL_ROOT = REPO_ROOT / "data" / "PAMAP2_Dataset"
SAVED_AUDIT = REPO_ROOT / "results" / "data_audit" / "segmentation"
PROTOCOL = load_protocol(REPO_ROOT / "configs" / "protocol.json")
THRESHOLD = 0.02 + 1e-6          # SPEC 6.3, written out independently
ALLOWED = {1, 2, 3, 4, 5, 6, 7, 12, 13, 16, 17}


def _write(path: Path, samples: list[tuple[float, int]]) -> Path:
    lines = []
    for t, activity in samples:
        tokens = [repr(t), str(activity)] + [str(1000 + i) for i in range(2, 54)]
        lines.append(" ".join(tokens))
    path.write_text("\n".join(lines) + "\n", encoding="ascii")
    return path


def _segment(tmp_path: Path, samples: list[tuple[float, int]], name="r.dat"):
    recording = parse_recording(_write(tmp_path / name, samples), 900, PROTOCOL)
    return recording, segment_recording(recording, PROTOCOL)


def _regular(activities: list[int], start: float = 0.0, dt: float = 0.01):
    return [(start + i * dt, a) for i, a in enumerate(activities)]


def _spans(segmentation) -> list[tuple[int, int, int]]:
    return [(s.start_row, s.end_row, s.activity_id) for s in segmentation.segments]


def _reference(times: list[float], activities: list[int]) -> list[tuple[int, int, int]]:
    """Row-by-row reference: open, extend or close a run at each row."""
    spans, start = [], None
    for i, (t, a) in enumerate(zip(times, activities)):
        if a not in ALLOWED:
            if start is not None:
                spans.append((start, i, activities[start]))
            start = None
            continue
        if start is not None:
            step = t - times[i - 1]
            if a != activities[i - 1] or not 0 < step <= THRESHOLD:
                spans.append((start, i, activities[start]))
                start = None
        if start is None:
            start = i
    if start is not None:
        spans.append((start, len(times), activities[start]))
    return spans


# --- Hand-worked cases --------------------------------------------------------

def test_threshold_is_the_protocol_value() -> None:
    assert step_threshold(PROTOCOL) == THRESHOLD


def test_one_continuous_run(tmp_path: Path) -> None:
    _, seg = _segment(tmp_path, _regular([4] * 5))
    (only,) = seg.segments
    assert (only.start_row, only.end_row, only.n_rows) == (0, 5, 5)
    assert (only.activity_id, only.class_id) == (4, 3)
    assert (only.start_reason, only.end_reason) == ("source_file", "source_file")
    assert only.start_timestamp == 0.0 and only.end_timestamp == pytest.approx(0.04)
    assert seg.discontinuities == ()


def test_excluded_labels_split_and_are_not_bridged(tmp_path: Path) -> None:
    _, seg = _segment(tmp_path, _regular([1, 1, 1, 0, 0, 1, 1, 24, 1, 9, 1, 1]))
    assert _spans(seg) == [(0, 3, 1), (5, 7, 1), (8, 9, 1), (10, 12, 1)]
    assert [s.end_reason for s in seg.segments[:3]] == [
        "activity_change+excluded_activity"] * 3
    assert seg.segments[1].start_reason == "activity_change+excluded_activity"
    pairs = [(d.before_row, d.after_row) for d in seg.discontinuities]
    assert pairs == [(2, 3), (4, 5), (6, 7), (7, 8), (8, 9), (9, 10)]
    assert all(d.bounds_segment for d in seg.discontinuities)


def test_direct_activity_change_splits(tmp_path: Path) -> None:
    _, seg = _segment(tmp_path, _regular([1, 1, 2, 2, 17]))
    assert _spans(seg) == [(0, 2, 1), (2, 4, 2), (4, 5, 17)]
    assert [s.start_reason for s in seg.segments] == [
        "source_file", "activity_change", "activity_change"]


@pytest.mark.parametrize("times, reason", [
    ([0.00, 0.01, 0.01, 0.02], "nonincreasing_timestamp"),     # duplicate
    ([0.00, 0.01, 0.005, 0.015], "nonincreasing_timestamp"),   # reversed
])
def test_nonincreasing_timestamps_split(tmp_path: Path, times, reason) -> None:
    _, seg = _segment(tmp_path, [(t, 4) for t in times])
    assert _spans(seg) == [(0, 2, 4), (2, 4, 4)]
    assert seg.segments[0].end_reason == reason
    (d,) = seg.discontinuities
    assert d.reasons == (reason,) and d.step_s <= 0


@pytest.mark.parametrize("step, splits", [
    (0.01, False), (0.02, False), (0.0200005, False), (0.020002, True),
    (0.021, True), (5.0, True),
])
def test_gap_threshold_boundary(tmp_path: Path, step: float, splits: bool) -> None:
    times = [100.0, 100.01, 100.01 + step, 100.02 + step]
    _, seg = _segment(tmp_path, [(t, 7) for t in times])
    if splits:
        assert _spans(seg) == [(0, 2, 7), (2, 4, 7)]
        assert seg.segments[1].start_reason == "timestamp_gap"
        assert [d.reasons for d in seg.discontinuities] == [("timestamp_gap",)]
    else:
        assert _spans(seg) == [(0, 4, 7)]
        assert seg.discontinuities == ()


def test_gap_and_label_change_together(tmp_path: Path) -> None:
    _, seg = _segment(tmp_path, [(0.0, 1), (0.01, 1), (3.0, 2), (3.01, 2)])
    assert _spans(seg) == [(0, 2, 1), (2, 4, 2)]
    assert seg.segments[1].start_reason == "activity_change+timestamp_gap"


def test_gap_inside_excluded_rows_is_logged_but_bounds_nothing(tmp_path: Path) -> None:
    samples = [(0.0, 1), (0.01, 0), (0.02, 0), (9.0, 0), (9.01, 1)]
    _, seg = _segment(tmp_path, samples)
    assert _spans(seg) == [(0, 1, 1), (4, 5, 1)]
    gap = [d for d in seg.discontinuities if d.before_row == 2]
    assert len(gap) == 1
    assert gap[0].reasons == ("excluded_activity", "timestamp_gap")
    assert gap[0].bounds_segment is False


def test_file_boundaries_are_never_crossed(tmp_path: Path) -> None:
    _, first = _segment(tmp_path, _regular([5] * 3), "a.dat")
    _, second = _segment(tmp_path, _regular([5] * 3, start=0.03), "b.dat")
    for seg in (first, second):
        assert _spans(seg) == [(0, 3, 5)]
        assert seg.segments[0].start_reason == "source_file"
        assert seg.segments[0].end_reason == "source_file"
    assert first.segments[0].source_file != second.segments[0].source_file


def test_segment_ids_are_stable_and_unique(tmp_path: Path) -> None:
    samples = _regular([1, 1, 0, 2, 2, 2])
    _, seg = _segment(tmp_path, samples)
    _, again = _segment(tmp_path, samples)
    ids = [s.segment_id for s in seg.segments]
    assert ids == ["s900_r0-2", "s900_r3-6"]
    assert ids == [s.segment_id for s in again.segments]


def test_all_excluded_recording_has_no_segments(tmp_path: Path) -> None:
    _, seg = _segment(tmp_path, _regular([0, 0, 24]))
    assert seg.segments == ()


# --- Reference comparison -------------------------------------------------------

@pytest.mark.parametrize("seed", range(5))
def test_random_recordings_match_reference(tmp_path: Path, seed: int) -> None:
    rng = random.Random(seed)
    labels = [1, 2, 12, 0, 24, 9]
    steps = [0.01] * 12 + [0.0, -0.01, 0.0200005, 0.020002, 0.5]
    times, activities, t, a = [], [], 0.0, 1
    for _ in range(400):
        if rng.random() < 0.05:
            a = rng.choice(labels)
        t = round(t + rng.choice(steps), 7)
        times.append(t)
        activities.append(a)
    recording, seg = _segment(tmp_path, list(zip(times, activities)))
    times = recording.timestamp.tolist()       # exactly the parsed values
    assert _spans(seg) == _reference(times, activities)

    covered = [r for s in seg.segments for r in range(s.start_row, s.end_row)]
    assert covered == [i for i, a in enumerate(activities) if a in ALLOWED]
    for s in seg.segments:
        rows = range(s.start_row, s.end_row)
        assert {activities[r] for r in rows} == {s.activity_id}
        assert all(0 < times[r] - times[r - 1] <= THRESHOLD for r in rows[1:])

    flagged = {(d.before_row, d.after_row) for d in seg.discontinuities}
    expected = {(i - 1, i) for i in range(1, len(times))
                if activities[i] != activities[i - 1]
                or not 0 < times[i] - times[i - 1] <= THRESHOLD}
    assert flagged == expected

    histogram = preprocessing.step_histogram(seg)
    totals = {scope: sum(r["count"] for r in histogram if r["scope"] == scope)
              for scope in preprocessing.SCOPES}
    same = sum(1 for i in range(1, len(times)) if activities[i] == activities[i - 1]
               and activities[i] in ALLOWED)
    assert totals == {"all_adjacent_rows": len(times) - 1,
                      "same_allowed_activity": same}


# --- Audit files and CLI --------------------------------------------------------

def _cohort_tree(root: Path, skip: int | None = None) -> None:
    protocol_dir = root / "Protocol"
    protocol_dir.mkdir(parents=True)
    for subject in range(101, 109):
        if subject != skip:
            _write(protocol_dir / f"subject{subject}.dat",
                   _regular([0, 1, 1, 1, 0, 2, 2]) + [(0.07 + 1.0, 2)])


def test_cli_writes_audit_for_synthetic_cohort(tmp_path: Path, capsys) -> None:
    _cohort_tree(tmp_path / "raw")
    out = tmp_path / "audit"
    code = preprocessing.main(["--data-root", str(tmp_path / "raw"),
                               "--out-dir", str(out)])
    assert code == 0
    assert "8 recordings into 24 segments" in capsys.readouterr().out
    for name in preprocessing.AUDIT_FILES:
        assert (out / name).is_file()
    with open(out / "segmentation_summary.csv", newline="") as handle:
        summary = list(csv.DictReader(handle))
    assert [int(r["subject_id"]) for r in summary] == list(range(101, 109))
    assert {r["n_segments"] for r in summary} == {"3"}
    assert {r["n_time_only_breaks"] for r in summary} == {"1"}
    assert {r["n_gap_steps"] for r in summary} == {"1"}
    assert {r["rows_in_segments_lt_window"] for r in summary} == {"6"}


def test_cli_fails_on_missing_recording(tmp_path: Path, capsys) -> None:
    _cohort_tree(tmp_path / "raw", skip=104)
    code = preprocessing.main(["--data-root", str(tmp_path / "raw"),
                               "--out-dir", str(tmp_path / "audit")])
    assert code == 1
    assert "SEGMENTATION FAILED" in capsys.readouterr().err
    assert not (tmp_path / "audit").exists()


# --- Real data ----------------------------------------------------------------

needs_raw = pytest.mark.skipif(not (REAL_ROOT / "Protocol").is_dir(),
                               reason="raw data absent")


@needs_raw
@pytest.mark.parametrize("subject_id", range(101, 109))
def test_real_segments_obey_boundaries(subject_id: int) -> None:
    recording = load_cohort_recording(REAL_ROOT, subject_id, PROTOCOL)
    seg = segment_recording(recording, PROTOCOL)
    t, a = recording.timestamp, recording.activity_id
    assert seg.segments
    previous_end = 0
    for s in seg.segments:
        assert s.start_row >= previous_end
        previous_end = s.end_row
        assert set(np.unique(a[s.start_row:s.end_row]).tolist()) == {s.activity_id}
        steps = np.diff(t[s.start_row:s.end_row])
        assert np.all(steps > 0) and np.all(steps <= THRESHOLD)
    allowed = np.isin(a, sorted(ALLOWED))
    assert sum(s.n_rows for s in seg.segments) == int(allowed.sum())
    # Every unlinked adjacent pair between allowed rows is in the audit.
    flagged = {(d.before_row, d.after_row) for d in seg.discontinuities}
    starts = {s.start_row for s in seg.segments}
    assert all((r - 1, r) in flagged for r in starts if r > 0 and allowed[r - 1])


@needs_raw
def test_saved_real_audit_matches_fresh_computation(tmp_path: Path) -> None:
    """Fails until the audit is generated with
    ``python -m wearsense.preprocessing --data-root data/PAMAP2_Dataset --out-dir results/data_audit/segmentation``.
    """
    preprocessing.audit_cohort(REAL_ROOT, tmp_path, PROTOCOL)
    for name in preprocessing.AUDIT_FILES:
        saved = SAVED_AUDIT / name
        assert saved.is_file(), f"saved audit missing: {saved}"
        assert saved.read_bytes() == (tmp_path / name).read_bytes(), name
