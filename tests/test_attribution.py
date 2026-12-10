"""Integrated Gradients: completeness on a linear model, subset determinism, LSTM/CNN layouts."""
from __future__ import annotations

import numpy as np
import torch
from torch import nn

from wearsense.attribution import _profile, integrated_gradients, representative_subset
from wearsense.models import make_cnn, make_lstm


def test_linear_model_is_exact() -> None:
    torch.manual_seed(0)
    model = nn.Linear(6, 3)
    x, y = torch.randn(5, 6), torch.tensor([0, 1, 2, 0, 1])
    attr, err, change = integrated_gradients(model, x, y, steps=4)
    assert err.abs().max() < 1e-5
    w = model.weight.detach()[y]
    assert torch.allclose(attr, x * w, atol=1e-6)


def test_subset_deterministic_and_bounded() -> None:
    labels = np.array([0] * 30 + [1] * 3 + [2] * 8)
    a, b = representative_subset(labels), representative_subset(labels)
    assert a == b and len(a) == 8 + 3 + 8 and a == sorted(a)
    assert all(labels[i] == c for i, c in zip(a, [0] * 8 + [1] * 3 + [2] * 8))


def test_networks_completeness_and_profile_shape(protocol) -> None:
    torch.manual_seed(0)
    for family, maker, name, shape in (("cnn", make_cnn, "CNN-1", (4, 18, 200)),
                                       ("lstm", make_lstm, "LSTM-1", (4, 200, 18))):
        model = maker(name, protocol)
        x, y = torch.randn(*shape), torch.tensor([0, 3, 5, 10])
        attr, err, change = integrated_gradients(model, x, y, steps=64)
        assert attr.shape == x.shape and _profile(attr, family).shape == (4, 18)
        assert (err.abs() / change.abs().clamp(min=1.0)).max() < 0.2


def test_heatmap_cnn_only_marks_missing_lstm(tmp_path) -> None:
    from wearsense.attribution import COLUMNS
    from wearsense.reporting import ig_heatmaps
    from wearsense.selection import write_log_csv
    rows = [{"fold": f, "test_subject": 100 + f, "class_id": c, "channel": f"ch{i}",
             "mean_abs_attribution": 1.0 + i, "n_windows": 3, "mean_abs_completeness_error": 0.0,
             "candidate_id": "CNN-1"} for f in (1, 2) for c in range(11) for i in range(18)]
    (tmp_path / "interpretability").mkdir()
    write_log_csv(tmp_path / "interpretability" / "cnn_integrated_gradients.csv", COLUMNS, rows)
    assert ig_heatmaps(tmp_path).is_file()
