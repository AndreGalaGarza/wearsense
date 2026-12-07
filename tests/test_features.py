"""T14 ordered 72 features (T-FEAT-01)."""

from __future__ import annotations

import numpy as np
import pytest

from wearsense.features import channel_groups, extract_rf_features, feature_names


def test_hand_computed_constant_and_ramp() -> None:
    signals = np.zeros((2, 200, 18), dtype=np.float32)
    signals[0, :, 0] = 5.0                      # constant
    signals[0, :, 1] = np.arange(200)           # ramp 0..199
    signals[1, :, 17] = -np.arange(200)
    out = extract_rf_features(signals)
    assert out.shape == (2, 72) and out.dtype == np.float32
    np.testing.assert_allclose(out[0, 0:4], [5, 0, 5, 5])
    # Population std of 0..n-1 is sqrt((n^2 - 1) / 12).
    np.testing.assert_allclose(out[0, 4:8], [99.5, np.sqrt((200**2 - 1) / 12), 0, 199],
                               rtol=1e-6)
    np.testing.assert_allclose(out[1, 68:72], [-99.5, np.sqrt(39999 / 12), -199, 0],
                               rtol=1e-6)
    assert not out[1, :68].any()


def test_names_and_groups(protocol) -> None:
    names = feature_names(protocol)
    assert len(names) == len(set(names)) == 72
    assert names[:5] == ("hand_acc_x__mean", "hand_acc_x__std", "hand_acc_x__min",
                         "hand_acc_x__max", "hand_acc_y__mean")
    assert names[24] == "chest_acc_x__mean" and names[-1] == "ankle_gyro_z__max"
    groups = channel_groups(protocol)
    assert len(groups) == 18 and groups["ankle_acc_x"] == (48, 49, 50, 51)
    assert sorted(i for g in groups.values() for i in g) == list(range(72))
    for name, columns in groups.items():
        assert all(names[i].startswith(name + "__") for i in columns)


@pytest.mark.parametrize("bad", [np.zeros((1, 18, 200)), np.zeros((200, 18)),
                                 np.zeros((0, 200, 18)), np.full((1, 200, 18), np.nan)])
def test_bad_input_rejected(bad) -> None:
    with pytest.raises(ValueError):
        extract_rf_features(bad.astype(np.float32))
