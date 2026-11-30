"""T08 eligibility tests (REQ-008; T-DATA-03 missingness thresholds).

Expected values come from hand-built 200x18 arrays, a cell-by-cell reference
loop and, for subjects 101-108, the earlier exploratory diagnostics written by
``scripts/audit_missing_runs.py`` (skipped when the raw files are absent).
"""

from __future__ import annotations

import csv
import math
from pathlib import Path

import numpy as np
import pytest

from wearsense.config import load_protocol
from wearsense.data import load_cohort_recording
from wearsense.preprocessing import (SCREENING_COLUMNS, CandidateWindow,
                                     build_candidate_windows, eligible_windows,
                                     screen_signal, screen_windows, screening_row)

REPO_ROOT = Path(__file__).resolve().parents[1]
REAL_ROOT = REPO_ROOT / "data" / "PAMAP2_Dataset"
DIAGNOSTICS = (REPO_ROOT / "results" / "data_audit_missing_runs"
               / "window_gap_diagnostics.csv")
PROTOCOL = load_protocol(REPO_ROOT / "configs" / "protocol.json")
ALLOWED = {1, 2, 3, 4, 5, 6, 7, 12, 13, 16, 17}
INF = "nonfinite_inf"
ENDPOINT = "missing_endpoint"
RUN = "missing_run_limit"
TOTAL = "total_missing_limit"


def _signal(*gaps: tuple[int, int, int], infs: tuple[tuple[int, int], ...] = ()):
    """Finite block with NaN ``(first_row, length, channel)`` gaps and Inf cells."""
    signal = np.arange(3600, dtype=np.float64).reshape(200, 18)
    for first, length, channel in gaps:
        signal[first:first + length, channel] = np.nan
    for row, channel in infs:
        signal[row, channel] = np.inf
    return signal


