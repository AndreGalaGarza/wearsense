"""T18 exact CNN variants (T-MODEL-01)."""

from __future__ import annotations

import numpy as np
import pytest
import torch
from torch import nn

from wearsense.models import make_cnn, model_inputs

WIDTHS = {"CNN-1": (32, 64), "CNN-2": (64, 128), "CNN-3": (128, 256)}


@pytest.mark.parametrize("candidate", list(WIDTHS))
def test_shapes_layers_and_gradients(protocol, candidate) -> None:
    torch.manual_seed(0)
    model = make_cnn(candidate, protocol)
    f1, f2 = WIDTHS[candidate]
    x = torch.randn(4, 18, 200)
    first = model.block1(x)
    assert first.shape == (4, f1, 100)
    assert model.block2(first).shape == (4, f2, 50)
    logits = model(x)
    assert logits.shape == (4, 11) and logits.dtype == torch.float32
    nn.functional.cross_entropy(logits, torch.tensor([0, 3, 7, 10]),
                                weight=torch.linspace(0.5, 1.5, 11)).backward()
    assert all(p.grad is not None and torch.isfinite(p.grad).all()
               for p in model.parameters())
    convs = [m for m in model.modules() if isinstance(m, nn.Conv1d)]
    assert [(c.in_channels, c.out_channels, c.kernel_size, c.stride, c.padding)
            for c in convs] == [(18, f1, (5,), (1,), (2,)), (f1, f2, (5,), (1,), (2,))]
    assert model.dropout.p == 0.3
    assert not any(isinstance(m, (nn.Softmax, nn.LSTM)) for m in model.modules())
    # Independent parameter count: convs, two batch norms, linear head.
    expected = (18 * f1 * 5 + f1) + 2 * f1 + (f1 * f2 * 5 + f2) + 2 * f2 + (f2 * 11 + 11)
    assert sum(p.numel() for p in model.parameters()) == expected


def test_train_and_eval_modes(protocol) -> None:
    torch.manual_seed(0)
    model = make_cnn("CNN-1", protocol)
    x = torch.randn(8, 18, 200)
    norm = model.block1[1]
    before = norm.running_mean.clone()
    model.train()
    assert not torch.equal(model(x), model(x))       # dropout active
    assert not torch.equal(norm.running_mean, before)
    model.eval()
    frozen = norm.running_mean.clone()
    with torch.no_grad():
        assert torch.equal(model(x), model(x))
        # One sample's output does not depend on its batch companions.
        torch.testing.assert_close(model(x[:1]), model(x)[:1])
    assert torch.equal(norm.running_mean, frozen)


def test_input_layouts_and_rejections(protocol) -> None:
    signals = np.arange(2 * 200 * 18, dtype=np.float32).reshape(2, 200, 18)
    cnn_input = model_inputs(signals, "cnn")
    assert cnn_input.shape == (2, 18, 200)
    assert cnn_input[1, 5, 7] == signals[1, 7, 5]
    assert model_inputs(signals, "lstm").shape == (2, 200, 18)
    for bad, family in ((signals.transpose(0, 2, 1), "cnn"), (signals, "rf")):
        with pytest.raises(ValueError):
            model_inputs(bad, family)
    with pytest.raises(ValueError):
        make_cnn("CNN-1", protocol)(torch.zeros(1, 200, 18))
    with pytest.raises(ValueError):
        make_cnn("CNN-4", protocol)
