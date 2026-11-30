"""T10 audit reconciliation tests (REQ-010; T-DATA-05).

Synthetic expected counts are worked by hand. Real-data counts are compared with
the T06 summary, the exploratory diagnostics (an independent script) and the T04
source manifest; those tests are skipped when the raw files are absent.
"""

from __future__ import annotations

import copy
import csv
import json
from collections import Counter
from pathlib import Path

import numpy as np
import pytest

from wearsense import audit
from wearsense.config import load_protocol
from wearsense.data import parse_recording, sha256_file

REPO_ROOT = Path(__file__).resolve().parents[1]
REAL_ROOT = REPO_ROOT / "data" / "PAMAP2_Dataset"
DATA_AUDIT = REPO_ROOT / "results" / "data_audit"
SAVED_DIR = DATA_AUDIT / "preprocessing"
SAVED_INDEX = REPO_ROOT / "results" / "preprocessing" / "window_index.csv"
MANIFEST = DATA_AUDIT / "source_manifest.csv"
DIAGNOSTICS = (REPO_ROOT / "results" / "data_audit_missing_runs"
               / "window_gap_diagnostics.csv")
PROTOCOL_PATH = REPO_ROOT / "configs" / "protocol.json"
PROTOCOL = load_protocol(PROTOCOL_PATH)
ALLOWED = (1, 2, 3, 4, 5, 6, 7, 12, 13, 16, 17)
ENDPOINT, RUN, TOTAL = "missing_endpoint", "missing_run_limit", "total_missing_limit"


def _read(path: Path) -> list[dict[str, str]]:
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _write_raw(path: Path) -> Path:
    """1305 rows with a known fate for every row.

    rows 0-9 activity 0; 10-1059 walking (5 windows + 50 tail); 1060-1079 activity
    24; 1080-1179 sitting (short); 1180-1184 activity 0; 1185-1304 ironing (short).
    Walking window 1 has a 5-row gap, window 2 a 6-row gap, window 3 a missing
    first row plus that gap is its only fault, window 4 is complete, window 0 too.
    """
    activities = ([0] * 10 + [4] * 1050 + [24] * 20 + [2] * 100 + [0] * 5 + [17] * 120)
    missing = {(r, 4) for r in range(260, 265)}       # window 1 (rows 210-409)
    missing |= {(r, 5) for r in range(460, 466)}      # window 2 (rows 410-609)
    missing |= {(610, 6)}                             # window 3 (rows 610-809)
    missing |= {(0, 4), (1190, 4)}                    # outside every candidate
    lines = []
    for r, a in enumerate(activities):
        tokens = [repr(r / 100), str(a)] + [str(r + 1000 * c) for c in range(2, 54)]
        for c in (4, 5, 6):
            if (r, c) in missing:
                tokens[c] = "NaN"
        lines.append(" ".join(tokens))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="ascii")
    return path


def _one_audit(tmp_path: Path, subject_id: int = 900, name: str = "r.dat"):
    path = _write_raw(tmp_path / name)
    recording = parse_recording(path, subject_id, PROTOCOL, source_file=name)
    return audit.audit_recording(recording, PROTOCOL, "hash")


def test_hand_worked_accounting(tmp_path: Path) -> None:
    result = _one_audit(tmp_path)
    audit.reconcile([result], 200)
    rows = {r["activity_id"]: r for r in result.activity_rows}
    assert sorted(rows) == sorted((0, 24, *ALLOWED))
    walking = rows[4]
    expected = {
        "raw_rows": 1050, "segment_rows": 1050, "segments": 1, "candidate_windows": 5,
        "accepted_windows": 3, "rejected_windows": 2, "accepted_rows": 600,
        "rejected_rows": 400, "tail_rows": 50, f"primary_{RUN}": 1,
        f"primary_{ENDPOINT}": 1, f"primary_{TOTAL}": 0, f"flag_{RUN}": 1,
        "candidate_nan_cells": 12, "accepted_filled_cells": 5,
        "accepted_windows_with_filled_cells": 1, "rejected_nan_cells": 7,
        "segment_nan_cells": 12, "excluded_rows": 0, "short_segments": 0}
    assert {k: walking[k] for k in expected} == expected
    assert (rows[0]["excluded_rows"], rows[0]["excluded_runs"]) == (15, 2)
    assert (rows[24]["excluded_rows"], rows[24]["excluded_runs"]) == (20, 1)
    for activity_id, length in ((2, 100), (17, 120)):
        r = rows[activity_id]
        assert (r["short_segments"], r["short_segment_rows"], r["tail_rows"],
                r["candidate_windows"]) == (1, length, length, 0)
    assert rows[17]["segment_nan_cells"] == 1
    assert all(rows[1][c] == 0 for c in audit.COUNT_COLUMNS)

    total = result.source_row
    assert (total["raw_rows"], total["excluded_rows"], total["accepted_rows"],
            total["rejected_rows"], total["tail_rows"]) == (1305, 35, 600, 400, 270)
    assert [r["eligible"] for r in result.index_rows] == [1, 1, 0, 0, 1]
    assert set(result.index_rows[0]) == set(audit.INDEX_COLUMNS)
    channels = result.channel_rows
    assert [c["candidate_nan_cells"] for c in channels[:3]] == [5, 6, 1]
    assert [c["accepted_filled_cells"] for c in channels[:3]] == [5, 0, 0]
    assert [c["segment_nan_cells"] for c in channels[:3]] == [6, 6, 1]


