"""T23 three-model synthetic fold and T25 eight-fold rehearsal. NON-SCIENTIFIC."""

from __future__ import annotations

import copy
import csv
import json
from pathlib import Path

import pytest
from sklearn.metrics import f1_score

from conftest import PROTOCOL_PATH, REPO_ROOT
from wearsense import runner, storage
from wearsense.config import Protocol
from wearsense.evaluation import macro_f1
from wearsense.synthetic import write_cohort


def _smoke_protocol(protocol) -> Protocol:
    data = copy.deepcopy(protocol.to_dict())
    data["training"]["nn"].update(max_epochs=2, early_stopping_patience=1)
    return Protocol(data=data, sha256="smoke-not-the-protocol")


def _rows(path: Path):
    with open(path, newline="") as handle:
        return list(csv.DictReader(handle))


@pytest.fixture(scope="module")
def data(tmp_path_factory, protocol):
    return write_cohort(tmp_path_factory.mktemp("rehearsal") / "smoke" / "data", protocol)


def _go(data, out, protocol, **kwargs):
    return runner.run_study(data, out, PROTOCOL_PATH,
                            smoke_protocol=_smoke_protocol(protocol), smoke_trees=3, **kwargs)


def test_eight_fold_rehearsal_has_72_fits_and_24_selections(data, protocol) -> None:
    primary = [REPO_ROOT / "results" / n for n in ("oof_predictions.csv", "manifest.json")]
    existed = [p.exists() for p in primary]
    out = data.parent / "full"
    mirror = data.parent / "mirror"
    manifest = _go(data, out, protocol, mirror=mirror)
    assert manifest["status"] == "COMPLETE", manifest["problems"]
    assert manifest["synthetic"] and manifest["n_fits"] == 72 and manifest["n_selected"] == 24
    runs = _rows(out / "training_runs.csv")
    assert {(int(r["fold"]), r["family"], r["candidate_id"]) for r in runs} == set(
        storage.expected_fit_keys(protocol))
    assert {r["scientific_status"] for r in runs} == {"NON-SCIENTIFIC"}
    oof = _rows(out / "oof_predictions.csv")
    ids = {m: sorted(r["window_id"] for r in oof if r["model"] == m)
           for m in ("rf", "cnn", "lstm")}
    assert ids["rf"] == ids["cnn"] == ids["lstm"] and len(ids["rf"]) == 8 * 22
    assert len(set(ids["rf"])) == len(ids["rf"])
    for family in ids:
        true = [int(r["true_class"]) for r in oof if r["model"] == family]
        pred = [int(r["pred_class"]) for r in oof if r["model"] == family]
        assert macro_f1(true, pred) == pytest.approx(f1_score(
            true, pred, labels=list(range(11)), average="macro", zero_division=0))
    assert len(_rows(out / "neural_epochs.csv")) >= 48
    assert (mirror / "tables" / "oof_predictions.csv").is_file()
    assert [p.exists() for p in primary] == existed
    # A second call refits nothing and reproduces the tables.
    before = manifest["tables_sha256"]
    assert _go(data, out, protocol)["tables_sha256"] == before


def test_interruption_resumes_without_refitting(data, protocol, monkeypatch) -> None:
    clean = _go(data, data.parent / "clean", protocol, folds_to_run=(1,))
    out = data.parent / "resumed"
    real = runner.train_candidate
    calls = []

    def interrupted(*args, **kwargs):
        calls.append(kwargs["candidate_id"])
        if len(calls) == 3:
            raise KeyboardInterrupt
        return real(*args, **kwargs)

    monkeypatch.setattr(runner, "train_candidate", interrupted)
    with pytest.raises(KeyboardInterrupt):
        _go(data, out, protocol, folds_to_run=(1,))
    assert not (out / "oof_predictions.csv").exists()
    calls.clear()
    monkeypatch.setattr(runner, "train_candidate",
                        lambda *a, **k: (calls.append(k["candidate_id"]), real(*a, **k))[1])
    resumed = _go(data, out, protocol, folds_to_run=(1,))
    assert calls == ["CNN-3", "LSTM-1", "LSTM-2", "LSTM-3"]
    assert resumed["status"] == "COMPLETE"
    for name in ("oof_predictions.csv", "selection.csv"):
        assert resumed["tables_sha256"][name] == clean["tables_sha256"][name]


def test_duplicate_or_missing_oof_ids_are_reported() -> None:
    rows = [{"model": "rf", "window_id": "a"}] * 2
    assert len(runner.check_oof(rows, {"a", "b"}, ("rf",))) == 2


def test_guards(data, protocol, tmp_path) -> None:
    with pytest.raises(runner.RunError):
        _go(data, tmp_path / "primary_out", protocol)
    with pytest.raises(runner.RunError, match="synthetic rehearsals only"):
        runner.run_study(data, data.parent / "x", PROTOCOL_PATH, smoke_trees=3)
    with pytest.raises(storage.StorageError):   # a synthetic PASS cannot gate a real run
        _go(data, data.parent / "g", protocol, folds_to_run=(1,))
        runner.run_study(data, data.parent / "g", PROTOCOL_PATH)
    with pytest.raises(runner.RunError, match="no protocol freeze"):
        runner.verify_freeze(data, tmp_path, protocol)


def test_freeze_needs_evidence_and_detects_change(tmp_path, protocol) -> None:
    real = REPO_ROOT / "data" / "PAMAP2_Dataset"
    if not real.is_dir():
        pytest.skip("PAMAP2 data not present")
    manifest = json.loads((REPO_ROOT / "results/preflight_manifest.json").read_text())
    storage.write_json_atomic(tmp_path / storage.PREFLIGHT_MANIFEST, manifest)
    names = {"member1": "Fixture A", "member2": "Fixture B"}   # test fixture, not approvals
    with pytest.raises(runner.RunError, match="reference"):
        runner.create_freeze(real, tmp_path, PROTOCOL_PATH, names,
                             {"member1": "x", "member2": ""})
    runner.create_freeze(real, tmp_path, PROTOCOL_PATH, names,
                         {"member1": "test", "member2": "test"})
    freeze = runner.verify_freeze(real, tmp_path, protocol)
    freeze["snapshot"]["files"]["wearsense/runner.py"] = "0" * 64
    storage.write_json_atomic(tmp_path / "primary" / "freeze.json", freeze)
    with pytest.raises(runner.RunError, match="changed since the freeze"):
        runner.verify_freeze(real, tmp_path, protocol)
