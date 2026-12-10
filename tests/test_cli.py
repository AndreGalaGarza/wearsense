"""T03 CLI scaffold tests (REQ-011, REQ-038 support).

The CLI must show help, reject bad arguments, refuse every action whose inputs or
gates are not met, never write PASS or COMPLETE when refusing, and import no
numerical or training stack before a refusal. ``analyze`` (T30) succeeds only on a
finished run's saved OOF predictions.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from wearsense import storage

REPO_ROOT = Path(__file__).resolve().parents[1]


def _run(*args: str, cwd: Path = REPO_ROOT) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-m", "wearsense", *args],
                          cwd=cwd, capture_output=True, text=True, check=False)


@pytest.mark.parametrize("args", [
    ["--help"], ["preflight", "--help"], ["run", "--help"], ["analyze", "--help"],
])
def test_help_exits_zero_and_documents_paths(args: list[str]) -> None:
    result = _run(*args)
    assert result.returncode == 0, result.stderr
    assert "usage:" in result.stdout
    if args[0] != "analyze" and args != ["--help"]:
        assert "--data-root" in result.stdout
    if args != ["--help"]:
        assert "--out" in result.stdout and "--protocol" in result.stdout


def test_top_level_help_lists_all_three_commands() -> None:
    out = _run("--help").stdout
    for name in ("preflight", "run", "analyze"):
        assert name in out


def test_no_command_is_a_usage_error() -> None:
    result = _run()
    assert result.returncode == 2
    assert "usage:" in result.stderr


def test_unknown_command_is_a_usage_error() -> None:
    result = _run("train")
    assert result.returncode == 2
    assert "invalid choice" in result.stderr


def test_unknown_option_is_a_usage_error() -> None:
    result = _run("preflight", "--bogus")
    assert result.returncode == 2


def test_run_refuses_and_exits_nonzero(tmp_path: Path) -> None:
    result = _run("run", "--out", str(tmp_path / "out"))
    assert result.returncode == 1
    assert result.stderr.startswith("error:")
    assert "refused" in result.stderr
    assert "COMPLETE" not in result.stdout + result.stderr


def test_analyze_without_a_finished_run_refuses(tmp_path: Path) -> None:
    result = _run("analyze", "--out", str(tmp_path / "out"))  # empty results folder
    assert result.returncode == 1  # nothing to analyze
    assert result.stderr.startswith("error: analyze refused:")  # clear reason
    assert "manifest.json not found" in result.stderr  # names the missing input
    assert "not implemented" not in result.stderr  # analyze is implemented now
    assert not (tmp_path / "out" / "metrics").exists()  # nothing written


_ACTIVITY = [1, 2, 3, 4, 5, 6, 7, 12, 13, 16, 17]  # class ID -> original activity ID


def _finished_run(folder: Path, *, oof_hash: str | None = None) -> Path:
    """Tiny OOF table (3 models, 2 participants) plus a matching COMPLETE manifest."""
    import hashlib  # manifest fingerprint
    import json  # manifest file

    folder.mkdir(parents=True)  # results folder
    lines = ["model,fold,test_subject,window_id,true_class,pred_class,"  # OOF header
             "original_true_id,original_pred_id,selected_config"]
    configs = {"rf": "RF-1", "cnn": "CNN-1", "lstm": "LSTM-1"}  # selected per model
    for model, config in configs.items():  # each model
        for fold, subject, pairs in ((1, 101, [(0, 0), (0, 1), (1, 1)]), (2, 102, [(1, 0), (2, 2)])):  # (true, pred)
            for i, (t, p) in enumerate(pairs):  # each window
                lines.append(f"{model},{fold},{subject},Protocol/subject{subject}.dat:{200 * i}-{200 * i + 200},"
                             f"{t},{p},{_ACTIVITY[t]},{_ACTIVITY[p]},{config}")  # one prediction
    oof = folder / "oof_predictions.csv"  # OOF path
    oof.write_text("\n".join(lines) + "\n", encoding="utf-8")  # write it
    digest = oof_hash or hashlib.sha256(oof.read_bytes()).hexdigest()  # real or deliberately wrong hash
    (folder / "manifest.json").write_text(json.dumps({  # minimal COMPLETE manifest
        "status": "COMPLETE", "synthetic": False, "problems": [], "run_id": "cli-fixture",
        "tables_sha256": {"oof_predictions.csv": digest},
        "models": [{"fold": f, "family": m, "selected": c} for m, c in configs.items() for f in (1, 2)]}),
        encoding="utf-8")
    return folder  # results folder


def test_analyze_on_a_finished_run_writes_metrics(tmp_path: Path) -> None:
    import json  # parse the printed summary

    out = _finished_run(tmp_path / "out")  # valid inputs
    result = _run("analyze", "--out", str(out))  # the public command
    assert result.returncode == 0, result.stderr  # success
    summary = json.loads(result.stdout)  # printed JSON summary
    assert summary["run_id"] == "cli-fixture" and set(summary["pooled"]) == {"rf", "cnn", "lstm"}  # all models
    assert summary["pooled"]["rf"]["n_windows"] == 5  # every window once
    # Pooled rf: class 0 TP=1 FP=1 FN=1 -> 1/2; class 1 TP=1 FP=1 FN=1 -> 1/2; class 2 -> 1; fixed 11 classes.
    assert summary["pooled"]["rf"]["macro_f1_fixed11"] == pytest.approx(2 / 11)  # hand value
    names = {"pooled.csv", "by_subject.csv", "by_class.csv", "analysis_manifest.json"}  # main outputs
    names |= {f"confusion_{m}_{k}.csv" for m in ("rf", "cnn", "lstm") for k in ("raw", "normalized")}  # matrices
    assert {p.name for p in (out / "metrics").iterdir()} == names  # exactly these files


def test_analyze_refuses_a_tampered_oof_table(tmp_path: Path) -> None:
    out = _finished_run(tmp_path / "out", oof_hash="0" * 64)  # manifest hash does not match
    result = _run("analyze", "--out", str(out))  # the public command
    assert result.returncode == 1  # refused
    assert "analyze refused" in result.stderr and "differs from the hash" in result.stderr  # reason
    assert not (out / "metrics").exists()  # nothing written


def test_preflight_on_missing_data_records_fail(tmp_path: Path) -> None:
    out = tmp_path / "out"
    result = _run("preflight", "--data-root", str(tmp_path / "none"), "--out", str(out))
    assert result.returncode == 1
    assert "preflight FAIL" in result.stderr
    assert storage.read_status(out / storage.PREFLIGHT_MANIFEST)["status"] == "FAIL"


def test_run_refuses_when_no_preflight_manifest(tmp_path: Path) -> None:
    result = _run("run", "--out", str(tmp_path))
    assert result.returncode == 1
    assert "run refused" in result.stderr
    assert "missing status file" in result.stderr


@pytest.mark.parametrize("status", ["FAIL", "INCOMPLETE", "FAILED"])
def test_run_refuses_non_pass_preflight(tmp_path: Path, status: str) -> None:
    storage.write_status(tmp_path / storage.PREFLIGHT_MANIFEST, status)
    result = _run("run", "--out", str(tmp_path))
    assert result.returncode == 1
    assert f"status is {status}, not PASS" in result.stderr


def test_run_with_pass_but_no_freeze_does_not_train(tmp_path: Path) -> None:
    storage.write_status(tmp_path / storage.PREFLIGHT_MANIFEST, "PASS")
    result = _run("run", "--out", str(tmp_path))
    assert result.returncode == 1
    assert "no protocol freeze" in result.stderr
    assert "No model was trained" in result.stderr


def test_synthetic_pass_cannot_gate_run(tmp_path: Path) -> None:
    smoke = tmp_path / "smoke"
    storage.write_status(smoke / storage.PREFLIGHT_MANIFEST, "PASS", synthetic=True)
    result = _run("run", "--out", str(smoke))
    assert result.returncode == 1
    assert "synthetic" in result.stderr


def test_invalid_protocol_is_rejected_before_action(tmp_path: Path) -> None:
    bad = tmp_path / "protocol.json"
    bad.write_text("{}", encoding="utf-8")
    result = _run("preflight", "--protocol", str(bad))
    assert result.returncode == 1
    assert "protocol check failed" in result.stderr


def test_missing_protocol_is_rejected(tmp_path: Path) -> None:
    result = _run("analyze", "--protocol", str(tmp_path / "none.json"))
    assert result.returncode == 1
    assert "protocol check failed" in result.stderr


def test_command_imports_no_numerical_or_training_stack(tmp_path: Path) -> None:
    code = (
        "import sys\n"
        "import wearsense.__main__ as m\n"
        "rc = m.main(['analyze', '--out', sys.argv[1]])\n"
        "bad = [n for n in ('numpy', 'pandas', 'torch', 'sklearn', 'joblib', "
        "'matplotlib') if n in sys.modules]\n"
        "print(rc, bad)\n"
    )
    result = subprocess.run([sys.executable, "-c", code, str(tmp_path / "o")],
                            cwd=REPO_ROOT, capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "1 []"
