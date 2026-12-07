"""Actual-data preflight and quality gate (REQ-011, T12). Never fits a model.

Inventory and hashes -> parser -> segments -> windows -> interpolation ->
independent invariant checks -> roster (D26) -> PASS/FAIL manifest at
``OUT/preflight_manifest.json``.

Real data must also match the committed source manifest, window index and
roster. A data tree holding the synthetic marker file is treated as
NON-SCIENTIFIC: its manifest may be written only under a ``smoke`` directory.
A PASS is an automated result, not a human gate approval.
"""

from __future__ import annotations

import csv
import hashlib
import platform
from dataclasses import dataclass
from datetime import datetime, timezone
from importlib import metadata
from pathlib import Path

import numpy as np

from wearsense import storage
from wearsense.audit import read_source_hashes
from wearsense.config import Protocol, load_protocol
from wearsense.data import PROTOCOL_DIR, SOURCE_PATTERN, load_cohort_recording, sha256_file
from wearsense.preprocessing import Window, build_windows, step_threshold
from wearsense.splits import FoldSpec, class_support, resolve_from_support, roster_rows

SYNTHETIC_MARKER = "SYNTHETIC_NON_SCIENTIFIC.txt"
PACKAGE_DIR = Path(__file__).resolve().parent


class PreflightError(RuntimeError):
    """A data-quality, provenance or split gate failed."""


@dataclass(frozen=True)
class Cohort:
    windows: tuple[Window, ...]            # eligible, cleaned, subject then row order
    index: tuple[dict, ...]                # every candidate with its eligible flag
    source_sha256: dict[int, str]
    recordings: tuple[dict, ...]           # per-file counts and timestamp figures


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise PreflightError(message)


def check_window(window: Window, recording, protocol: Protocol) -> None:
    """Re-check one retained window against its source rows."""
    length = protocol["windowing"]["window_length"]
    name = window.window_id
    rows = slice(window.start_row, window.stop_row)
    _require(window.stop_row - window.start_row == length
             and window.signal.shape == (length, 18), f"{name}: wrong shape")
    _require(window.signal.dtype == np.float32 and bool(np.isfinite(window.signal).all()),
             f"{name}: signal is not finite float32")
    _require(window.subject_id == recording.subject_id
             and window.source_file == recording.source_file, f"{name}: wrong recording")
    _require(bool((recording.activity_id[rows] == window.activity_id).all())
             and bool((recording.class_id[rows] == window.class_id).all())
             and window.class_id in range(protocol["classes"]["n_classes"]),
             f"{name}: crosses a label boundary")
    steps = np.diff(recording.timestamp[rows])
    _require(bool(((steps > 0) & (steps <= step_threshold(protocol))).all()),
             f"{name}: crosses a timestamp boundary")
    raw = recording.signals[rows]
    observed = ~np.isnan(raw)
    _require(bool(np.array_equal(window.signal[observed], raw[observed].astype(np.float32))),
             f"{name}: observed readings changed")
    limits = protocol["missingness"]
    _require(int((~observed).sum()) <= limits["max_nan_cells_per_window"]
             and bool(observed[0].all()) and bool(observed[-1].all()),
             f"{name}: missingness limit violated")


def load_cohort(data_root: Path, protocol: Protocol) -> Cohort:
    """Parse, window, clean and check every cohort recording."""
    windows, index, hashes, recordings = [], [], {}, []
    for subject in protocol["cohort"]["subjects"]:
        path = Path(data_root) / PROTOCOL_DIR / SOURCE_PATTERN.format(subject_id=subject)
        recording = load_cohort_recording(data_root, subject, protocol)
        hashes[subject] = sha256_file(path)
        built = build_windows(recording, protocol)
        for window in built.windows:
            check_window(window, recording, protocol)
        for item in built.audit:
            w = item.window
            index.append({"window_id": w.window_id, "subject_id": w.subject_id,
                          "activity_id": w.activity_id, "class_id": w.class_id,
                          "eligible": int(item.screening.eligible)})
        _require(sum(r["eligible"] for r in index if r["subject_id"] == subject)
                 == len(built.windows), f"subject {subject}: audit does not reconcile")
        steps = np.diff(recording.timestamp)
        recordings.append({
            "subject_id": subject, "rows": len(recording),
            "candidate_windows": len(built.audit), "eligible_windows": len(built.windows),
            "nonincreasing_steps": int((~(steps > 0)).sum()),
            "gap_steps": int((steps > step_threshold(protocol)).sum()),
            "inf_readings": len(recording.inf_issues)})
        windows.extend(built.windows)
    ids = [row["window_id"] for row in index]
    _require(len(set(ids)) == len(ids), "window IDs are not unique")
    return Cohort(tuple(windows), tuple(index), hashes, tuple(recordings))


