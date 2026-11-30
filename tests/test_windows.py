"""T07 candidate-window tests (REQ-007; T-DATA-02 window counts).

Synthetic rows carry their row number in every sensor column, so each window
identifies the source rows it was cut from. Real-data tests are checked against
hand-computed counts, an independent reading of the raw files and the earlier
exploratory audit (``scripts/audit_pamap2.py``); they are skipped when the raw
files are absent.
"""

from __future__ import annotations

import csv
from pathlib import Path

import numpy as np
import pytest

from wearsense import preprocessing
from wearsense.config import load_protocol
from wearsense.data import load_cohort_recording, parse_recording
from wearsense.preprocessing import build_candidate_windows, write_window_index

REPO_ROOT = Path(__file__).resolve().parents[1]
REAL_ROOT = REPO_ROOT / "data" / "PAMAP2_Dataset"
EXPLORATORY = REPO_ROOT / "results" / "data_audit" / "candidate_windows.csv"
PROTOCOL = load_protocol(REPO_ROOT / "configs" / "protocol.json")
THRESHOLD = 0.02 + 1e-6
ALLOWED = {1, 2, 3, 4, 5, 6, 7, 12, 13, 16, 17}
# SPEC 6.1, written out independently of the protocol file.
RAW_COLUMNS = (4, 5, 6, 10, 11, 12, 21, 22, 23, 27, 28, 29, 38, 39, 40, 44, 45, 46)


def _write(path: Path, samples: list[tuple[float, int]],
           overrides: dict[tuple[int, int], str] | None = None) -> Path:
    """Sensor column ``c`` of row ``r`` holds ``100*r + c`` unless overridden."""
    lines = []
    for r, (t, activity) in enumerate(samples):
        tokens = [repr(t), str(activity)] + [str(100 * r + c) for c in range(2, 54)]
        for (row, column), token in (overrides or {}).items():
            if row == r:
                tokens[column] = token
        lines.append(" ".join(tokens))
    path.write_text("\n".join(lines) + "\n", encoding="ascii")
    return path


def _regular(activities: list[int]) -> list[tuple[float, int]]:
    return [(i / 100, a) for i, a in enumerate(activities)]


def _build(tmp_path: Path, samples, name="r.dat", subject=900, overrides=None):
    path = _write(tmp_path / name, samples, overrides)
    recording = parse_recording(path, subject, PROTOCOL, source_file=name)
    return recording, build_candidate_windows(recording, PROTOCOL)


def _spans(result) -> list[tuple[int, int]]:
    return [(w.start_row, w.stop_row) for w in result.windows]


def _expected_signal(start: int, stop: int) -> np.ndarray:
    return np.array([[100 * r + c for c in RAW_COLUMNS] for r in range(start, stop)],
                    dtype=np.float64)


# --- Length cases --------------------------------------------------------------

@pytest.mark.parametrize("n_rows, spans, tail", [
    (1, [], 1),
    (199, [], 199),
    (200, [(0, 200)], 0),
    (201, [(0, 200)], 1),
    (399, [(0, 200)], 199),
    (400, [(0, 200), (200, 400)], 0),
])
def test_window_and_tail_counts(tmp_path: Path, n_rows, spans, tail) -> None:
    _, result = _build(tmp_path, _regular([4] * n_rows))
    assert _spans(result) == spans
    (account,) = result.tails
    assert (account.n_windows, account.tail_rows) == (len(spans), tail)
    assert account.tail_start_row == n_rows - tail
    for w in result.windows:
        assert w.signal.shape == (200, 18)
        np.testing.assert_array_equal(w.signal, _expected_signal(w.start_row, w.stop_row))


def test_record_fields_and_provenance(tmp_path: Path) -> None:
    samples = _regular([0] * 7 + [12] * 450)
    recording, result = _build(tmp_path, samples)
    first, second = result.windows
    assert first.window_id == "r.dat:7-207"
    assert second.window_id == "r.dat:207-407"
    assert [w.segment_offset for w in result.windows] == [0, 200]
    assert second.segment_id == "s900_r7-457"
    assert (second.subject_id, second.source_file) == (900, "r.dat")
    assert (second.activity_id, second.class_id) == (12, 7)
    assert (second.start_time_s, second.end_time_s) == (2.07, 4.06)
    assert (result.tails[0].tail_start_row, result.tails[0].tail_rows) == (407, 50)
    assert np.shares_memory(second.signal, recording.signals)


