"""T19 exact LSTM variants (T-MODEL-02, REQ-018). Synthetic tensors only; no data needed."""

from __future__ import annotations  # allow modern type-hint syntax on Python 3.11

import numpy as np  # builds the numpy input used for the model_inputs integration check
import pytest  # test runner: parametrize, raises
import torch  # tensors, seeding, no_grad
from torch import nn  # module classes used in isinstance checks and the loss

from wearsense.models import make_lstm, model_inputs  # the T19 factory under test and the shared layout helper

HIDDEN = {"LSTM-1": 32, "LSTM-2": 64, "LSTM-3": 128}  # SPEC 8: approved candidate -> hidden size, written out independently of the protocol


def _windows(batch: int, seed: int = 0) -> torch.Tensor:  # a reproducible batch of fake normalized windows
    generator = torch.Generator().manual_seed(seed)  # private generator, so tests do not disturb the global RNG
    return torch.randn(batch, 200, 18, generator=generator)  # float32 [B, 200, 18], the LSTM input layout


def test_candidates_match_spec(protocol) -> None:  # the protocol lists exactly the three approved candidates
    candidates = protocol["models"]["lstm"]["candidates"]  # candidate entries from configs/protocol.json
    assert {c["id"]: c["hidden_size"] for c in candidates} == HIDDEN  # same ids and hidden sizes as SPEC 8
    assert list(protocol["selection"]["config_tie_order"]["lstm"]) == list(HIDDEN)  # tie order 32 -> 64 -> 128 (simplest first)


@pytest.mark.parametrize("candidate", list(HIDDEN))  # run once per candidate: LSTM-1, LSTM-2, LSTM-3
def test_shapes_layers_and_gradients(protocol, candidate) -> None:  # architecture, output shape and backward pass
    torch.manual_seed(0)  # fixed initialization so the test is repeatable
    model = make_lstm(candidate, protocol)  # fresh, untrained model
    h = HIDDEN[candidate]  # expected hidden size for this candidate
    recurrent = [m for m in model.modules() if isinstance(m, nn.LSTM)]  # every LSTM module inside the model
    assert len(recurrent) == 1 and recurrent[0] is model.lstm  # exactly one recurrent module: no hidden second path
    lstm = model.lstm  # the recurrent layer, for attribute checks
    assert (lstm.input_size, lstm.hidden_size, lstm.num_layers) == (18, h, 1)  # 18 channels in, h hidden units, one layer
    assert lstm.batch_first is True and lstm.bidirectional is False  # [B, T, C] layout, forward in time only
    assert lstm.dropout == 0  # built-in LSTM dropout unused (it has no effect with one layer anyway)
    assert isinstance(model.dropout, nn.Dropout) and model.dropout.p == 0.3  # the explicit head dropout exists with p = 0.3
    assert (model.head.in_features, model.head.out_features) == (h, 11)  # head maps the final hidden state to 11 classes
    assert not any(isinstance(m, (nn.Softmax, nn.LogSoftmax, nn.Conv1d)) for m in model.modules())  # no softmax in the model, no CNN parts
    # Independent parameter count: four gates, each with input weights (18*h), recurrent
    # weights (h*h) and two bias vectors (2*h); then the linear head (h*11 + 11).
    expected = 4 * (18 * h + h * h + 2 * h) + (h * 11 + 11)  # e.g. LSTM-1: 4*(576+1024+64) + 363 = 7019
    assert sum(p.numel() for p in model.parameters()) == expected  # nothing extra or missing
    x = _windows(4)  # four fake windows
    logits = model(x)  # forward pass in the default train() mode
    assert logits.shape == (4, 11) and logits.dtype == torch.float32  # raw logits [B, 11], float32
    assert not torch.allclose(logits.sum(1), torch.ones(4))  # rows do not sum to 1: raw logits, not softmax probabilities
    loss = nn.functional.cross_entropy(logits, torch.tensor([0, 3, 7, 10]),  # weighted cross-entropy on the raw logits,
                                       weight=torch.linspace(0.5, 1.5, 11))  # with unequal class weights like training uses
    loss.backward()  # backpropagate through the head and all 200 LSTM steps
    assert all(p.grad is not None and torch.isfinite(p.grad).all()  # every parameter received a finite gradient
               for p in model.parameters())  # (input, recurrent, bias and head weights)


def test_final_hidden_state_matches_manual_recurrence(protocol) -> None:  # independent check of what the model computes
    torch.manual_seed(1)  # fixed weights
    model = make_lstm("LSTM-1", protocol).eval()  # eval(): dropout off, so the output is deterministic
    x = _windows(3, seed=2)  # three windows
    lstm = model.lstm  # access the learned weights for the hand computation
    w_ih, w_hh = lstm.weight_ih_l0, lstm.weight_hh_l0  # input->gates [4h, 18] and hidden->gates [4h, h]
    bias = lstm.bias_ih_l0 + lstm.bias_hh_l0  # PyTorch adds both bias vectors
    h = torch.zeros(3, 32)  # hidden state starts at zero for every window
    c = torch.zeros(3, 32)  # cell state starts at zero for every window
    with torch.no_grad():  # no gradients needed for the reference
        for t in range(200):  # step through all 200 samples of each window
            gates = x[:, t] @ w_ih.T + h @ w_hh.T + bias  # all four gate pre-activations at once [3, 4h]
            i, f, g, o = gates.chunk(4, dim=1)  # PyTorch gate order: input, forget, cell candidate, output
            c = torch.sigmoid(f) * c + torch.sigmoid(i) * torch.tanh(g)  # update the cell state
            h = torch.sigmoid(o) * torch.tanh(c)  # new hidden state
        sequence, (h_n, _) = lstm(x)  # the library's result for the same windows
        torch.testing.assert_close(h_n[-1], h, rtol=1e-4, atol=1e-5)  # library final state equals the hand recurrence
        torch.testing.assert_close(h_n[-1], sequence[:, -1])  # final hidden state is the output at the last time step (200)
        torch.testing.assert_close(model(x), model.head(h), rtol=1e-4, atol=1e-5)  # model output = head(final hidden state) in eval mode