@pytest.mark.parametrize("column, message", [
    ("raw_rows", "raw != excluded"), ("tail_rows", "segment rows"),
    ("accepted_windows", "candidates != accepted"),
    (f"primary_{RUN}", "primary reasons"), ("accepted_filled_cells", "missing cells"),
])
def test_reconcile_detects_corrupted_counts(tmp_path: Path, column, message) -> None:
    result = _one_audit(tmp_path)
    broken = copy.deepcopy(result.activity_rows)
    next(r for r in broken if r["activity_id"] == 4)[column] += 1
    bad = audit.RecordingAudit(broken, result.source_row, result.channel_rows,
                               result.index_rows, {})
    with pytest.raises(audit.AuditError, match=message):
        audit.reconcile([bad], 200)


def test_reconcile_detects_duplicate_and_missing_index_rows(tmp_path: Path) -> None:
    result = _one_audit(tmp_path)
    with pytest.raises(audit.AuditError, match="duplicate window_id"):
        audit.reconcile([result, result], 200)
    short = audit.RecordingAudit(result.activity_rows, result.source_row,
                                 result.channel_rows, result.index_rows[:-1], {})
    with pytest.raises(audit.AuditError, match="index rows != candidates"):
        audit.reconcile([short], 200)


# --- Whole-cohort run on synthetic files ----------------------------------------

def _cohort(tmp_path: Path) -> tuple[Path, Path]:
    root = tmp_path / "raw"
    lines = ["record_type,subject_id,relative_path,size_bytes,sha256,source_doi"]
    for subject in range(101, 109):
        path = _write_raw(root / "Protocol" / f"subject{subject}.dat")
        lines.append(f"source,{subject},Protocol/{path.name},{path.stat().st_size},"
                     f"{sha256_file(path)},synthetic")
    manifest = tmp_path / "manifest.csv"
    manifest.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return root, manifest


def _args(tmp_path: Path, root: Path, manifest: Path, out: str = "out") -> list[str]:
    return ["--data-root", str(root), "--manifest", str(manifest),
            "--protocol", str(PROTOCOL_PATH), "--out-dir", str(tmp_path / out),
            "--index-out", str(tmp_path / out / "index" / "window_index.csv")]


