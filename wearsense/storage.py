"""Status and manifest storage (T03 scaffold; full freeze and manifest arrive in T24).

Writes are atomic (temporary file in the same directory, then ``os.replace``).
Synthetic payloads may be written only under a directory named ``smoke`` so that
NON-SCIENTIFIC outputs cannot land in primary result paths (SPEC §4.2, §10.3).
"""

from __future__ import annotations

import json
import os
import tempfile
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
