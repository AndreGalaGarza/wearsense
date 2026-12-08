"""Neural model factories. Shared file: coordinate edits.

Owners (PLAN.md): the CNN section is T18 (Member 1). Member 2 adds the LSTM
(T19) as ``make_lstm(candidate_id, protocol)`` in its own section below.
The random-forest factory is ``wearsense.rf.make_rf``.

Every neural model returns raw logits ``[B, 11]`` (no softmax).
"""

from __future__ import annotations

import torch
from torch import nn

from wearsense.config import Protocol


def model_inputs(signals, family: str) -> torch.Tensor:
    """Normalized ``[N, 200, 18]`` windows -> the family's float32 layout (SPEC 6.6).

    ``cnn`` gets ``[N, 18, 200]``; ``lstm`` keeps ``[N, 200, 18]``.
    """
    tensor = torch.as_tensor(signals, dtype=torch.float32)
    if tensor.ndim != 3 or tensor.shape[1:] != (200, 18):
        raise ValueError(f"expected [N, 200, 18], got {tuple(tensor.shape)}")
    if family == "cnn":
        return tensor.transpose(1, 2).contiguous()
    if family == "lstm":
        return tensor
    raise ValueError(f"unknown neural family {family!r}")


# --- CNN (T18, Member 1) -----------------------------------------------------

def _block(inputs: int, outputs: int, cnn) -> nn.Sequential:
    return nn.Sequential(
        nn.Conv1d(inputs, outputs, kernel_size=cnn["kernel_size"],
                  stride=cnn["conv_stride"], padding=cnn["padding"]),
        nn.BatchNorm1d(outputs),
        nn.ReLU(),
        nn.MaxPool1d(cnn["pool_size"]))


class SensorCNN(nn.Module):
    """Two conv blocks, global average pool, dropout, linear head."""

    def __init__(self, filters: tuple[int, int], cnn, n_outputs: int) -> None:
        super().__init__()
        first, second = filters
        self.block1 = _block(cnn["input_shape"][0], first, cnn)
        self.block2 = _block(first, second, cnn)
        self.pool = nn.AdaptiveAvgPool1d(cnn["global_pool_output_length"])
        self.dropout = nn.Dropout(cnn["dropout"])
        self.head = nn.Linear(second, n_outputs)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        if x.ndim != 3 or x.shape[1:] != (18, 200):
            raise ValueError(f"CNN expects [B, 18, 200], got {tuple(x.shape)}")
        features = self.pool(self.block2(self.block1(x))).flatten(1)
        return self.head(self.dropout(features))


def make_cnn(candidate_id: str, protocol: Protocol) -> SensorCNN:
    """A freshly initialized CNN-1/2/3. Seed first (``training.seed_everything``)."""
    cnn = protocol["models"]["cnn"]
    filters = {c["id"]: c["filters"] for c in cnn["candidates"]}
    if candidate_id not in filters:
        raise ValueError(f"unknown CNN candidate {candidate_id!r}")
    return SensorCNN(tuple(filters[candidate_id]), cnn, protocol["models"]["n_outputs"])


# --- LSTM (T19, Member 2) ----------------------------------------------------
#
# Tensor contract (SPEC 6.6, SPEC 8 "LSTM", REQ-018):
#   input   float32 [B, 200, 18]   one normalized window per row, time first (batch_first)
#   LSTM    one forward-only layer with hidden size h in {32, 64, 128}
#   h_n[-1] float32 [B, h]         final hidden state of each window (after step 200)
#   output  float32 [B, 11]        raw logits, no softmax (the loss applies it)
# Every forward call starts from a zero hidden/cell state, so nothing is carried
# between windows, batches or subjects. Dropout is the separate head
# ``nn.Dropout``: ``nn.LSTM(dropout=...)`` does nothing when there is one layer.


class SensorLSTM(nn.Module):  # the LSTM model; subclassing nn.Module lets PyTorch track its weights
    """One unidirectional LSTM layer, final hidden state, dropout, linear head."""

    def __init__(self, hidden_size: int, lstm, n_outputs: int) -> None:  # build the layers; `lstm` is the protocol's "lstm" settings block
        super().__init__()  # run nn.Module's own setup so the layers below are registered as parameters
        self.input_shape = tuple(lstm["input_shape"])  # expected per-window shape (200, 18) from the protocol, kept for the input check in forward
        self.lstm = nn.LSTM(  # the recurrent layer that reads each window one time step at a time
            input_size=lstm["input_size"],  # 18 sensor channels enter at every time step
            hidden_size=hidden_size,  # size of the hidden state: 32, 64 or 128 depending on the candidate
            num_layers=lstm["num_layers"],  # 1: a single LSTM layer, no stacking
            batch_first=lstm["batch_first"],  # True: input is [batch, time, channels], i.e. [B, 200, 18]
            bidirectional=lstm["bidirectional"])  # False: reads forward in time only
        self.dropout = nn.Dropout(lstm["dropout"])  # explicit head dropout, p = 0.3; active only in train() mode
        self.head = nn.Linear(hidden_size, n_outputs)  # maps the h-dimensional final hidden state to 11 class logits

    def forward(self, x: torch.Tensor) -> torch.Tensor:  # x: a batch of windows, float32 [B, 200, 18]
        if x.ndim != 3 or tuple(x.shape[1:]) != self.input_shape:  # reject anything that is not [B, 200, 18] (e.g. the CNN's [B, 18, 200] layout)
            raise ValueError(f"LSTM expects [B, 200, 18], got {tuple(x.shape)}")  # fail loudly rather than silently reading channels as time
        _, (h_n, _) = self.lstm(x)  # no initial state is passed, so PyTorch starts every window from zeros; h_n is [1, B, h], one final hidden state per window
        return self.head(self.dropout(h_n[-1]))  # h_n[-1] picks the (only) layer's final state [B, h], then dropout, then linear head -> raw logits [B, 11]


def make_lstm(candidate_id: str, protocol: Protocol) -> SensorLSTM:  # factory for "LSTM-1", "LSTM-2" or "LSTM-3"
    """A freshly initialized LSTM-1/2/3. Seed first (``training.seed_everything``)."""
    lstm = protocol["models"]["lstm"]  # the validated LSTM settings from configs/protocol.json
    approved = (lstm["num_layers"] == 1  # SPEC/D16: exactly one recurrent layer
                and lstm["batch_first"] is True  # input layout must be [B, 200, 18]
                and lstm["bidirectional"] is False  # forward-only; bidirectional is out of scope
                and lstm["representation"] == "final_hidden_state"  # classify from the last hidden state, not pooled outputs
                and lstm["reset_state_between_windows"] is True)  # windows are independent; state is never carried over
    if not approved:  # any other setting would be an unapproved architecture
        raise ValueError("protocol LSTM settings differ from the approved "  # refuse to build it instead of
                         "single-layer, forward-only, final-hidden-state design")  # quietly training a different model
    sizes = {c["id"]: c["hidden_size"] for c in lstm["candidates"]}  # map candidate id -> hidden size: LSTM-1 32, LSTM-2 64, LSTM-3 128
    if candidate_id not in sizes:  # only the three approved candidates exist
        raise ValueError(f"unknown LSTM candidate {candidate_id!r}")  # e.g. "LSTM-4" is rejected
    return SensorLSTM(sizes[candidate_id], lstm, protocol["models"]["n_outputs"])  # new, untrained model with 11 outputs
