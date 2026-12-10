"""Generate the LaTeX tables and copy the figures used by the report and slides.

Reads only saved results (results/metrics, selection.csv, training_runs.csv, efficiency, interpretability).
Writes report/tables/*.tex and report/figures/*.png. No fitting, no raw data.
Usage: python scripts/make_report_tables.py
"""
from __future__ import annotations

import shutil
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / "results"
OUT = ROOT / "report"
TAB = OUT / "tables"
FIG = OUT / "figures"
M = {"rf": "RF", "cnn": "CNN", "lstm": "LSTM"}
FIGURES = ["performance_pooled", "per_class_f1", "paired_subject_scores", "confusion_rf", "confusion_cnn",
           "confusion_lstm", "loss_curves_cnn", "loss_curves_lstm", "validation_f1_curves_cnn",
           "validation_f1_curves_lstm", "rf_permutation_importance", "integrated_gradients_heatmaps", "efficiency"]


def tex(df: pd.DataFrame, spec: str, header: str) -> str:
    body = "\n".join(" & ".join(map(str, row)) + r" \\" for row in df.itertuples(index=False))
    return f"\\begin{{tabular}}{{{spec}}}\n\\toprule\n{header} \\\\\n\\midrule\n{body}\n\\bottomrule\n\\end{{tabular}}\n"


def main() -> None:
    TAB.mkdir(parents=True, exist_ok=True)
    FIG.mkdir(parents=True, exist_ok=True)
    for name in FIGURES:
        shutil.copy2(R / "plots" / f"{name}.png", FIG / f"{name}.png")

    import matplotlib.image as mpimg  # slide-only crop: CNN panel of the IG figure (the LSTM panel is intentionally empty)
    ig = mpimg.imread(R / "plots/integrated_gradients_heatmaps.png")
    mpimg.imsave(FIG / "integrated_gradients_cnn_only.png", ig[:, : int(0.60 * ig.shape[1])])

    pooled = pd.read_csv(R / "metrics/pooled.csv").set_index("model")
    subj = pd.read_csv(R / "metrics/by_subject.csv")
    cls = pd.read_csv(R / "metrics/by_class.csv")
    mean_sub = subj.groupby("model").macro_f1_supported.mean()

    rows = [[M[m], f"{pooled.loc[m, 'macro_f1_fixed11']:.3f}", f"{pooled.loc[m, 'accuracy']:.3f}",
             f"{mean_sub[m]:.3f}"] for m in M]
    (TAB / "performance.tex").write_text(
        tex(pd.DataFrame(rows), "lrrr", r"Model & Pooled macro-F1 (primary) & Pooled accuracy & Mean participant F1$^\dagger$"))

    wide = subj.pivot(index="subject_id", columns="model", values="macro_f1_supported")
    info = subj[subj.model == "rf"].set_index("subject_id")
    rows = [[s, int(info.loc[s, "n_windows"]), int(info.loc[s, "n_present_classes"])] +
            [f"{wide.loc[s, m]:.3f}" for m in M] for s in wide.index]
    (TAB / "by_subject.tex").write_text(
        tex(pd.DataFrame(rows), "rrrrrr", "Held-out participant & Windows & Classes present & RF & CNN & LSTM"))

    f1 = cls.pivot(index="class_id", columns="model", values="f1")
    meta = cls[cls.model == "rf"].set_index("class_id")
    rows = [[c, meta.loc[c, "activity_name"], int(meta.loc[c, "support"])] + [f"{f1.loc[c, m]:.3f}" for m in M]
            for c in f1.index]
    (TAB / "by_class.tex").write_text(
        tex(pd.DataFrame(rows), "rlrrrr", "ID & Activity & Support & RF & CNN & LSTM"))

    sel = pd.read_csv(R / "selection.csv")
    runs = pd.read_csv(R / "training_runs.csv")
    val = runs.groupby("fold").validation_subject.first()
    test = {1: 101, 2: 102, 3: 103, 4: 104, 5: 105, 6: 106, 7: 107, 8: 108}
    chosen = sel[sel.selected].pivot(index="fold", columns="family", values="candidate_id")
    vf1 = sel[sel.selected].pivot(index="fold", columns="family", values="best_validation_macro_f1")
    rows = [[f, test[f], int(val[f])] + [f"{chosen.loc[f, m]} ({vf1.loc[f, m]:.3f})" for m in M] for f in chosen.index]
    (TAB / "selected.tex").write_text(
        tex(pd.DataFrame(rows), "rrrlll", "Fold & Test & Validation & RF (val. F1) & CNN (val. F1) & LSTM (val. F1)"))

    eff = pd.read_csv(R / "efficiency/efficiency.csv")
    rows = []
    for m in M:
        e = eff[eff.family == m]
        par = f"{int(e.n_nodes.median()):,} nodes" if m == "rf" else f"{int(e.n_parameters.median()):,}"
        rows.append([M[m], par, f"{e.size_mb.median():.3f}", f"{e.median_ms_per_window.median():.2f}",
                     f"{e.selected_fit_seconds.sum():.0f}", f"{e.search_fit_seconds.sum():.0f}"])
    (TAB / "efficiency.tex").write_text(
        tex(pd.DataFrame(rows), "lrrrrr",
            "Model & Size, median over folds & Saved model (MB) & CPU ms / window & Selected fits (s, total) & All 3 candidates (s, total)"))

    imp = pd.read_csv(R / "interpretability/rf_permutation_channel_summary.csv").sort_values(
        "mean_of_subject_means", ascending=False).head(6)
    rows = [[r.channel.replace("_", r"\_"), f"{r.mean_of_subject_means:.3f}", f"{r.sd_across_subjects:.3f}",
             f"{int(r.n_subjects_positive)}/8"] for r in imp.itertuples()]
    (TAB / "rf_top.tex").write_text(
        tex(pd.DataFrame(rows), "lrrr", "Channel & Mean F1 drop & SD across participants & Participants with drop $>0$"))
    print("tables and figures written to", OUT)


if __name__ == "__main__":
    main()
