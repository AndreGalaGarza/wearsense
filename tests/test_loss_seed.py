"""T20 training-only class weights and candidate seeding (T-LOSS-01)."""

from __future__ import annotations

from collections import Counter

import numpy as np
import pytest
import torch

from wearsense.models import make_cnn
from wearsense.training import (TrainingError, class_weights, make_loader, make_optimizer,
                                seed_everything, train_epoch)


def test_weights_match_independent_counts_and_ignore_held_out() -> None:
    train = np.repeat(np.arange(11), np.arange(1, 12))       # n_c = c + 1, N = 66
    weights = class_weights(train)
    counts = Counter(train.tolist())
    assert weights.dtype == torch.float32
    np.testing.assert_allclose(weights.numpy(), [66 / (11 * counts[c]) for c in range(11)],
                               rtol=1e-6)
    assert weights[0] == pytest.approx(6.0)
    held_out = train.copy()
    held_out[:] = 3                                           # not an argument at all
    assert torch.equal(class_weights(train), weights)


@pytest.mark.parametrize("labels", [np.arange(10), np.array([], dtype=int),
                                    np.arange(12), np.arange(11.0)])
def test_missing_or_invalid_labels_abort(labels) -> None:
    with pytest.raises(TrainingError):
        class_weights(labels)


def _mini_run(protocol, candidate: str):
    record = seed_everything(42)
    model = make_cnn(candidate, protocol)
    initial = [p.clone() for p in model.parameters()]
    generator = torch.Generator().manual_seed(1)
    x = torch.randn(200, 18, 200, generator=generator)
    y = np.arange(200) % 11
    loader = make_loader(x, y, protocol, train=True, seed=42)
    loss = train_epoch(model, loader, make_optimizer(model, protocol), class_weights(y),
                       protocol)
    return record, initial, loss, [p.detach().clone() for p in model.parameters()]


def test_repeatable_and_independent_of_candidate_order(protocol) -> None:
    record, initial, loss, final = _mini_run(protocol, "CNN-1")
    _mini_run(protocol, "CNN-2")            # another candidate in between
    torch.randn(1000)                       # and unrelated RNG use
    _, initial2, loss2, final2 = _mini_run(protocol, "CNN-1")
    assert loss == loss2
    assert all(map(torch.equal, initial, initial2))
    assert all(map(torch.equal, final, final2))
    assert record["seed"] == 42 and record["device"] == "cpu"
    assert record["deterministic_algorithms"] == "warn_only"
    assert record["torch_threads"] == 1
