"""T03 synthetic-fixture tests: shape, determinism, marking and isolation.

Fixtures are NON-SCIENTIFIC. They must never be written under data/ and must be
distinguishable from PAMAP2 Protocol subjects 101-109.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent / "fixtures"))

import synthetic_pamap2 as fx  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_rows_have_54_numeric_or_nan_tokens() -> None:
    lines = fx.synthetic_lines([1, 4], samples_per_run=5)
    assert len(lines) == 10
    for line in lines:
        tokens = line.split()
        assert len(tokens) == fx.N_COLUMNS == 54
        float(tokens[fx.TIMESTAMP_COL])
        int(tokens[fx.ACTIVITY_COL])


def test_timestamps_advance_by_dt_and_labels_follow_runs() -> None:
    lines = fx.synthetic_lines([2, 3], samples_per_run=3, dt=0.01)
    times = [float(line.split()[0]) for line in lines]
    steps = [b - a for a, b in zip(times, times[1:])]
    assert all(abs(s - 0.01) < 1e-9 for s in steps)
    assert [line.split()[1] for line in lines] == ["2", "2", "2", "3", "3", "3"]


def test_generation_is_deterministic_for_a_seed() -> None:
    assert fx.synthetic_lines([1], samples_per_run=4, seed=42) == \
        fx.synthetic_lines([1], samples_per_run=4, seed=42)
    assert fx.synthetic_lines([1], samples_per_run=4, seed=1) != \
        fx.synthetic_lines([1], samples_per_run=4, seed=42)


def test_nan_injection_hits_only_sensor_cells() -> None:
    lines = fx.synthetic_lines([1], samples_per_run=3,
                               nan_cells=[(0, 4), (1, 0), (2, 1)])
    tokens = [line.split() for line in lines]
    assert tokens[0][4] == "NaN"
    assert tokens[1][0] != "NaN"  # timestamp is never replaced
    assert tokens[2][1] == "1"    # activity is never replaced


def test_write_recording_marks_output_and_names_it_synthetic(tmp_path: Path) -> None:
    path = fx.write_recording(tmp_path / "fx", 901, fx.synthetic_lines([1], samples_per_run=2))
    assert path.name == "synthetic_subject901.dat"
    assert (tmp_path / "fx" / fx.MARKER_NAME).exists()
    assert len(path.read_text(encoding="utf-8").splitlines()) == 2


@pytest.mark.parametrize("subject", [101, 108, 109])
def test_primary_like_subject_ids_are_refused(tmp_path: Path, subject: int) -> None:
    with pytest.raises(ValueError, match="subject IDs"):
        fx.write_recording(tmp_path, subject, fx.synthetic_lines([1], samples_per_run=1))


def test_writing_under_raw_data_tree_is_refused() -> None:
    raw = REPO_ROOT / "data" / "PAMAP2_Dataset" / "Protocol"
    with pytest.raises(ValueError, match="raw data tree"):
        fx.write_recording(raw, 901, fx.synthetic_lines([1], samples_per_run=1))
    assert not (raw / "synthetic_subject901.dat").exists()


def test_guard_refuses_symlinked_raw_tree(tmp_path) -> None:
    """Regression (2026-12-09): a clone's data/ symlinked to the real tree must still be refused."""
    real = tmp_path / "elsewhere" / "PAMAP2_Dataset" / "Protocol"
    real.mkdir(parents=True)
    (real / "subject101.dat").write_text("x")
    link = tmp_path / "clone" / "data"
    link.parent.mkdir()
    link.symlink_to(real.parent.parent)
    for target in (link / "PAMAP2_Dataset" / "Protocol", real):
        with pytest.raises(ValueError, match="raw data tree"):
            fx.write_recording(target, 901, fx.synthetic_lines([1], samples_per_run=1))
    assert not list(real.glob("synthetic*")) and not (real / fx.MARKER_NAME).exists()
