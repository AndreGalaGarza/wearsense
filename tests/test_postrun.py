"""T33 timing boundaries, supplementary IG and figure code (T-COST-01)."""

from __future__ import annotations

import csv

import pytest
import torch
from torch import nn

from wearsense.attribution import integrated_gradients
from wearsense.efficiency import time_passes
from wearsense.reporting import learning_curves


def test_one_warmup_then_five_timed_passes(protocol) -> None:
    calls, ticks = [], iter(range(100))
    seconds = time_passes(lambda: calls.append(1), protocol, clock=lambda: float(next(ticks)))
    assert len(calls) == 6 and seconds == [1.0] * 5


def test_integrated_gradients_exact_for_a_linear_model() -> None:
    torch.manual_seed(0)
    model = nn.Sequential(nn.Flatten(), nn.Linear(18 * 200, 11))
    x = torch.randn(3, 18, 200)
    targets = torch.tensor([0, 4, 10])
    attributions, error, _ = integrated_gradients(model, x, targets, steps=4)
    weight = model[1].weight[targets].reshape(3, 18, 200)
    torch.testing.assert_close(attributions, (x * weight).detach())
    assert error.abs().max() < 1e-3


def test_learning_curve_figure_from_saved_tables(tmp_path) -> None:
    def write(name, rows):
        with open(tmp_path / name, "w", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)

    write("neural_epochs.csv", [{"fold": 1, "candidate_id": "CNN-1", "epoch": e,
                                 "train_loss": 1 / e, "validation_loss": 2 / e}
                                for e in (1, 2)])
    write("selection.csv", [{"fold": 1, "family": "cnn", "candidate_id": "CNN-1",
                             "selected": "True", "best_epoch": 2}])
    write("training_runs.csv", [{"scientific_status": "NON-SCIENTIFIC"}])
    assert learning_curves(tmp_path, "cnn").stat().st_size > 10_000
