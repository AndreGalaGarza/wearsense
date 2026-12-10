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


MODEL_COLORS = {"rf": "#0072B2", "cnn": "#D55E00", "lstm": "#009E73"}  # colour-blind-safe, fixed per model
MODEL_NAMES = {"rf": "RF", "cnn": "CNN", "lstm": "LSTM"}
FAMILIES = ("rf", "cnn", "lstm")


def _save(figure: Figure, out: Path, name: str) -> Path:
    target = Path(out) / "plots" / name
    target.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(target, dpi=200)
    return target


def _metrics(out: Path, name: str) -> list[dict[str, str]]:
    return _rows(Path(out) / "metrics" / name)


def performance_figure(out_dir: Path) -> Path:
    """Pooled fixed-11 macro-F1 per model (bars) with the eight per-participant scores overlaid.

    Bar height = pooled out-of-fold fixed-11 macro-F1 (the primary score, pooled.csv). Dots =
    supported-class macro-F1 of each held-out participant (by_subject.csv); they show spread
    across people and are NOT the bar's components. No confidence interval was computed.
    """
    out = Path(out_dir)
    pooled = {r["model"]: r for r in _metrics(out, "pooled.csv")}
    subject = _metrics(out, "by_subject.csv")
    n_windows = int(pooled["rf"]["n_windows"])
    figure = Figure(figsize=(6.6, 4.6), layout="constrained")
    axis = figure.subplots()
    for position, family in enumerate(FAMILIES):
        value = float(pooled[family]["macro_f1_fixed11"])
        axis.bar(position, value, color=MODEL_COLORS[family], alpha=0.85, width=0.6)
        axis.text(position, 0.02, f"{value:.3f}", ha="center", va="bottom", fontsize=11, fontweight="bold",
                  color="white")
        dots = [float(r["macro_f1_supported"]) for r in subject if r["model"] == family]
        axis.scatter([position] * len(dots), dots, color="black", s=16, zorder=3,
                     label="One held-out participant (supported-class macro-F1)" if position == 0 else None)
    axis.set_xticks(range(3), [MODEL_NAMES[f] for f in FAMILIES])
    axis.set_ylabel("Macro-F1 (0-1)")
    axis.set_ylim(0, 1.05)
    axis.legend(loc="upper right", fontsize=8)
    axis.set_title("Pooled out-of-fold macro-F1, leave-one-subject-out")
    figure.supxlabel(f"Bars: pooled fixed-11-class macro-F1 over {n_windows:,} held-out windows, 8 participants. "
                     "No confidence interval computed.", fontsize=8)
    return _save(figure, out, "performance_pooled.png")


def class_figure(out_dir: Path) -> Path:
    """Per-class F1 of the three models with class supports (pooled over all 8 held-out participants)."""
    out = Path(out_dir)
    rows = _metrics(out, "by_class.csv")
    names = {int(r["class_id"]): r["activity_name"] for r in rows}
    support = {int(r["class_id"]): int(r["support"]) for r in rows}
    figure = Figure(figsize=(11, 5.0), layout="constrained")
    axis = figure.subplots()
    width = 0.27
    for k, family in enumerate(FAMILIES):
        values = {int(r["class_id"]): float(r["f1"]) for r in rows if r["model"] == family}
        axis.bar([c + (k - 1) * width for c in range(11)], [values[c] for c in range(11)], width,
                 color=MODEL_COLORS[family], label=MODEL_NAMES[family])
    axis.set_xticks(range(11), [f"{names[c]}\n(n={support[c]})" for c in range(11)], rotation=40, ha="right",
                    fontsize=8)
    axis.set_ylabel("Per-class F1 (0-1)")
    axis.set_ylim(0, 1.05)
    axis.legend(ncol=3, loc="lower right")
    axis.set_title("Per-class F1, pooled out-of-fold windows (n = true-class support)")
    return _save(figure, out, "per_class_f1.png")


