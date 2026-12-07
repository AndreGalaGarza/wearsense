"""Public command entry point: ``python -m wearsense {preflight,run,analyze}``.

Every action validates the frozen protocol first. ``preflight`` runs the data
gates (T12) and never fits a model. ``run`` and ``analyze`` are not implemented:
they exit nonzero so a scaffold cannot be mistaken for a result.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from wearsense import storage
from wearsense.config import ProtocolError, load_protocol

DEFAULT_DATA_ROOT = Path("data/PAMAP2_Dataset")
DEFAULT_OUT = Path("results")
DEFAULT_PROTOCOL = Path("configs/protocol.json")


def _refuse(message: str) -> int:
    print(f"error: {message}", file=sys.stderr)
    return 1


def _check_protocol(path: Path) -> int | None:
    try:
        load_protocol(path)
    except ProtocolError as error:
        return _refuse(f"protocol check failed: {error}")
    return None


def cmd_preflight(args: argparse.Namespace) -> int:
    problem = _check_protocol(args.protocol)
    if problem is not None:
        return problem
    from wearsense.preflight import run_preflight  # numerical stack, loaded on demand

    try:
        _, folds, record = run_preflight(args.data_root, args.out, args.protocol)
    except Exception as error:  # noqa: BLE001 - recorded in the FAIL manifest
        return _refuse(f"preflight FAIL: {error}")
    counts = record["counts"]
    label = " (SYNTHETIC, NON-SCIENTIFIC)" if record["synthetic"] else ""
    print(f"preflight PASS{label}: {counts['eligible_windows']} of "
          f"{counts['candidate_windows']} candidate windows eligible, {len(folds)} folds; "
          f"wrote {args.out / storage.PREFLIGHT_MANIFEST}")
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    problem = _check_protocol(args.protocol)
    if problem is not None:
        return problem
    try:
        storage.require_passed_preflight(args.out)
    except storage.StorageError as error:
        return _refuse(f"run refused: {error}. A matching PASS preflight is required "
                       "before any training (REQ-011).")
    return _refuse("run is not implemented yet (T03 scaffold). No model was trained.")


def cmd_analyze(args: argparse.Namespace) -> int:
    problem = _check_protocol(args.protocol)
    if problem is not None:
        return problem
    return _refuse(
        "analyze is not implemented yet. It needs saved OOF predictions from a "
        "completed run. Nothing was computed.")


def _add_common(parser: argparse.ArgumentParser, *, data: bool) -> None:
    if data:
        parser.add_argument(
            "--data-root", type=Path, default=DEFAULT_DATA_ROOT,
            help="PAMAP2 root holding Protocol/subject101.dat-subject108.dat; "
                 "read-only (default: %(default)s)")
    parser.add_argument(
        "--out", type=Path, default=DEFAULT_OUT,
        help="results directory for manifests and outputs (default: %(default)s)")
    parser.add_argument(
        "--protocol", type=Path, default=DEFAULT_PROTOCOL,
        help="frozen protocol JSON, validated before any action "
             "(default: %(default)s)")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m wearsense",
        description="WearSense command interface (SPEC §4.2). preflight is "
                    "implemented; run and analyze are not.")
    sub = parser.add_subparsers(dest="command", metavar="{preflight,run,analyze}",
                                required=True)

    pre = sub.add_parser(
        "preflight", help="check raw data and protocol gates; never trains",
        description="Verify the eight Protocol files, schema, windows and split "
                    "coverage, then write OUT/preflight_manifest.json with PASS or FAIL.")
    _add_common(pre, data=True)
    pre.set_defaults(handler=cmd_preflight)

    run = sub.add_parser(
        "run", help="primary 72-fit run; refused without a matching PASS preflight (not yet implemented)",
        description="Planned: refuse to start unless OUT/preflight_manifest.json has "
                    "status PASS and the frozen protocol matches. Currently always exits 1.")
    _add_common(run, data=True)
    run.set_defaults(handler=cmd_run)

    ana = sub.add_parser(
        "analyze", help="metrics from saved OOF predictions, without training (not yet implemented)",
        description="Planned: compute metrics and figures from saved predictions and logs "
                    "only. Currently exits 1.")
    _add_common(ana, data=False)
    ana.set_defaults(handler=cmd_analyze)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.handler(args))


if __name__ == "__main__":
    raise SystemExit(main())
