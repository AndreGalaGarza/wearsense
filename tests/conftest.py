from __future__ import annotations

from pathlib import Path

import pytest

from wearsense.config import load_protocol
from wearsense.preflight import run_preflight
from wearsense.synthetic import write_cohort

REPO_ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_PATH = REPO_ROOT / "configs" / "protocol.json"


@pytest.fixture(scope="session")
def protocol():
    return load_protocol(PROTOCOL_PATH)


@pytest.fixture(scope="session")
def synthetic_run(tmp_path_factory, protocol):
    """(cohort, folds, manifest) from a passing preflight on synthetic data."""
    base = tmp_path_factory.mktemp("synthetic") / "smoke"
    data = write_cohort(base / "data", protocol)
    return run_preflight(data, base / "out", PROTOCOL_PATH)


@pytest.fixture(scope="session")
def real_run(tmp_path_factory):
    """(cohort, folds, manifest) from preflight on the real files (writes to tmp)."""
    data = REPO_ROOT / "data" / "PAMAP2_Dataset"
    if not data.is_dir():
        pytest.skip("PAMAP2 data not present")
    return run_preflight(
        data, tmp_path_factory.mktemp("real"), PROTOCOL_PATH,
        source_manifest=REPO_ROOT / "results/data_audit/source_manifest.csv",
        window_index=REPO_ROOT / "results/preprocessing/window_index.csv",
        roster=REPO_ROOT / "configs/loso_folds.csv")
