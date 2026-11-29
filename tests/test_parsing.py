"""T05 row-parser tests (REQ-003, REQ-004, REQ-005; T-DATA-01).

Expected channel positions and labels are written out by hand from the PAMAP2
readme.pdf (1-based columns, sections II.1 and II.2) and SPEC 6.1-6.2, not taken
from the protocol file or the module. Fixtures are synthetic. The real-data
tests read the eight cohort files and are skipped when they are absent.
"""

from __future__ import annotations

import csv
import logging
import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parent / "fixtures"))

from synthetic_pamap2 import synthetic_lines, write_recording  # noqa: E402
from wearsense.config import load_protocol
from wearsense.data import (
    EXCLUDED_CLASS_ID,
    ParseError,
    RowSchema,
    SourceError,
    load_cohort_recording,
    parse_recording,
    sha256_file,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
REAL_ROOT = REPO_ROOT / "data" / "PAMAP2_Dataset"
MANIFEST = REPO_ROOT / "results" / "data_audit" / "source_manifest.csv"
PROTOCOL = load_protocol(REPO_ROOT / "configs" / "protocol.json")

# readme.pdf 1-based columns: IMU blocks start at 4, 21, 38; within a block,
# columns 2-4 are the +/-16g accelerometer and 8-10 the gyroscope.
README_COLUMNS_1_BASED = (5, 6, 7, 11, 12, 13, 22, 23, 24, 28, 29, 30,
                          39, 40, 41, 45, 46, 47)
EXPECTED_INDICES = [4, 5, 6, 10, 11, 12, 21, 22, 23, 27, 28, 29, 38, 39, 40, 44, 45, 46]
EXPECTED_NAMES = [f"{place}_{kind}_{axis}"
                  for place in ("hand", "chest", "ankle")
                  for kind in ("acc", "gyro")
                  for axis in "xyz"]
EXPECTED_CLASSES = [
    (0, 1, "Lying"), (1, 2, "Sitting"), (2, 3, "Standing"), (3, 4, "Walking"),
    (4, 5, "Running"), (5, 6, "Cycling"), (6, 7, "Nordic walking"),
    (7, 12, "Ascending stairs"), (8, 13, "Descending stairs"),
    (9, 16, "Vacuum cleaning"), (10, 17, "Ironing"),
]
README_ACTIVITY_IDS = {0, 1, 2, 3, 4, 5, 6, 7, 9, 10, 11, 12, 13, 16, 17, 18, 19, 20, 24}


def _row(timestamp: str = "12.34", activity: str = "4",
         overrides: dict[int, str] | None = None) -> list[str]:
    """Sentinel row: every column ``i >= 2`` holds ``1000 + i``."""
    tokens = [timestamp, activity] + [str(1000 + i) for i in range(2, 54)]
    for column, token in (overrides or {}).items():
        tokens[column] = token
    return tokens


def _write(tmp_path: Path, rows: list[list[str]], newline: str = "\n") -> Path:
    path = tmp_path / "synthetic.dat"
    path.write_bytes("".join(" ".join(r) + newline for r in rows).encode("utf-8"))
    return path


def _parse(path: Path):
    return parse_recording(path, 900, PROTOCOL)


# --- Mapping ------------------------------------------------------------------

def test_channel_dictionary_matches_documentation() -> None:
    channels = RowSchema.from_protocol(PROTOCOL).channels
    assert [c.raw_index for c in channels] == EXPECTED_INDICES
    assert [c - 1 for c in README_COLUMNS_1_BASED] == EXPECTED_INDICES
    assert [c.name for c in channels] == EXPECTED_NAMES
    assert [c.channel_id for c in channels] == list(range(18))
    assert [f"{c.location}_{c.modality}_{c.axis}" for c in channels] == EXPECTED_NAMES
    assert {(c.modality, c.unit) for c in channels} == {("acc", "m/s^2"),
                                                        ("gyro", "rad/s")}


def test_eleven_labels_map_forward_and_back() -> None:
    schema = RowSchema.from_protocol(PROTOCOL)
    assert [(c.class_id, c.activity_id, c.name) for c in schema.classes] == EXPECTED_CLASSES
    for class_id, activity_id, name in EXPECTED_CLASSES:
        assert schema.class_id_for(activity_id) == class_id
        assert schema.activity_for(class_id).activity_id == activity_id
        assert schema.activity_for(class_id).name == name
    included = {activity for _, activity, _ in EXPECTED_CLASSES}
    for activity_id in (README_ACTIVITY_IDS | {-1, 8, 99}) - included:
        assert schema.class_id_for(activity_id) == EXCLUDED_CLASS_ID
    for bad in (EXCLUDED_CLASS_ID, 11):
        with pytest.raises(KeyError):
            schema.activity_for(bad)


# --- Accepted rows ------------------------------------------------------------

def test_sentinel_row_yields_exactly_the_18_channels(tmp_path: Path) -> None:
    recording = _parse(_write(tmp_path, [_row()]))
    assert len(recording) == 1
    assert recording.signals.shape == (1, 18)
    # Heart rate (1002), temperature, +/-6g, magnetometer and orientation are absent.
    assert recording.signals[0].tolist() == [1000.0 + i for i in EXPECTED_INDICES]
    assert recording.timestamp.tolist() == [12.34]
    assert recording.activity_id.tolist() == [4]
    assert recording.class_id.tolist() == [3]
    assert recording.row_index.tolist() == [0]
    assert recording.subject_id == 900
    assert recording.inf_issues == ()


def test_excluded_rows_keep_their_positions(tmp_path: Path) -> None:
    activities = ["1", "0", "24", "9", "99", "17.0", "1"]
    rows = [_row(f"{i / 100:.2f}", a) for i, a in enumerate(activities)]
    recording = _parse(_write(tmp_path, rows))
    assert recording.row_index.tolist() == list(range(7))
    assert recording.activity_id.tolist() == [1, 0, 24, 9, 99, 17, 1]
    assert recording.class_id.tolist() == [0, -1, -1, -1, -1, 10, 0]
    assert recording.signals.shape == (7, 18)


def test_sensor_nan_is_preserved_in_place(tmp_path: Path) -> None:
    rows = [_row(overrides={2: "NaN", 3: "NaN", 4: "NaN"}), _row("12.35",
            overrides={46: "NaN"})]
    recording = _parse(_write(tmp_path, rows))
    assert np.argwhere(np.isnan(recording.signals)).tolist() == [[0, 0], [1, 17]]
    assert recording.inf_issues == ()


def test_selected_inf_is_preserved_and_logged(tmp_path: Path, caplog) -> None:
    rows = [_row(), _row("12.35", overrides={5: "inf", 44: "-Inf", 7: "inf", 2: "inf"})]
    path = _write(tmp_path, rows)
    with caplog.at_level(logging.WARNING, logger="wearsense.data"):
        recording = _parse(path)
    assert [(i.line_number, i.channel_id, i.channel_name, i.raw_index)
            for i in recording.inf_issues] == [
        (2, 1, "hand_acc_y", 5), (2, 15, "ankle_gyro_x", 44)]
    assert recording.signals[1, 1] == math.inf
    assert recording.signals[1, 15] == -math.inf
    assert "2 infinite selected-channel readings" in caplog.text
    assert str(path) in caplog.text


def test_timestamp_order_is_left_to_segmentation(tmp_path: Path) -> None:
    rows = [_row("2.0"), _row("2.0"), _row("1.0"), _row("50.0")]
    assert _parse(_write(tmp_path, rows)).timestamp.tolist() == [2.0, 2.0, 1.0, 50.0]


def test_crlf_and_missing_final_newline(tmp_path: Path) -> None:
    path = _write(tmp_path, [_row(), _row("12.35")], newline="\r\n")
    assert len(_parse(path)) == 2
    path.write_bytes(path.read_bytes().rstrip())
    assert len(_parse(path)) == 2


def test_arrays_are_read_only_and_source_is_unchanged(tmp_path: Path) -> None:
    path = _write(tmp_path, [_row()])
    before = path.read_bytes()
    recording = _parse(path)
    for values in (recording.row_index, recording.timestamp, recording.activity_id,
                   recording.class_id, recording.signals):
        with pytest.raises(ValueError):
            values[0] = 0
    assert path.read_bytes() == before


def test_synthetic_fixture_round_trip(tmp_path: Path) -> None:
    lines = synthetic_lines([1, 0, 17], samples_per_run=3, nan_cells=[(1, 10)])
    recording = _parse(write_recording(tmp_path, 900, lines))
    tokens = [line.split() for line in lines]
    expected = np.array([[float(t[c - 1]) for c in README_COLUMNS_1_BASED]
                         for t in tokens])
    np.testing.assert_array_equal(recording.signals, expected)
    assert recording.class_id.tolist() == [0] * 3 + [-1] * 3 + [10] * 3


# --- Rejected input -----------------------------------------------------------

@pytest.mark.parametrize("bad_row, message", [
    (_row()[:53], "found 53"),
    (_row() + ["1"], "found 55"),
    ([], "found 0"),
    (_row(overrides={5: "abc"}), "malformed number 'abc' in 0-based column 5"),
    (_row(overrides={53: "1.2.3"}), "column 53"),
    (_row(overrides={2: "1_000"}), "malformed number '1_000' in 0-based column 2"),
    (_row(overrides={4: "1,5"}), "column 4"),
    (_row(overrides={4: "nan"}), "unsupported missing token 'nan'"),
    (_row(overrides={20: "-NaN"}), "unsupported missing token"),
    (_row(timestamp="NaN"), "timestamp is not finite"),
    (_row(timestamp="inf"), "timestamp is not finite"),
    (_row(timestamp="1e999"), "timestamp is not finite"),
    (_row(timestamp="t0"), "column 0"),
    (_row(activity="1.5"), "activity ID is not an integer"),
    (_row(activity="NaN"), "activity ID is not an integer"),
    (_row(activity="inf"), "activity ID is not an integer"),
    (_row(activity="1e300"), "activity ID is not an integer"),
    (_row(activity="walking"), "column 1"),
    (_row(overrides={4: "½"}), "non-ASCII"),
])
def test_invalid_row_fails_with_file_and_line(
        tmp_path: Path, bad_row: list[str], message: str) -> None:
    path = _write(tmp_path, [_row(), bad_row, _row("12.36")])
    with pytest.raises(ParseError) as info:
        _parse(path)
    assert info.value.line_number == 2
    assert info.value.source_file == str(path)
    assert f"{path}:2: " in str(info.value)
    assert message in str(info.value)


def test_empty_file_fails(tmp_path: Path) -> None:
    with pytest.raises(ParseError, match="no rows"):
        _parse(_write(tmp_path, []))


def test_missing_file_fails(tmp_path: Path) -> None:
    with pytest.raises(SourceError, match="unreadable"):
        _parse(tmp_path / "absent.dat")


def test_subject_restrictions(tmp_path: Path) -> None:
    protocol_dir = tmp_path / "Protocol"
    protocol_dir.mkdir()
    for subject_id in (101, 109):
        (protocol_dir / f"subject{subject_id}.dat").write_text(" ".join(_row()) + "\n")
    recording = load_cohort_recording(tmp_path, 101, PROTOCOL)
    assert recording.source_file == "Protocol/subject101.dat"
    assert recording.subject_id == 101
    for subject_id in (109, 900, 100):
        with pytest.raises(SourceError, match="not in the protocol cohort"):
            load_cohort_recording(tmp_path, subject_id, PROTOCOL)
    with pytest.raises(SourceError, match="excluded"):
        parse_recording(protocol_dir / "subject109.dat", 109, PROTOCOL)
    with pytest.raises(SourceError, match="missing"):
        load_cohort_recording(tmp_path, 102, PROTOCOL)


# --- Real data ----------------------------------------------------------------

@pytest.mark.skipif(not (REAL_ROOT / "Protocol").is_dir(), reason="raw data absent")
@pytest.mark.parametrize("subject_id", range(101, 109))
def test_real_cohort_file_parses_and_matches_raw_rows(subject_id: int) -> None:
    recording = load_cohort_recording(REAL_ROOT, subject_id, PROTOCOL)
    path = REAL_ROOT / recording.source_file

    # Independent reading: every 997th raw line, the last line and the line count.
    n_lines = 0
    sampled: dict[int, list[str]] = {}
    with open(path, encoding="ascii") as handle:
        for index, line in enumerate(handle):
            n_lines += 1
            if index % 997 == 0:
                sampled[index] = line.split()
            last = line
    sampled[n_lines - 1] = last.split()
    assert len(recording) == n_lines
    np.testing.assert_array_equal(recording.row_index, np.arange(n_lines))
    for index, tokens in sampled.items():
        assert len(tokens) == 54
        assert recording.timestamp[index] == float(tokens[0])
        assert recording.activity_id[index] == int(tokens[1])
        np.testing.assert_array_equal(
            recording.signals[index],
            [float(tokens[c - 1]) for c in README_COLUMNS_1_BASED])

    assert set(np.unique(recording.activity_id).tolist()) <= README_ACTIVITY_IDS
    inverse = {class_id: activity for class_id, activity, _ in EXPECTED_CLASSES}
    allowed = recording.class_id != EXCLUDED_CLASS_ID
    assert set(recording.activity_id[~allowed].tolist()).isdisjoint(inverse.values())
    assert [inverse[c] for c in recording.class_id[allowed].tolist()] == (
        recording.activity_id[allowed].tolist())
    assert recording.inf_issues == ()
    assert not np.isinf(recording.signals).any()

    # Parsing left the source bytes as inventoried in T04.
    with open(MANIFEST, encoding="utf-8", newline="") as handle:
        hashes = {r["relative_path"]: r["sha256"] for r in csv.DictReader(handle)}
    assert sha256_file(path) == hashes[recording.source_file]


@pytest.mark.skipif(not (REAL_ROOT / "Protocol").is_dir(), reason="raw data absent")
def test_real_lying_rows_have_physically_plausible_units() -> None:
    """While lying, each accelerometer reads about 1 g and each gyroscope little."""
    recording = load_cohort_recording(REAL_ROOT, 101, PROTOCOL)
    lying = recording.signals[recording.activity_id == 1]
    assert len(lying) > 0
    for block in range(3):
        acc = lying[:, 6 * block:6 * block + 3]
        gyro = lying[:, 6 * block + 3:6 * block + 6]
        assert 8.8 < np.nanmedian(np.linalg.norm(acc, axis=1)) < 10.8
        assert np.nanmedian(np.linalg.norm(gyro, axis=1)) < 0.5
