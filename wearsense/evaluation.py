"""Scoring primitives (REQ-026, REQ-027, T15; SPEC 8.5).

Labels are always the fixed encoded set 0..10, never inferred from the data.
Any zero denominator gives 0.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

N_CLASSES = 11


def _labels(values: Sequence[int], name: str) -> np.ndarray:
    array = np.asarray(values)
    if array.ndim != 1 or not len(array):
        raise ValueError(f"{name} must be a non-empty 1-D sequence")
    if not np.issubdtype(array.dtype, np.integer):
        raise ValueError(f"{name} must hold integer class IDs")
    if array.min() < 0 or array.max() >= N_CLASSES:
        raise ValueError(f"{name} holds a class ID outside 0..{N_CLASSES - 1}")
    return array


def confusion_matrix(y_true: Sequence[int], y_pred: Sequence[int]) -> np.ndarray:
    """int64 [11, 11]; rows are true classes, columns predictions."""
    true, pred = _labels(y_true, "y_true"), _labels(y_pred, "y_pred")
    if len(true) != len(pred):
        raise ValueError("y_true and y_pred differ in length")
    matrix = np.zeros((N_CLASSES, N_CLASSES), dtype=np.int64)
    np.add.at(matrix, (true, pred), 1)
    return matrix


def _divide(numerator: np.ndarray, denominator: np.ndarray) -> np.ndarray:
    return np.divide(numerator, denominator, out=np.zeros(N_CLASSES),
                     where=denominator > 0)


def per_class(y_true: Sequence[int], y_pred: Sequence[int]) -> dict[str, np.ndarray]:
    matrix = confusion_matrix(y_true, y_pred)
    tp = np.diag(matrix).astype(float)
    support, predicted = matrix.sum(axis=1), matrix.sum(axis=0)
    return {"precision": _divide(tp, predicted), "recall": _divide(tp, support),
            "f1": _divide(2 * tp, support + predicted), "support": support}


def accuracy(y_true: Sequence[int], y_pred: Sequence[int]) -> float:
    matrix = confusion_matrix(y_true, y_pred)
    return float(np.trace(matrix) / matrix.sum())


def macro_f1(y_true: Sequence[int], y_pred: Sequence[int]) -> float:
    """Primary form: unweighted mean over all 11 classes."""
    return float(per_class(y_true, y_pred)["f1"].mean())


def subject_scores(y_true: Sequence[int], y_pred: Sequence[int]) -> dict[str, object]:
    """One subject: macro-F1 over the classes present in the ground truth only."""
    table = per_class(y_true, y_pred)
    present = np.flatnonzero(table["support"] > 0)
    return {"macro_f1_supported": float(table["f1"][present].mean()),
            "accuracy": accuracy(y_true, y_pred),
            "present_classes": tuple(present.tolist()),
            "n_windows": int(table["support"].sum())}