def test_signal_is_raw_and_read_only(tmp_path: Path) -> None:
    recording, result = _build(tmp_path, _regular([1] * 200),
                               overrides={(0, 4): "NaN", (5, 21): "inf"})
    (w,) = result.windows
    assert w.signal.dtype == np.float64
    assert np.isnan(w.signal[0, 0]) and np.isposinf(w.signal[5, 6])
    assert int((~np.isfinite(w.signal)).sum()) == 2
    np.testing.assert_array_equal(w.signal, recording.signals)
    with pytest.raises(ValueError):
        w.signal[0, 0] = 0.0


# --- No carry-over across boundaries --------------------------------------------

@pytest.mark.parametrize("boundary", [[2], [0], [24], [9]])
def test_rows_never_carry_over_labels(tmp_path: Path, boundary) -> None:
    # 150 + 150 rows of activity 1 around one other row: no window may use both.
    _, result = _build(tmp_path, _regular([1] * 150 + boundary + [1] * 150))
    assert result.windows == ()
    assert sum(t.tail_rows for t in result.tails) == 300 + (boundary[0] in ALLOWED)


def test_offsets_restart_in_each_segment(tmp_path: Path) -> None:
    activities = [1] * 250 + [0] * 3 + [1] * 410 + [2] * 200
    _, result = _build(tmp_path, _regular(activities))
    assert _spans(result) == [(0, 200), (253, 453), (453, 653), (663, 863)]
    assert [w.activity_id for w in result.windows] == [1, 1, 1, 2]
    assert [t.tail_rows for t in result.tails] == [50, 10, 0]


@pytest.mark.parametrize("step, spans", [
    (0.0200005, [(0, 200), (200, 400)]),
    (0.020002, [(150, 350)]),
    (0.0, [(150, 350)]),
])
def test_time_breaks_bound_windows(tmp_path: Path, step: float, spans) -> None:
    times = [i / 100 for i in range(150)]
    resume = times[-1] + step
    times += [resume + i / 100 for i in range(250)]
    _, result = _build(tmp_path, [(t, 4) for t in times])
    assert _spans(result) == spans


def test_nonconsecutive_row_index_is_rejected(tmp_path: Path) -> None:
    recording, _ = _build(tmp_path, _regular([4] * 201))
    keep = np.delete(np.arange(201), 100)
    thinned = type(recording)(
        subject_id=900, source_file="r.dat", row_index=recording.row_index[keep],
        timestamp=recording.timestamp[keep], activity_id=recording.activity_id[keep],
        class_id=recording.class_id[keep], signals=recording.signals[keep],
        inf_issues=())
    with pytest.raises(ValueError, match="not consecutive"):
        build_candidate_windows(thinned, PROTOCOL)


# --- Identity and index files ---------------------------------------------------

def test_ids_depend_only_on_source_and_rows(tmp_path: Path) -> None:
    samples = _regular([1] * 400 + [2] * 200)
    (tmp_path / "one").mkdir()
    (tmp_path / "two").mkdir()
    _, a = _build(tmp_path / "one", samples)
    _, b = _build(tmp_path / "two", samples)
    _, other = _build(tmp_path, samples, name="s.dat")
    ids = [w.window_id for w in a.windows]
    assert ids == [w.window_id for w in b.windows]
    assert ids == ["r.dat:0-200", "r.dat:200-400", "r.dat:400-600"]
    assert not set(ids) & {w.window_id for w in other.windows}


