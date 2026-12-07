"""Random-forest candidates, validation-only selection, persistence (T16).

REQ-016, REQ-023, REQ-024. Three forests differ only in ``max_depth``; each is
fitted on training rows only, scored with unweighted 11-class macro-F1 on the
validation subject, and the winner is returned as fitted (no train+validation
refit). Exact ties go to the earlier entry of ``config_tie_order`` (shallower).
No function here accepts test data.
"""

from __future__ import annotations

import json
import time
from collections.abc import Mapping, Sequence
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier

from wearsense import storage
from wearsense.config import Protocol
from wearsense.data import sha256_file
from wearsense.evaluation import N_CLASSES, macro_f1
from wearsense.splits import FoldSpec


class SelectionError(RuntimeError):
    """Invalid fit inputs, incomplete candidate records or a bad artifact."""


def make_rf(candidate_id: str, protocol: Protocol, *,
            smoke_trees: int | None = None) -> RandomForestClassifier:
    """A fresh forest. ``smoke_trees`` is for synthetic tests only."""
    settings = protocol["models"]["rf"]
    depth = {c["id"]: c["max_depth"] for c in settings["candidates"]}
    if candidate_id not in depth:
        raise SelectionError(f"unknown RF candidate {candidate_id!r}")
    params = dict(settings["fixed"], max_depth=depth[candidate_id])
    if smoke_trees is not None:
        params["n_estimators"] = smoke_trees
    return RandomForestClassifier(**params)


def _check_xy(x: np.ndarray, y: np.ndarray, role: str) -> None:
    if x.ndim != 2 or x.shape[1] != 72 or len(x) != len(y) or not np.isfinite(x).all():
        raise SelectionError(f"{role}: expected finite [N, 72] features with N labels")
    if set(np.unique(y).tolist()) != set(range(N_CLASSES)):
        raise SelectionError(f"{role}: all {N_CLASSES} classes are required")


def select_candidate(records: Sequence[Mapping[str, object]],
                     protocol: Protocol) -> tuple[str, str]:
    """(winner ID, reason) from exactly one finite score per candidate."""
    order = list(protocol["selection"]["config_tie_order"]["rf"])
    scores = {r["candidate_id"]: r["validation_macro_f1"] for r in records}
    if len(records) != len(order) or set(scores) != set(order):
        raise SelectionError("selection needs exactly one record per RF candidate")
    if not all(np.isfinite(s) for s in scores.values()):
        raise SelectionError("nonfinite validation score")
    best = max(scores.values())
    tied = [c for c in order if scores[c] == best]
    reason = ("highest validation macro-F1" if len(tied) == 1
              else f"exact tie among {', '.join(tied)}; simplest configuration")
    return tied[0], reason


def fit_and_select(x_train: np.ndarray, y_train: np.ndarray, x_val: np.ndarray,
                   y_val: np.ndarray, protocol: Protocol, *,
                   smoke_trees: int | None = None):
    """Fit all three candidates. Returns (fitted winner, records, winner ID, reason)."""
    _check_xy(x_train, y_train, "train")
    _check_xy(x_val, y_val, "validation")
    models, records = {}, []
    for candidate in protocol["selection"]["config_tie_order"]["rf"]:
        model = make_rf(candidate, protocol, smoke_trees=smoke_trees)
        started = time.perf_counter()
        model.fit(x_train, y_train)
        score = macro_f1(y_val, model.predict(x_val))
        records.append({
            "family": "rf", "candidate_id": candidate, "max_depth": model.max_depth,
            "n_estimators": model.n_estimators, "seed": model.random_state,
            "n_train": len(y_train), "n_validation": len(y_val),
            "validation_macro_f1": score,
            "fit_seconds": time.perf_counter() - started})
        models[candidate] = model
    winner, reason = select_candidate(records, protocol)
    return models[winner], records, winner, reason


def save_model(model: RandomForestClassifier, path: Path, fold: FoldSpec,
               candidate_id: str, *, synthetic: bool = False) -> dict[str, object]:
    """joblib artifact plus a ``.json`` sidecar with hash and provenance."""
    path = Path(path)
    if synthetic and "smoke" not in path.resolve().parts:
        raise SelectionError("synthetic model must be under a smoke directory")
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".tmp")
    joblib.dump(model, temp)
    temp.replace(path)
    record = {
        "family": "rf", "candidate_id": candidate_id, "fold": fold.fold,
        "train_subjects": list(fold.train_subjects),
        "validation_subject": fold.validation_subject,
        "test_subject": fold.test_subject, "seed": model.random_state,
        "n_estimators": model.n_estimators, "max_depth": model.max_depth,
        "n_nodes": int(sum(t.tree_.node_count for t in model.estimators_)),
        "size_bytes": path.stat().st_size, "sha256": sha256_file(path),
        "scientific_status": "NON-SCIENTIFIC" if synthetic else "primary",
    }
    storage.write_json_atomic(path.with_suffix(".json"), record)
    return record


def load_model(path: Path, fold: FoldSpec) -> RandomForestClassifier:
    """Load only an artifact whose hash and fold provenance match."""
    path = Path(path)
    record = json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))
    if sha256_file(path) != record["sha256"]:
        raise SelectionError(f"{path}: artifact hash mismatch")
    if (record["fold"], record["test_subject"], tuple(record["train_subjects"])) != (
            fold.fold, fold.test_subject, fold.train_subjects):
        raise SelectionError(f"{path}: artifact belongs to a different fold")
    return joblib.load(path)
