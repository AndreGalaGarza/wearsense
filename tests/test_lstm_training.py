"""T20/T21 integration with the real T19 LSTM (HANDOFF_MEMBER2.md items 2-3).

Reruns the shared-loop checks of ``tests/test_training.py`` (which use ``_StandIn``)
with the real LSTM candidates, checks seeded LSTM repeatability on the
``tests/test_loss_seed.py`` pattern, and adds the LSTM to the SPEC 10.3 item 4
real-batch loss/gradient check. Member 1's test files are not modified.
Synthetic tensors except the last test, which needs the real PAMAP2 data.
"""

from __future__ import annotations  # postponed annotations, as in the other test files

import numpy as np  # synthetic data and reference arithmetic
import pytest  # fixtures, parametrization, approx and raises
import torch  # tensors, RNG and gradient checks
from torch import nn  # functional cross-entropy for the real-batch check

from wearsense import training  # module whose clip function is spied on
from wearsense.models import make_lstm, model_inputs  # real T19 LSTM and its input layout
from wearsense.training import (TrainingError, class_weights, evaluate, make_loader,  # shared T20/T21 API
                                make_optimizer, predict, run_epoch, seed_everything,  # continued
                                train_epoch)  # continued

LSTM_CANDIDATES = ("LSTM-1", "LSTM-2", "LSTM-3")  # the three approved LSTM configurations


def _data(n: int, seed: int = 0):  # same synthetic windows as tests/test_training.py
    rng = np.random.default_rng(seed)  # local generator, no global RNG use
    labels = np.arange(n) % 11  # every class present, cycling 0..10
    signals = rng.normal(size=(n, 200, 18)).astype(np.float32)  # [N, 200, 18] float32 noise
    signals += (labels[:, None, None] % 3).astype(np.float32)  # weak class-dependent offset
    return signals, labels  # windows and integer labels


def _lstm(candidate: str, protocol):  # a freshly seeded real LSTM candidate
    seed_everything(42)  # documented seeding point: immediately before construction
    return make_lstm(candidate, protocol)  # real SensorLSTM from models.py


@pytest.mark.parametrize("candidate", LSTM_CANDIDATES)  # all three hidden sizes
def test_one_epoch_with_real_lstm(protocol, candidate) -> None:  # mirrors test_one_epoch_with_both_layouts
    signals, labels = _data(88)  # 88 windows: one full and one partial batch of 64
    model = _lstm(candidate, protocol)  # real LSTM, not the stand-in
    inputs = model_inputs(signals, "lstm")  # LSTM layout [N, 200, 18]
    assert tuple(inputs.shape) == (88, 200, 18)  # layout is the one the LSTM expects
    weights = class_weights(labels[:70])  # training-only weights from a label subset
    before = [p.detach().clone() for p in model.parameters()]  # weights before the epoch
    record = run_epoch(  # one shared-loop epoch: train, then validate
        1, model, make_loader(inputs, labels, protocol, train=True),  # epoch 1, shuffled training loader
        make_loader(inputs, labels, protocol, train=False),  # ordered validation loader
        make_optimizer(model, protocol), weights, protocol)  # shared Adam, shared weights
    assert record.epoch == 1 and record.seconds > 0  # epoch metadata recorded
    assert np.isfinite([record.train_loss, record.validation_loss]).all()  # finite weighted CE
    assert 0 <= record.validation_macro_f1 <= 1  # valid macro-F1
    assert any(not torch.equal(a, b) for a, b in zip(before, model.parameters()))  # optimizer stepped
    assert not model.training  # evaluation left the model in eval() mode


def test_clip_after_backward_and_before_step_with_lstm(protocol, monkeypatch) -> None:  # mirrors the clip-order test
    signals, labels = _data(70)  # 70 windows: batches of 64 and 6
    model = _lstm("LSTM-1", protocol)  # real LSTM
    optimizer = make_optimizer(model, protocol)  # shared Adam
    events = []  # order of clip and step calls
    real_clip, real_step = torch.nn.utils.clip_grad_norm_, optimizer.step  # originals to delegate to

    def clip(parameters, max_norm):  # spy on the global L2 clip
        parameters = list(parameters)  # materialize the generator once
        assert all(p.grad is not None for p in parameters) and max_norm == 1.0  # after backward, norm 1.0
        events.append("clip")  # record the call
        return real_clip(parameters, max_norm)  # perform the real clip

    def step(*args, **kwargs):  # spy on the optimizer step
        total = torch.sqrt(sum((p.grad ** 2).sum() for p in model.parameters()))  # global gradient norm
        assert total <= 1.0 + 1e-5 and model.training  # clipped already, train() mode (dropout on)
        events.append("step")  # record the call
        return real_step(*args, **kwargs)  # perform the real step

    monkeypatch.setattr(training.torch.nn.utils, "clip_grad_norm_", clip)  # install clip spy
    monkeypatch.setattr(optimizer, "step", step)  # install step spy
    train_epoch(model, make_loader(model_inputs(signals * 100, "lstm"), labels, protocol,  # large inputs force clipping
                                   train=True), optimizer, class_weights(labels), protocol)  # one training pass
    assert events == ["clip", "step"] * 2  # clip then step, once per batch