def test_index_files(tmp_path: Path) -> None:
    _, first = _build(tmp_path, _regular([1] * 401), name="a.dat", subject=900)
    _, second = _build(tmp_path, _regular([2] * 199), name="b.dat", subject=901)
    out = tmp_path / "index"
    write_window_index(out, [first, second])
    index_name, tail_name = preprocessing.INDEX_FILES
    assert (out / index_name).read_text().splitlines() == [
        "window_id,subject_id,source_file,segment_id,segment_offset,start_row,"
        "stop_row,start_time_s,end_time_s,activity_id,class_id",
        "a.dat:0-200,900,a.dat,s900_r0-401,0,0,200,0.000000000,1.990000000,1,0",
        "a.dat:200-400,900,a.dat,s900_r0-401,200,200,400,2.000000000,3.990000000,1,0",
    ]
    assert (out / tail_name).read_text().splitlines() == [
        "subject_id,source_file,segment_id,activity_id,class_id,n_rows,n_windows,"
        "tail_start_row,tail_stop_row,tail_rows",
        "900,a.dat,s900_r0-401,1,0,401,2,400,401,1",
        "901,b.dat,s901_r0-199,2,1,199,0,0,199,199",
    ]


def test_index_rejects_duplicate_ids(tmp_path: Path) -> None:
    _, result = _build(tmp_path, _regular([1] * 200))
    with pytest.raises(ValueError, match="duplicate window_id"):
        write_window_index(tmp_path / "index", [result, result])
    assert not (tmp_path / "index").exists()


# --- Real data ------------------------------------------------------------------

# subject: (candidate windows, tail rows), summed by hand as floor(n_rows / 200)
# over the saved T06 segments.csv; tail rows = allowed rows - 200 * windows.
REAL_COUNTS = {101: (1178, 1445), 102: (1244, 1287), 103: (866, 1138),
               104: (1150, 1421), 105: (1317, 1309), 106: (1243, 1240),
               107: (1157, 1376), 108: (1259, 1496)}

needs_raw = pytest.mark.skipif(not (REAL_ROOT / "Protocol").is_dir(),
                               reason="raw data absent")


def _independent_check(path: Path, windows) -> int:
    """Re-read the raw file and verify every window row by row; return allowed rows."""
    by_start = {w.start_row: w for w in windows}
    current, values, n_allowed, checked = None, [], 0, 0
    previous_time = None
    with open(path, "rb") as handle:
        for row, line in enumerate(handle):
            head = line.split(None, 2)
            t, activity = float(head[0]), int(head[1])
            n_allowed += activity in ALLOWED
            if row in by_start:
                assert current is None, "overlapping windows"
                current, values = by_start[row], []
                assert current.start_time_s == t
            if current is not None:
                assert activity == current.activity_id and activity in ALLOWED
                if row > current.start_row:
                    assert 0 < t - previous_time <= THRESHOLD
                tokens = line.split()
                values.append([float(tokens[c]) for c in RAW_COLUMNS])
                if row == current.stop_row - 1:
                    assert current.end_time_s == t
                    assert len(values) == 200
                    np.testing.assert_array_equal(current.signal, np.array(values))
                    current, checked = None, checked + 1
            previous_time = t
    assert current is None and checked == len(windows)
    return n_allowed


@needs_raw
@pytest.mark.parametrize("subject_id", range(101, 109))
def test_real_windows_match_independent_references(subject_id: int) -> None:
    recording = load_cohort_recording(REAL_ROOT, subject_id, PROTOCOL)
    result = build_candidate_windows(recording, PROTOCOL)
    n_windows, tail_rows = REAL_COUNTS[subject_id]
    assert len(result.windows) == n_windows
    assert sum(t.tail_rows for t in result.tails) == tail_rows
    assert all(0 <= t.tail_rows < 200 for t in result.tails)
    assert len({w.window_id for w in result.windows}) == n_windows

    path = REAL_ROOT / "Protocol" / f"subject{subject_id}.dat"
    n_allowed = _independent_check(path, result.windows)
    assert 200 * n_windows + tail_rows == n_allowed

    # The exploratory audit used its own code; its 0.03 s gap rule is equivalent
    # here only because T06 found no step above 0.01 s.
    with open(EXPLORATORY, newline="") as handle:
        earlier = [(int(r["start_row_0_based"]), int(r["end_row_exclusive_0_based"]),
                    int(r["activity_id"])) for r in csv.DictReader(handle)
                   if int(r["subject"]) == subject_id
                   and int(r["activity_id"]) in ALLOWED]
    assert [(w.start_row, w.stop_row, w.activity_id) for w in result.windows] == earlier
