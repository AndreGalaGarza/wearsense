"""T12 preflight gate: valid cohorts pass, injected violations block (REQ-011)."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from conftest import PROTOCOL_PATH, REPO_ROOT
from wearsense import storage
from wearsense.data import ParseError
from wearsense.preflight import PreflightError, check_window, run_preflight
from wearsense.splits import SplitError
from wearsense.synthetic import write_cohort


@pytest.fixture
def cohort_dir(tmp_path: Path, protocol) -> Path:
    return write_cohort(tmp_path / "smoke" / "data", protocol)


def _run(data: Path):
    return run_preflight(data, data.parent / "out", PROTOCOL_PATH)


def _edit(data: Path, subject: int, change) -> None:
    path = data / "Protocol" / f"subject{subject}.dat"
    rows = [line.split() for line in path.read_text().splitlines()]
    path.write_text("".join(" ".join(r) + "\n" for r in change(rows)))


def _expect_fail(data: Path, error: type[Exception]) -> str:
    with pytest.raises(error):
        _run(data)
    record = storage.read_status(data.parent / "out" / storage.PREFLIGHT_MANIFEST)
    assert record["status"] == "FAIL"
    return record["failure"]


def test_valid_synthetic_cohort_passes_and_is_marked(synthetic_run) -> None:
    cohort, folds, record = synthetic_run
    assert record["status"] == "PASS" and record["synthetic"] is True
    assert record["scientific_status"] == "NON-SCIENTIFIC"
    # 450 rows per activity -> 2 windows, 11 activities, 8 subjects.
    assert len(cohort.windows) == 8 * 11 * 2 and len(folds) == 8
    assert record["models_fitted"] == 0


def test_synthetic_pass_cannot_gate_run(synthetic_run) -> None:
    _, _, record = synthetic_run
    assert record["synthetic"]


def test_53_fields_fails(cohort_dir) -> None:
    _edit(cohort_dir, 101, lambda r: [r[0][:-1], *r[1:]])
    assert "53" in _expect_fail(cohort_dir, ParseError)


def test_empty_test_subject_fails(cohort_dir) -> None:
    _edit(cohort_dir, 103, lambda r: [[row[0], "0", *row[2:]] for row in r])
    assert "103" in _expect_fail(cohort_dir, SplitError)


def test_missing_class_everywhere_fails(cohort_dir) -> None:
    for subject in range(101, 109):
        _edit(cohort_dir, subject,
              lambda r: [[row[0], "0" if row[1] == "5" else row[1], *row[2:]] for row in r])
    assert "D26" in _expect_fail(cohort_dir, SplitError)


def test_timestamp_gaps_and_nan_endpoints_remove_windows(cohort_dir) -> None:
    channel = 4

    def corrupt(rows):
        for i, row in enumerate(rows):
            row[0] = f"{i * 0.05:.6f}"  # every step exceeds 0.02 s
            row[channel] = "NaN"
        return rows

    _edit(cohort_dir, 102, corrupt)
    _expect_fail(cohort_dir, SplitError)


def test_missing_source_file_fails(cohort_dir) -> None:
    (cohort_dir / "Protocol" / "subject108.dat").rename(cohort_dir / "moved.dat")
    with pytest.raises(Exception):
        _run(cohort_dir)


def test_synthetic_manifest_refused_outside_smoke(cohort_dir, tmp_path) -> None:
    with pytest.raises(storage.StorageError):
        run_preflight(cohort_dir, tmp_path / "primary", PROTOCOL_PATH)


def test_unmarked_data_must_match_committed_records(cohort_dir, tmp_path) -> None:
    (cohort_dir / "SYNTHETIC_NON_SCIENTIFIC.txt").unlink()
    with pytest.raises(PreflightError, match="source manifest"):
        run_preflight(cohort_dir, tmp_path / "out", PROTOCOL_PATH,
                      source_manifest=REPO_ROOT / "results/data_audit/source_manifest.csv")


def test_tampered_window_is_rejected(protocol, cohort_dir) -> None:
    from dataclasses import replace

    from wearsense.data import load_cohort_recording
    from wearsense.preprocessing import build_windows

    recording = load_cohort_recording(cohort_dir, 101, protocol)
    window = build_windows(recording, protocol).windows[0]
    check_window(window, recording, protocol)
    bad = window.signal.copy()
    bad[5, 5] = np.inf
    for tampered in (replace(window, signal=bad), replace(window, class_id=3),
                     replace(window, start_row=window.start_row - 5,
                             stop_row=window.stop_row - 5)):
        with pytest.raises(PreflightError):
            check_window(tampered, recording, protocol)


def test_real_data_passes(real_run) -> None:
    cohort, folds, record = real_run
    assert record["status"] == "PASS" and record["synthetic"] is False
    assert record["counts"] == {"candidate_windows": 9414, "eligible_windows": 8437,
                                "rejected_windows": 977}
    assert not any(f.validation_replaced for f in folds)


def test_preflight_imports_no_training_stack(cohort_dir) -> None:
    code = ("import sys\nfrom pathlib import Path\n"
            "from wearsense.preflight import run_preflight\n"
            "run_preflight(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))\n"
            "print([n for n in ('torch', 'sklearn', 'joblib') if n in sys.modules])\n")
    result = subprocess.run(
        [sys.executable, "-c", code, str(cohort_dir), str(cohort_dir.parent / "o"),
         str(PROTOCOL_PATH)], cwd=REPO_ROOT, capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "[]"
