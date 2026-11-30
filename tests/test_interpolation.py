"""T09 interpolation tests (REQ-009; T-DATA-04).

Expected values are worked by hand or come from a cell-by-cell reference that
applies the two-point formula to the nearest observed readings. Real-data tests
read subjects 101-108, compare retention with the earlier exploratory
diagnostics and are skipped when the raw files are absent.
"""

from __future__ import annotations

import csv
import math
from pathlib import Path

import numpy as np
import pytest

from wearsense import preprocessing
from wearsense.config import load_protocol
from wearsense.data import load_cohort_recording, parse_recording
from wearsense.preprocessing import (SCREENING_COLUMNS, InterpolationError,
                                     build_candidate_windows, build_windows,
                                     clean_window, interpolate_signal,
                                     screen_windows, screening_row)

REPO_ROOT = Path(__file__).resolve().parents[1]
REAL_ROOT = REPO_ROOT / "data" / "PAMAP2_Dataset"
DIAGNOSTICS = (REPO_ROOT / "results" / "data_audit_missing_runs"
               / "window_gap_diagnostics.csv")
PROTOCOL = load_protocol(REPO_ROOT / "configs" / "protocol.json")
ALLOWED = {1, 2, 3, 4, 5, 6, 7, 12, 13, 16, 17}
FAILURE = "interpolation_or_nonfinite_output"


def _times(n: int = 200) -> np.ndarray:
    return np.arange(n) / 100


def _signal() -> np.ndarray:
    return np.random.default_rng(0).normal(size=(200, 18))


def _reference_fill(signal: np.ndarray, times: np.ndarray) -> np.ndarray:
    """Cell by cell: two-point formula between the nearest observed neighbours."""
    out = signal.copy()
    for row, channel in zip(*np.nonzero(np.isnan(signal))):
        before, after = row - 1, row + 1
        while math.isnan(signal[before, channel]):
            before -= 1
        while math.isnan(signal[after, channel]):
            after += 1
        v0, v1 = signal[before, channel], signal[after, channel]
        weight = (times[row] - times[before]) / (times[after] - times[before])
        out[row, channel] = v0 + weight * (v1 - v0)
    return out


def test_hand_computed_irregular_time_value() -> None:
    # t = (0, .01, .03), v = (2, NaN, 8) -> 2 + (.01/.03)*6 = 4 (by index: 5).
    times = np.concatenate(([0.00, 0.01], 0.03 + np.arange(198) / 100))
    signal = np.zeros((200, 18))
    signal[:3, 5] = [2.0, np.nan, 8.0]
    cleaned = interpolate_signal(signal, times, PROTOCOL)
    assert cleaned[:3, 5].tolist() == [2.0, 4.0, 8.0]
    assert np.count_nonzero(cleaned) == 3


def test_five_row_run_uses_actual_times() -> None:
    steps = np.full(199, 0.01)
    steps[100:106] = [0.002, 0.018, 0.005, 0.02, 0.001, 0.014]  # sum 0.06
    times = np.concatenate(([0.0], np.cumsum(steps)))
    signal = np.zeros((200, 18))
    signal[100, 0], signal[106, 0] = 10.0, 70.0
    signal[101:106, 0] = np.nan
    cleaned = interpolate_signal(signal, times, PROTOCOL)
    np.testing.assert_allclose(cleaned[101:106, 0], [12, 30, 35, 55, 56], rtol=1e-6)


@pytest.mark.parametrize("seed", range(20))
def test_random_blocks_match_reference_and_keep_observed(seed: int) -> None:
    rng = np.random.default_rng(seed)
    signal = rng.normal(scale=20.0, size=(200, 18))
    times = 1000 + np.cumsum(rng.uniform(0.001, 0.02, size=200))
    for _ in range(6):
        first, length = rng.integers(1, 190), rng.integers(1, 6)
        channel = rng.integers(0, 18)
        # Keep runs separated so none exceeds five rows.
        if not np.isnan(signal[first - 1:first + length + 1, channel]).any():
            signal[first:first + length, channel] = np.nan
    missing = np.isnan(signal)
    assert missing.any()
    before = signal.copy()
    cleaned = interpolate_signal(signal, times, PROTOCOL)
    np.testing.assert_array_equal(signal, before)
    assert cleaned.dtype == np.float32 and cleaned.shape == (200, 18)
    assert np.isfinite(cleaned).all()
    np.testing.assert_array_equal(cleaned[~missing], before.astype(np.float32)[~missing])
    np.testing.assert_allclose(cleaned[missing],
                               _reference_fill(before, times)[missing],
                               rtol=1e-6, atol=1e-5)


