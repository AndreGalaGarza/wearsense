"""Public command entry point: ``python -m wearsense {preflight,run,analyze}``.

Every action validates the frozen protocol first. ``preflight`` runs the data
gates (T12) and never fits a model. ``run`` (T25) trains only behind a matching
freeze. ``analyze`` (T30) recomputes the metrics from a finished run's saved OOF
predictions only (no training, no raw data) and writes them to OUT/metrics/.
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
    if not (args.out / "primary" / "freeze.json").is_file():
        return _refuse("run refused: no protocol freeze. Both students must approve G5 "
                       "and record it with the freeze command. No model was trained.")
    import logging

    from wearsense.runner import run_study  # training stack, loaded on demand

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    try:
        manifest = run_study(args.data_root, args.out, args.protocol, mirror=args.mirror)
    except Exception as error:  # noqa: BLE001 - nonzero exit; finished fits are kept
        logging.exception("run stopped")
        return _refuse(f"run stopped: {error}")
    print(f"run {manifest['status']}: {manifest['n_fits']} fits, "
          f"{manifest['n_selected']} selected models")
    return 0 if manifest["status"] == "COMPLETE" else 1


def cmd_freeze(args: argparse.Namespace) -> int:
    problem = _check_protocol(args.protocol)
    if problem is not None:
        return problem
    from wearsense.runner import create_freeze

    try:
        run_id = create_freeze(
            args.data_root, args.out, args.protocol,
            {"member1": args.member1, "member2": args.member2},
            {"member1": args.member1_evidence, "member2": args.member2_evidence})
    except Exception as error:  # noqa: BLE001
        return _refuse(f"freeze refused: {error}")
    print(f"protocol frozen: run {run_id}")
    return 0


def cmd_analyze(args: argparse.Namespace) -> int:
    problem = _check_protocol(args.protocol)  # frozen protocol must be valid first
    if problem is not None:  # invalid or missing protocol
        return problem  # already reported
    for name in ("manifest.json", "oof_predictions.csv"):  # inputs of a finished run
        if not (args.out / name).is_file():  # checked before loading the numerical stack
            return _refuse(f"analyze refused: {args.out / name} not found. analyze needs a "
                           "finished run's manifest.json and oof_predictions.csv. "
                           "Nothing was computed.")  # actionable message, exit 1
    import json  # printing the summary

    from wearsense.analysis import AnalysisError, analyze  # T30 metrics, loaded on demand

    try:  # every refusal becomes a clear message and exit 1
        summary = analyze(args.out, args.protocol)  # validate OOF, score, write OUT/metrics/
    except (AnalysisError, OSError, KeyError, ValueError) as error:  # bad or inconsistent inputs
        return _refuse(f"analyze refused: {error}")  # nonzero exit
    print(json.dumps(summary, indent=2))  # pooled scores and output fingerprints
    return 0  # success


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
        description="WearSense command interface (SPEC §4.2): preflight, run, freeze "
                    "and analyze.")  # all four commands implemented
    sub = parser.add_subparsers(dest="command", metavar="{preflight,run,freeze,analyze}",
                                required=True)

    pre = sub.add_parser(
        "preflight", help="check raw data and protocol gates; never trains",
        description="Verify the eight Protocol files, schema, windows and split "
                    "coverage, then write OUT/preflight_manifest.json with PASS or FAIL.")
    _add_common(pre, data=True)
    pre.set_defaults(handler=cmd_preflight)

    run = sub.add_parser(
        "run", help="primary 72-fit run; needs a PASS preflight and a freeze",
        description="Resumable. Refuses without OUT/preflight_manifest.json PASS and a "
                    "matching OUT/primary/freeze.json.")
    _add_common(run, data=True)
    run.add_argument("--mirror", type=Path, default=None,
                     help="backup folder that receives a copy of every finished file")
    run.set_defaults(handler=cmd_run)

    frz = sub.add_parser(
        "freeze", help="record the pre-test freeze after both students approved G5",
        description="Writes OUT/primary/freeze.json once. Enter only approvals that "
                    "were actually given, with a reference to where.")
    _add_common(frz, data=True)
    for name in ("member1", "member2"):
        frz.add_argument(f"--{name}", required=True, help="approver name")
        frz.add_argument(f"--{name}-evidence", required=True, help="where it was given")
    frz.set_defaults(handler=cmd_freeze)

    ana = sub.add_parser(
        "analyze", help="metrics from saved OOF predictions; never trains or reads raw data",
        description="Reads OUT/manifest.json and OUT/oof_predictions.csv of a COMPLETE, "
                    "non-synthetic run (the OOF hash must match the manifest) and writes "
                    "OUT/metrics/: pooled.csv, by_subject.csv, by_class.csv, raw and "
                    "row-normalized confusion CSVs per model, analysis_manifest.json. "
                    "Exits 1 with a reason if the inputs are missing or inconsistent.")  # inputs, outputs, failure
    _add_common(ana, data=False)
    ana.set_defaults(handler=cmd_analyze)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.handler(args))


if __name__ == "__main__":
    raise SystemExit(main())