def test_cli_smoke_outputs_and_determinism(tmp_path: Path, capsys) -> None:
    root, manifest = _cohort(tmp_path)
    before = {p.name: sha256_file(p) for p in (root / "Protocol").iterdir()}
    assert audit.main(_args(tmp_path, root, manifest)) == 0
    assert "40 candidates = 24 accepted + 16 rejected" in capsys.readouterr().out
    assert {p.name: sha256_file(p) for p in (root / "Protocol").iterdir()} == before
    out = tmp_path / "out"
    summary = json.loads((out / audit.SUMMARY_FILE).read_text())
    assert summary["totals"]["raw_rows"] == 8 * 1305
    assert summary["totals"][f"primary_{ENDPOINT}"] == 8
    assert summary["active_activities_without_filled_example"] == [5, 6, 7, 12, 13, 16]
    assert summary["classes_without_retained_windows"]["101"] == [
        1, 2, 3, 5, 6, 7, 12, 13, 16, 17]
    for name, digest in summary["output_sha256"].items():
        path = out / "index" / name if name == "window_index.csv" else out / name
        assert sha256_file(path) == digest
    support = _read(out / audit.SUPPORT_FILE)
    assert [(r["activity_4"], r["total"], r["n_classes_present"]) for r in support] == [
        ("3", "3", "1")] * 8
    index = _read(out / "index" / "window_index.csv")
    assert len(index) == len({r["window_id"] for r in index}) == 40
    assert (out / audit.FIGURE_FILE).read_bytes().startswith(b"\x89PNG")
    # The only filled walking window ties across subjects: lowest subject wins.
    values = _read(out / audit.WAVEFORM_FILE)
    assert {r["window_id"] for r in values} == {"Protocol/subject101.dat:210-410"}
    assert [int(r["source_row"]) for r in values] == list(range(210, 410))
    filled = [r for r in values if r["filled"] == "1"]
    assert [(int(r["source_row"]), r["raw_value"], float(r["clean_value"]))
            for r in filled] == [(r, "", r + 4000.0) for r in range(260, 265)]

    assert audit.main(_args(tmp_path, root, manifest, "again")) == 0
    for name in (*audit.TABLE_FILES, audit.SUMMARY_FILE):
        assert (out / name).read_bytes() == (tmp_path / "again" / name).read_bytes()


def test_plotted_coordinates_match_values(tmp_path: Path) -> None:
    result = _one_audit(tmp_path)
    (waveform,) = result.waveforms.values()
    rows = audit.waveform_rows([waveform])
    figure = audit.waveform_figure([waveform], {4: "Walking"})
    full, zoom = figure.axes
    source = np.arange(210, 410) + 4000.0
    source[50:55] = np.nan
    for axis, view in ((full, slice(None)), (zoom, slice(38, 67))):
        lines = {line.get_gid(): line for line in axis.get_lines()}
        times = np.array([float(r["time_s"]) for r in rows])[view]
        np.testing.assert_allclose(lines["raw"].get_xdata(), times, atol=1e-9)
        np.testing.assert_array_equal(lines["raw"].get_ydata(), source[view])
        expected = np.where(np.isnan(source), np.arange(210, 410) + 4000.0, np.nan)
        np.testing.assert_array_equal(lines["filled"].get_ydata(), expected[view])


def test_example_rank_prefers_longer_gap_then_larger_spread() -> None:
    longer_still = audit._rank(5, 0.1, 108, 900)
    shorter_moving = audit._rank(4, 9.0, 101, 0)
    still = audit._rank(4, 0.1, 101, 0)
    assert sorted([still, shorter_moving, longer_still]) == [
        longer_still, shorter_moving, still]
    assert audit._rank(4, 1.0, 101, 5) < audit._rank(4, 1.0, 102, 0)
    assert audit._gap_channel((0, 3, 1, 3)) == 1


def test_empty_figure_is_explicit() -> None:
    figure = audit.waveform_figure([], {})
    assert "No retained" in figure.axes[0].texts[0].get_text()


@pytest.mark.parametrize("damage", ["content", "manifest_subject", "no_manifest"])
def test_cli_fails_without_writing(tmp_path: Path, capsys, damage: str) -> None:
    root, manifest = _cohort(tmp_path)
    if damage == "content":
        with open(root / "Protocol" / "subject105.dat", "r+b") as handle:
            handle.seek(-2, 2)
            handle.write(b"7")
    elif damage == "manifest_subject":
        text = manifest.read_text().splitlines()
        manifest.write_text("\n".join(text[:-1]) + "\n")
    else:
        manifest.unlink()
    assert audit.main(_args(tmp_path, root, manifest)) == 1
    assert "AUDIT FAILED" in capsys.readouterr().err
    assert not (tmp_path / "out").exists()


# --- Real data ------------------------------------------------------------------

needs_raw = pytest.mark.skipif(not (REAL_ROOT / "Protocol").is_dir(),
                               reason="raw data absent")


@pytest.fixture(scope="module")
def real_run(tmp_path_factory):
    out = tmp_path_factory.mktemp("audit")
    summary = audit.run_audit(REAL_ROOT, out, out / "window_index.csv", MANIFEST,
                              PROTOCOL_PATH)
    return out, summary


