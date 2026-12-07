"""Status, checkpoint, freeze and fit-ledger storage (T03; T24 independent parts).

Not yet wired into a runner (T25). Nothing here writes the real protocol freeze
on its own. Only the standard library is imported at module level.

Writes are atomic (temporary file in the same directory, then ``os.replace``).
Synthetic payloads may be written only under a directory named ``smoke`` so that
NON-SCIENTIFIC outputs cannot land in primary result paths (SPEC §4.2, §10.3).
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import tempfile
from collections.abc import Callable
from importlib import metadata
from pathlib import Path
from typing import Any

PREFLIGHT_MANIFEST = "preflight_manifest.json"
STATUSES = frozenset({"PASS", "FAIL", "INCOMPLETE", "COMPLETE", "FAILED"})
SMOKE_DIR_NAME = "smoke"


class StorageError(RuntimeError):
    """A status file is missing, unreadable, invalid or in the wrong location."""


def write_json_atomic(path: str | Path, payload: dict[str, Any]) -> None:
    """Write ``payload`` as sorted JSON; leave no partial file behind on failure."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(dir=target.parent, prefix=f".{target.name}.",
                                     suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2, sort_keys=True, allow_nan=False)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, target)
    except BaseException:
        Path(temp_name).unlink(missing_ok=True)
        raise


def write_status(path: str | Path, status: str, *, synthetic: bool = False,
                 **fields: Any) -> None:
    """Write a status record. Synthetic records must live under a ``smoke`` directory."""
    if status not in STATUSES:
        raise StorageError(f"unknown status {status!r}; expected one of {sorted(STATUSES)}")
    if synthetic and SMOKE_DIR_NAME not in Path(path).resolve().parts:
        raise StorageError(
            f"synthetic output must be written under a '{SMOKE_DIR_NAME}' directory, "
            f"not {path}")
    payload: dict[str, Any] = {"status": status, "synthetic": bool(synthetic), **fields}
    if synthetic:
        payload["scientific_status"] = "NON-SCIENTIFIC"
    write_json_atomic(path, payload)


def read_status(path: str | Path) -> dict[str, Any]:
    """Read and minimally validate a status record."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise StorageError(f"missing status file {path}") from error
    except (OSError, UnicodeDecodeError, ValueError) as error:
        raise StorageError(f"unreadable status file {path}: {error}") from error
    if not isinstance(data, dict) or data.get("status") not in STATUSES:
        raise StorageError(f"invalid status record in {path}")
    return data


def require_passed_preflight(out_dir: str | Path) -> dict[str, Any]:
    """Return the preflight record only if it is a real, non-synthetic PASS."""
    record = read_status(Path(out_dir) / PREFLIGHT_MANIFEST)
    if record["status"] != "PASS":
        raise StorageError(f"preflight status is {record['status']}, not PASS")
    if record.get("synthetic"):
        raise StorageError("preflight record is synthetic and cannot gate a run")
    return record


# --- Hashing and atomic binary writes (T24) ----------------------------------

def file_sha256(path: str | Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def canonical_digest(payload: Any) -> str:
    text = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def write_bytes_atomic(path: str | Path, writer: Callable[[Any], None]) -> None:
    """``writer`` fills a temporary binary file that then replaces ``path``."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(dir=target.parent, prefix=f".{target.name}.",
                                     suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as handle:
            writer(handle)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, target)
    except BaseException:
        Path(temp_name).unlink(missing_ok=True)
        raise


# --- Neural checkpoints (REQ-035) --------------------------------------------

def save_checkpoint(path: str | Path, model: Any, *, family: str, candidate_id: str,
                    fold: Any, epoch: int, seed: int, scaler_sha256: str,
                    synthetic: bool = False) -> dict[str, Any]:
    """Write ``state_dict`` plus a ``.json`` sidecar. Does not decide what is best.

    If interrupted between the two writes the hashes disagree and
    :func:`load_checkpoint` refuses the pair.
    """
    import torch

    path = Path(path)
    if synthetic and SMOKE_DIR_NAME not in path.resolve().parts:
        raise StorageError("synthetic checkpoint must be under a smoke directory")
    if family not in ("cnn", "lstm") or epoch < 1:
        raise StorageError(f"invalid checkpoint identity {family!r}, epoch {epoch}")
    write_bytes_atomic(path, lambda handle: torch.save(model.state_dict(), handle))
    record = {
        "family": family, "candidate_id": candidate_id, "fold": fold.fold,
        "train_subjects": list(fold.train_subjects),
        "validation_subject": fold.validation_subject, "test_subject": fold.test_subject,
        "epoch": epoch, "seed": seed, "scaler_sha256": scaler_sha256,
        "n_parameters": sum(p.numel() for p in model.parameters() if p.requires_grad),
        "size_bytes": path.stat().st_size, "sha256": file_sha256(path),
        "scientific_status": "NON-SCIENTIFIC" if synthetic else "primary",
    }
    write_json_atomic(path.with_suffix(".json"), record)
    return record


