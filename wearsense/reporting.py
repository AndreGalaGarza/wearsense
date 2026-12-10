"""T34 (part): figures drawn only from saved run files. No fitting.

Learning curves of each fold's selected CNN and LSTM, and the efficiency
overview. Performance, confusion and importance figures wait for the T30-T32
tables (Member 2).

Usage: ``python -m wearsense.reporting --out results``
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

from matplotlib.figure import Figure


def _rows(path: Path) -> list[dict[str, str]]:
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _label(rows: list[dict[str, str]]) -> str:
    synthetic = any(r.get("scientific_status") == "NON-SCIENTIFIC" for r in rows)
    return " (NON-SCIENTIFIC synthetic)" if synthetic else ""


def learning_curves(out_dir: Path, family: str) -> Path:
    out = Path(out_dir)
    epochs = _rows(out / "neural_epochs.csv")
    selection = _rows(out / "selection.csv")
    chosen = {int(r["fold"]): r for r in selection
              if r["family"] == family and r["selected"] == "True"}
    figure = Figure(figsize=(14, 6.5), layout="constrained")
    axes = figure.subplots(2, 4, sharex=True, sharey=True).ravel()
    for axis, fold in zip(axes, range(1, 9)):
        axis.set_title(f"Fold {fold}")
        if fold not in chosen:
            axis.set_title(f"Fold {fold}: not available")
            continue
        candidate = chosen[fold]["candidate_id"]
        history = [r for r in epochs
                   if int(r["fold"]) == fold and r["candidate_id"] == candidate]
        x = [int(r["epoch"]) for r in history]
        axis.plot(x, [float(r["train_loss"]) for r in history], color="#0072B2",
                  label="Training")
        axis.plot(x, [float(r["validation_loss"]) for r in history], color="#D55E00",
                  linestyle="--", label="Validation")
        axis.axvline(int(chosen[fold]["best_epoch"]), color="0.5", linewidth=1,
                     linestyle=":", label="Kept epoch")
        axis.set_title(f"Fold {fold}: {candidate}")
    for axis in axes[4:]:
        axis.set_xlabel("Epoch")
    for axis in axes[::4]:
        axis.set_ylabel("Weighted cross-entropy")
    axes[0].legend(frameon=False)
    figure.suptitle(f"Selected {family.upper()}: training and validation loss"
                    + _label(_rows(out / "training_runs.csv")))
    target = out / "plots" / f"loss_curves_{family}.png"
    target.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(target, dpi=200)
    return target


def validation_f1_curves(out_dir: Path, family: str) -> Path:
    """Validation macro-F1 per epoch of each fold's selected network (SPEC: loss AND F1 curves)."""
    out = Path(out_dir)
    epochs = _rows(out / "neural_epochs.csv")
    chosen = {int(r["fold"]): r for r in _rows(out / "selection.csv")
              if r["family"] == family and r["selected"] == "True"}
    figure = Figure(figsize=(14, 6.5), layout="constrained")
    axes = figure.subplots(2, 4, sharex=True, sharey=True).ravel()
    for axis, fold in zip(axes, range(1, 9)):
        if fold not in chosen:
            axis.set_title(f"Fold {fold}: not available")
            continue
        candidate = chosen[fold]["candidate_id"]
        history = [r for r in epochs if int(r["fold"]) == fold and r["candidate_id"] == candidate]
        axis.plot([int(r["epoch"]) for r in history],
                  [float(r["validation_macro_f1"]) for r in history], color="#009E73")
        axis.axvline(int(chosen[fold]["best_epoch"]), color="0.5", linewidth=1, linestyle=":",
                     label="Kept epoch")
        axis.set_title(f"Fold {fold}: {candidate}")
        axis.set_ylim(0, 1)
    for axis in axes[4:]:
        axis.set_xlabel("Epoch")
    for axis in axes[::4]:
        axis.set_ylabel("Validation macro-F1")
    axes[0].legend(frameon=False)
    figure.suptitle(f"Selected {family.upper()}: validation macro-F1 (validation subject only)"
                    + _label(_rows(out / "training_runs.csv")))
    target = out / "plots" / f"validation_f1_curves_{family}.png"
    figure.savefig(target, dpi=200)
    return target


