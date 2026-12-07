"""The 72 random-forest statistics (REQ-015, T14; SPEC 6.6).

For each of the 18 channels in protocol order: mean, std (ddof=0), min, max over
the 200 normalized samples. No other features and no extra scaling.
"""

from __future__ import annotations

import numpy as np

from wearsense.config import Protocol

STATISTICS = ("mean", "std", "min", "max")


def feature_names(protocol: Protocol) -> tuple[str, ...]:
    if tuple(protocol["rf_features"]["statistics"]) != STATISTICS:
        raise ValueError("protocol statistics differ from the implemented order")
    return tuple(f"{c['name']}__{s}" for c in protocol["sensors"]["channels"]
                 for s in STATISTICS)


def channel_groups(protocol: Protocol) -> dict[str, tuple[int, ...]]:
    """Channel name -> its four contiguous feature columns."""
    n = len(STATISTICS)
    return {c["name"]: tuple(range(i * n, (i + 1) * n))
            for i, c in enumerate(protocol["sensors"]["channels"])}


def extract_rf_features(signals: np.ndarray) -> np.ndarray:
    """float32 [N, 200, 18] normalized windows -> float32 [N, 72], same row order."""
    if signals.ndim != 3 or signals.shape[1:] != (200, 18) or not len(signals):
        raise ValueError(f"expected [N, 200, 18], got {signals.shape}")
    values = np.asarray(signals, dtype=np.float64)
    stats = np.stack([values.mean(axis=1), values.std(axis=1, ddof=0),
                      values.min(axis=1), values.max(axis=1)], axis=2)  # [N, 18, 4]
    result = stats.reshape(len(values), -1).astype(np.float32)
    if not np.isfinite(result).all():
        raise ValueError("nonfinite RF feature")
    return result
