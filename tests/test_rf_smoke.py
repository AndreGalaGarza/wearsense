"""T17 synthetic end-to-end random-forest slice (NON-SCIENTIFIC)."""

from __future__ import annotations

import csv
import json

import pytest
from sklearn.metrics import f1_score

from conftest import PROTOCOL_PATH, REPO_ROOT
from wearsense import storage
from wearsense.smoke import run_smoke


def test_end_to_end(tmp_path) -> None:
    primary = REPO_ROOT / "results" / "oof_predictions.csv"
    existed = primary.exists()
    out = tmp_path / "smoke" / "rf"
    metrics = run_smoke(out, PROTOCOL_PATH)
    rows = list(csv.DictReader((out / "predictions.csv").open()))
    assert {r["scientific_status"] for r in rows} == {"NON-SCIENTIFIC"}
    assert {r["subject_id"] for r in rows} == {"101"}
    # 11 activities x 2 windows for the one held-out synthetic subject.
    assert len(rows) == len({r["window_id"] for r in rows}) == 22
    true = [int(r["true_class_id"]) for r in rows]
    pred = [int(r["pred_class_id"]) for r in rows]
    assert metrics["fixed_11_class_macro_f1"] == pytest.approx(
        f1_score(true, pred, labels=list(range(11)), average="macro", zero_division=0))
    saved = json.loads((out / "metrics.json").read_text())
    assert saved["scientific_status"] == "NON-SCIENTIFIC" and len(saved["candidates"]) == 3
    assert storage.read_status(out / "smoke_status.json")["status"] == "COMPLETE"
    with pytest.raises(storage.StorageError):
        storage.require_passed_preflight(out)
    assert primary.exists() == existed


def test_refuses_primary_output_directory(tmp_path) -> None:
    with pytest.raises(ValueError):
        run_smoke(tmp_path / "results", PROTOCOL_PATH)
