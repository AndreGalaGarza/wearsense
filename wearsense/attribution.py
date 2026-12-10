"""SUPPLEMENTARY, EXPLORATORY: Integrated Gradients for the selected CNN and LSTM of each fold.

Scope and numerical protocol approved by both students 2026-12-09 (see
results/experiment_log.md). Not part of model selection or tuning, not causal, and not
comparable with RF permutation importance. Run only after the COMPLETE primary run.

Fixed rule (written before the LSTM run and before any convergence result):
* model: each fold's validation-selected checkpoint, ``eval()`` mode (no dropout);
* samples: EVERY held-out test window of the fold (final analysis);
* target: the pre-softmax logit of the window's true class;
* baseline: zeros in the fold's standardized space (= the training channel means);
* midpoint Riemann rule on the straight path, ``steps`` points (starts at 32);
* per-window attribution map [18 channels, 200 time steps]; summary per channel =
  sum over time of |attribution|; reported = mean over windows per fold x true class.

Convergence check (``steps`` S versus 2S) on a deterministic representative subset: in each
fold, for every true class present in the test windows, the windows of that class at
``linspace(0, n-1, 8)`` rounded ranks in window order (<= 8 per class; no randomness).
Diagnostics per window and the pass thresholds (fixed here, before any result):
* completeness: |sum(attr) - (F(x)-F(0))| / max(|F(x)-F(0)|, 1)  at S steps; median <= 0.05
  and 95th percentile <= 0.25;
* map stability: relative L1 change  ||a_2S - a_S||_1 / ||a_2S||_1 of the time-summed
  absolute channel profile; median <= 0.05, 95th percentile <= 0.20;
* profile agreement: Pearson r between the two channel profiles; median >= 0.99, 5th pct >= 0.90;
* reported-quantity stability: relative L1 change of every fold x class mean channel profile
  between S and 2S steps (computed on the subset); median <= 0.03, max <= 0.10.
If any criterion fails at S, the check is repeated with S doubled (max 256); the final analysis
uses the smallest S that passes against 2S. The criteria are numerical-convergence criteria
only; they say nothing about the scientific meaning of the attributions.

Usage: ``python -m wearsense.attribution --family cnn|lstm|both --out results``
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
from wearsense.models import make_cnn, make_lstm, model_inputs
from wearsense.normalization import apply_normalizer, load_normalizer, scaler_path
from wearsense.preflight import load_cohort
from wearsense.selection import write_log_csv
from wearsense.splits import class_support, resolve_from_support

STEPS = 32
MAX_STEPS = 256
PER_CLASS = 8
BATCH = 64
MAKERS = {"cnn": make_cnn, "lstm": make_lstm}
COLUMNS = ("fold", "test_subject", "class_id", "channel", "mean_abs_attribution",
           "n_windows", "mean_abs_completeness_error", "candidate_id")
CONVERGENCE_COLUMNS = ("family", "fold", "class_id", "window_rank", "steps",
                       "completeness_rel_error", "map_rel_l1_change", "profile_pearson_r")
THRESHOLDS = {
    "completeness_rel_error": {"median_max": 0.05, "p95_max": 0.25},
    "map_rel_l1_change": {"median_max": 0.05, "p95_max": 0.20},
    "profile_pearson_r": {"median_min": 0.99, "p05_min": 0.90},
    "class_mean_profile_rel_l1_change": {"median_max": 0.03, "max_max": 0.10},
}


def integrated_gradients(model: nn.Module, inputs: torch.Tensor, targets: torch.Tensor,
                         steps: int = STEPS) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    """(attributions shaped like inputs, completeness error, F(x)-F(0)) per sample; baseline 0."""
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
    return attributions, attributions.flatten(1).sum(dim=1) - change, change


def _profile(attributions: torch.Tensor, family: str) -> torch.Tensor:
    """|attribution| summed over time -> [N, 18]; CNN layout [N,18,T], LSTM [N,T,18]."""
    return attributions.abs().sum(dim=2 if family == "cnn" else 1)


def _batched(model, inputs, labels, steps):
    parts = [integrated_gradients(model, x, y, steps)
             for x, y in zip(inputs.split(BATCH), labels.split(BATCH))]
    return [torch.cat([p[i] for p in parts]) for i in range(3)]


def representative_subset(labels: np.ndarray) -> list[int]:
    """Deterministic: per class, <= PER_CLASS windows at evenly spaced ranks in window order."""
    chosen: list[int] = []
    for class_id in sorted(set(labels.tolist())):
        positions = np.flatnonzero(labels == class_id)
        take = np.unique(np.round(np.linspace(0, len(positions) - 1,
                                              min(PER_CLASS, len(positions)))).astype(int))
        chosen.extend(int(positions[i]) for i in take)
    return chosen


def _load(family, data_root, out_dir, run_root, protocol_path):
    manifest = json.loads((Path(run_root) / "manifest.json").read_text(encoding="utf-8"))
    if manifest["status"] != "COMPLETE":
        raise RuntimeError("attribution needs a COMPLETE run")
    run_dir = Path(run_root) / manifest["run_directory"]
    protocol = load_protocol(protocol_path)
    cohort = load_cohort(data_root, protocol)
    folds = resolve_from_support(class_support(cohort.index, protocol), protocol)
    channels = [c["name"] for c in protocol["sensors"]["channels"]]
    torch.set_num_threads(2)
    torch.set_flush_denormal(True)
    for fold in folds:
        unit = json.loads((run_dir / "units" / f"fold{fold.fold}_{family}.json").read_text())
        path = scaler_path(run_dir / "normalization", fold)
        model, _ = storage.load_checkpoint(
            run_dir / unit["model_path"], lambda c: MAKERS[family](c, protocol), fold,
            storage.file_sha256(path))
        test = [w for w in cohort.windows if w.subject_id == fold.test_subject]
        inputs = model_inputs(apply_normalizer(test, load_normalizer(path, fold)), family)
        labels = torch.tensor([w.class_id for w in test])
        yield fold, unit, model, inputs, labels, channels


def convergence_check(family: str, steps: int, data_root: Path, out_dir: Path, run_root: Path,
                      protocol_path: Path) -> tuple[list[dict], dict]:
    """Compare ``steps`` with ``2*steps`` on the representative subset; apply THRESHOLDS."""
    rows, class_changes = [], []
    for fold, _unit, model, inputs, labels, _ in _load(family, data_root, out_dir, run_root,
                                                       protocol_path):
        subset = representative_subset(labels.numpy())
        x, y = inputs[subset], labels[subset]
        low = _batched(model, x, y, steps)
        high = _batched(model, x, y, 2 * steps)
        p_low, p_high = _profile(low[0], family), _profile(high[0], family)
        rel_c = (low[1].abs() / low[2].abs().clamp(min=1.0))
        rel_l1 = (p_high - p_low).abs().sum(1) / p_high.abs().sum(1)
        centred_l, centred_h = p_low - p_low.mean(1, keepdim=True), p_high - p_high.mean(1, keepdim=True)
        r = (centred_l * centred_h).sum(1) / (centred_l.norm(dim=1) * centred_h.norm(dim=1))
        for class_id in sorted(set(y.tolist())):
            keep = (y == class_id)
            class_changes.append(float((p_high[keep].mean(0) - p_low[keep].mean(0)).abs().sum()
                                       / p_high[keep].mean(0).abs().sum()))
        for i, index in enumerate(subset):
            rows.append({"family": family, "fold": fold.fold, "class_id": int(y[i]),
                         "window_rank": index, "steps": steps,
                         "completeness_rel_error": float(rel_c[i]),
                         "map_rel_l1_change": float(rel_l1[i]),
                         "profile_pearson_r": float(r[i])})
    col = lambda name: np.array([row[name] for row in rows])  # noqa: E731
    cc, ml, pr = col("completeness_rel_error"), col("map_rel_l1_change"), col("profile_pearson_r")
    cm = np.array(class_changes)
    stats = {
        "completeness_rel_error": {"median": float(np.median(cc)), "p95": float(np.percentile(cc, 95))},
        "map_rel_l1_change": {"median": float(np.median(ml)), "p95": float(np.percentile(ml, 95))},
        "profile_pearson_r": {"median": float(np.median(pr)), "p05": float(np.percentile(pr, 5))},
        "class_mean_profile_rel_l1_change": {"median": float(np.median(cm)), "max": float(cm.max())},
    }
    t = THRESHOLDS
    checks = {
        "completeness_rel_error": stats["completeness_rel_error"]["median"] <= t["completeness_rel_error"]["median_max"]
        and stats["completeness_rel_error"]["p95"] <= t["completeness_rel_error"]["p95_max"],
        "map_rel_l1_change": stats["map_rel_l1_change"]["median"] <= t["map_rel_l1_change"]["median_max"]
        and stats["map_rel_l1_change"]["p95"] <= t["map_rel_l1_change"]["p95_max"],
        "profile_pearson_r": stats["profile_pearson_r"]["median"] >= t["profile_pearson_r"]["median_min"]
        and stats["profile_pearson_r"]["p05"] >= t["profile_pearson_r"]["p05_min"],
        "class_mean_profile_rel_l1_change": stats["class_mean_profile_rel_l1_change"]["median"] <= t["class_mean_profile_rel_l1_change"]["median_max"]
        and stats["class_mean_profile_rel_l1_change"]["max"] <= t["class_mean_profile_rel_l1_change"]["max_max"],
    }
    summary = {"family": family, "steps": steps, "compared_with": 2 * steps,
               "n_windows": len(rows), "stats": stats, "checks": checks, "passed": all(checks.values())}
    return rows, summary


def attribute_run(family: str, steps: int, data_root: Path, out_dir: Path, run_root: Path,
                  protocol_path: Path) -> list[dict]:
    rows = []
    for fold, unit, model, inputs, labels, channels in _load(family, data_root, out_dir, run_root,
                                                             protocol_path):
        attr, err, _ = _batched(model, inputs, labels, steps)
        values = _profile(attr, family).numpy()  # [N, 18]
        errors = err.abs().numpy()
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
    write_log_csv(Path(out_dir) / "interpretability" / f"{family}_integrated_gradients.csv",
                  COLUMNS, rows)
    return rows


def run_family(family, data_root, out_dir, run_root, protocol_path, start_steps=STEPS) -> dict:
    """Convergence check (doubling S until it passes), then the all-window run at that S."""
    out = Path(out_dir) / "interpretability"
    out.mkdir(parents=True, exist_ok=True)
    steps, history, all_rows = start_steps, [], []
    while True:
        rows, summary = convergence_check(family, steps, data_root, out_dir, run_root, protocol_path)
        history.append(summary)
        all_rows.extend(rows)
        print(f"{family}: {steps} vs {2 * steps} steps -> {'PASS' if summary['passed'] else 'FAIL'}",
              flush=True)
        if summary["passed"] or steps * 2 > MAX_STEPS:
            break
        steps *= 2
    final = {"family": family, "final_steps": steps, "convergence_passed": history[-1]["passed"],
             "thresholds": THRESHOLDS, "subset_rule": f"<= {PER_CLASS} windows per class per fold at "
             "evenly spaced ranks in window order", "history": history}
    write_log_csv(out / f"{family}_ig_convergence_windows.csv", CONVERGENCE_COLUMNS, all_rows)
    rows = attribute_run(family, steps, data_root, out_dir, run_root, protocol_path)
    final["median_completeness_abs_error_all_windows"] = float(np.median(
        [r["mean_abs_completeness_error"] for r in rows]))
    (out / f"{family}_ig_convergence.json").write_text(json.dumps(final, indent=2) + "\n",
                                                       encoding="utf-8")
    return final


def write_provenance(out_dir: Path, run_root: Path, protocol_path: Path) -> Path:
    """Record what the IG outputs were computed from (hashes of model, scaler, protocol)."""
    run_root = Path(run_root)
    manifest = json.loads((run_root / "manifest.json").read_text(encoding="utf-8"))
    run_dir = run_root / manifest["run_directory"]
    protocol = load_protocol(protocol_path)
    cnn = json.loads((Path(out_dir) / "interpretability" / "cnn_ig_convergence.json").read_text())
    models = {}
    for family in ("cnn", "lstm"):
        for fold in range(1, 9):  # LSTM checkpoints listed for traceability only
            unit = json.loads((run_dir / "units" / f"fold{fold}_{family}.json").read_text())
            models[f"fold{fold}_{family}"] = {
                "candidate": unit["selected"], "model_sha256": unit["model_sha256"],
                "file_sha256_verified": storage.file_sha256(run_dir / unit["model_path"])
                == unit["model_sha256"]}
    record = {"run_id": manifest["run_id"], "protocol_sha256": storage.file_sha256(protocol_path),
              "torch": torch.__version__, "torch_threads": 2, "device": "cpu",
              "cnn_convergence": {k: cnn[k] for k in ("final_steps", "convergence_passed", "thresholds",
                                                      "subset_rule")} | {"stats_32_vs_64": cnn["history"][-1]["stats"]},
              "lstm_convergence": {"status": "NOT ACHIEVED (32-vs-64 through 256-vs-512 steps); not interpreted",
                                   "diagnostics": "lstm_ig_convergence_diagnostics.json"},
              "demonstrated": "CNN passes all four numerical criteria at 32 steps; LSTM fails them at every tested step count; float64 reproduces float32 (fold 4, 17 windows) so precision is not the cause; error is non-monotone in steps",
              "hypothesis_not_tested": "oscillatory or saturating LSTM gate behaviour along the straight path alpha*x",
              "limitations": "exploratory, noncausal, not model selection, not comparable with RF permutation importance; one checkpoint per fold",
              "models": models, "protocol_version": protocol["protocol_version"]}
    target = Path(out_dir) / "interpretability" / "ig_provenance.json"
    storage.write_json_atomic(target, record)
    return target


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m wearsense.attribution")
    parser.add_argument("--family", choices=("cnn", "lstm", "both"), default="both")
    parser.add_argument("--data-root", type=Path, default=Path("data/PAMAP2_Dataset"))
    parser.add_argument("--out", type=Path, default=Path("results"))
    parser.add_argument("--run-root", type=Path, default=None,
                        help="directory holding manifest.json and the run (default: --out)")
    parser.add_argument("--protocol", type=Path, default=Path("configs/protocol.json"))
    parser.add_argument("--provenance-only", action="store_true")
    args = parser.parse_args(argv)
    if args.provenance_only:
        print(write_provenance(args.out, args.run_root or args.out, args.protocol))
        return 0
    for family in (("cnn", "lstm") if args.family == "both" else (args.family,)):
        result = run_family(family, args.data_root, args.out, args.run_root or args.out, args.protocol)
        print(json.dumps({k: result[k] for k in ("family", "final_steps", "convergence_passed")}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
