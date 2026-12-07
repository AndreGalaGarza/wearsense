"""T13 training-only normalization (T-NORM-01, T-NORM-02, T-INT-03)."""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pytest

from conftest import REPO_ROOT
from wearsense.normalization import (NormalizationError, apply_normalizer, fit_normalizer,
                                     load_normalizer, save_normalizer, scaler_path)


def _split(cohort, fold, role):
    return [w for w in cohort.windows if w.subject_id in fold.subjects(role)]


def test_matches_independent_population_statistics(synthetic_run, protocol) -> None:
    cohort, folds, _ = synthetic_run
    train = _split(cohort, folds[0], "train")
    scaler = fit_normalizer(train, folds[0], protocol)
    flat = np.concatenate([w.signal for w in train]).astype(np.float64)
    mean = flat.sum(axis=0) / len(flat)
    std = np.sqrt(((flat - mean) ** 2).sum(axis=0) / len(flat))
    np.testing.assert_allclose(scaler.mean, mean, rtol=1e-12)
    np.testing.assert_allclose(scaler.std, std, rtol=1e-12)
    out = apply_normalizer(train, scaler)
    assert out.dtype == np.float32 and out.shape == (len(train), 200, 18)
    np.testing.assert_allclose(out[0], (train[0].signal - mean) / std, rtol=1e-5, atol=1e-6)


def test_held_out_values_cannot_change_the_fit(synthetic_run, protocol) -> None:
    cohort, folds, _ = synthetic_run
    fold = folds[0]
    held_out = {fold.validation_subject, fold.test_subject}
    shifted = [replace(w, signal=w.signal * 1000 + 1e6) if w.subject_id in held_out else w
               for w in cohort.windows]
    pick = lambda ws: [w for w in ws if w.subject_id in fold.train_subjects]
    before = fit_normalizer(pick(cohort.windows), fold, protocol)
    after = fit_normalizer(pick(shifted), fold, protocol)
    assert before == after
    np.testing.assert_array_equal(apply_normalizer(pick(cohort.windows), before),
                                  apply_normalizer(pick(shifted), after))


@pytest.mark.parametrize("role", ["validation", "test"])
def test_fit_refuses_held_out_subjects(synthetic_run, protocol, role) -> None:
    cohort, folds, _ = synthetic_run
    leaked = _split(cohort, folds[0], "train") + _split(cohort, folds[0], role)
    with pytest.raises(NormalizationError):
        fit_normalizer(leaked, folds[0], protocol)


def test_constant_channel_and_immutability(synthetic_run, protocol) -> None:
    cohort, folds, _ = synthetic_run
    train = []
    for w in _split(cohort, folds[0], "train"):
        signal = w.signal.copy()
        signal[:, 3] = 7.0
        train.append(replace(w, signal=signal))
    original = train[0].signal.copy()
    scaler = fit_normalizer(train, folds[0], protocol)
    assert scaler.zero_variance[3] and scaler.scale[3] == 1.0
    assert sum(scaler.zero_variance) == 1
    assert (apply_normalizer(train, scaler)[:, :, 3] == 0).all()
    np.testing.assert_array_equal(train[0].signal, original)


def test_overflow_and_wrong_fold_are_rejected(synthetic_run, protocol, tmp_path) -> None:
    cohort, folds, _ = synthetic_run
    train = _split(cohort, folds[0], "train")
    scaler = fit_normalizer(train, folds[0], protocol)
    with pytest.raises(NormalizationError):
        apply_normalizer(train[:1], replace(scaler, scale=(1e-300,) * 18))
    path = tmp_path / "smoke" / "s.json"
    save_normalizer(path, scaler, synthetic=True)
    assert load_normalizer(path, folds[0]) == scaler
    with pytest.raises(NormalizationError):
        load_normalizer(path, folds[1])


def test_saved_real_scalers_match_independent_calculation(real_run, protocol) -> None:
    cohort, folds, _ = real_run
    for fold in folds:
        saved = load_normalizer(
            scaler_path(REPO_ROOT / "results/normalization", fold), fold)
        flat = np.concatenate([w.signal for w in _split(cohort, fold, "train")]
                              ).astype(np.float64)
        np.testing.assert_allclose(saved.mean, np.mean(flat, axis=0), rtol=1e-10)
        np.testing.assert_allclose(saved.std, np.std(flat, axis=0), rtol=1e-10)
        assert not any(saved.zero_variance)


def test_real_folds_give_finite_normalized_features(real_run, protocol) -> None:
    """Shared representation on the real windows; no model is fitted."""
    from wearsense.features import extract_rf_features

    cohort, folds, _ = real_run
    for fold in folds:
        scaler = fit_normalizer(_split(cohort, fold, "train"), fold, protocol)
        for role in ("train", "validation", "test"):
            windows = _split(cohort, fold, role)
            features = extract_rf_features(apply_normalizer(windows, scaler))
            assert features.shape == (len(windows), 72) and np.isfinite(features).all()