def signal_digest(windows) -> str:
    """One hash over every retained window ID, label and cleaned signal."""
    digest = hashlib.sha256()
    for w in windows:
        digest.update(f"{w.window_id}|{w.class_id}\n".encode())
        digest.update(np.ascontiguousarray(w.signal, dtype="<f4").tobytes())
    return digest.hexdigest()


def code_digest() -> dict[str, str]:
    return {p.name: sha256_file(p) for p in sorted(PACKAGE_DIR.glob("*.py"))}


def is_synthetic(data_root: Path) -> bool:
    root = Path(data_root)
    return any((d / SYNTHETIC_MARKER).exists() for d in (root, root / PROTOCOL_DIR))


def _read_rows(path: Path) -> list[dict[str, str]]:
    _require(Path(path).is_file(), f"missing required record {path}")
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _check_committed_records(cohort: Cohort, folds, support, source_manifest: Path,
                             window_index: Path, roster: Path) -> None:
    _require(Path(source_manifest).is_file(), f"missing required record {source_manifest}")
    _require(read_source_hashes(source_manifest) == cohort.source_sha256,
             "raw files differ from the committed source manifest")
    saved = {r["window_id"]: (int(r["subject_id"]), int(r["class_id"]), int(r["eligible"]))
             for r in _read_rows(window_index)}
    fresh = {r["window_id"]: (r["subject_id"], r["class_id"], r["eligible"])
             for r in cohort.index}
    _require(saved == fresh, "fresh windows differ from the committed window index")
    expected = [{k: str(v) for k, v in row.items()} for row in roster_rows(folds, support)]
    _require(_read_rows(roster) == expected, "committed roster differs from fresh roster")


def run_preflight(data_root: Path, out_dir: Path, protocol_path: Path, *,
                  source_manifest: Path = Path("results/data_audit/source_manifest.csv"),
                  window_index: Path = Path("results/preprocessing/window_index.csv"),
                  roster: Path = Path("configs/loso_folds.csv"),
                  ) -> tuple[Cohort, tuple[FoldSpec, ...], dict]:
    """Run every gate. Write a FAIL manifest and re-raise on any violation."""
    synthetic = is_synthetic(data_root)
    target = Path(out_dir) / storage.PREFLIGHT_MANIFEST
    stamp = {"created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
             "data_root": str(data_root)}
    try:
        protocol = load_protocol(protocol_path)
        cohort = load_cohort(data_root, protocol)
        support = class_support(cohort.index, protocol)
        folds = resolve_from_support(support, protocol)
        if not synthetic:
            _check_committed_records(cohort, folds, support, source_manifest,
                                     window_index, roster)
    except Exception as error:
        storage.write_status(target, "FAIL", synthetic=synthetic,
                             failure=f"{type(error).__name__}: {error}", **stamp)
        raise
    eligible = len(cohort.windows)
    fields = dict(
        stamp,
        protocol_sha256=protocol.sha256,
        source_sha256={str(k): v for k, v in cohort.source_sha256.items()},
        roster=roster_rows(folds, support),
        roster_sha256=None if synthetic else sha256_file(Path(roster)),
        window_index_sha256=None if synthetic else sha256_file(Path(window_index)),
        signal_sha256=signal_digest(cohort.windows),
        code_sha256=code_digest(),
        counts={"candidate_windows": len(cohort.index), "eligible_windows": eligible,
                "rejected_windows": len(cohort.index) - eligible},
        recordings=list(cohort.recordings),
        class_support={str(s): list(c) for s, c in support.items()},
        environment={"python": platform.python_version(),
                     **{n: metadata.version(n) for n in
                        ("numpy", "scikit-learn", "joblib", "torch")}},
        models_fitted=0,
        human_gate_approval="none recorded by this command",
    )
    storage.write_status(target, "PASS", synthetic=synthetic, **fields)
    return cohort, folds, storage.read_status(target)
