"""T29 audit rejects the injected faults of PLAN T29."""

from __future__ import annotations

import copy

import pytest

from wearsense import storage
from wearsense.run_audit import audit_tables


@pytest.fixture()
def good(protocol):
    keys = storage.expected_fit_keys(protocol)
    runs = [{"fold": f, "family": m, "candidate_id": c, "status": "COMPLETE",
             "fit_seconds": "1.0", "best_validation_macro_f1": "0.5"} for f, m, c in keys]
    sel = [{"fold": str(f), "family": m, "candidate_id": c, "selected": str(c.endswith("1"))}
           for f, m, c in keys]
    oof = [{"model": m, "fold": str(f), "window_id": f"w{f}", "true_class": "0",
            "pred_class": "0", "selected_config": f"{m.upper()}-1"}
           for f in range(1, 9) for m in ("rf", "cnn", "lstm")]
    return keys, runs, sel, oof, {f"w{f}" for f in range(1, 9)}, {f"w{f}": 0 for f in range(1, 9)}


def _run(good, **changes):
    keys, runs, sel, oof, ids, labels = (copy.deepcopy(x) for x in good)
    parts = dict(runs=runs, selection=sel, oof=oof, ids=ids, labels=labels)
    parts.update(changes)
    return audit_tables(parts["runs"], parts["selection"], parts["oof"], keys, parts["ids"],
                        parts["labels"], ("rf", "cnn", "lstm"))


def test_consistent_tables_pass(good) -> None:
    assert _run(good) == []


@pytest.mark.parametrize("fault", ["missing_fit", "failed_fit", "duplicate_oof", "missing_oof",
                                   "wrong_label", "two_selected", "wrong_config"])
def test_each_fault_is_reported(good, fault) -> None:
    _, runs, sel, oof, ids, labels = (copy.deepcopy(x) for x in good)
    if fault == "missing_fit":
        runs.pop()
    elif fault == "failed_fit":
        runs[0]["status"] = "FAILED"
    elif fault == "duplicate_oof":
        oof.append(dict(oof[0]))
    elif fault == "missing_oof":
        oof.pop()
    elif fault == "wrong_label":
        oof[0]["true_class"] = "3"
    elif fault == "two_selected":
        sel[1]["selected"] = "True"
    elif fault == "wrong_config":
        oof[0]["selected_config"] = "RF-3"
    assert _run(good, runs=runs, selection=sel, oof=oof, ids=ids, labels=labels)
