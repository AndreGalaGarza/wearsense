"""Shared neural-network training code. Shared file: coordinate edits.

T20 (class weights, seeding) and T21 (one optimization loop for CNN and LSTM).
Early stopping, strict-best checkpoint choice, candidate selection and fit logs
are T22 (Member 2) and are deliberately NOT here: nothing in this module decides
when to stop or which epoch or configuration wins. No function takes test data
for training.

Seeding point (REQ-021, pending Member 2 review): for every fold and candidate
call :func:`seed_everything` immediately BEFORE constructing the model, then
build the loaders with :func:`make_loader` and the same seed. Results then do not
depend on the order in which candidates are fitted.
"""

from __future__ import annotations

import logging
import math
import platform
import random
import time
from dataclasses import dataclass

import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

from wearsense.config import Protocol
from wearsense.evaluation import N_CLASSES, macro_f1

# Per-epoch CSV schema (REQ-029). The last two columns are filled by T22.
EPOCH_COLUMNS = ("fold", "family", "candidate_id", "epoch", "train_loss",
                 "validation_loss", "validation_macro_f1", "seconds",
                 "checkpoint_saved", "stop_reason")


LOGGER = logging.getLogger(__name__)
NEURAL_THREADS = 1  # determinism convention, see seed_everything


class TrainingError(RuntimeError):
    """Invalid inputs or a nonfinite loss, logit or gradient."""


# --- T20 ----------------------------------------------------------------------

def class_weights(train_labels) -> torch.Tensor:
    """``N_train / (11 * n_c)`` from training labels only; float32 [11]."""
    labels = np.asarray(train_labels)
    if (labels.ndim != 1 or not len(labels) or not np.issubdtype(labels.dtype, np.integer)
            or labels.min() < 0 or labels.max() >= N_CLASSES):
        raise TrainingError("training labels must be integers in 0..10")
    counts = np.bincount(labels, minlength=N_CLASSES)
    if (counts == 0).any():
        raise TrainingError(
            f"training classes missing: {np.flatnonzero(counts == 0).tolist()}")
    return torch.tensor(len(labels) / (N_CLASSES * counts), dtype=torch.float32)


def seed_everything(seed: int) -> dict[str, object]:
    """Seed Python, NumPy and PyTorch; return the determinism record for the fit.

    Also sets PyTorch to one CPU thread. With two threads the oneDNN convolution
    backward gave different weights on identical seeded runs (observed
    2026-12-07, torch 2.15.0+cpu); one thread gave identical runs.

    It also flushes denormal floats (magnitude below about 1.2e-38) to zero.
    Without this, LSTM training on this CPU was about 15 times slower
    (observed 2026-12-08, random data).
    """
    torch.set_num_threads(NEURAL_THREADS)
    flush = torch.set_flush_denormal(True)
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    # warn_only: an operation without a deterministic kernel warns, never silently.
    torch.use_deterministic_algorithms(True, warn_only=True)
    return {"seed": seed, "device": "cpu", "deterministic_algorithms": "warn_only",
            "torch_threads": torch.get_num_threads(), "flush_denormal": bool(flush),
            "torch": torch.__version__,
            "numpy": np.__version__, "python": platform.python_version(),
            "machine": platform.machine()}


# --- T21 ----------------------------------------------------------------------

def make_loader(inputs: torch.Tensor, labels, protocol: Protocol, *, train: bool,
                seed: int | None = None) -> DataLoader:
    """Batch 64, final partial batch kept. Training shuffles with a seeded generator."""
    settings = protocol["training"]["nn"]
    targets = torch.as_tensor(np.asarray(labels), dtype=torch.int64)
    if inputs.dtype != torch.float32 or inputs.ndim != 3 or len(inputs) != len(targets) \
            or not len(targets) or not torch.isfinite(inputs).all():
        raise TrainingError("expected finite float32 [N, ., .] inputs with N labels")
    generator = None
    if train:
        generator = torch.Generator()
        generator.manual_seed(protocol["reproducibility"]["seed"] if seed is None else seed)
    return DataLoader(TensorDataset(inputs, targets), batch_size=settings["batch_size"],
                      shuffle=train, generator=generator, drop_last=False,
                      num_workers=settings["dataloader_num_workers"])


def make_optimizer(model: nn.Module, protocol: Protocol) -> torch.optim.Adam:
    settings = protocol["training"]["nn"]
    return torch.optim.Adam(model.parameters(), lr=settings["learning_rate"],
                            weight_decay=settings["weight_decay"])