def test_no_state_carried_between_windows_or_batches(protocol) -> None:  # windows are independent (REQ-018 state reset)
    torch.manual_seed(0)  # fixed weights
    model = make_lstm("LSTM-2", protocol).eval()  # eval(): dropout off, outputs comparable across calls
    first, second = _windows(5, seed=3), _windows(5, seed=4)  # two different batches (e.g. different subjects)
    with torch.no_grad():  # inference only
        alone = model(second)  # second batch on a model that has seen nothing else
        model(first)  # process another batch in between
        after = model(second)  # second batch again, after the other batch
        assert torch.equal(alone, after)  # bit-identical: nothing left over from the earlier batch
        single = model(second[2:3])  # one window on its own
        torch.testing.assert_close(single, alone[2:3])  # same result as inside its batch: no mixing with batch companions
        reordered = model(second.flip(0))  # same windows in reverse order
        torch.testing.assert_close(reordered.flip(0), alone)  # each window's output does not depend on position or neighbours
        changed = second.clone()  # copy, so the original batch is untouched
        changed[0] += 5.0  # alter only the first window
        torch.testing.assert_close(model(changed)[1:], alone[1:])  # other windows' outputs are unchanged


def test_head_dropout_is_active_only_in_training(protocol) -> None:  # the explicit head dropout really acts on the hidden state
    torch.manual_seed(0)  # fixed weights and dropout masks
    model = make_lstm("LSTM-3", protocol)  # largest candidate, 128 hidden units
    seen = []  # records what goes into and out of the dropout layer
    model.dropout.register_forward_hook(lambda _m, inputs, output: seen.append((inputs[0], output)))  # spy on the dropout layer
    x = _windows(16, seed=5)  # 16 windows -> 16*128 = 2048 hidden values
    with torch.no_grad():  # no gradients needed
        model.train()  # training mode: dropout on
        a, b = model(x), model(x)  # two passes on the same input
        hidden, dropped = seen[-1]  # dropout input (final hidden states) and output for the last pass
        assert hidden.shape == (16, 128)  # dropout acts on the final hidden state [B, h]
        zeroed = dropped == 0  # positions dropout set to zero
        assert 0.2 < zeroed.float().mean() < 0.4  # about 30% dropped (p = 0.3; 2048 values make 0.2-0.4 near certain)
        torch.testing.assert_close(dropped[~zeroed], hidden[~zeroed] / 0.7)  # survivors scaled by 1/(1-p)
        assert not torch.equal(a, b)  # different random masks -> different logits
        model.eval()  # evaluation mode: dropout off
        c, d = model(x), model(x)  # two passes again
        hidden, dropped = seen[-1]  # dropout input and output in eval mode
        assert torch.equal(dropped, hidden)  # dropout passes values through unchanged
        assert torch.equal(c, d)  # deterministic logits


def test_input_layout_and_rejections(protocol) -> None:  # interface with the shared pipeline and refusal of wrong inputs
    signals = np.arange(2 * 200 * 18, dtype=np.float32).reshape(2, 200, 18)  # numpy windows as the pipeline stores them
    model = make_lstm("LSTM-1", protocol).eval()  # any candidate will do
    inputs = model_inputs(signals, "lstm")  # the shared helper's LSTM layout
    assert inputs.shape == (2, 200, 18) and inputs.dtype == torch.float32  # kept as [N, 200, 18] float32
    with torch.no_grad():  # inference only
        assert model(inputs).shape == (2, 11)  # pipeline layout goes straight into the model
    for bad in (torch.zeros(2, 18, 200), torch.zeros(200, 18), torch.zeros(2, 199, 18)):  # CNN layout, missing batch axis, short window
        with pytest.raises(ValueError):  # each must be refused, not silently processed
            model(bad)  # forward with the wrong shape
    with pytest.raises(ValueError):  # a candidate outside the approved grid
        make_lstm("LSTM-4", protocol)  # is refused


@pytest.mark.parametrize("key, value", [  # each line is one unapproved change to the LSTM settings
    ("num_layers", 2),  # stacked LSTM
    ("bidirectional", True),  # bidirectional LSTM
    ("batch_first", False),  # [T, B, C] layout
    ("representation", "mean_pool"),  # classifying from something other than the final hidden state
    ("reset_state_between_windows", False),  # carrying state across windows
])
def test_unapproved_settings_are_refused(protocol, key, value) -> None:  # factory refuses anything but the approved design
    changed = protocol.to_dict()  # editable copy; the real protocol stays read-only and unchanged
    changed["models"]["lstm"][key] = value  # apply the one unapproved change
    with pytest.raises(ValueError, match="approved"):  # must fail with the approved-design message
        make_lstm("LSTM-1", changed)  # building from the altered settings