@needs_raw
def test_real_audit_matches_independent_references(real_run) -> None:
    out, summary = real_run
    totals = summary["totals"]
    t06 = {int(r["subject_id"]): r for r in
           _read(DATA_AUDIT / "segmentation" / "segmentation_summary.csv")}
    manifest = audit.read_source_hashes(MANIFEST)
    sources = _read(out / audit.SOURCE_FILE_TABLE)
    assert [int(r["subject_id"]) for r in sources] == list(range(101, 109))
    for r in sources:
        earlier = t06[int(r["subject_id"])]
        assert r["raw_rows"] == earlier["n_rows"]
        assert r["segment_rows"] == earlier["n_allowed_rows"]
        assert r["excluded_rows"] == earlier["n_excluded_rows"]
        assert r["segments"] == earlier["n_segments"]
        assert r["sha256"] == manifest[int(r["subject_id"])]
        assert sha256_file(REAL_ROOT / r["source_file"]) == r["sha256"]

    diagnostics = [r for r in _read(DIAGNOSTICS) if int(r["subject"]) <= 108
                   and int(r["activity_id"]) in ALLOWED]
    candidates, accepted, cells = Counter(), Counter(), Counter()
    for r in diagnostics:
        key = (r["subject"], r["activity_id"])
        candidates[key] += 1
        cells[key] += int(r["missing_cells"])
        accepted[key] += r["potentially_recoverable"] == "True"
    table = _read(out / audit.ACCOUNTING_FILE)
    for r in table:
        key = (r["subject_id"], r["activity_id"])
        assert int(r["candidate_windows"]) == candidates[key], key
        assert int(r["accepted_windows"]) == accepted[key], key
        assert int(r["candidate_nan_cells"]) == cells[key], key
    for r in _read(out / audit.SUPPORT_FILE):
        for a in ALLOWED:
            assert int(r[f"activity_{a}"]) == accepted[(r["subject_id"], str(a))]

    assert totals["raw_rows"] == sum(int(r["n_rows"]) for r in t06.values())
    assert (totals["candidate_windows"], totals["accepted_windows"],
            totals["rejected_windows"], totals["tail_rows"]) == (9414, 8437, 977, 10712)
    assert [totals[c] for c in audit.PRIMARY_COLUMNS] == [0, 194, 122, 661, 0]
    assert totals["accepted_windows_with_filled_cells"] == 2653
    assert totals["raw_rows"] == (totals["excluded_rows"] + totals["accepted_rows"]
                                  + totals["rejected_rows"] + totals["tail_rows"])

    index = _read(out / "window_index.csv")
    assert len(index) == len({r["window_id"] for r in index}) == 9414
    assert [int(r["eligible"]) for r in index] == [
        int(r["potentially_recoverable"] == "True") for r in diagnostics]


@needs_raw
def test_real_waveform_values_match_raw_files(real_run) -> None:
    out, summary = real_run
    values = _read(out / audit.WAVEFORM_FILE)
    windows = {r["window_id"] for r in values}
    assert len(values) == 200 * len(windows)
    assert len(windows) == 7 - len(summary["active_activities_without_filled_example"])
    raw_columns = (4, 5, 6, 10, 11, 12, 21, 22, 23, 27, 28, 29, 38, 39, 40, 44, 45, 46)
    for window_id in windows:
        rows = [r for r in values if r["window_id"] == window_id]
        source_file = window_id.rsplit(":", 1)[0]
        wanted = {int(r["source_row"]): r for r in rows}
        column = raw_columns[int(rows[0]["channel_id"])]
        with open(REAL_ROOT / source_file, "rb") as handle:
            for number, line in enumerate(handle):
                if number not in wanted:
                    continue
                token = line.split()[column]
                r = wanted.pop(number)
                if r["filled"] == "1":
                    assert token == b"NaN" and r["raw_value"] == ""
                else:
                    assert float(r["raw_value"]) == float(token)
                    assert np.float32(r["clean_value"]) == np.float32(float(token))
                if not wanted:
                    break
        assert not wanted


@needs_raw
def test_saved_real_audit_matches_fresh_computation(real_run) -> None:
    """Fails until the audit is generated with
    ``python -m wearsense.audit --data-root data/PAMAP2_Dataset``.
    """
    out, _ = real_run
    pairs = [(SAVED_DIR / n, out / n) for n in (*audit.TABLE_FILES, audit.SUMMARY_FILE)]
    pairs.append((SAVED_INDEX, out / "window_index.csv"))
    for saved, fresh in pairs:
        assert saved.is_file(), f"saved audit missing: {saved}"
        assert saved.read_bytes() == fresh.read_bytes(), saved.name
    assert (SAVED_DIR / audit.FIGURE_FILE).is_file()
