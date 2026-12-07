"""T16 candidates, validation-only selection and artifacts (T-SELECT-01, T-ART-01)."""

from __future__ import annotations

import numpy as np
import pytest
from sklearn.ensemble import RandomForestClassifier

from wearsense.rf import (SelectionError, fit_and_select, load_model, make_rf, save_model,
                          select_candidate)


def _data(n_per_class: int, seed: int):
    rng = np.random.default_rng(seed)
    y = np.repeat(np.arange(11), n_per_class)
    x = rng.normal(size=(len(y), 72)).astype(np.float32)
    x[:, :11] += 3 * np.eye(11, dtype=np.float32)[y]
    return x, y


def test_exact_configurations(protocol) -> None:
    for candidate, depth in (("RF-1", 10), ("RF-2", 20), ("RF-3", None)):
        params = make_rf(candidate, protocol).get_params()
        expected = dict(n_estimators=200, min_samples_leaf=2, max_features="sqrt",
                        bootstrap=True, class_weight="balanced", random_state=42,
                        max_depth=depth)
        assert {k: params[k] for k in expected} == expected
    with pytest.raises(SelectionError):
        make_rf("RF-4", protocol)


@pytest.mark.parametrize("scores,winner", [
    ((0.5, 0.5, 0.5), "RF-1"), ((0.4, 0.6, 0.6), "RF-2"), ((0.4, 0.5, 0.6), "RF-3"),
    ((0.6, 0.6 - 1e-12, 0.6), "RF-1")])
def test_selection_and_ties(protocol, scores, winner) -> None:
    records = [{"candidate_id": f"RF-{i}", "validation_macro_f1": s}
               for i, s in enumerate(scores, 1)]
    assert select_candidate(records, protocol)[0] == winner
    assert select_candidate(records[::-1], protocol)[0] == winner


def test_incomplete_records_rejected(protocol) -> None:
    with pytest.raises(SelectionError):
        select_candidate([{"candidate_id": "RF-1", "validation_macro_f1": 1.0}], protocol)


def test_fit_sees_training_rows_only_and_does_not_refit(protocol, monkeypatch) -> None:
    x_train, y_train = _data(20, 1)
    x_val, y_val = _data(5, 2)
    seen = []
    original = RandomForestClassifier.fit

    def spy(self, x, y, *args, **kwargs):
        seen.append((x.copy(), y.copy()))
        return original(self, x, y, *args, **kwargs)

    monkeypatch.setattr(RandomForestClassifier, "fit", spy)
    model, records, winner, _ = fit_and_select(x_train, y_train, x_val, y_val, protocol,
                                               smoke_trees=5)
    assert len(seen) == len(records) == 3
    for x, y in seen:
        np.testing.assert_array_equal(x, x_train)
        np.testing.assert_array_equal(y, y_train)
    again, records2, winner2, _ = fit_and_select(x_train, y_train, x_val, y_val, protocol,
                                                 smoke_trees=5)
    assert winner == winner2
    np.testing.assert_array_equal(model.predict_proba(x_val), again.predict_proba(x_val))


def test_missing_class_blocks_fit(protocol) -> None:
    x, y = _data(5, 3)
    keep = y != 4
    with pytest.raises(SelectionError):
        fit_and_select(x[keep], y[keep], x, y, protocol, smoke_trees=2)
    with pytest.raises(SelectionError):
        fit_and_select(x, y, x[keep], y[keep], protocol, smoke_trees=2)


def test_artifact_reload_and_tamper(protocol, synthetic_run, tmp_path) -> None:
    _, folds, _ = synthetic_run
    x, y = _data(8, 4)
    model = make_rf("RF-1", protocol, smoke_trees=5).fit(x, y)
    path = tmp_path / "m.joblib"
    record = save_model(model, path, folds[0], "RF-1")
    assert record["size_bytes"] > 0 and record["n_estimators"] == 5
    np.testing.assert_array_equal(load_model(path, folds[0]).predict(x), model.predict(x))
    with pytest.raises(SelectionError, match="different fold"):
        load_model(path, folds[1])
    path.write_bytes(path.read_bytes() + b"x")
    with pytest.raises(SelectionError, match="hash"):
        load_model(path, folds[0])
