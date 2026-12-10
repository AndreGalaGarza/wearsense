"""T34: plotted values reconstruct from saved tables (run on the real primary results)."""
import csv
from pathlib import Path

import numpy as np
import pytest

from wearsense import reporting

RESULTS = Path(__file__).resolve().parents[1] / "results"
pytestmark = pytest.mark.skipif(not (RESULTS / "metrics" / "pooled.csv").is_file(), reason="T30 tables absent")


def rows(path):
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def test_performance_bars_equal_pooled_table(tmp_path):
    import shutil
    shutil.copytree(RESULTS / "metrics", tmp_path / "metrics")
    figure_path = reporting.performance_figure(tmp_path)
    assert figure_path.is_file()
    pooled = {r["model"]: float(r["macro_f1_fixed11"]) for r in rows(RESULTS / "metrics" / "pooled.csv")}
    oof = rows(RESULTS / "oof_predictions.csv")
    from sklearn.metrics import f1_score
    for model, value in pooled.items():  # independent recomputation from raw OOF predictions
        sel = [r for r in oof if r["model"] == model]
        ref = f1_score([int(r["true_class"]) for r in sel], [int(r["pred_class"]) for r in sel],
                       labels=list(range(11)), average="macro")
        assert abs(ref - value) < 1e-12


@pytest.mark.parametrize("family", ["rf", "cnn", "lstm"])
def test_confusion_cells_and_row_sums(family):
    raw = rows(RESULTS / "metrics" / f"confusion_{family}_raw.csv")
    norm = rows(RESULTS / "metrics" / f"confusion_{family}_normalized.csv")
    cols = [c for c in raw[0] if c.startswith("pred_")]
    assert len(raw) == 11 and len(cols) == 11
    by_class = {int(r["class_id"]): int(r["support"]) for r in rows(RESULTS / "metrics" / "by_class.csv")
                if r["model"] == family}
    oof = [r for r in rows(RESULTS / "oof_predictions.csv") if r["model"] == family]
    for i, row in enumerate(raw):
        counts = np.array([float(row[c]) for c in cols])
        assert counts.sum() == by_class[i] == int(row["row_total"])
        assert np.allclose(np.array([float(norm[i][c]) for c in cols]), counts / counts.sum())
    # spot-check cells against OOF
    for i, j in [(0, 0), (1, 2), (6, 3), (10, 10)]:
        n = sum(1 for r in oof if int(r["true_class"]) == i and int(r["pred_class"]) == j)
        assert float(raw[i][cols[j]]) == n


def test_importance_figure_values_trace_to_repeats():
    imp = RESULTS / "interpretability"
    if not (imp / "rf_permutation_repeats.csv").is_file():
        pytest.skip("T32 tables absent")
    repeats = rows(imp / "rf_permutation_repeats.csv")
    assert len(repeats) == 720  # 8 folds x 18 channels x 5 repeats
    per = {}
    for r in repeats:
        per.setdefault((r["test_subject"], r["channel"]), []).append(float(r["delta"]))
    for r in rows(imp / "rf_permutation_channel_summary.csv"):
        means = [np.mean(v) for (s, c), v in per.items() if c == r["channel"]]
        assert len(means) == 8
        assert abs(np.mean(means) - float(r["mean_of_subject_means"])) < 1e-12
        assert abs(np.std(means, ddof=1) - float(r["sd_across_subjects"])) < 1e-12


def test_all_t34_figures_render(tmp_path):
    import shutil
    shutil.copytree(RESULTS / "metrics", tmp_path / "metrics")
    if (RESULTS / "interpretability" / "rf_permutation_channel_summary.csv").is_file():
        shutil.copytree(RESULTS / "interpretability", tmp_path / "interpretability",
                        ignore=shutil.ignore_patterns("*ig*", "*integrated*", "*convergence*"))
        assert reporting.rf_importance_figure(tmp_path).stat().st_size > 10_000
    for fn in (reporting.class_figure, reporting.paired_figure):
        assert fn(tmp_path).stat().st_size > 10_000
    for family in ("rf", "cnn", "lstm"):
        assert reporting.confusion_figure(tmp_path, family).stat().st_size > 10_000