def load_checkpoint(path: str | Path, make_model: Callable[[str], Any], fold: Any,
                    scaler_sha256: str) -> tuple[Any, dict[str, Any]]:
    """Verify hash, fold and scaler, then rebuild ``make_model(candidate_id)`` on CPU."""
    import torch

    path = Path(path)
    try:
        record = json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))
        actual = file_sha256(path)
    except (OSError, ValueError) as error:
        raise StorageError(f"unreadable checkpoint {path}: {error}") from error
    if actual != record["sha256"]:
        raise StorageError(f"{path}: checkpoint hash mismatch")
    if (record["fold"], record["test_subject"], tuple(record["train_subjects"])) != (
            fold.fold, fold.test_subject, tuple(fold.train_subjects)):
        raise StorageError(f"{path}: checkpoint belongs to a different fold")
    if record["scaler_sha256"] != scaler_sha256:
        raise StorageError(f"{path}: checkpoint was fitted with a different scaler")
    model = make_model(record["candidate_id"])
    model.load_state_dict(torch.load(path, map_location="cpu", weights_only=True))
    model.eval()
    return model, record


# --- Freeze snapshot (REQ-036) ------------------------------------------------

FREEZE_PACKAGES = ("numpy", "pandas", "scikit-learn", "joblib", "torch")
REQUIRED_APPROVERS = ("member1", "member2")


def build_snapshot(repo_root: str | Path, data_root: str | Path,
                   subjects: tuple[int, ...]) -> dict[str, Any]:
    """Hashes of everything that must not change during a run, read from disk now."""
    root = Path(repo_root)
    files = [root / "configs" / "protocol.json", root / "configs" / "loso_folds.csv",
             root / "requirements.txt", *sorted((root / "wearsense").glob("*.py"))]
    sources = {f"subject{s}.dat": Path(data_root) / "Protocol" / f"subject{s}.dat"
               for s in subjects}
    return {
        "files": {p.relative_to(root).as_posix(): file_sha256(p) for p in files},
        "sources": {name: file_sha256(p) for name, p in sources.items()},
        "environment": {"python": platform.python_version(),
                        "machine": platform.machine(),
                        **{n: metadata.version(n) for n in FREEZE_PACKAGES}},
    }


def snapshot_mismatches(frozen: dict[str, Any], current: dict[str, Any]) -> list[str]:
    problems = []
    for section in ("files", "sources", "environment"):
        old, new = frozen.get(section, {}), current.get(section, {})
        problems += [f"{section}: {key}" for key in sorted(set(old) | set(new))
                     if old.get(key) != new.get(key)]
    return problems


def write_freeze(path: str | Path, snapshot: dict[str, Any],
                 approvals: dict[str, str], frozen_utc: str) -> str:
    """Record the pre-test freeze once. Both students' names must be supplied.

    Callers must pass only approvals the students actually gave. Never overwrites.
    Returns the run ID derived from the snapshot.
    """
    names = [str(approvals.get(k, "")).strip() for k in REQUIRED_APPROVERS]
    if set(approvals) != set(REQUIRED_APPROVERS) or not all(names) or len(set(names)) != 2:
        raise StorageError("freeze needs two distinct approvals: member1 and member2")
    if Path(path).exists():
        raise StorageError(f"{path} exists; a correction needs a new run, not an overwrite")
    run_id = canonical_digest(snapshot)[:16]
    write_json_atomic(path, {"run_id": run_id, "frozen_utc": frozen_utc,
                             "approvals": dict(approvals), "snapshot": snapshot})
    return run_id


# --- Fit ledger and interruption recovery (REQ-037) ---------------------------

LEDGER_STATUSES = ("INCOMPLETE", "COMPLETE", "FAILED")


class FitLedger:
    """One JSON file per (fold, family, candidate) key under one frozen run.

    A fit is resumable only while INCOMPLETE. COMPLETE and FAILED records are
    final within a run, so a retry cannot silently replace a result.
    """

    def __init__(self, directory: str | Path, run_id: str) -> None:
        self.directory = Path(directory)
        self.run_id = run_id

    def _path(self, key: tuple[int, str, str]) -> Path:
        fold, family, candidate = key
        return self.directory / f"fold{fold}_{family}_{candidate}.json"

    def read(self, key: tuple[int, str, str]) -> dict[str, Any] | None:
        path = self._path(key)
        if not path.exists():
            return None
        record = read_status(path)
        if record.get("run_id") != self.run_id:
            raise StorageError(f"{path} belongs to run {record.get('run_id')}, "
                               f"not {self.run_id}")
        return record

    def record(self, key: tuple[int, str, str], status: str,
               artifacts: tuple[str | Path, ...] = (), **fields: Any) -> None:
        if status not in LEDGER_STATUSES:
            raise StorageError(f"invalid fit status {status!r}")
        previous = self.read(key)
        if previous is not None and previous["status"] != "INCOMPLETE":
            raise StorageError(f"fit {key} is already {previous['status']} in this run")
        hashes = {Path(a).resolve().as_posix(): file_sha256(a) for a in artifacts}
        write_json_atomic(self._path(key), {
            **fields, "status": status, "run_id": self.run_id, "fold": key[0],
            "family": key[1], "candidate_id": key[2], "artifacts": hashes})

    def is_complete(self, key: tuple[int, str, str]) -> bool:
        """True only for a COMPLETE record whose artifacts still match their hashes."""
        record = self.read(key)
        if record is None or record["status"] != "COMPLETE":
            return False
        for name, digest in record["artifacts"].items():
            if not Path(name).is_file() or file_sha256(name) != digest:
                raise StorageError(f"artifact of completed fit {key} changed: {name}")
        return True


def expected_fit_keys(protocol: Any) -> tuple[tuple[int, str, str], ...]:
    """The 72 primary (fold, family, candidate) keys."""
    return tuple((fold["fold"], family, candidate["id"])
                 for fold in protocol["splits"]["initial_folds"]
                 for family in protocol["fit_budget"]["model_families"]
                 for candidate in protocol["models"][family]["candidates"])
