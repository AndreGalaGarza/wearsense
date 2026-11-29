"""T04 source-inventory tests (REQ-002).

Fixtures are small synthetic byte files in temporary directories, not PAMAP2 data.
The hash oracle is hashlib over the same bytes, computed independently of the module.
"""

from __future__ import annotations

import hashlib
import os
import subprocess
import sys
from pathlib import Path

import pytest

from wearsense import data
from wearsense.data import SourceError, inventory_protocol_sources

REPO_ROOT = Path(__file__).resolve().parents[1]
COHORT = tuple(range(101, 109))
REAL_ROOT = REPO_ROOT / "data" / "PAMAP2_Dataset"


def _make_tree(root: Path, subjects=COHORT, payload: bytes = b"x") -> dict[int, bytes]:
    protocol = root / "Protocol"
    protocol.mkdir(parents=True, exist_ok=True)
    contents = {}
    for s in subjects:
        body = payload + str(s).encode()
        (protocol / f"subject{s}.dat").write_bytes(body)
        contents[s] = body
    return contents


def test_selects_exactly_the_eight_primary_files(tmp_path: Path) -> None:
    _make_tree(tmp_path)
    records = inventory_protocol_sources(tmp_path, COHORT)
    assert [r.subject_id for r in records] == list(COHORT)
    assert [r.relative_path for r in records] == [
        f"Protocol/subject{s}.dat" for s in COHORT]


def test_size_and_sha256_match_independent_reference(tmp_path: Path) -> None:
    contents = _make_tree(tmp_path)
    for record in inventory_protocol_sources(tmp_path, COHORT):
        body = contents[record.subject_id]
        assert record.size_bytes == len(body)
        assert record.sha256 == hashlib.sha256(body).hexdigest()


def test_streaming_hash_matches_multi_chunk_file(tmp_path: Path) -> None:
    body = os.urandom(data.CHUNK_BYTES * 2 + 17)
    path = tmp_path / "big.bin"
    path.write_bytes(body)
    assert data.sha256_file(path) == hashlib.sha256(body).hexdigest()


@pytest.mark.parametrize("missing", [101, 108])
def test_missing_file_blocks(tmp_path: Path, missing: int) -> None:
    _make_tree(tmp_path)
    (tmp_path / "Protocol" / f"subject{missing}.dat").unlink()
    with pytest.raises(SourceError, match="missing"):
        inventory_protocol_sources(tmp_path, COHORT)


def test_empty_file_blocks(tmp_path: Path) -> None:
    _make_tree(tmp_path)
    (tmp_path / "Protocol" / "subject103.dat").write_bytes(b"")
    with pytest.raises(SourceError, match="empty"):
        inventory_protocol_sources(tmp_path, COHORT)


def test_directory_in_place_of_file_blocks(tmp_path: Path) -> None:
    _make_tree(tmp_path)
    target = tmp_path / "Protocol" / "subject104.dat"
    target.unlink()
    target.mkdir()
    with pytest.raises(SourceError, match="not a regular file"):
        inventory_protocol_sources(tmp_path, COHORT)


@pytest.mark.skipif(hasattr(os, "geteuid") and os.geteuid() == 0,
                    reason="root can read mode-000 files")
def test_unreadable_file_blocks(tmp_path: Path) -> None:
    _make_tree(tmp_path)
    target = tmp_path / "Protocol" / "subject105.dat"
    target.chmod(0)
    try:
        with pytest.raises(SourceError, match="unreadable"):
            inventory_protocol_sources(tmp_path, COHORT)
    finally:
        target.chmod(0o644)


def test_missing_protocol_directory_blocks(tmp_path: Path) -> None:
    with pytest.raises(SourceError, match="Protocol directory missing"):
        inventory_protocol_sources(tmp_path, COHORT)


def test_extra_subject109_and_optional_files_are_not_selected(tmp_path: Path) -> None:
    contents = _make_tree(tmp_path)
    _make_tree(tmp_path, subjects=(109,), payload=b"y")
    optional = tmp_path / "Optional"
    optional.mkdir()
    (optional / "subject101_optional.dat").write_bytes(b"optional")
    records = inventory_protocol_sources(tmp_path, COHORT)
    assert len(records) == 8
    assert {r.subject_id for r in records} == set(COHORT)
    assert all(r.sha256 == hashlib.sha256(contents[r.subject_id]).hexdigest()
               for r in records)
    assert data.excluded_present(tmp_path, COHORT) == ["subject109.dat"]


def test_changed_content_changes_the_hash(tmp_path: Path) -> None:
    _make_tree(tmp_path)
    before = {r.subject_id: r.sha256 for r in inventory_protocol_sources(tmp_path, COHORT)}
    target = tmp_path / "Protocol" / "subject106.dat"
    target.write_bytes(target.read_bytes() + b"\n")
    after = {r.subject_id: r.sha256 for r in inventory_protocol_sources(tmp_path, COHORT)}
    assert after[106] != before[106]
    assert all(after[s] == before[s] for s in COHORT if s != 106)


def test_inventory_does_not_modify_sources(tmp_path: Path) -> None:
    _make_tree(tmp_path)
    protocol = tmp_path / "Protocol"
    snapshot = {p.name: (p.stat().st_size, p.stat().st_mtime_ns, p.read_bytes())
                for p in protocol.iterdir()}
    inventory_protocol_sources(tmp_path, COHORT)
    after = {p.name: (p.stat().st_size, p.stat().st_mtime_ns, p.read_bytes())
             for p in protocol.iterdir()}
    assert after == snapshot


def test_manifest_csv_contents(tmp_path: Path) -> None:
    _make_tree(tmp_path)
    (tmp_path / "readme.pdf").write_bytes(b"%PDF-doc")
    out = tmp_path / "out" / "source_manifest.csv"
    records = inventory_protocol_sources(tmp_path, COHORT)
    data.write_manifest(out, tmp_path, records)
    lines = out.read_text(encoding="utf-8").splitlines()
    assert lines[0] == ",".join(data.MANIFEST_COLUMNS)
    assert len(lines) == 1 + 8 + 1
    assert lines[-1].startswith("documentation,,readme.pdf,8,")
    assert not [p for p in out.parent.iterdir() if p.suffix == ".tmp"]


def test_cli_fails_nonzero_on_missing_source(tmp_path: Path) -> None:
    protocol = REPO_ROOT / "configs" / "protocol.json"
    result = subprocess.run(
        [sys.executable, "-m", "wearsense.data", "--data-root", str(tmp_path),
         "--out", str(tmp_path / "m.csv"), "--protocol", str(protocol)],
        cwd=REPO_ROOT, capture_output=True, text=True, check=False)
    assert result.returncode == 1
    assert "INVENTORY FAILED" in result.stderr
    assert not (tmp_path / "m.csv").exists()


@pytest.mark.skipif(not (REAL_ROOT / "Protocol" / "subject101.dat").exists(),
                    reason="local PAMAP2 data not present")
def test_committed_manifest_matches_real_files() -> None:
    """Regression: the saved manifest must match the current real files."""
    manifest = REPO_ROOT / "results" / "data_audit" / "source_manifest.csv"
    rows = [line.split(",") for line in manifest.read_text(encoding="utf-8").splitlines()[1:]]
    saved = {int(r[1]): (r[2], int(r[3]), r[4]) for r in rows if r[0] == "source"}
    assert sorted(saved) == list(COHORT)
    for record in inventory_protocol_sources(REAL_ROOT, COHORT):
        path, size, digest = saved[record.subject_id]
        assert record.relative_path == path
        assert record.size_bytes == size
        assert record.sha256 == digest