def paired_figure(out_dir: Path) -> Path:
    """Per-participant supported-class macro-F1 for the three models, and paired differences."""
    out = Path(out_dir)
    rows = _metrics(out, "by_subject.csv")
    subjects = sorted({int(r["subject_id"]) for r in rows})
    figure = Figure(figsize=(11.5, 4.8), layout="constrained")
    left, right = figure.subplots(1, 2, gridspec_kw={"width_ratios": [1, 1.25]})
    score = {(r["model"], int(r["subject_id"])): float(r["macro_f1_supported"]) for r in rows}
    present = {int(r["subject_id"]): int(r["n_present_classes"]) for r in rows if r["model"] == "rf"}
    for s in subjects:
        left.plot(range(3), [score[(f, s)] for f in FAMILIES], marker="o", lw=1.2,
                  label=f"{s} ({present[s]} classes)")
    left.set_xticks(range(3), [MODEL_NAMES[f] for f in FAMILIES])
    left.set_ylabel("Supported-class macro-F1 (0-1)")
    left.set_ylim(0, 1.0)
    left.legend(title="Participant (classes scored)", fontsize=7, title_fontsize=8, loc="lower left")
    left.set_title("Same 8 held-out participants, three models")
    summary = {(r["pair"], r["metric"]): r for r in _metrics(out, "paired_summary.csv")}
    pairs = [("rf-cnn", "RF - CNN"), ("rf-lstm", "RF - LSTM"), ("cnn-lstm", "CNN - LSTM")]
    diffs = _metrics(out, "paired_by_subject.csv")
    for position, (pair, _) in enumerate(pairs):
        values = [float(r["difference"]) for r in diffs if r["pair"] == pair and r["metric"] == "macro_f1_supported"]
        right.scatter(values, [position] * len(values), color="black", s=18, zorder=3)
        info = summary[(pair, "macro_f1_supported")]
        right.text(1.02, position, f"first higher in {info['wins_first']}/{info['n_participants']}\n"
                   f"median {float(info['median_difference']):+.3f}", transform=right.get_yaxis_transform(),
                   va="center", fontsize=8)
    right.axvline(0, color="grey", lw=1)
    right.set_yticks(range(3), [label for _, label in pairs])
    right.set_xlabel("Difference in supported-class macro-F1 (first - second)")
    right.set_title("Per-participant differences (each dot = one participant)")
    right.set_xlim(-0.15, 0.65)
    right.invert_yaxis()
    figure.suptitle("Paired per-participant comparison (descriptive; n = 8, no significance test)")
    return _save(figure, out, "paired_subject_scores.png")


def confusion_figure(out_dir: Path, family: str) -> Path:
    """Raw-count and row-normalized 11x11 confusion matrices of one model (true class = row)."""
    import numpy as np
    out = Path(out_dir)
    raw_rows = _metrics(out, f"confusion_{family}_raw.csv")
    norm_rows = _metrics(out, f"confusion_{family}_normalized.csv")
    pred_cols = [c for c in raw_rows[0] if c.startswith("pred_")]
    raw = np.array([[float(r[c]) for c in pred_cols] for r in raw_rows])
    norm = np.array([[float(r[c]) for c in pred_cols] for r in norm_rows])
    names = [r["true_activity_name"] for r in raw_rows]
    totals = [int(float(r["row_total"])) for r in raw_rows]
    figure = Figure(figsize=(14, 6.6), layout="constrained")
    axes = figure.subplots(1, 2)
    for axis, grid, title, label, vmax in (
            (axes[0], raw, "Raw counts (windows)", "Windows", float(raw.max())),
            (axes[1], norm, "Row-normalized (share of true-class windows)", "Row share", 1.0)):
        image = axis.imshow(grid, cmap="Blues", vmin=0, vmax=vmax)
        axis.set_xticks(range(11), names, rotation=60, ha="right", fontsize=8)
        axis.set_yticks(range(11), [f"{n} (n={t})" for n, t in zip(names, totals)], fontsize=8)
        axis.set_xlabel("Predicted class")
        axis.set_ylabel("True class (n = row total)")
        axis.set_title(title)
        for i in range(11):
            for j in range(11):
                if grid[i, j] > 0:
                    text = f"{grid[i, j]:.0f}" if vmax > 1 else f"{grid[i, j]:.2f}"
                    axis.text(j, i, text, ha="center", va="center", fontsize=6.5,
                              color="white" if grid[i, j] > vmax / 2 else "black")
        figure.colorbar(image, ax=axis, shrink=0.8, label=label)
    figure.suptitle(f"{MODEL_NAMES[family]}: pooled out-of-fold confusion, leave-one-subject-out "
                    f"({int(raw.sum()):,} windows)")
    return _save(figure, out, f"confusion_{family}.png")