def test_lstm_evaluation_is_dataset_wide_weighted_mean(protocol) -> None:  # mirrors the weighted-mean test
    signals, labels = _data(150, seed=3)  # 150 windows: three batches, last partial
    model = _lstm("LSTM-2", protocol)  # real LSTM
    inputs = model_inputs(signals, "lstm")  # LSTM layout
    weights = class_weights(np.repeat(np.arange(11), np.arange(1, 12)))  # unequal class weights
    model.train()  # start in train mode so evaluate() must switch it
    state = {k: v.clone() for k, v in model.state_dict().items()}  # weights before evaluation
    result = evaluate(model, make_loader(inputs, labels, protocol, train=False), weights)  # shared evaluation
    assert not model.training and all(p.grad is None for p in model.parameters())  # eval(), no gradients
    assert all(torch.equal(state[k], v) for k, v in model.state_dict().items())  # weights untouched
    with torch.no_grad():  # independent reference pass
        log_p = torch.log_softmax(model(inputs), dim=1).numpy()  # one full-batch forward in eval()
    w = weights.numpy()[labels]  # per-window weight
    expected = (w * -log_p[np.arange(150), labels]).sum() / w.sum()  # dataset-wide weighted CE
    assert result.loss == pytest.approx(expected, rel=1e-5)  # matches recomputed weighted mean
    np.testing.assert_array_equal(result.predictions, log_p.argmax(axis=1))  # dropout off in eval
    np.testing.assert_array_equal(predict(model, inputs), result.predictions)  # predict() agrees
    again = evaluate(model, make_loader(inputs, labels, protocol, train=False), weights)  # second evaluation
    assert again.loss == result.loss  # evaluation is deterministic (no dropout, no state carried)


def test_nonfinite_lstm_output_is_raised(protocol) -> None:  # mirrors the failure test
    signals, labels = _data(22)  # small synthetic set
    model = _lstm("LSTM-1", protocol)  # real LSTM
    with torch.no_grad():  # corrupt one weight outside autograd
        model.head.weight[0, 0] = float("nan")  # NaN weight makes logits non-finite
    loader = make_loader(model_inputs(signals, "lstm"), labels, protocol, train=True)  # training loader
    with pytest.raises(TrainingError):  # non-finite values must abort, not pass silently
        train_epoch(model, loader, make_optimizer(model, protocol), class_weights(labels), protocol)  # one pass


def _mini_run(protocol, candidate: str):  # tests/test_loss_seed.py pattern, with the LSTM
    record = seed_everything(42)  # seed immediately before construction
    model = make_lstm(candidate, protocol)  # real LSTM
    initial = [p.clone() for p in model.parameters()]  # initialization to compare
    generator = torch.Generator().manual_seed(1)  # fixed private generator for inputs
    x = torch.randn(200, 200, 18, generator=generator)  # 200 windows, LSTM layout
    y = np.arange(200) % 11  # every class present
    loader = make_loader(x, y, protocol, train=True, seed=42)  # seeded shuffle
    loss = train_epoch(model, loader, make_optimizer(model, protocol), class_weights(y),  # one training epoch
                       protocol)  # continued
    return record, initial, loss, [p.detach().clone() for p in model.parameters()]  # results to compare


@pytest.mark.parametrize("candidate", LSTM_CANDIDATES)  # repeatability for every hidden size
def test_lstm_repeatable_and_independent_of_candidate_order(protocol, candidate) -> None:
    other = "LSTM-3" if candidate != "LSTM-3" else "LSTM-1"  # a different candidate to run in between
    record, initial, loss, final = _mini_run(protocol, candidate)  # first run
    _mini_run(protocol, other)  # another candidate in between
    torch.randn(1000)  # unrelated global RNG use
    np.random.rand(1000)  # unrelated NumPy RNG use
    _, initial2, loss2, final2 = _mini_run(protocol, candidate)  # repeat run
    assert loss == loss2  # identical training loss, bit for bit
    assert all(map(torch.equal, initial, initial2))  # identical initialization
    assert all(map(torch.equal, final, final2))  # identical weights after training
    assert record["seed"] == 42 and record["device"] == "cpu"  # determinism record contents
    assert record["torch_threads"] == 1  # the 1-thread convention is in force


def test_real_training_batch_gives_finite_lstm_loss_and_gradients(real_run, protocol) -> None:
    """SPEC 10.3 item 4 for the LSTM. One backward pass, no optimizer step, no fit."""
    from wearsense.normalization import apply_normalizer, fit_normalizer  # real fold scaler

    cohort, folds, _ = real_run  # real preflight output (skips without data)
    train = [w for w in cohort.windows if w.subject_id in folds[0].train_subjects]  # fold 1 training windows
    scaler = fit_normalizer(train, folds[0], protocol)  # training-only scaler
    batch = train[::len(train) // 64][:64]  # 64 windows spread across the training set
    inputs = model_inputs(apply_normalizer(batch, scaler), "lstm")  # normalized LSTM layout
    weights = class_weights(np.array([w.class_id for w in train]))  # training-only class weights
    target = torch.tensor([w.class_id for w in batch])  # true labels of the batch
    for candidate in LSTM_CANDIDATES:  # all three LSTM candidates
        model = _lstm(candidate, protocol)  # seeded real LSTM
        logits = model(inputs)  # raw logits [64, 11]
        assert tuple(logits.shape) == (64, 11) and torch.isfinite(logits).all()  # finite logits
        loss = nn.functional.cross_entropy(logits, target, weight=weights)  # weighted CE on raw logits
        loss.backward()  # one backward pass, no step
        assert torch.isfinite(loss)  # finite loss
        assert all(p.grad is not None and torch.isfinite(p.grad).all()  # every parameter has a finite gradient
                   for p in model.parameters())  # continued
