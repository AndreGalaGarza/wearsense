"""T01 environment checks (REQ-038, REQ-039 support).

These tests verify that the documented, pinned environment is the one actually
installed and that the numerical/ML stack can compute gradients. They are
environment-readiness checks only; they say nothing about any scientific
pipeline result.
"""

from __future__ import annotations

import importlib
import re
import subprocess
import sys
from importlib import metadata
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
REQUIREMENTS = REPO_ROOT / "requirements.txt"

# Distribution name -> import name for the direct dependencies required by SPEC §4.1.
DIRECT_DEPENDENCIES = {
    "numpy": "numpy",
    "pandas": "pandas",
    "matplotlib": "matplotlib",
    "torch": "torch",
    "scikit-learn": "sklearn",
    "joblib": "joblib",
    "pytest": "pytest",
}

_PIN = re.compile(r"^([A-Za-z0-9_.\-]+)==([^\s#]+)")


def _normalize(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def _read_pins() -> dict[str, str]:
    pins: dict[str, str] = {}
    for line in REQUIREMENTS.read_text(encoding="utf-8").splitlines():
        match = _PIN.match(line.strip())
        if match:
            pins[_normalize(match.group(1))] = match.group(2)
    return pins


def test_python_version_is_documented_interpreter() -> None:
    # Tested interpreter is 3.11.x (deviation from SPEC §4.1's 3.10 target is logged).
    assert sys.version_info[:2] == (3, 11), sys.version


def test_every_requirement_line_is_exactly_pinned() -> None:
    for line in REQUIREMENTS.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or stripped.startswith("--"):
            continue
        assert _PIN.match(stripped), f"Unpinned or malformed requirement: {stripped!r}"


def test_direct_dependencies_are_pinned() -> None:
    pins = _read_pins()
    missing = [d for d in DIRECT_DEPENDENCIES if _normalize(d) not in pins]
    assert not missing, f"Direct dependencies missing from requirements.txt: {missing}"


def test_installed_versions_match_pins() -> None:
    mismatches = {}
    for name, pinned in _read_pins().items():
        try:
            installed = metadata.version(name)
        except metadata.PackageNotFoundError:
            mismatches[name] = (pinned, "NOT INSTALLED")
            continue
        if installed != pinned:
            mismatches[name] = (pinned, installed)
    assert not mismatches, f"Pinned vs installed mismatches: {mismatches}"


@pytest.mark.parametrize("module_name", sorted(DIRECT_DEPENDENCIES.values()))
def test_direct_dependency_imports(module_name: str) -> None:
    importlib.import_module(module_name)


def test_torch_is_cpu_build() -> None:
    import torch

    assert torch.__version__.endswith("+cpu"), torch.__version__
    assert torch.version.cuda is None


def test_torch_forward_backward_scalar() -> None:
    import torch

    torch.manual_seed(42)
    x = torch.tensor([1.0, 2.0, 3.0], requires_grad=True)
    w = torch.tensor([0.5, -1.0, 2.0])
    loss = (w * x).sum() ** 2  # scalar
    loss.backward()
    # d/dx (w·x)^2 = 2 (w·x) w, with w·x = 0.5 - 2 + 6 = 4.5
    expected = 2 * 4.5 * w
    assert torch.isfinite(loss)
    assert x.grad is not None
    assert torch.allclose(x.grad, expected)


def test_torch_small_module_backward() -> None:
    import torch
    from torch import nn

    torch.manual_seed(42)
    model = nn.Sequential(nn.Conv1d(18, 4, kernel_size=5, padding=2), nn.ReLU(),
                          nn.AdaptiveAvgPool1d(1), nn.Flatten(), nn.Linear(4, 11))
    logits = model(torch.randn(2, 18, 200))
    assert logits.shape == (2, 11)
    nn.CrossEntropyLoss()(logits, torch.tensor([0, 10])).backward()
    grads = [p.grad for p in model.parameters()]
    assert all(g is not None and torch.isfinite(g).all() for g in grads)


def test_sklearn_and_joblib_roundtrip(tmp_path: Path) -> None:
    import joblib
    import numpy as np
    from sklearn.ensemble import RandomForestClassifier

    rng = np.random.default_rng(42)
    X = rng.normal(size=(40, 4)).astype(np.float32)
    y = np.repeat([0, 1], 20)
    model = RandomForestClassifier(n_estimators=5, random_state=42).fit(X, y)
    path = tmp_path / "rf.joblib"
    joblib.dump(model, path)
    reloaded = joblib.load(path)
    assert (reloaded.predict(X) == model.predict(X)).all()


def test_raw_data_is_git_ignored() -> None:
    result = subprocess.run(
        ["git", "check-ignore", "-q", "data/PAMAP2_Dataset/Protocol/subject101.dat"],
        cwd=REPO_ROOT, check=False,
    )
    assert result.returncode == 0, "Raw PAMAP2 data must be ignored by git"


@pytest.mark.parametrize("path", [
    "results/manifest.json",
    "results/experiment_log.md",
    "results/data_audit/audit_summary.json",
    "results/preprocessing/window_index.csv",
    "results/metrics/pooled.csv",
    "results/oof_predictions.csv",
    "configs/protocol.json",
    "AI_USE_LOG.md",
])
def test_required_scientific_artifacts_are_not_ignored(path: str) -> None:
    result = subprocess.run(
        ["git", "check-ignore", "-q", path], cwd=REPO_ROOT, check=False,
    )
    assert result.returncode == 1, f"{path} must not be git-ignored"
