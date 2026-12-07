"""T21 shared epoch machinery. Synthetic tensors only.

``_StandIn`` takes the LSTM input layout to exercise the shared interface. It is
NOT an LSTM; integrated acceptance with the real T19 model is still open.
"""

from __future__ import annotations

import numpy as np
import pytest
import torch
from torch import nn

from wearsense import training
from wearsense.models import make_cnn, model_inputs
from wearsense.training import (TrainingError, class_weights, evaluate, make_loader,
                                make_optimizer, predict, run_epoch, train_epoch)


class _StandIn(nn.Module):
    def __init__(self) -> None:
        super().__init__()
        self.head = nn.Linear(18, 11)

    def forward(self, x):                       # [B, 200, 18]
        return self.head(x.mean(dim=1))


def _data(n: int, seed: int = 0):
    rng = np.random.default_rng(seed)
    labels = np.arange(n) % 11
    signals = rng.normal(size=(n, 200, 18)).astype(np.float32)
    signals += (labels[:, None, None] % 3).astype(np.float32)
    return signals, labels


def _model(family: str, protocol):
    torch.manual_seed(0)
    return make_cnn("CNN-1", protocol) if family == "cnn" else _StandIn()


def test_optimizer_settings_and_partial_batch(protocol) -> None:
    optimizer = make_optimizer(_StandIn(), protocol)
    assert type(optimizer) is torch.optim.Adam
    assert optimizer.defaults["lr"] == 0.001 and optimizer.defaults["weight_decay"] == 0.0001
    signals, labels = _data(130)
    inputs = model_inputs(signals, "cnn")
    assert [len(y) for _, y in make_loader(inputs, labels, protocol, train=True)] == [64, 64, 2]
    ordered = torch.cat([y for _, y in make_loader(inputs, labels, protocol, train=False)])
    assert ordered.tolist() == labels.tolist()
    shuffled = torch.cat([y for _, y in make_loader(inputs, labels, protocol, train=True)])
    assert shuffled.tolist() != labels.tolist()


@pytest.mark.parametrize("family", ["cnn", "lstm"])
def test_one_epoch_with_both_layouts(protocol, family) -> None:
    signals, labels = _data(88)
    model = _model(family, protocol)
    weights = class_weights(labels[:70])
    before = [p.detach().clone() for p in model.parameters()]
    record = run_epoch(
        1, model, make_loader(model_inputs(signals, family), labels, protocol, train=True),
        make_loader(model_inputs(signals, family), labels, protocol, train=False),
        make_optimizer(model, protocol), weights, protocol)
    assert record.epoch == 1 and record.seconds > 0
    assert np.isfinite([record.train_loss, record.validation_loss]).all()
    assert 0 <= record.validation_macro_f1 <= 1
    assert any(not torch.equal(a, b) for a, b in zip(before, model.parameters()))


def test_clip_happens_after_backward_and_before_step(protocol, monkeypatch) -> None:
    signals, labels = _data(70)
    model = _StandIn()
    optimizer = make_optimizer(model, protocol)
    events = []
    real_clip, real_step = torch.nn.utils.clip_grad_norm_, optimizer.step

    def clip(parameters, max_norm):
        parameters = list(parameters)
        assert all(p.grad is not None for p in parameters) and max_norm == 1.0
        events.append("clip")
        return real_clip(parameters, max_norm)

    def step(*args, **kwargs):
        total = torch.sqrt(sum((p.grad ** 2).sum() for p in model.parameters()))
        assert total <= 1.0 + 1e-5 and model.training
        events.append("step")
        return real_step(*args, **kwargs)

    monkeypatch.setattr(training.torch.nn.utils, "clip_grad_norm_", clip)
    monkeypatch.setattr(optimizer, "step", step)
    train_epoch(model, make_loader(torch.from_numpy(signals * 100), labels, protocol,
                                   train=True), optimizer, class_weights(labels), protocol)
    assert events == ["clip", "step"] * 2


def test_evaluation_loss_is_dataset_wide_weighted_mean(protocol) -> None:
    signals, labels = _data(150, seed=3)
    model = _model("cnn", protocol)
    inputs = model_inputs(signals, "cnn")
    weights = class_weights(np.repeat(np.arange(11), np.arange(1, 12)))
    state = {k: v.clone() for k, v in model.state_dict().items()}
    result = evaluate(model, make_loader(inputs, labels, protocol, train=False), weights)
    assert not model.training and all(p.grad is None for p in model.parameters())
    assert all(torch.equal(state[k], v) for k, v in model.state_dict().items())
    with torch.no_grad():
        log_p = torch.log_softmax(model(inputs), dim=1).numpy()
    w = weights.numpy()[labels]
    expected = (w * -log_p[np.arange(150), labels]).sum() / w.sum()
    assert result.loss == pytest.approx(expected, rel=1e-5)
    np.testing.assert_array_equal(result.predictions, log_p.argmax(axis=1))
    np.testing.assert_array_equal(predict(model, inputs), result.predictions)


def test_failures_are_raised_not_hidden(protocol) -> None:
    signals, labels = _data(22)
    inputs = torch.from_numpy(signals)
    weights = class_weights(labels)

    class Broken(_StandIn):
        def forward(self, x):
            return super().forward(x) * float("nan")

    model = Broken()
    loader = make_loader(inputs, labels, protocol, train=True)
    with pytest.raises(TrainingError):
        train_epoch(model, loader, make_optimizer(model, protocol), weights, protocol)
    with pytest.raises(TrainingError, match="shuffle"):
        evaluate(_StandIn(), loader, weights)
    with pytest.raises(TrainingError):
        make_loader(inputs.double(), labels, protocol, train=True)
    with pytest.raises(TrainingError):
        run_epoch(61, _StandIn(), loader, make_loader(inputs, labels, protocol, train=False),
                  make_optimizer(_StandIn(), protocol), weights, protocol)


def test_real_training_batch_gives_finite_cnn_loss_and_gradients(real_run, protocol) -> None:
    """SPEC 10.3 item 4, CNN only. One backward pass, no optimizer step, no fit."""
    from wearsense.normalization import apply_normalizer, fit_normalizer

    cohort, folds, _ = real_run
    train = [w for w in cohort.windows if w.subject_id in folds[0].train_subjects]
    scaler = fit_normalizer(train, folds[0], protocol)
    batch = train[::len(train) // 64][:64]
    inputs = model_inputs(apply_normalizer(batch, scaler), "cnn")
    weights = class_weights(np.array([w.class_id for w in train]))
    target = torch.tensor([w.class_id for w in batch])
    for candidate in ("CNN-1", "CNN-2", "CNN-3"):
        torch.manual_seed(42)
        model = make_cnn(candidate, protocol)
        loss = nn.functional.cross_entropy(model(inputs), target, weight=weights)
        loss.backward()
        assert torch.isfinite(loss)
        assert all(torch.isfinite(p.grad).all() for p in model.parameters())
