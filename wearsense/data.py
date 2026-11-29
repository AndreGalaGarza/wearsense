"""Raw PAMAP2 source inventory and row parsing (REQ-002 to REQ-005, T04-T05).

Row parsing (T05)
-----------------
:func:`load_cohort_recording` turns one cohort ``.dat`` file into a read-only
:class:`Recording` holding every source row: 0-based row index, timestamp,
original activity ID, encoded class and the 18 protocol channels. Rows outside
the 11 classes stay in place with class :data:`EXCLUDED_CLASS_ID`, so that
segmentation can treat them as boundaries. Sensor ``NaN`` is preserved; ``Inf``
in a selected channel is preserved and logged for later window rejection. A wrong
field count, malformed number, non-ASCII byte, nonfinite timestamp or
nonintegral activity ID raises :class:`ParseError` naming the file and line.
Timestamp order and gaps are not judged here (T06). Any integral activity ID
outside the mapping is excluded, not rejected.

Inventory (T04)
---------------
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
import logging
import math
import os
import sys
import tempfile
from array import array
from dataclasses import dataclass
from operator import itemgetter
from pathlib import Path

import numpy as np

from wearsense.config import Protocol, load_protocol

LOGGER = logging.getLogger(__name__)
EXCLUDED_CLASS_ID = -1
_MAX_ACTIVITY_MAGNITUDE = 2**31 - 1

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


# --- Row parsing (T05) --------------------------------------------------------

class ParseError(ValueError):
    """A raw file violates the row schema. ``line_number`` is 1-based, 0 = whole file."""

    def __init__(self, source_file: str, line_number: int, reason: str) -> None:
        where = f"{source_file}:{line_number}" if line_number else source_file
        super().__init__(f"{where}: {reason}")
        self.source_file = source_file
        self.line_number = line_number
        self.reason = reason


@dataclass(frozen=True)
class Channel:
    channel_id: int
    name: str
    raw_index: int
    location: str
    modality: str
    axis: str
    unit: str


@dataclass(frozen=True)
class ActivityClass:
    class_id: int
    activity_id: int
    name: str


@dataclass(frozen=True)
class RowSchema:
    """Column, channel and label mapping taken only from the validated protocol."""

    n_columns: int
    timestamp_index: int
    activity_index: int
    missing_token: str
    channels: tuple[Channel, ...]
    classes: tuple[ActivityClass, ...]

    @classmethod
    def from_protocol(cls, protocol: Protocol) -> RowSchema:
        raw, sensors = protocol["raw_schema"], protocol["sensors"]
        channels = []
        for entry in sensors["channels"]:
            location, modality, axis = entry["name"].split("_")
            channels.append(Channel(
                channel_id=entry["channel_id"], name=entry["name"],
                raw_index=entry["raw_index"], location=location, modality=modality,
                axis=axis, unit=sensors["units"][modality]))
        return cls(
            n_columns=raw["n_columns"],
            timestamp_index=raw["timestamp_index"],
            activity_index=raw["activity_index"],
            missing_token=raw["allowed_missing_token"],
            channels=tuple(channels),
            classes=tuple(ActivityClass(m["class_id"], m["activity_id"], m["name"])
                          for m in protocol["classes"]["mapping"]),
        )

    def class_id_for(self, activity_id: int) -> int:
        """Encoded class of an original activity ID, or :data:`EXCLUDED_CLASS_ID`."""
        for entry in self.classes:
            if entry.activity_id == activity_id:
                return entry.class_id
        return EXCLUDED_CLASS_ID

    def activity_for(self, class_id: int) -> ActivityClass:
        """Inverse mapping: original activity ID and name of an encoded class."""
        for entry in self.classes:
            if entry.class_id == class_id:
                return entry
        raise KeyError(f"unknown class ID {class_id!r}")


@dataclass(frozen=True)
class InfIssue:
    """An infinite reading in a selected channel (invalid, never interpolated)."""

    source_file: str
    line_number: int
    channel_id: int
    channel_name: str
    raw_index: int


@dataclass(frozen=True, eq=False)
class Recording:
    """All rows of one source file, in source order. Arrays are read-only."""

    subject_id: int
    source_file: str
    row_index: np.ndarray    # int64 [N], 0-based source row (line number - 1)
    timestamp: np.ndarray    # float64 [N], seconds, finite
    activity_id: np.ndarray  # int64 [N], original PAMAP2 ID
    class_id: np.ndarray     # int8 [N], 0..10 or EXCLUDED_CLASS_ID
    signals: np.ndarray      # float64 [N, 18], protocol channel order
    inf_issues: tuple[InfIssue, ...]

    def __len__(self) -> int:
        return len(self.row_index)


def _is_number(token: str) -> bool:
    try:
        float(token)
    except ValueError:
        return False
    return "_" not in token


def _frozen_array(values: object, dtype: type) -> np.ndarray:
    result = np.array(values, dtype=dtype)
    result.setflags(write=False)
    return result


def parse_recording(path: Path, subject_id: int, protocol: Protocol,
                    source_file: str | None = None) -> Recording:
    """Parse every row of ``path``; raise on the first schema violation.

    Low-level entry point (also used for synthetic fixtures). Primary data must
    be read through :func:`load_cohort_recording`.
    """
    if subject_id in protocol["cohort"]["excluded_subjects"]:
        raise SourceError(f"subject {subject_id} is excluded by the protocol")
    schema = RowSchema.from_protocol(protocol)
    name = str(path) if source_file is None else source_file
    class_of = {c.activity_id: c.class_id for c in schema.classes}
    select = itemgetter(*(c.raw_index for c in schema.channels))
    timestamps, signals = array("d"), array("d")
    activities, classes = array("q"), array("b")
    inf_issues: list[InfIssue] = []
    line_number = 0
    try:
        with open(path, "rb") as handle:
            for line_number, line in enumerate(handle, start=1):
                try:
                    text = line.decode("ascii")
                except UnicodeDecodeError:
                    raise ParseError(name, line_number, "non-ASCII bytes") from None
                tokens = text.split()
                if len(tokens) != schema.n_columns:
                    raise ParseError(name, line_number, f"expected {schema.n_columns} "
                                     f"fields, found {len(tokens)}")
                try:
                    values = list(map(float, tokens))
                except ValueError:
                    values = None
                # float() accepts digit separators; PAMAP2 numbers have none.
                if values is None or "_" in text:
                    column = next(i for i, t in enumerate(tokens) if not _is_number(t))
                    raise ParseError(name, line_number, "malformed number "
                                     f"{tokens[column]!r} in 0-based column {column}")
                if "n" in text or "N" in text:
                    for column, (token, value) in enumerate(zip(tokens, values)):
                        if value != value and token != schema.missing_token:
                            raise ParseError(
                                name, line_number, f"unsupported missing token "
                                f"{token!r} in 0-based column {column}")
                timestamp = values[schema.timestamp_index]
                if not math.isfinite(timestamp):
                    raise ParseError(name, line_number, "timestamp is not finite: "
                                     f"{tokens[schema.timestamp_index]!r}")
                activity = values[schema.activity_index]
                # is_integer() is False for NaN and Inf.
                if not (activity.is_integer()
                        and abs(activity) <= _MAX_ACTIVITY_MAGNITUDE):
                    raise ParseError(name, line_number, "activity ID is not an integer: "
                                     f"{tokens[schema.activity_index]!r}")
                selected = select(values)
                if math.inf in selected or -math.inf in selected:
                    inf_issues.extend(
                        InfIssue(name, line_number, c.channel_id, c.name, c.raw_index)
                        for c, value in zip(schema.channels, selected)
                        if math.isinf(value))
                timestamps.append(timestamp)
                activities.append(int(activity))
                classes.append(class_of.get(int(activity), EXCLUDED_CLASS_ID))
                signals.extend(selected)
    except OSError as error:
        raise SourceError(f"unreadable file {path}: {error}") from error
    if not line_number:
        raise ParseError(name, 0, "file contains no rows")
    if inf_issues:
        first = inf_issues[0]
        LOGGER.warning(
            "%s: %d infinite selected-channel readings (first: line %d, %s)",
            name, len(inf_issues), first.line_number, first.channel_name)
    matrix = np.frombuffer(signals, dtype=np.float64).reshape(-1, len(schema.channels))
    matrix.setflags(write=False)
    return Recording(
        subject_id=subject_id,
        source_file=name,
        row_index=_frozen_array(np.arange(line_number), np.int64),
        timestamp=_frozen_array(timestamps, np.float64),
        activity_id=_frozen_array(activities, np.int64),
        class_id=_frozen_array(classes, np.int8),
        signals=matrix,
        inf_issues=tuple(inf_issues),
    )


def load_cohort_recording(data_root: Path, subject_id: int,
                          protocol: Protocol) -> Recording:
    """Parse ``Protocol/subject<ID>.dat`` for a cohort subject only."""
    if subject_id not in protocol["cohort"]["subjects"]:
        raise SourceError(f"subject {subject_id} is not in the protocol cohort")
    path = Path(data_root) / PROTOCOL_DIR / SOURCE_PATTERN.format(subject_id=subject_id)
    _check_readable(path)
    return parse_recording(path, subject_id, protocol,
                           source_file=path.relative_to(data_root).as_posix())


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
