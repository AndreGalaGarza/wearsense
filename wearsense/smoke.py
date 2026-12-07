"""Synthetic raw-to-score random-forest walkthrough (T17). NON-SCIENTIFIC.

source files -> parser -> cleaning -> preflight -> fold -> training-only scaler
-> 72 features -> three small forests -> validation selection -> held-out
prediction -> CSV -> metrics recomputed from that CSV -> artifact reload.

Abbreviated forest size; nothing here counts toward the 72 primary fits.

Usage: ``python -m wearsense.smoke``
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

import numpy as np

from wearsense import storage
from wearsense.config import load_protocol
from wearsense.data import RowSchema, sha256_file
from wearsense.evaluation import accuracy, macro_f1, subject_scores
from wearsense.features import extract_rf_features
from wearsense.normalization import (apply_normalizer, fit_normalizer, load_normalizer,
                                     save_normalizer, scaler_path)
from wearsense.preflight import run_preflight
from wearsense.preprocessing import write_csv_atomic
from wearsense.rf import fit_and_select, load_model, save_model
from wearsense.synthetic import write_cohort

LABEL = "NON-SCIENTIFIC"
SMOKE_TREES = 10
PREDICTION_COLUMNS = ("scientific_status", "model", "fold", "subject_id", "window_id",
                      "config_id", "true_class_id", "pred_class_id",
                      "true_activity_id", "pred_activity_id")


def run_smoke(out_dir: Path, protocol_path: Path) -> dict[str, object]:
    out = Path(out_dir)
    if "smoke" not in out.resolve().parts:
        raise ValueError("smoke output must be under a 'smoke' directory")
    status = out / "smoke_status.json"
    storage.write_status(status, "INCOMPLETE", synthetic=True)
    protocol = load_protocol(protocol_path)
    schema = RowSchema.from_protocol(protocol)
    data = write_cohort(out / "data", protocol)
    cohort, folds, _ = run_preflight(data, out, protocol_path)
    fold = folds[0]
    windows = {role: [w for w in cohort.windows if w.subject_id in fold.subjects(role)]
               for role in ("train", "validation", "test")}

    path = scaler_path(out / "normalization", fold)
    save_normalizer(path, fit_normalizer(windows["train"], fold, protocol), synthetic=True)
    scaler = load_normalizer(path, fold)
    x = {role: extract_rf_features(apply_normalizer(w, scaler)) for role, w in windows.items()}
    y = {role: np.array([w.class_id for w in ws]) for role, ws in windows.items()}

    model, records, winner, reason = fit_and_select(
        x["train"], y["train"], x["validation"], y["validation"], protocol,
        smoke_trees=SMOKE_TREES)
    artifact = out / "models" / f"rf_fold_{fold.test_subject}.joblib"
    saved = save_model(model, artifact, fold, winner, synthetic=True)
    predicted = model.predict(x["test"])
    if not np.array_equal(load_model(artifact, fold).predict(x["test"]), predicted):
        raise RuntimeError("reloaded model does not reproduce predictions")

    csv_path = out / "predictions.csv"
    write_csv_atomic(csv_path, PREDICTION_COLUMNS, [{
        "scientific_status": LABEL, "model": "rf", "fold": fold.fold,
        "subject_id": w.subject_id, "window_id": w.window_id, "config_id": winner,
        "true_class_id": w.class_id, "pred_class_id": int(p),
        "true_activity_id": w.activity_id,
        "pred_activity_id": schema.activity_for(int(p)).activity_id,
    } for w, p in zip(windows["test"], predicted)])
    with open(csv_path, newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    true = [int(r["true_class_id"]) for r in rows]
    pred = [int(r["pred_class_id"]) for r in rows]
    metrics = {
        "scientific_status": LABEL, "fold": fold.fold, "test_subject": fold.test_subject,
        "train_subjects": list(fold.train_subjects),
        "validation_subject": fold.validation_subject,
        "n_windows": {role: len(w) for role, w in windows.items()},
        "candidates": records, "selected": winner, "selection_reason": reason,
        "fixed_11_class_macro_f1": macro_f1(true, pred), "accuracy": accuracy(true, pred),
        "supported_macro_f1": subject_scores(true, pred)["macro_f1_supported"],
        "predictions_sha256": sha256_file(csv_path), "model_sha256": saved["sha256"],
        "reload_reproduces_predictions": True,
    }
    storage.write_json_atomic(out / "metrics.json", metrics)
    storage.write_status(status, "COMPLETE", synthetic=True)
    return metrics


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m wearsense.smoke",
        description="NON-SCIENTIFIC synthetic random-forest end-to-end check.")
    parser.add_argument("--out", type=Path, default=Path("results/smoke/rf"))
    parser.add_argument("--protocol", type=Path, default=Path("configs/protocol.json"))
    args = parser.parse_args(argv)
    metrics = run_smoke(args.out, args.protocol)
    print(f"{LABEL} smoke COMPLETE: fold {metrics['fold']}, selected {metrics['selected']}, "
          f"test macro-F1 {metrics['fixed_11_class_macro_f1']:.3f} on "
          f"{metrics['n_windows']['test']} synthetic windows; outputs in {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