def ig_heatmaps(out_dir: Path) -> Path:
    """Channel x true-class heatmaps of Integrated Gradients, one panel per network.

    Per fold and class the 18 mean-|attribution| values are divided by their sum (so each
    column is a share of that class's total and the two networks' logit scales do not
    matter), then averaged over the folds whose test subject has that class. Exploratory,
    noncausal; not comparable with RF permutation importance. Same ordering and colour scale.
    """
    import numpy as np
    out = Path(out_dir)
    figure = Figure(figsize=(13, 6.5), layout="constrained")
    axes = figure.subplots(1, 2)
    image = None
    for axis, family in zip(axes, ("cnn", "lstm")):
        table = out / "interpretability" / f"{family}_integrated_gradients.csv"
        if not table.is_file():  # never draw missing attributions as zeros
            axis.set_xticks([])
            axis.set_yticks([])
            axis.set_title(f"{family.upper()}: not shown")
            axis.text(0.5, 0.5, "Numerical convergence not achieved\n(32-512 steps)\n"
                      "Not interpreted; see\nlstm_ig_convergence_diagnostics.json",
                      ha="center", va="center", transform=axis.transAxes)
            continue
        rows = _rows(table)
        channels = list(dict.fromkeys(r["channel"] for r in rows))
        grid = np.zeros((len(channels), 11))
        for class_id in range(11):
            shares = []
            for fold in sorted({int(r["fold"]) for r in rows}):
                part = {r["channel"]: float(r["mean_abs_attribution"]) for r in rows
                        if int(r["fold"]) == fold and int(r["class_id"]) == class_id}
                if part:
                    total = sum(part.values())
                    shares.append([part[c] / total for c in channels])
            grid[:, class_id] = np.mean(shares, axis=0)
        image = axis.imshow(grid, aspect="auto", cmap="viridis", vmin=0, vmax=0.25)
        axis.set_xticks(range(11), [str(i) for i in range(11)])
        axis.set_xlabel("True class (0-10, SPEC order)")
        axis.set_title(f"{family.upper()}: mean share of |attribution|")
        axis.set_yticks(range(len(channels)), channels)
    figure.colorbar(image, ax=axes[0], label="Share of class total (mean over folds)")
    figure.suptitle("Integrated Gradients (exploratory, noncausal): selected networks, "
                    "all held-out windows")
    target = out / "plots" / "integrated_gradients_heatmaps.png"
    target.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(target, dpi=200)
    return target


def efficiency_figure(out_dir: Path) -> Path:
    out = Path(out_dir)
    rows = _rows(out / "efficiency" / "efficiency.csv")
    families = ("rf", "cnn", "lstm")
    panels = (("search_fit_seconds", "Three-configuration fit time (s)"),
              ("median_ms_per_window", "CPU inference (ms per window)"),
              ("size_mb", "Saved model size (MB)"))
    figure = Figure(figsize=(12, 3.8), layout="constrained")
    for axis, (column, title) in zip(figure.subplots(1, 3), panels):
        for position, family in enumerate(families):
            values = [float(r[column]) for r in rows if r["family"] == family]
            axis.scatter([position] * len(values), values, color="#0072B2", alpha=0.7)
        axis.set_xticks(range(3), [f.upper() for f in families])
        axis.set_title(title)
        axis.set_ylim(bottom=0)
    figure.suptitle("Cost per fold (each point is one held-out subject)" + _label(rows))
    target = out / "plots" / "efficiency.png"
    target.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(target, dpi=200)
    return target


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m wearsense.reporting")
    parser.add_argument("--out", type=Path, default=Path("results"))
    args = parser.parse_args(argv)
    written = [learning_curves(args.out, family) for family in ("cnn", "lstm")]
    written += [validation_f1_curves(args.out, family) for family in ("cnn", "lstm")]
    if (args.out / "interpretability" / "cnn_integrated_gradients.csv").is_file():
        written.append(ig_heatmaps(args.out))
    if (args.out / "efficiency" / "efficiency.csv").is_file():
        written.append(efficiency_figure(args.out))
    print(*written, sep="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