def test_complete_block_is_only_cast_and_read_only() -> None:
    signal = _signal()
    cleaned = interpolate_signal(signal, _times(), PROTOCOL)
    np.testing.assert_array_equal(cleaned, signal.astype(np.float32))
    assert not np.shares_memory(cleaned, signal) and signal.flags.writeable
    with pytest.raises(ValueError):
        cleaned[0, 0] = 0.0


@pytest.mark.parametrize("rows, value", [
    ([0], np.nan), ([199], np.nan), (range(50, 56), np.nan), ([80], np.inf),
])
def test_ineligible_block_is_refused(rows, value) -> None:
    signal = _signal()
    signal[list(rows), 2] = value
    with pytest.raises(ValueError, match="ineligible window"):
        interpolate_signal(signal, _times(), PROTOCOL)


def test_too_many_missing_cells_is_refused() -> None:
    signal = _signal()
    for i in range(37):
        signal[10 + 2 * (i // 18), i % 18] = np.nan
    with pytest.raises(ValueError, match="total_missing_limit"):
        interpolate_signal(signal, _times(), PROTOCOL)


def _bad_times(kind: str) -> np.ndarray:
    times = _times()
    if kind == "short":
        return times[:-1]
    times[100] = {"duplicate": times[99], "reversed": times[98],
                  "nan": np.nan, "inf": np.inf}[kind]
    return times


@pytest.mark.parametrize("kind", ["short", "duplicate", "reversed", "nan", "inf"])
def test_bad_timestamps_are_refused(kind: str) -> None:
    with pytest.raises(ValueError, match="timestamps must be"):
        interpolate_signal(_signal(), _bad_times(kind), PROTOCOL)


@pytest.mark.parametrize("value", [1e39, -1e39])
def test_float32_overflow_is_rejected(value: float) -> None:
    signal = _signal()
    signal[7, 7] = value  # finite in float64, infinite in float32
    with pytest.raises(InterpolationError):
        interpolate_signal(signal, _times(), PROTOCOL)


# --- Recording level ------------------------------------------------------------

def _recording(tmp_path: Path, cells: dict[tuple[int, int], str], n_rows: int = 600,
               name: str = "r.dat"):
    """Sensor column ``c`` of row ``r`` holds ``r + 1000*c`` unless overridden."""
    lines = []
    for r in range(n_rows):
        tokens = [repr(r / 100), "4"] + [str(r + 1000 * c) for c in range(2, 54)]
        for (row, column), token in cells.items():
            if row == r:
                tokens[column] = token
        lines.append(" ".join(tokens))
    path = tmp_path / name
    path.write_text("\n".join(lines) + "\n", encoding="ascii")
    return parse_recording(path, 900, PROTOCOL, source_file=name)


def test_build_windows_records_and_audit(tmp_path: Path) -> None:
    cells = {(r, 4): "NaN" for r in range(10, 13)}          # window 0: filled
    cells[(30, 5)] = "NaN"
    cells.update({(r, 4): "NaN" for r in range(250, 256)})  # window 1: run of six
    cells[(450, 21)] = "1e39"                               # window 2: cast overflow
    recording = _recording(tmp_path, cells, n_rows=800)
    raw = recording.signals.copy()
    built = build_windows(recording, PROTOCOL)

    assert len(built.candidates.windows) == len(built.audit) == 4
    assert [a.screening.primary_reason for a in built.audit] == [
        None, "missing_run_limit", FAILURE, None]
    assert [w.window_id for w in built.windows] == ["r.dat:0-200", "r.dat:600-800"]
    first = built.windows[0]
    assert (first.subject_id, first.source_file, first.segment_id) == (
        900, "r.dat", "s900_r0-800")
    assert (first.start_row, first.stop_row, first.start_time_s, first.end_time_s) == (
        0, 200, 0.0, 1.99)
    assert (first.activity_id, first.class_id) == (4, 3)
    assert (first.missing_count_before, first.max_missing_run_before) == (4, 3)
    # Values rise by one per row, so linear filling restores them exactly.
    np.testing.assert_array_equal(first.signal[:, 0], np.arange(200) + 4000)
    np.testing.assert_array_equal(first.signal[:, 1], np.arange(200) + 5000)
    assert np.isnan(first.signal).sum() == 0 and first.signal.dtype == np.float32
    np.testing.assert_array_equal(recording.signals, raw)
    assert np.isnan(built.candidates.windows[0].signal).sum() == 4

    rows = [screening_row(a) for a in built.audit]
    assert all(set(r) == set(SCREENING_COLUMNS) for r in rows)
    assert [r["eligible"] for r in rows] == [1, 0, 0, 1]
    assert [r[FAILURE] for r in rows] == [0, 0, 1, 0]


def test_no_influence_from_outside_the_window(tmp_path: Path) -> None:
    # Gaps directly inside both edges of the middle window.
    gaps = {(201, 4): "NaN", (398, 4): "NaN"}
    outside = {(r, c): "-98765" for r in list(range(200)) + list(range(400, 600))
               for c in (4, 5)}
    base = build_windows(_recording(tmp_path, gaps, name="a.dat"), PROTOCOL)
    changed = build_windows(
        _recording(tmp_path, {**gaps, **outside}, name="b.dat"), PROTOCOL)
    np.testing.assert_array_equal(base.windows[1].signal, changed.windows[1].signal)
    assert base.windows[1].signal[[1, 198], 0].tolist() == [4201.0, 4398.0]
    assert not np.array_equal(base.windows[0].signal, changed.windows[0].signal)


def test_neighbouring_value_cannot_fill_an_endpoint(tmp_path: Path) -> None:
    built = build_windows(_recording(tmp_path, {(200, 4): "NaN"}), PROTOCOL)
    assert [w.start_row for w in built.windows] == [0, 400]
    assert built.audit[1].screening.primary_reason == "missing_endpoint"


def test_foreign_timestamps_are_refused(tmp_path: Path) -> None:
    recording = _recording(tmp_path, {})
    screened = screen_windows(
        build_candidate_windows(recording, PROTOCOL).windows, PROTOCOL)
    with pytest.raises(ValueError, match="do not belong"):
        clean_window(screened[1], recording.timestamp[:200], PROTOCOL)
    assert clean_window(screened[1], recording.timestamp[200:400],
                        PROTOCOL).start_row == 200


def test_failure_reason_is_the_configured_name() -> None:
    assert preprocessing.INTERPOLATION_FAILURE == FAILURE
    assert PROTOCOL["missingness"]["rejection_precedence"][-1] == FAILURE


# --- Real data ------------------------------------------------------------------

@pytest.mark.skipif(not (REAL_ROOT / "Protocol").is_dir(), reason="raw data absent")
@pytest.mark.parametrize("subject_id", range(101, 109))
def test_real_cleaned_windows(subject_id: int) -> None:
    recording = load_cohort_recording(REAL_ROOT, subject_id, PROTOCOL)
    raw = recording.signals.copy()
    built = build_windows(recording, PROTOCOL)
    with open(DIAGNOSTICS, newline="") as handle:
        earlier = [r for r in csv.DictReader(handle) if int(r["subject"]) == subject_id
                   and int(r["activity_id"]) in ALLOWED]
    expected = [(int(r["start_row_0_based"]), int(r["missing_cells"]),
                 int(r["longest_missing_run_samples"]))
                for r in earlier if r["potentially_recoverable"] == "True"]
    assert [(w.start_row, w.missing_count_before, w.max_missing_run_before)
            for w in built.windows] == expected
    assert len(built.audit) == len(earlier)
    assert not any(FAILURE in a.screening.reasons for a in built.audit)

    for w in built.windows:
        rows = slice(w.start_row, w.stop_row)
        source = raw[rows]
        missing = np.isnan(source)
        assert w.signal.shape == (200, 18) and w.signal.dtype == np.float32
        assert np.isfinite(w.signal).all()
        np.testing.assert_array_equal(w.signal[~missing],
                                      source.astype(np.float32)[~missing])
        if missing.any():
            reference = _reference_fill(source, recording.timestamp[rows])
            np.testing.assert_allclose(w.signal[missing], reference[missing],
                                       rtol=1e-6, atol=1e-5)
        # Linear filling cannot create a new per-channel extreme.
        np.testing.assert_array_equal(
            w.signal.max(axis=0), np.nanmax(source, axis=0).astype(np.float32))
        np.testing.assert_array_equal(
            w.signal.min(axis=0), np.nanmin(source, axis=0).astype(np.float32))
    np.testing.assert_array_equal(recording.signals, raw)
