"""Raw PAMAP2 source inventory (REQ-002, T04).

Selects only ``Protocol/subject101.dat`` to ``subject108.dat`` (IDs taken from
the frozen protocol), validates that each is a readable, nonempty regular file,
and records its size and SHA-256. Files are opened read-only and streamed;
nothing is parsed, copied or modified. Optional sessions and subject 109 are
never enumerated: they are reported only as present-but-excluded.

Usage: ``python -m wearsense.data --data-root data/PAMAP2_Dataset --out results/data_audit/source_manifest.csv``
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import os
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

from wearsense.config import load_protocol

PROTOCOL_DIR = "Protocol"
SOURCE_PATTERN = "subject{subject_id}.dat"
DOCUMENTATION_FILES = ("readme.pdf",)
SOURCE_DOI = "https://doi.org/10.24432/C5NW2H"
CHUNK_BYTES = 1 << 20
MANIFEST_COLUMNS = ("record_type", "subject_id", "relative_path", "size_bytes",
                    "sha256", "source_doi")


class SourceError(RuntimeError):
    """A required raw source file is missing, empty, unreadable or not a file."""


@dataclass(frozen=True)
class SourceRecord:
    subject_id: int
    relative_path: str
    size_bytes: int
    sha256: str


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(CHUNK_BYTES), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _check_readable(path: Path) -> int:
    if not path.is_file():
        raise SourceError(f"not a regular file or missing: {path}")
    size = path.stat().st_size
    if size == 0:
        raise SourceError(f"empty file: {path}")
    try:
        with open(path, "rb") as handle:
            handle.read(1)
    except OSError as error:
        raise SourceError(f"unreadable file {path}: {error}") from error
    return size


def inventory_protocol_sources(data_root: Path, subjects: tuple[int, ...]) -> list[SourceRecord]:
    """Return one record per subject in ``subjects``; raise on any problem."""
    protocol_dir = Path(data_root) / PROTOCOL_DIR
    if not protocol_dir.is_dir():
        raise SourceError(f"Protocol directory missing: {protocol_dir}")
    records = []
    for subject_id in subjects:
        path = protocol_dir / SOURCE_PATTERN.format(subject_id=subject_id)
        size = _check_readable(path)
        records.append(SourceRecord(
            subject_id=subject_id,
            relative_path=path.relative_to(data_root).as_posix(),
            size_bytes=size,
            sha256=sha256_file(path),
        ))
    return records


def excluded_present(data_root: Path, subjects: tuple[int, ...]) -> list[str]:
    """Names of Protocol files present but outside the cohort (reported, never read)."""
    protocol_dir = Path(data_root) / PROTOCOL_DIR
    wanted = {SOURCE_PATTERN.format(subject_id=s) for s in subjects}
    if not protocol_dir.is_dir():
        return []
    return sorted(p.name for p in protocol_dir.glob("subject*.dat") if p.name not in wanted)


def write_manifest(path: Path, data_root: Path, records: list[SourceRecord]) -> None:
    """Atomically write the CSV manifest, including documentation hashes."""
    rows = [{"record_type": "source", "subject_id": r.subject_id,
             "relative_path": r.relative_path, "size_bytes": r.size_bytes,
             "sha256": r.sha256, "source_doi": SOURCE_DOI} for r in records]
    for name in DOCUMENTATION_FILES:
        doc = Path(data_root) / name
        rows.append({"record_type": "documentation", "subject_id": "",
                     "relative_path": doc.relative_to(data_root).as_posix(),
                     "size_bytes": doc.stat().st_size, "sha256": sha256_file(doc),
                     "source_doi": SOURCE_DOI})
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=MANIFEST_COLUMNS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, path)
    except BaseException:
        Path(temp_name).unlink(missing_ok=True)
        raise


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m wearsense.data",
        description="Inventory and hash PAMAP2 Protocol subjects 101-108 (read-only).")
    parser.add_argument("--data-root", type=Path, default=Path("data/PAMAP2_Dataset"))
    parser.add_argument("--out", type=Path, default=Path("results/data_audit/source_manifest.csv"))
    parser.add_argument("--protocol", type=Path, default=Path("configs/protocol.json"))
    args = parser.parse_args(argv)
    try:
        subjects = tuple(load_protocol(args.protocol)["cohort"]["subjects"])
        records = inventory_protocol_sources(args.data_root, subjects)
        write_manifest(args.out, args.data_root, records)
    except Exception as error:  # noqa: BLE001 - reported to the user, exits nonzero
        print(f"INVENTORY FAILED: {error}", file=sys.stderr)
        return 1
    print(f"selected {len(records)} source files; wrote {args.out}")
    for name in excluded_present(args.data_root, subjects):
        print(f"present but excluded (not read): Protocol/{name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
