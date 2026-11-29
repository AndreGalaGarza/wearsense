"""T03 storage and synthetic-isolation tests (REQ-011, REQ-037 support)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from wearsense import storage


def test_atomic_write_creates_parents_and_leaves_no_temp(tmp_path: Path) -> None:
    target = tmp_path / "a" / "b" / "record.json"
    storage.write_json_atomic(target, {"z": 1, "a": [1, 2]})
    assert json.loads(target.read_text(encoding="utf-8")) == {"z": 1, "a": [1, 2]}
    assert [p.name for p in target.parent.iterdir()] == ["record.json"]


def test_atomic_write_rejects_nonfinite_and_leaves_no_partial_file(tmp_path: Path) -> None:
    target = tmp_path / "bad.json"
    with pytest.raises(ValueError):
        storage.write_json_atomic(target, {"x": float("nan")})
    assert not target.exists()
    assert list(tmp_path.iterdir()) == []


def test_write_status_rejects_unknown_status(tmp_path: Path) -> None:
    with pytest.raises(storage.StorageError, match="unknown status"):
        storage.write_status(tmp_path / "s.json", "DONE")


def test_synthetic_status_only_under_smoke(tmp_path: Path) -> None:
    with pytest.raises(storage.StorageError, match="smoke"):
        storage.write_status(tmp_path / "results" / "s.json", "PASS", synthetic=True)
    path = tmp_path / "results" / "smoke" / "s.json"
    storage.write_status(path, "PASS", synthetic=True)
    record = storage.read_status(path)
    assert record["scientific_status"] == "NON-SCIENTIFIC"
    assert record["synthetic"] is True


def test_real_status_round_trip(tmp_path: Path) -> None:
    path = tmp_path / "p.json"
    storage.write_status(path, "FAIL", reason="test")
    record = storage.read_status(path)
    assert record == {"status": "FAIL", "synthetic": False, "reason": "test"}


@pytest.mark.parametrize("content", ["not json", "[]", '{"status": "DONE"}'])
def test_invalid_status_files_are_rejected(tmp_path: Path, content: str) -> None:
    path = tmp_path / "p.json"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(storage.StorageError):
        storage.read_status(path)


def test_require_passed_preflight_accepts_only_real_pass(tmp_path: Path) -> None:
    storage.write_status(tmp_path / storage.PREFLIGHT_MANIFEST, "PASS")
    assert storage.require_passed_preflight(tmp_path)["status"] == "PASS"


def test_require_passed_preflight_missing_file(tmp_path: Path) -> None:
    with pytest.raises(storage.StorageError, match="missing"):
        storage.require_passed_preflight(tmp_path)
