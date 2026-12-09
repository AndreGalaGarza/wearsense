"""SUPPLEMENTARY: Integrated Gradients for the selected CNN of each fold.

Added after the instructor's December 8 preference for direct neural
interpretability. Not part of model selection; run only after the primary run.
Scope (CNN and LSTM IG) approved by both students 2026-12-09; the numerical protocol was approved by both on 2026-12-09 (32 steps, then a 32-versus-64 check; see results/experiment_log.md). This module still implements the CNN only, without the convergence check.

Rule fixed before any primary result exists (no sample picking):
* model: each fold's validation-selected CNN checkpoint;
* samples: EVERY held-out test window of that fold;
* target: the logit of the window's true class;
* baseline: all zeros in normalized space (the training-set channel means);
* 32 midpoint steps on the straight path; completeness error is recorded;
* summary: mean absolute attribution per channel (summed over the 200 time
  steps), per fold and true class. Attribution is not causal importance.

Usage: ``python -m wearsense.attribution --out results``
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import torch
from torch import nn

from wearsense import storage
from wearsense.config import load_protocol
from wearsense.models import make_cnn, model_inputs
from wearsense.normalization import apply_normalizer, load_normalizer, scaler_path
from wearsense.preflight import load_cohort
from wearsense.selection import write_log_csv
from wearsense.splits import class_support, resolve_from_support

STEPS = 32
COLUMNS = ("fold", "test_subject", "class_id", "channel", "mean_abs_attribution",
           "n_windows", "mean_abs_completeness_error", "candidate_id")


def integrated_gradients(model: nn.Module, inputs: torch.Tensor, targets: torch.Tensor,
                         steps: int = STEPS) -> tuple[torch.Tensor, torch.Tensor]:
    """(attributions shaped like inputs, completeness error per sample); baseline 0."""
    model.eval()
    total = torch.zeros_like(inputs)
    rows = torch.arange(len(inputs))
    for step in range(steps):
        point = (inputs * ((step + 0.5) / steps)).requires_grad_(True)
        (gradient,) = torch.autograd.grad(model(point)[rows, targets].sum(), point)
        total += gradient
    attributions = inputs * total / steps
    with torch.no_grad():
        change = model(inputs)[rows, targets] - model(torch.zeros_like(inputs))[rows, targets]
    return attributions, attributions.flatten(1).sum(dim=1) - change


def attribute_run(data_root: Path, out_dir: Path, protocol_path: Path) -> list[dict]:
    out = Path(out_dir)
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    if manifest["status"] != "COMPLETE":
        raise RuntimeError("attribution needs a COMPLETE run")
    run_dir = out / manifest["run_directory"]
    protocol = load_protocol(protocol_path)
    cohort = load_cohort(data_root, protocol)
    folds = resolve_from_support(class_support(cohort.index, protocol), protocol)
    channels = [c["name"] for c in protocol["sensors"]["channels"]]
    torch.set_num_threads(1)
    torch.set_flush_denormal(True)
    rows = []
    for fold in folds:
        unit = json.loads((run_dir / "units" / f"fold{fold.fold}_cnn.json").read_text())
        path = scaler_path(run_dir / "normalization", fold)
        model, _ = storage.load_checkpoint(
            run_dir / unit["model_path"], lambda c: make_cnn(c, protocol), fold,
            storage.file_sha256(path))
        test = [w for w in cohort.windows if w.subject_id == fold.test_subject]
        inputs = model_inputs(apply_normalizer(test, load_normalizer(path, fold)), "cnn")
        labels = torch.tensor([w.class_id for w in test])
        parts = [integrated_gradients(model, x, y)
                 for x, y in zip(inputs.split(64), labels.split(64))]
        values = torch.cat([p[0] for p in parts]).abs().sum(dim=2).numpy()  # [N, 18]
        errors = torch.cat([p[1] for p in parts]).abs().numpy()
        for class_id in sorted(set(labels.tolist())):
            keep = labels.numpy() == class_id
            for index, name in enumerate(channels):
                rows.append({
                    "fold": fold.fold, "test_subject": fold.test_subject,
                    "class_id": class_id, "channel": name,
                    "mean_abs_attribution": float(np.mean(values[keep, index])),
                    "n_windows": int(keep.sum()),
                    "mean_abs_completeness_error": float(errors[keep].mean()),
                    "candidate_id": unit["selected"]})
    write_log_csv(out / "interpretability" / "cnn_integrated_gradients.csv", COLUMNS, rows)
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m wearsense.attribution")
    parser.add_argument("--data-root", type=Path, default=Path("data/PAMAP2_Dataset"))
    parser.add_argument("--out", type=Path, default=Path("results"))
    parser.add_argument("--protocol", type=Path, default=Path("configs/protocol.json"))
    args = parser.parse_args(argv)
    rows = attribute_run(args.data_root, args.out, args.protocol)
    print(f"wrote {len(rows)} rows -> {args.out / 'interpretability'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
