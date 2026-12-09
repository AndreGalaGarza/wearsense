"""T03 CLI scaffold tests (REQ-011, REQ-038 support).

The scaffold must show help, reject bad arguments, refuse every action it cannot
perform, never write PASS or COMPLETE, and import no numerical or training stack.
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


@pytest.mark.parametrize("args", [["run"], ["analyze"]])
def test_every_action_refuses_and_exits_nonzero(args: list[str], tmp_path: Path) -> None:
    result = _run(*args, "--out", str(tmp_path / "out"))
    assert result.returncode == 1
    assert result.stderr.startswith("error:")
    assert "not implemented" in result.stderr or "refused" in result.stderr
    assert "COMPLETE" not in result.stdout + result.stderr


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
