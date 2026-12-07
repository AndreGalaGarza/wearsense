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
# Intentionally empty: owned by Member 2.
