"""Fixed LOSO roster and the D26 validation contingency (REQ-012, REQ-013, T11).

The eight folds come from ``protocol["splits"]["initial_folds"]`` (SPEC 6.5) and
must equal :data:`INITIAL_VALIDATION`. Only eligible-window counts per subject
and class are used; no model result is ever an input.

D26: if, and only if, a fold's scheduled validation subject has zero eligible
windows for any class, every non-test subject is evaluated in ascending ID. A
candidate qualifies when it has all classes and the remaining six non-test
subjects (the new training group) also cover all classes. The qualifying
candidate with the largest minimum per-class count wins; ties go to the lowest
ID. If none qualifies, :class:`SplitError` is raised: stop for a protocol
revision. A training group missing a class, or a test subject with fewer than
``min_test_windows`` eligible windows, also raises; folds are never dropped.

Windows are assigned to folds through their subject only, so the roster plus
the window index fixes the window IDs of every role (:func:`fold_window_ids`);
there is no window-level random split.

Usage: ``python -m wearsense.splits``
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path

from wearsense.config import Protocol, load_protocol
from wearsense.data import sha256_file
from wearsense.preprocessing import write_csv_atomic

# SPEC 6.5 / D06: test subject -> initially scheduled validation subject.
INITIAL_VALIDATION = {101: 105, 102: 106, 103: 108, 104: 101,
                      105: 108, 106: 105, 107: 101, 108: 106}

KEEP_REASON = "scheduled validation covers all classes"
ROLES = ("train", "validation", "test")
ROSTER_COLUMNS = (
    "fold", "test_subject", "initial_validation_subject", "validation_subject",
    "train_subjects", "validation_replaced", "reason", "n_train_windows",
    "n_validation_windows", "n_test_windows", "train_min_class_windows",
    "validation_min_class_windows", "test_classes_present")
CANDIDATE_COLUMNS = (
    "fold", "test_subject", "scheduled_validation_subject", "candidate_subject",
    "candidate_has_all_classes", "remaining_train_has_all_classes",
    "candidate_min_class_windows", "eligible", "selected")
SUPPORT_FILE = "fold_class_support.csv"
CANDIDATE_FILE = "d26_candidates.csv"

Support = dict[int, tuple[int, ...]]  # subject -> eligible windows per class_id


class SplitError(RuntimeError):
    """The roster violates an invariant or D26 has no feasible candidate."""


@dataclass(frozen=True)
class Candidate:
    subject: int
    has_all_classes: bool
    remaining_train_has_all_classes: bool
    min_class_windows: int

    @property
    def eligible(self) -> bool:
        return self.has_all_classes and self.remaining_train_has_all_classes


@dataclass(frozen=True)
class FoldSpec:
    fold: int
    test_subject: int
    initial_validation_subject: int
    validation_subject: int
    train_subjects: tuple[int, ...]
    reason: str
    candidates: tuple[Candidate, ...] = ()  # empty unless D26 was triggered

    @property
    def validation_replaced(self) -> bool:
        return self.validation_subject != self.initial_validation_subject

    def subjects(self, role: str) -> tuple[int, ...]:
        return {"train": self.train_subjects, "validation": (self.validation_subject,),
                "test": (self.test_subject,)}[role]


def _class_ids(protocol: Protocol) -> dict[int, int]:
    return {m["activity_id"]: m["class_id"] for m in protocol["classes"]["mapping"]}


def class_support(window_index: Iterable[Mapping[str, object]],
                  protocol: Protocol) -> Support:
    """Eligible windows per cohort subject and class_id from window-index rows."""
    subjects = tuple(protocol["cohort"]["subjects"])
    classes = _class_ids(protocol)
    counts = {s: [0] * len(classes) for s in subjects}
    for row in window_index:
        if int(row["eligible"]) not in (0, 1):
            raise SplitError(f"window {row['window_id']}: eligible must be 0 or 1")
        subject = int(row["subject_id"])
        if subject not in counts:
            raise SplitError(f"window {row['window_id']}: subject {subject} not in cohort")
        activity, class_id = int(row["activity_id"]), int(row["class_id"])
        if classes.get(activity) != class_id:
            raise SplitError(f"window {row['window_id']}: activity {activity} does not "
                             f"map to class {class_id}")
        if int(row["eligible"]):
            counts[subject][class_id] += 1
    return {s: tuple(c) for s, c in counts.items()}


def _pooled(support: Support, subjects: Iterable[int]) -> tuple[int, ...]:
    return tuple(map(sum, zip(*(support[s] for s in subjects))))


def _covers(counts: tuple[int, ...]) -> bool:
    return min(counts) > 0


def _missing_activities(counts: tuple[int, ...], protocol: Protocol) -> list[int]:
    by_class = {c: a for a, c in _class_ids(protocol).items()}
    return [by_class[c] for c, n in enumerate(counts) if n == 0]


def _check_inputs(support: Support, protocol: Protocol) -> None:
    splits = protocol["splits"]
    subjects = tuple(protocol["cohort"]["subjects"])
    n_classes = protocol["classes"]["n_classes"]
    if sorted(support) != sorted(subjects):
        raise SplitError("class support subjects differ from the protocol cohort")
    if any(len(c) != n_classes or min(c) < 0 for c in support.values()):
        raise SplitError(f"class support must hold {n_classes} non-negative counts")
    scheduled = {f["test_subject"]: f["validation_subject"]
                 for f in splits["initial_folds"]}
    if scheduled != INITIAL_VALIDATION:
        raise SplitError("protocol initial folds differ from the SPEC 6.5 roster")
    if not (splits["train_requires_all_classes"]
            and splits["validation_requires_all_classes"]
            and splits["validation_contingency"]["id"] == "D26"):
        raise SplitError("protocol split rules differ from the approved D26 contract")


def evaluate_candidates(support: Support, test_subject: int,
                        subjects: Iterable[int]) -> tuple[Candidate, ...]:
    """D26 evidence for every non-test subject, in ascending ID."""
    non_test = sorted(s for s in subjects if s != test_subject)
    return tuple(
        Candidate(c, _covers(support[c]),
                  _covers(_pooled(support, [s for s in non_test if s != c])),
                  min(support[c]))
        for c in non_test)


def resolve_from_support(support: Support, protocol: Protocol) -> tuple[FoldSpec, ...]:
    """Apply D26 to the SPEC 6.5 roster; raise :class:`SplitError` if blocked."""
    _check_inputs(support, protocol)
    subjects = tuple(protocol["cohort"]["subjects"])
    min_test = protocol["splits"]["min_test_windows"]
    folds, problems = [], []
    for f in protocol["splits"]["initial_folds"]:
        test, scheduled = f["test_subject"], f["validation_subject"]
        validation, train = scheduled, tuple(f["train_subjects"])
        reason, candidates = KEEP_REASON, ()
        if not _covers(support[scheduled]):
            missing = _missing_activities(support[scheduled], protocol)
            non_test = [s for s in subjects if s != test]
            candidates = evaluate_candidates(support, test, subjects)
            eligible = [c for c in candidates if c.eligible]
            if not eligible:
                problems.append(
                    f"fold {f['fold']}: validation {scheduled} lacks activities "
                    f"{missing} and no D26 candidate qualifies "
                    f"({[(c.subject, c.has_all_classes, c.remaining_train_has_all_classes) for c in candidates]})")
                continue
            best = max(eligible, key=lambda c: (c.min_class_windows, -c.subject))
            validation = best.subject
            train = tuple(s for s in non_test if s != validation)
            reason = ("D26: scheduled validation lacks activity IDs "
                      + " ".join(map(str, missing)))
        spec = FoldSpec(f["fold"], test, scheduled, validation, train, reason, candidates)
        if not _covers(_pooled(support, train)):
            problems.append(f"fold {spec.fold}: training subjects {train} lack activities "
                            f"{_missing_activities(_pooled(support, train), protocol)}")
        if sum(support[test]) < min_test:
            problems.append(f"fold {spec.fold}: test subject {test} has "
                            f"{sum(support[test])} eligible windows (< {min_test})")
        folds.append(spec)
    if problems:
        raise SplitError("roster blocked, protocol revision required before fitting: "
                         + "; ".join(problems))
    check_folds(folds, support, protocol)
    return tuple(folds)


def resolve_folds(window_index: Iterable[Mapping[str, object]],
                  protocol: Protocol) -> tuple[FoldSpec, ...]:
    """SPEC 5.2 contract: window-index rows -> eight checked :class:`FoldSpec`."""
    return resolve_from_support(class_support(window_index, protocol), protocol)


def check_folds(folds: Iterable[FoldSpec], support: Support, protocol: Protocol) -> None:
    """Re-check every roster invariant; raise :class:`SplitError` on a violation."""
    folds = list(folds)
    subjects = sorted(protocol["cohort"]["subjects"])
    splits = protocol["splits"]
    problems = []
    if len(folds) != splits["n_folds"]:
        problems.append(f"{len(folds)} folds, expected {splits['n_folds']}")
    if sorted(f.test_subject for f in folds) != subjects:
        problems.append("test subjects are not each cohort subject exactly once")
    for f in folds:
        roster = [*f.train_subjects, f.validation_subject, f.test_subject]
        if (len(f.train_subjects) != splits["n_train_subjects"]
                or len(set(roster)) != len(roster) or sorted(roster) != subjects):
            problems.append(f"fold {f.fold}: train/validation/test not a 6/1/1 partition")
            continue
        if INITIAL_VALIDATION.get(f.test_subject) != f.initial_validation_subject:
            problems.append(f"fold {f.fold}: initial validation differs from SPEC 6.5")
        if f.validation_replaced and _covers(support[f.initial_validation_subject]):
            problems.append(f"fold {f.fold}: validation replaced without a D26 trigger")
        for role in ("train", "validation"):
            if not _covers(_pooled(support, f.subjects(role))):
                problems.append(f"fold {f.fold}: {role} lacks a class")
        if sum(support[f.test_subject]) < splits["min_test_windows"]:
            problems.append(f"fold {f.fold}: test subject has too few eligible windows")
    if problems:
        raise SplitError("invalid roster: " + "; ".join(problems))


def fold_window_ids(window_index: Iterable[Mapping[str, object]],
                    fold: FoldSpec) -> dict[str, tuple[str, ...]]:
    """Eligible window IDs of each role, in window-index order."""
    role_of = {s: role for role in ROLES for s in fold.subjects(role)}
    ids: dict[str, list[str]] = {role: [] for role in ROLES}
    for row in window_index:
        if int(row["eligible"]):
            ids[role_of[int(row["subject_id"])]].append(str(row["window_id"]))
    return {role: tuple(v) for role, v in ids.items()}


# --- Saved outputs -----------------------------------------------------------

def _join(subjects: Iterable[int]) -> str:
    return ";".join(map(str, subjects))


def roster_rows(folds: Iterable[FoldSpec], support: Support) -> list[dict[str, object]]:
    rows = []
    for f in folds:
        pooled = {role: _pooled(support, f.subjects(role)) for role in ROLES}
        rows.append({
            "fold": f.fold, "test_subject": f.test_subject,
            "initial_validation_subject": f.initial_validation_subject,
            "validation_subject": f.validation_subject,
            "train_subjects": _join(f.train_subjects),
            "validation_replaced": int(f.validation_replaced), "reason": f.reason,
            **{f"n_{role}_windows": sum(pooled[role]) for role in ROLES},
            "train_min_class_windows": min(pooled["train"]),
            "validation_min_class_windows": min(pooled["validation"]),
            "test_classes_present": sum(n > 0 for n in pooled["test"])})
    return rows


def support_columns(protocol: Protocol) -> tuple[str, ...]:
    activities = [f"activity_{m['activity_id']}" for m in protocol["classes"]["mapping"]]
    return ("fold", "role", "subjects", *activities, "total", "n_classes_present")


def fold_support_rows(folds: Iterable[FoldSpec], support: Support,
                      protocol: Protocol) -> list[dict[str, object]]:
    columns = support_columns(protocol)[3:-2]
    rows = []
    for f in folds:
        for role in ROLES:
            counts = _pooled(support, f.subjects(role))
            rows.append({"fold": f.fold, "role": role, "subjects": _join(f.subjects(role)),
                         **dict(zip(columns, counts)), "total": sum(counts),
                         "n_classes_present": sum(n > 0 for n in counts)})
    return rows


def candidate_rows(folds: Iterable[FoldSpec]) -> list[dict[str, object]]:
    return [{"fold": f.fold, "test_subject": f.test_subject,
             "scheduled_validation_subject": f.initial_validation_subject,
             "candidate_subject": c.subject,
             "candidate_has_all_classes": int(c.has_all_classes),
             "remaining_train_has_all_classes": int(c.remaining_train_has_all_classes),
             "candidate_min_class_windows": c.min_class_windows,
             "eligible": int(c.eligible),
             "selected": int(c.subject == f.validation_subject)}
            for f in folds for c in f.candidates]


def read_csv(path: Path) -> list[dict[str, str]]:
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def write_outputs(folds: tuple[FoldSpec, ...], support: Support, protocol: Protocol,
                  roster_path: Path, audit_dir: Path) -> None:
    write_csv_atomic(Path(audit_dir) / SUPPORT_FILE, support_columns(protocol),
                     fold_support_rows(folds, support, protocol))
    write_csv_atomic(Path(audit_dir) / CANDIDATE_FILE, CANDIDATE_COLUMNS,
                     candidate_rows(folds))
    write_csv_atomic(Path(roster_path), ROSTER_COLUMNS, roster_rows(folds, support))


def run(index_path: Path, audit_summary: Path, protocol_path: Path,
        roster_path: Path, audit_dir: Path) -> tuple[FoldSpec, ...]:
    """Resolve the roster from the audited window index and write the outputs."""
    protocol = load_protocol(protocol_path)
    recorded = json.loads(Path(audit_summary).read_text(encoding="utf-8"))
    expected = recorded["output_sha256"].get(Path(index_path).name)
    if expected != sha256_file(Path(index_path)):
        raise SplitError(f"{index_path} differs from the hash in {audit_summary}")
    index = read_csv(Path(index_path))
    support = class_support(index, protocol)
    folds = resolve_from_support(support, protocol)
    write_outputs(folds, support, protocol, roster_path, audit_dir)
    return folds


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m wearsense.splits",
        description="Resolve the fixed LOSO roster (SPEC 6.5) with the D26 contingency.")
    parser.add_argument("--index", type=Path,
                        default=Path("results/preprocessing/window_index.csv"))
    parser.add_argument("--audit-summary", type=Path,
                        default=Path("results/data_audit/preprocessing/audit_summary.json"))
    parser.add_argument("--protocol", type=Path, default=Path("configs/protocol.json"))
    parser.add_argument("--roster-out", type=Path, default=Path("configs/loso_folds.csv"))
    parser.add_argument("--audit-dir", type=Path,
                        default=Path("results/data_audit/splits"))
    args = parser.parse_args(argv)
    try:
        folds = run(args.index, args.audit_summary, args.protocol, args.roster_out,
                    args.audit_dir)
    except Exception as error:  # noqa: BLE001 - reported to the user, exits nonzero
        print(f"ROSTER BLOCKED: {error}", file=sys.stderr)
        return 1
    replaced = [f.fold for f in folds if f.validation_replaced]
    print(f"roster resolved: {len(folds)} folds, D26 replacements in folds "
          f"{replaced or 'none'}; wrote {args.roster_out} and {args.audit_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