def _scattered(n_cells: int) -> list[tuple[int, int, int]]:
    """``n_cells`` isolated internal NaNs (runs of one), two per channel and more."""
    return [(10 + 2 * (i // 18), 1, i % 18) for i in range(n_cells)]


def _reference(signal: np.ndarray) -> tuple[int, list[int], int, int, tuple[str, ...]]:
    """Cell-by-cell reference with the SPEC 6.3 limits written out."""
    total, runs, edges, infs = 0, [], 0, 0
    for channel in range(18):
        longest = current = 0
        for row in range(200):
            value = float(signal[row, channel])
            infs += math.isinf(value)
            if math.isnan(value):
                total += 1
                current += 1
                edges += row in (0, 199)
                longest = max(longest, current)
            else:
                current = 0
        runs.append(longest)
    flags = ((INF, infs > 0), (ENDPOINT, edges > 0), (RUN, max(runs) > 5),
             (TOTAL, total > 36))
    return total, runs, edges, infs, tuple(name for name, failed in flags if failed)


def _check(signal, reasons: tuple[str, ...]):
    screening = screen_signal(signal, PROTOCOL)
    assert screening.reasons == reasons
    assert screening.eligible is (not reasons)
    assert screening.primary_reason == (reasons[0] if reasons else None)
    return screening


def test_complete_window_is_eligible() -> None:
    s = _check(_signal(), ())
    assert (s.nan_cells, s.max_nan_run, s.endpoint_nan_cells, s.inf_cells) == (0, 0, 0, 0)
    assert s.nan_runs_by_channel == (0,) * 18


@pytest.mark.parametrize("first", [1, 100, 194])
@pytest.mark.parametrize("length, reasons", [(5, ()), (6, (RUN,))])
def test_run_limit_boundary(first: int, length: int, reasons) -> None:
    if first + length > 199:
        first = 199 - length          # latest position that stays internal
    s = _check(_signal((first, length, 7)), reasons)
    assert (s.nan_cells, s.max_nan_run, s.nan_runs_by_channel[7]) == (length,) * 3


def test_runs_are_counted_per_channel_and_not_joined() -> None:
    # Ten consecutive missing rows overall, but five in each of two channels.
    s = _check(_signal((20, 5, 0), (25, 5, 1)), ())
    assert s.max_nan_run == 5
    # Two runs of five in one channel separated by one observed value.
    assert _check(_signal((20, 5, 0), (26, 5, 0)), ()).max_nan_run == 5
    # The last row of a channel and the first of the next are not consecutive.
    assert _check(_signal((196, 3, 0), (1, 3, 1)), ()).max_nan_run == 3


@pytest.mark.parametrize("cells, reasons", [(35, ()), (36, ()), (37, (TOTAL,))])
def test_total_limit_boundary(cells: int, reasons) -> None:
    s = _check(_signal(*_scattered(cells)), reasons)
    assert (s.nan_cells, s.max_nan_run) == (cells, 1)


def test_both_inclusive_limits_together() -> None:
    gaps = [(10, 5, c) for c in range(7)] + [(30, 1, 7)]
    s = _check(_signal(*gaps), ())
    assert (s.nan_cells, s.max_nan_run) == (36, 5)


@pytest.mark.parametrize("row", [0, 199])
@pytest.mark.parametrize("channel", [0, 17])
def test_single_endpoint_nan_rejects(row: int, channel: int) -> None:
    s = _check(_signal((row, 1, channel)), (ENDPOINT,))
    assert (s.nan_cells, s.endpoint_nan_cells) == (1, 1)


@pytest.mark.parametrize("row", [1, 198])
def test_rows_next_to_endpoints_are_internal(row: int) -> None:
    assert _check(_signal((row, 1, 4)), ()).endpoint_nan_cells == 0


@pytest.mark.parametrize("value", [np.inf, -np.inf])
@pytest.mark.parametrize("row", [0, 100, 199])
def test_inf_rejects_and_is_not_missing(value: float, row: int) -> None:
    signal = _signal()
    signal[row, 3] = value
    s = _check(signal, (INF,))
    assert (s.inf_cells, s.nan_cells, s.max_nan_run, s.endpoint_nan_cells) == (1, 0, 0, 0)


def test_inf_does_not_extend_runs_or_totals() -> None:
    # NaN x3, Inf, NaN x3 is two runs of three, not seven.
    s = _check(_signal((50, 3, 2), (54, 3, 2), infs=((53, 2),)), (INF,))
    assert (s.max_nan_run, s.nan_cells) == (3, 6)
    s = _check(_signal(*_scattered(36), infs=((150, 0),)), (INF,))
    assert s.nan_cells == 36


@pytest.mark.parametrize("gaps, infs, reasons", [
    ([(0, 6, 0)], ((100, 1),), (INF, ENDPOINT, RUN)),
    ([(0, 40, 0)], ((100, 1),), (INF, ENDPOINT, RUN, TOTAL)),
    ([(0, 6, 0)], (), (ENDPOINT, RUN)),
    ([(100, 37, 0)], (), (RUN, TOTAL)),
    (_scattered(37) + [(199, 1, 0)], (), (ENDPOINT, TOTAL)),
    (_scattered(37), ((150, 0),), (INF, TOTAL)),
])
def test_overlapping_reasons_follow_precedence(gaps, infs, reasons) -> None:
    _check(_signal(*gaps, infs=infs), reasons)


def test_configured_precedence_matches_spec() -> None:
    order = list(PROTOCOL["missingness"]["rejection_precedence"])
    assert [r for r in order if r in (INF, ENDPOINT, RUN, TOTAL)] == [
        INF, ENDPOINT, RUN, TOTAL]


@pytest.mark.parametrize("seed", range(40))
def test_random_blocks_match_reference(seed: int) -> None:
    rng = np.random.default_rng(seed)
    signal = _signal()
    for _ in range(rng.integers(0, 14)):
        first, length = rng.integers(0, 200), rng.integers(1, 8)
        signal[first:first + length, rng.integers(0, 18)] = np.nan
    if rng.random() < 0.3:
        signal[rng.integers(0, 200), rng.integers(0, 18)] = rng.choice([np.inf, -np.inf])
    total, runs, edges, infs, reasons = _reference(signal)
    s = _check(signal, reasons)
    assert (s.nan_cells, list(s.nan_runs_by_channel)) == (total, runs)
    assert (s.endpoint_nan_cells, s.inf_cells) == (edges, infs)


def test_screening_does_not_modify_input() -> None:
    signal = _signal((10, 6, 0), infs=((3, 3),))
    before = signal.copy()
    signal.setflags(write=False)
    screen_signal(signal, PROTOCOL)
    np.testing.assert_array_equal(signal, before)


@pytest.mark.parametrize("signal", [
    np.zeros((199, 18)), np.zeros((201, 18)), np.zeros((200, 17)),
    np.zeros((18, 200)), np.zeros(3600), np.zeros((200, 18), dtype=np.int64),
])
def test_wrong_shape_or_dtype_is_an_error(signal: np.ndarray) -> None:
    with pytest.raises(ValueError, match="expected a floating"):
        screen_signal(signal, PROTOCOL)


def _window(start: int, signal: np.ndarray) -> CandidateWindow:
    return CandidateWindow(
        window_id=f"r.dat:{start}-{start + 200}", subject_id=900, source_file="r.dat",
        segment_id="s900_r0-600", segment_offset=start, start_row=start,
        stop_row=start + 200, start_time_s=0.0, end_time_s=1.99, activity_id=4,
        class_id=3, signal=signal)


def test_rejected_windows_never_pass_the_gate() -> None:
    windows = (_window(0, _signal((100, 5, 0))), _window(200, _signal((100, 6, 0))),
               _window(400, _signal((0, 1, 0), infs=((9, 9),))))
    screened = screen_windows(windows, PROTOCOL)
    assert [s.window for s in screened] == list(windows)
    assert [s.window.window_id for s in eligible_windows(screened)] == ["r.dat:0-200"]
    assert eligible_windows(screened[1:]) == ()


def test_audit_row_schema() -> None:
    windows = (_window(0, _signal()), _window(200, _signal((0, 6, 1))))
    accepted, rejected = map(screening_row, screen_windows(windows, PROTOCOL))
    assert set(accepted) == set(rejected) == set(SCREENING_COLUMNS)
    assert (accepted["eligible"], accepted["primary_reason"]) == (1, "")
    assert [accepted[r] for r in (INF, ENDPOINT, RUN, TOTAL)] == [0, 0, 0, 0]
    assert (rejected["window_id"], rejected["start_row"]) == ("r.dat:200-400", 200)
    assert (rejected["eligible"], rejected["primary_reason"]) == (0, ENDPOINT)
    assert [rejected[r] for r in (INF, ENDPOINT, RUN, TOTAL)] == [0, 1, 1, 0]
    assert (rejected["nan_cells"], rejected["max_nan_run"],
            rejected["endpoint_nan_cells"], rejected["inf_cells"]) == (6, 6, 1, 0)
    assert rejected["nan_runs_by_channel"] == "0;6" + ";0" * 16


# --- Real data ------------------------------------------------------------------

@pytest.mark.skipif(not (REAL_ROOT / "Protocol").is_dir(), reason="raw data absent")
@pytest.mark.parametrize("subject_id", range(101, 109))
def test_real_screening_matches_exploratory_diagnostics(subject_id: int) -> None:
    result = build_candidate_windows(
        load_cohort_recording(REAL_ROOT, subject_id, PROTOCOL), PROTOCOL)
    screened = screen_windows(result.windows, PROTOCOL)
    with open(DIAGNOSTICS, newline="") as handle:
        earlier = [r for r in csv.DictReader(handle) if int(r["subject"]) == subject_id
                   and int(r["activity_id"]) in ALLOWED]
    assert len(screened) == len(earlier) > 0
    for item, row in zip(screened, earlier):
        w, s = item.window, item.screening
        assert (w.start_row, w.stop_row) == (int(row["start_row_0_based"]),
                                             int(row["end_row_exclusive_0_based"]))
        # The earlier script counts any nonfinite cell; no real window holds Inf.
        assert s.inf_cells == 0
        assert s.nan_cells == int(row["missing_cells"])
        assert s.max_nan_run == int(row["longest_missing_run_samples"])
        assert (s.endpoint_nan_cells > 0) == (row["missing_at_window_edge"] == "True")
        assert s.eligible == (row["potentially_recoverable"] == "True")
    accepted = eligible_windows(screened)
    rejected = [s for s in screened if s.screening.primary_reason is not None]
    assert len(accepted) + len(rejected) == len(screened)
    for item in screened[::97] + tuple(rejected[::11]):
        assert item.screening.reasons == _reference(item.window.signal)[4]
