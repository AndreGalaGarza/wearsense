"""T15 scoring primitives (T-METRIC-01, T-METRIC-02)."""

from __future__ import annotations

import numpy as np
import pytest
from sklearn.metrics import f1_score, precision_recall_fscore_support

from wearsense.evaluation import (accuracy, confusion_matrix, macro_f1, per_class,
                                  subject_scores)


def test_hand_worked_case_keeps_eleven_class_denominator() -> None:
    # Class 0: TP=2, FP=1, FN=1 -> F1 = 2/3. Class 1: TP=1, FP=1, FN=1 -> 1/2.
    y_true = [0, 0, 0, 1, 1]
    y_pred = [0, 0, 1, 1, 0]
    table = per_class(y_true, y_pred)
    assert table["f1"][0] == pytest.approx(2 / 3)
    assert table["f1"][1] == pytest.approx(1 / 2)
    assert macro_f1(y_true, y_pred) == pytest.approx((2 / 3 + 1 / 2) / 11)
    assert accuracy(y_true, y_pred) == pytest.approx(3 / 5)
    assert subject_scores(y_true, y_pred)["macro_f1_supported"] == pytest.approx(7 / 12)


def test_prediction_into_absent_class_still_counts_against_truth() -> None:
    scores = subject_scores([0, 0], [0, 9])
    assert scores["present_classes"] == (0,)
    assert scores["macro_f1_supported"] == pytest.approx(2 / 3)


def test_pooled_differs_from_mean_of_subject_scores() -> None:
    a_true, a_pred = [0] * 8, [0] * 8
    b_true, b_pred = [0, 1], [1, 0]
    mean_subject = np.mean([subject_scores(a_true, a_pred)["macro_f1_supported"],
                            subject_scores(b_true, b_pred)["macro_f1_supported"]])
    pooled = macro_f1(a_true + b_true, a_pred + b_pred)
    # Class 0: TP=8, FP=1, FN=1 -> 16/18; class 1: 0.
    assert pooled == pytest.approx((16 / 18) / 11)
    assert mean_subject == pytest.approx(0.5)


def test_agrees_with_scikit_learn_on_random_labels() -> None:
    rng = np.random.default_rng(0)
    for _ in range(20):
        y_true, y_pred = rng.integers(0, 9, 60), rng.integers(0, 11, 60)
        labels = list(range(11))
        assert macro_f1(y_true, y_pred) == pytest.approx(
            f1_score(y_true, y_pred, labels=labels, average="macro", zero_division=0))
        p, r, f, s = precision_recall_fscore_support(y_true, y_pred, labels=labels,
                                                     zero_division=0)
        table = per_class(y_true, y_pred)
        for key, expected in zip(("precision", "recall", "f1", "support"), (p, r, f, s)):
            np.testing.assert_allclose(table[key], expected)
        assert confusion_matrix(y_true, y_pred).sum() == 60


@pytest.mark.parametrize("y_true,y_pred", [
    ([], []), ([0], [0, 1]), ([11], [0]), ([0], [-1]), ([0.0], [0])])
def test_invalid_labels_rejected(y_true, y_pred) -> None:
    with pytest.raises(ValueError):
        macro_f1(y_true, y_pred)