def _weighted_sum(model: nn.Module, x: torch.Tensor, y: torch.Tensor,
                  weights: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    """(sum of w_y * CE, sum of w_y, logits) for one batch."""
    logits = model(x)
    if logits.shape != (len(y), N_CLASSES) or not torch.isfinite(logits).all():
        raise TrainingError("model must return finite logits [B, 11]")
    total = nn.functional.cross_entropy(logits, y, weight=weights, reduction="sum")
    if not torch.isfinite(total):
        raise TrainingError("nonfinite loss")
    return total, weights[y].sum(), logits


def train_epoch(model: nn.Module, loader: DataLoader, optimizer: torch.optim.Optimizer,
                weights: torch.Tensor, protocol: Protocol) -> float:
    """One pass: weighted CE, backward, global L2 clip, step.

    The batch objective is PyTorch's weighted mean. The returned value is the
    epoch-wide sum(w_y CE) / sum(w_y), measured as each batch was seen.
    """
    clip = protocol["training"]["nn"]["grad_clip_global_l2_norm"]
    model.train()
    numerator = denominator = 0.0
    for x, y in loader:
        optimizer.zero_grad()
        total, weight, _ = _weighted_sum(model, x, y, weights)
        (total / weight).backward()
        norm = torch.nn.utils.clip_grad_norm_(model.parameters(), clip)
        if not torch.isfinite(norm):
            raise TrainingError("nonfinite gradient")
        optimizer.step()
        numerator += total.item()
        denominator += weight.item()
    return numerator / denominator


@dataclass(frozen=True)
class Evaluation:
    loss: float                 # weighted CE with the TRAINING weights
    macro_f1: float             # unweighted, fixed 11 classes
    predictions: np.ndarray     # int64 [N], loader order


def predict(model: nn.Module, inputs: torch.Tensor, batch_size: int = 64) -> np.ndarray:
    """Class IDs in input order, in eval mode without gradients. No labels needed."""
    model.eval()
    with torch.no_grad():
        outputs = [model(batch) for batch in inputs.split(batch_size)]
    logits = torch.cat(outputs)
    if not torch.isfinite(logits).all():
        raise TrainingError("nonfinite logits")
    return logits.argmax(dim=1).numpy()


def evaluate(model: nn.Module, loader: DataLoader, weights: torch.Tensor) -> Evaluation:
    """Validation pass in eval mode under ``no_grad``; loader must not shuffle."""
    if not isinstance(loader.sampler, torch.utils.data.SequentialSampler):
        raise TrainingError("evaluation loader must not shuffle")
    model.eval()
    numerator = denominator = 0.0
    predictions, targets = [], []
    with torch.no_grad():
        for x, y in loader:
            total, weight, logits = _weighted_sum(model, x, y, weights)
            numerator += total.item()
            denominator += weight.item()
            predictions.append(logits.argmax(dim=1))
            targets.append(y)
    predicted = torch.cat(predictions).numpy()
    return Evaluation(numerator / denominator,
                      macro_f1(torch.cat(targets).numpy(), predicted), predicted)


@dataclass(frozen=True)
class EpochRecord:
    epoch: int
    train_loss: float
    validation_loss: float
    validation_macro_f1: float
    seconds: float


def run_epoch(epoch: int, model: nn.Module, train_loader: DataLoader,
              validation_loader: DataLoader, optimizer: torch.optim.Optimizer,
              weights: torch.Tensor, protocol: Protocol) -> EpochRecord:
    """Train once, then score all validation windows. T22 calls this per epoch."""
    if not 1 <= epoch <= protocol["training"]["nn"]["max_epochs"]:
        raise TrainingError(f"epoch {epoch} is outside 1..max_epochs")
    started = time.perf_counter()
    train_loss = train_epoch(model, train_loader, optimizer, weights, protocol)
    result = evaluate(model, validation_loader, weights)
    record = EpochRecord(epoch, train_loss, result.loss, result.macro_f1,
                         time.perf_counter() - started)
    if not all(map(math.isfinite, (record.train_loss, record.validation_loss))):
        raise TrainingError("nonfinite epoch loss")
    LOGGER.info("epoch %d train_loss %.4f val_loss %.4f val_f1 %.4f %.1fs", epoch,
                record.train_loss, record.validation_loss, record.validation_macro_f1,
                record.seconds)
    return record