def rf_importance_figure(out_dir: Path) -> Path:
    """Grouped RF channel permutation importance: mean drop in supported-class macro-F1 (signed)."""
    from matplotlib.patches import Patch
    out = Path(out_dir)
    channel = _rows(out / "interpretability" / "rf_permutation_channel_summary.csv")
    location = _rows(out / "interpretability" / "rf_permutation_location_summary.csv")
    palette = {"hand": "#0072B2", "chest": "#E69F00", "ankle": "#CC79A7"}
    figure = Figure(figsize=(11.5, 6.0), layout="constrained")
    left, right = figure.subplots(1, 2, gridspec_kw={"width_ratios": [2.6, 1]})
    order = sorted(channel, key=lambda r: float(r["mean_of_subject_means"]))
    for position, r in enumerate(order):
        left.barh(position, float(r["mean_of_subject_means"]), xerr=float(r["sd_across_subjects"]),
                  color=palette[r["location"]], ecolor="black", capsize=2, error_kw={"lw": 0.8})
    left.set_yticks(range(len(order)), [r["channel"] for r in order], fontsize=8)
    left.axvline(0, color="grey", lw=1)
    left.set_xlabel("Drop in supported-class macro-F1 when channel is permuted (baseline - permuted; signed)")
    left.set_title("18 channels: mean over 8 participants (5 repeats each); whisker = SD across participants")
    left.title.set_fontsize(9)
    left.legend(handles=[Patch(color=c, label=n) for n, c in palette.items()], title="Sensor location",
                loc="lower right")
    for position, r in enumerate(location):
        value = float(r["mean_across_subjects"])
        right.bar(position, value, yerr=float(r["sd_across_subjects"]), color=palette[r["location"]],
                  ecolor="black", capsize=3)
    right.set_xticks(range(len(location)), [r["location"] for r in location])
    right.axhline(0, color="grey", lw=1)
    right.set_ylabel("Mean of the six channel scores (F1 drop)")
    right.set_title("By location (average of channel scores)", fontsize=9)
    figure.suptitle("Random forest grouped channel permutation importance (post-selection, descriptive, not causal)")
    figure.supxlabel("Correlated channels can substitute for each other, so a small drop does not mean no information. "
                     "Location bars average channel scores; they are not whole-sensor ablations.", fontsize=8)
    return _save(figure, out, "rf_permutation_importance.png")


FIGURE_SOURCES = {  # figure -> saved tables it is drawn from (relative to the results folder)
    "performance_pooled.png": ["metrics/pooled.csv", "metrics/by_subject.csv"],
    "per_class_f1.png": ["metrics/by_class.csv"],
    "paired_subject_scores.png": ["metrics/by_subject.csv", "metrics/paired_by_subject.csv",
                                  "metrics/paired_summary.csv"],
    "confusion_rf.png": ["metrics/confusion_rf_raw.csv", "metrics/confusion_rf_normalized.csv"],
    "confusion_cnn.png": ["metrics/confusion_cnn_raw.csv", "metrics/confusion_cnn_normalized.csv"],
    "confusion_lstm.png": ["metrics/confusion_lstm_raw.csv", "metrics/confusion_lstm_normalized.csv"],
    "rf_permutation_importance.png": ["interpretability/rf_permutation_channel_summary.csv",
                                      "interpretability/rf_permutation_location_summary.csv"],
    "loss_curves_cnn.png": ["neural_epochs.csv", "selection.csv"],
    "loss_curves_lstm.png": ["neural_epochs.csv", "selection.csv"],
    "validation_f1_curves_cnn.png": ["neural_epochs.csv", "selection.csv"],
    "validation_f1_curves_lstm.png": ["neural_epochs.csv", "selection.csv"],
    "efficiency.png": ["efficiency/efficiency.csv"],
    "integrated_gradients_heatmaps.png": ["interpretability/cnn_integrated_gradients.csv"],
}


def write_figure_index(out_dir: Path) -> Path:
    """results/plots/figure_sources.csv: each figure, its source tables and their SHA-256 (provenance)."""
    import hashlib
    out = Path(out_dir)
    lines = [["figure", "figure_sha256", "source_table", "source_sha256"]]
    for figure, sources in FIGURE_SOURCES.items():
        path = out / "plots" / figure
        if not path.is_file():
            continue
        for source in sources:
            digest = hashlib.sha256((out / source).read_bytes()).hexdigest()
            lines.append([figure, hashlib.sha256(path.read_bytes()).hexdigest(), f"results/{source}", digest])
    target = out / "plots" / "figure_sources.csv"
    with open(target, "w", newline="", encoding="utf-8") as handle:
        csv.writer(handle).writerows(lines)
    return target


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m wearsense.reporting")
    parser.add_argument("--out", type=Path, default=Path("results"))
    args = parser.parse_args(argv)
    written = [learning_curves(args.out, family) for family in ("cnn", "lstm")]
    written += [validation_f1_curves(args.out, family) for family in ("cnn", "lstm")]
    if (args.out / "metrics" / "pooled.csv").is_file():  # T30/T31 tables exist
        written += [performance_figure(args.out), class_figure(args.out), paired_figure(args.out)]
        written += [confusion_figure(args.out, family) for family in FAMILIES]
    if (args.out / "interpretability" / "rf_permutation_channel_summary.csv").is_file():
        written.append(rf_importance_figure(args.out))
    if (args.out / "interpretability" / "cnn_integrated_gradients.csv").is_file():
        written.append(ig_heatmaps(args.out))
    if (args.out / "efficiency" / "efficiency.csv").is_file():
        written.append(efficiency_figure(args.out))
    written.append(write_figure_index(args.out))
    print(*written, sep="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
