"""T24 independent parts: checkpoints, freeze snapshot, fit ledger (T-ART-01, T-INT-07)."""

from __future__ import annotations

import json
import shutil

import pytest
import torch

from conftest import PROTOCOL_PATH, REPO_ROOT
from wearsense import storage
from wearsense.models import make_cnn, model_inputs
from wearsense.splits import FoldSpec
from wearsense.training import predict

FOLD = FoldSpec(1, 101, 105, 105, (102, 103, 104, 106, 107, 108), "test")
OTHER = FoldSpec(2, 102, 106, 106, (101, 103, 104, 105, 107, 108), "test")


def _save(path, protocol, **changes):
    torch.manual_seed(0)
    model = make_cnn("CNN-1", protocol)
    kwargs = dict(family="cnn", candidate_id="CNN-1", fold=FOLD, epoch=3, seed=42,
                  scaler_sha256="abc")
    kwargs.update(changes)
    return model.eval(), storage.save_checkpoint(path, model, **kwargs)


def test_checkpoint_reload_reproduces_predictions(protocol, tmp_path) -> None:
    path = tmp_path / "m.pt"
    model, record = _save(path, protocol)
    x = model_inputs(torch.randn(20, 200, 18), "cnn")
    loaded, meta = storage.load_checkpoint(
        path, lambda c: make_cnn(c, protocol), FOLD, "abc")
    assert meta == record and meta["epoch"] == 3 and not loaded.training
    with torch.no_grad():
        assert torch.equal(loaded(x), model(x))
    assert (predict(loaded, x) == predict(model, x)).all()
    factory = lambda c: make_cnn(c, protocol)
    for fold, scaler, message in ((OTHER, "abc", "fold"), (FOLD, "zzz", "scaler")):
        with pytest.raises(storage.StorageError, match=message):
            storage.load_checkpoint(path, factory, fold, scaler)
    path.write_bytes(path.read_bytes()[:-10])
    with pytest.raises(storage.StorageError, match="hash"):
        storage.load_checkpoint(path, factory, FOLD, "abc")


def test_interrupted_write_leaves_previous_file(tmp_path) -> None:
    target = tmp_path / "a.bin"
    storage.write_bytes_atomic(target, lambda h: h.write(b"old"))

    def boom(handle):
        handle.write(b"partial")
        raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        storage.write_bytes_atomic(target, boom)
    assert target.read_bytes() == b"old" and list(tmp_path.iterdir()) == [target]


def test_synthetic_checkpoint_needs_smoke_directory(protocol, tmp_path) -> None:
    with pytest.raises(storage.StorageError):
        _save(tmp_path / "m.pt", protocol, synthetic=True)


def _tree(tmp_path):
    root = tmp_path / "repo"
    (root / "configs").mkdir(parents=True)
    (root / "wearsense").mkdir()
    (tmp_path / "data" / "Protocol").mkdir(parents=True)
    shutil.copy(PROTOCOL_PATH, root / "configs/protocol.json")
    shutil.copy(REPO_ROOT / "configs/loso_folds.csv", root / "configs/loso_folds.csv")
    shutil.copy(REPO_ROOT / "requirements.txt", root / "requirements.txt")
    (root / "wearsense/a.py").write_text("x = 1\n")
    (tmp_path / "data/Protocol/subject101.dat").write_text("row\n")
    return root, tmp_path / "data"


@pytest.mark.parametrize("name", ["repo/configs/protocol.json", "repo/configs/loso_folds.csv",
                                  "repo/wearsense/a.py", "data/Protocol/subject101.dat"])
def test_snapshot_detects_each_mutation(tmp_path, name) -> None:
    root, data = _tree(tmp_path)
    frozen = storage.build_snapshot(root, data, (101,))
    assert storage.snapshot_mismatches(frozen, storage.build_snapshot(root, data, (101,))) == []
    with open(tmp_path / name, "a") as handle:
        handle.write(" ")
    problems = storage.snapshot_mismatches(frozen, storage.build_snapshot(root, data, (101,)))
    assert len(problems) == 1 and problems[0].endswith(name.split("/")[-1])


@pytest.mark.parametrize("approvals", [
    {}, {"member1": "A"}, {"member1": "A", "member2": ""}, {"member1": "A", "member2": "A"},
    {"member1": "A", "member2": "B", "extra": "C"}])
def test_freeze_requires_both_approvals(tmp_path, approvals) -> None:
    with pytest.raises(storage.StorageError):
        storage.write_freeze(tmp_path / "f.json", {"files": {}}, approvals, "t")
    assert not (tmp_path / "f.json").exists()


def test_freeze_is_written_once(tmp_path) -> None:
    approvals = {"member1": "Test Person A", "member2": "Test Person B"}
    run_id = storage.write_freeze(tmp_path / "f.json", {"files": {}}, approvals, "t")
    assert json.loads((tmp_path / "f.json").read_text())["run_id"] == run_id
    with pytest.raises(storage.StorageError, match="overwrite"):
        storage.write_freeze(tmp_path / "f.json", {"files": {}}, approvals, "t")


def test_ledger_resume_rules(protocol, tmp_path) -> None:
    keys = storage.expected_fit_keys(protocol)
    assert len(keys) == len(set(keys)) == 72
    ledger = storage.FitLedger(tmp_path / "fits", "run-a")
    key = keys[0]
    artifact = tmp_path / "model.bin"
    artifact.write_bytes(b"1")
    assert not ledger.is_complete(key)
    ledger.record(key, "INCOMPLETE")
    ledger.record(key, "INCOMPLETE")               # interrupted fit may restart
    ledger.record(key, "COMPLETE", (artifact,), validation_macro_f1=0.5)
    assert ledger.is_complete(key)
    for status in ("INCOMPLETE", "COMPLETE", "FAILED"):
        with pytest.raises(storage.StorageError, match="already"):
            ledger.record(key, status)
    with pytest.raises(storage.StorageError, match="belongs to run"):
        storage.FitLedger(tmp_path / "fits", "run-b").is_complete(key)
    artifact.write_bytes(b"2")
    with pytest.raises(storage.StorageError, match="changed"):
        ledger.is_complete(key)
    ledger.record(keys[1], "FAILED", error="x")
    with pytest.raises(storage.StorageError):
        ledger.record(keys[1], "COMPLETE")
