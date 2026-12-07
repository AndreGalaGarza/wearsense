"""One training-only channel scaler per fold (REQ-014, T13; SPEC 6.6).

Population mean and standard deviation (ddof=0) in float64 over every time step
of every training-subject window. The same saved parameters are applied to the
fold's train, validation and test windows for all model families.

Usage: ``python -m wearsense.normalization``
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

from wearsense import storage
from wearsense.config import Protocol, load_protocol
from wearsense.preprocessing import Window
from wearsense.splits import FoldSpec


class NormalizationError(RuntimeError):
    """Wrong fitting scope, wrong fold statistics or nonfinite output."""


@dataclass(frozen=True)
class Normalizer:
    fold: int
    test_subject: int
    fitted_subjects: tuple[int, ...]
    n_windows: int
    channels: tuple[str, ...]
    mean: tuple[float, ...]
    std: tuple[float, ...]            # original ddof=0 standard deviation
    scale: tuple[float, ...]          # divisor actually used
    zero_variance: tuple[bool, ...]


def stack_signals(windows: Sequence[Window]) -> np.ndarray:
    if not windows:
        raise NormalizationError("no windows")
    return np.stack([w.signal for w in windows])


def fit_normalizer(train_windows: Sequence[Window], fold: FoldSpec,
                   protocol: Protocol) -> Normalizer:
    """Fit on exactly the fold's six training subjects; refuse any other scope."""
    settings = protocol["normalization"]
    subjects = {w.subject_id for w in train_windows}
    if subjects != set(fold.train_subjects):
        raise NormalizationError(
            f"fold {fold.fold}: scaler windows come from subjects {sorted(subjects)}, "
            f"expected the training subjects {sorted(fold.train_subjects)}")
    signals = stack_signals(train_windows).astype(np.float64)
    if not np.isfinite(signals).all():
        raise NormalizationError("nonfinite training signal")
    mean = signals.mean(axis=(0, 1))
    std = signals.std(axis=(0, 1), ddof=settings["std_ddof"])
    constant = std < settings["zero_variance_threshold"]
    scale = np.where(constant, settings["zero_variance_scale"], std)
    return Normalizer(
        fold=fold.fold, test_subject=fold.test_subject,
        fitted_subjects=tuple(sorted(subjects)), n_windows=len(train_windows),
        channels=tuple(c["name"] for c in protocol["sensors"]["channels"]),
        mean=tuple(mean.tolist()), std=tuple(std.tolist()),
        scale=tuple(scale.tolist()), zero_variance=tuple(constant.tolist()))


def check_fold(normalizer: Normalizer, fold: FoldSpec) -> None:
    if (normalizer.fold, normalizer.test_subject, normalizer.fitted_subjects) != (
            fold.fold, fold.test_subject, tuple(sorted(fold.train_subjects))):
        raise NormalizationError(f"scaler does not belong to fold {fold.fold}")


def apply_normalizer(windows: Sequence[Window], normalizer: Normalizer) -> np.ndarray:
    """New float32 [N, 200, 18] array; the stored windows are not changed."""
    signals = stack_signals(windows).astype(np.float64)
    with np.errstate(over="ignore", invalid="ignore"):
        result = ((signals - np.array(normalizer.mean))
                  / np.array(normalizer.scale)).astype(np.float32)
    if not np.isfinite(result).all():
        raise NormalizationError("nonfinite value after normalization")
    return result


def scaler_path(directory: Path, fold: FoldSpec) -> Path:
    return Path(directory) / f"fold_{fold.test_subject}.json"


def save_normalizer(path: Path, normalizer: Normalizer, *, synthetic: bool = False,
                    source_sha256: dict[str, str] | None = None) -> None:
    payload = asdict(normalizer)
    if source_sha256 is not None:
        payload["source_sha256"] = source_sha256  # SPEC 12.3
    if synthetic:
        if "smoke" not in Path(path).resolve().parts:
            raise NormalizationError("synthetic scaler must be under a smoke directory")
        payload["scientific_status"] = "NON-SCIENTIFIC"
    storage.write_json_atomic(path, payload)


def load_normalizer(path: Path, fold: FoldSpec) -> Normalizer:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    data.pop("scientific_status", None)
    data.pop("source_sha256", None)
    normalizer = Normalizer(**{k: tuple(v) if isinstance(v, list) else v
                               for k, v in data.items()})
    check_fold(normalizer, fold)
    return normalizer


def main(argv: list[str] | None = None) -> int:
    from wearsense.preflight import run_preflight

    parser = argparse.ArgumentParser(
        prog="python -m wearsense.normalization",
        description="Rerun preflight, then fit and save the eight fold scalers.")
    parser.add_argument("--data-root", type=Path, default=Path("data/PAMAP2_Dataset"))
    parser.add_argument("--out", type=Path, default=Path("results"))
    parser.add_argument("--protocol", type=Path, default=Path("configs/protocol.json"))
    args = parser.parse_args(argv)
    protocol = load_protocol(args.protocol)
    cohort, folds, record = run_preflight(args.data_root, args.out, args.protocol)
    for fold in folds:
        train = [w for w in cohort.windows if w.subject_id in fold.train_subjects]
        save_normalizer(scaler_path(args.out / "normalization", fold),
                        fit_normalizer(train, fold, protocol),
                        synthetic=record["synthetic"],
                        source_sha256={k: v for k, v in record["source_sha256"].items()
                                       if int(k) in fold.train_subjects})
    print(f"saved {len(folds)} fold scalers to {args.out / 'normalization'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
