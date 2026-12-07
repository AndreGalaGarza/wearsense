"""T11 LOSO roster and D26 contingency tests (REQ-012, REQ-013; T-SPLIT-01/02).

Synthetic expectations are worked by hand. The real-data reference values below
were summed by hand from the T10 ``class_support_matrix.csv`` (train = column
total minus validation and test subject), not computed with the module.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from wearsense import splits
from wearsense.config import Protocol, load_protocol
from wearsense.data import sha256_file

REPO_ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_PATH = REPO_ROOT / "configs" / "protocol.json"
PROTOCOL = load_protocol(PROTOCOL_PATH)
SAVED_INDEX = REPO_ROOT / "results" / "preprocessing" / "window_index.csv"
AUDIT_DIR = REPO_ROOT / "results" / "data_audit"
SAVED_SUPPORT = AUDIT_DIR / "preprocessing" / "class_support_matrix.csv"
AUDIT_SUMMARY = AUDIT_DIR / "preprocessing" / "audit_summary.json"
SAVED_SPLITS = AUDIT_DIR / "splits"
SAVED_ROSTER = REPO_ROOT / "configs" / "loso_folds.csv"
SUBJECTS = tuple(range(101, 109))
ACTIVITIES = (1, 2, 3, 4, 5, 6, 7, 12, 13, 16, 17)

# Independent reference (SPEC 6.5), deliberately not read from the protocol.
REFERENCE_VALIDATION = {101: 105, 102: 106, 103: 108, 104: 101,
                        105: 108, 106: 105, 107: 101, 108: 106}


def _support(base: int = 10, **subjects: list[int]) -> splits.Support:
    """Every subject has ``base`` windows per class unless overridden (s101=...)."""
    support = {s: (base,) * 11 for s in SUBJECTS}
    for key, counts in subjects.items():
        support[int(key[1:])] = tuple(counts)
    return support


def _with(counts: dict[int, int], base: int = 10) -> list[int]:
    """11 counts of ``base`` with class_id -> count overrides."""
    return [counts.get(c, base) for c in range(11)]


def _protocol_with(**splits_overrides) -> Protocol:
    data = PROTOCOL.to_dict()
    data["splits"].update(splits_overrides)
    return Protocol(data=data, sha256="test")


def _by_fold(folds):
    return {f.fold: f for f in folds}


# --- Roster (T-SPLIT-01) ------------------------------------------------------

def test_initial_roster_matches_spec_reference() -> None:
    assert splits.INITIAL_VALIDATION == REFERENCE_VALIDATION
    folds = PROTOCOL["splits"]["initial_folds"]
    assert [f["fold"] for f in folds] == list(range(1, 9))
    for f in folds:
        test, validation = f["test_subject"], f["validation_subject"]
        assert REFERENCE_VALIDATION[test] == validation
        assert sorted(f["train_subjects"]) == sorted(set(SUBJECTS) - {test, validation})


def test_full_coverage_keeps_every_scheduled_validation() -> None:
    folds = splits.resolve_from_support(_support(), PROTOCOL)
    assert [f.test_subject for f in folds] == list(SUBJECTS)
    for f in folds:
        assert f.validation_subject == REFERENCE_VALIDATION[f.test_subject]
        assert not f.validation_replaced and f.candidates == ()
        assert f.reason == splits.KEEP_REASON
        assert len(f.train_subjects) == 6
        assert len({*f.train_subjects, f.validation_subject, f.test_subject}) == 8


def test_test_subject_may_lack_classes() -> None:
    support = _support(s103=_with({4: 0, 5: 0, 6: 0}))
    folds = _by_fold(splits.resolve_from_support(support, PROTOCOL))
    assert folds[3].test_subject == 103 and not folds[3].validation_replaced
    assert not any(f.validation_replaced for f in folds.values())


# --- D26 (T-SPLIT-02) ---------------------------------------------------------

def test_d26_picks_maximum_minimum_class_count() -> None:
    # 105 (scheduled for folds 1 and 6) lacks class 0. 107: min 20. 103: high
    # counts but one class at 5. Everyone else: min 10.
    support = _support(s105=_with({0: 0}, 40), s107=[20] * 11,
                       s103=_with({7: 5}, 90))
    folds = _by_fold(splits.resolve_from_support(support, PROTOCOL))
    for number, test in ((1, 101), (6, 106)):
        fold = folds[number]
        assert fold.initial_validation_subject == 105
        assert fold.validation_subject == 107 and fold.validation_replaced
        assert fold.train_subjects == tuple(s for s in SUBJECTS if s not in (test, 107))
        assert 105 in fold.train_subjects
        assert fold.reason == "D26: scheduled validation lacks activity IDs 1"
        evidence = {c.subject: c for c in fold.candidates}
        assert sorted(evidence) == sorted(set(SUBJECTS) - {test})
        assert not evidence[105].eligible and evidence[105].min_class_windows == 0
        assert evidence[103].eligible and evidence[103].min_class_windows == 5
        assert evidence[107].min_class_windows == 20
    others = [f for n, f in folds.items() if n not in (1, 6)]
    assert not any(f.validation_replaced for f in others)


def test_d26_tie_goes_to_lowest_subject_id() -> None:
    support = _support(s105=_with({3: 0}))
    folds = _by_fold(splits.resolve_from_support(support, PROTOCOL))
    assert folds[1].validation_subject == 102   # test 101: lowest candidate 102
    assert folds[6].validation_subject == 101   # test 106: lowest candidate 101
    assert folds[1].reason == "D26: scheduled validation lacks activity IDs 4"


def test_d26_tie_among_higher_minimum_candidates() -> None:
    support = _support(s105=_with({3: 0}), s104=[15] * 11, s108=[15] * 11)
    folds = _by_fold(splits.resolve_from_support(support, PROTOCOL))
    assert folds[1].validation_subject == 104
    assert folds[6].validation_subject == 104


def test_candidate_leaving_training_without_a_class_is_invalid() -> None:
    # Class 4 exists only in 107: 107 has all classes, but choosing it leaves the
    # other six without class 4, and nobody else qualifies.
    only_107 = {f"s{s}": _with({4: 0}) for s in SUBJECTS if s != 107}
    only_107["s105"] = _with({4: 0, 0: 0})
    support = _support(**only_107)
    evidence = {c.subject: c for c in splits.evaluate_candidates(support, 101, SUBJECTS)}
    assert evidence[107].has_all_classes
    assert not evidence[107].remaining_train_has_all_classes
    assert not evidence[107].eligible
    assert not any(c.eligible for c in evidence.values())
    with pytest.raises(splits.SplitError, match=r"fold 1: validation 105 lacks "
                       r"activities \[1, 5\] and no D26 candidate"):
        splits.resolve_from_support(support, PROTOCOL)


def test_no_feasible_candidate_blocks() -> None:
    # Class 0 exists only in the test subject of fold 1.
    support = _support(**{f"s{s}": _with({0: 0}) for s in SUBJECTS if s != 101})
    with pytest.raises(splits.SplitError, match="protocol revision required"):
        splits.resolve_from_support(support, PROTOCOL)


def test_training_gap_without_validation_trigger_blocks() -> None:
    # Class 9 only in 101 and 105: fold 1 (test 101, validation 105) keeps its
    # complete validation subject, so D26 is not triggered, but training lacks 9.
    support = _support(**{f"s{s}": _with({9: 0}) for s in SUBJECTS if s not in (101, 105)})
    with pytest.raises(splits.SplitError,
                       match=r"fold 1: training subjects .* lack activities \[16\]"):
        splits.resolve_from_support(support, PROTOCOL)


def test_test_subject_without_windows_blocks() -> None:
    support = _support(s103=[0] * 11)
    with pytest.raises(splits.SplitError, match="test subject 103 has 0 eligible"):
        splits.resolve_from_support(support, PROTOCOL)


def test_changed_protocol_roster_is_rejected() -> None:
    folds = [dict(f) for f in PROTOCOL.to_dict()["splits"]["initial_folds"]]
    folds[0]["validation_subject"], folds[0]["train_subjects"] = 104, [102, 103, 105,
                                                                      106, 107, 108]
    with pytest.raises(splits.SplitError, match="SPEC 6.5"):
        splits.resolve_from_support(_support(), _protocol_with(initial_folds=folds))


def test_check_folds_rejects_tampered_rosters() -> None:
    support = _support()
    good = list(splits.resolve_from_support(support, PROTOCOL))
    splits.check_folds(good, support, PROTOCOL)
    spec = splits.FoldSpec
    cases = (
        spec(1, 101, 105, 105, (102, 103, 104, 106, 107, 105), "overlap"),
        spec(1, 102, 105, 105, good[0].train_subjects, "duplicate test"),
        spec(1, 101, 105, 102, (103, 104, 105, 106, 107, 108), "no D26 trigger"),
    )
    for bad in cases:
        with pytest.raises(splits.SplitError):
            splits.check_folds([bad, *good[1:]], support, PROTOCOL)
    with pytest.raises(splits.SplitError, match="7 folds"):
        splits.check_folds(good[1:], support, PROTOCOL)


# --- Window index and window IDs ------------------------------------------------

def _row(window_id: str, subject: int, activity: int, eligible: int = 1) -> dict:
    return {"window_id": window_id, "subject_id": str(subject),
            "activity_id": str(activity), "class_id": str(ACTIVITIES.index(activity)),
            "eligible": str(eligible)}


def _synthetic_index(per_class: int = 1) -> list[dict]:
    rows = [_row(f"s{s}-a{a}-{i}", s, a)
            for s in SUBJECTS for a in ACTIVITIES for i in range(per_class)]
    rows.append(_row("rejected-1", 101, 5, eligible=0))
    return rows


def test_class_support_counts_only_eligible_windows() -> None:
    support = splits.class_support(_synthetic_index(2), PROTOCOL)
    assert support == {s: (2,) * 11 for s in SUBJECTS}


@pytest.mark.parametrize("row, message", [
    (_row("x", 109, 1), "not in cohort"),
    ({**_row("x", 101, 1), "class_id": "3"}, "does not map"),
    ({**_row("x", 101, 1), "activity_id": "24"}, "does not map"),
    ({**_row("x", 101, 1), "eligible": "2"}, "0 or 1"),
])
def test_class_support_rejects_bad_rows(row, message) -> None:
    with pytest.raises(splits.SplitError, match=message):
        splits.class_support([*_synthetic_index(), row], PROTOCOL)


def test_fold_window_ids_partition_eligible_windows() -> None:
    index = _synthetic_index()
    folds = splits.resolve_folds(index, PROTOCOL)
    eligible = [r["window_id"] for r in index if r["eligible"] == "1"]
    for fold in folds:
        ids = splits.fold_window_ids(index, fold)
        assert splits.fold_window_ids(index, fold) == ids
        assert sum(map(len, ids.values())) == len(eligible) == 88
        assert set().union(*map(set, ids.values())) == set(eligible)
        assert len(ids["test"]) == len(ids["validation"]) == 11
        assert all(i.startswith(f"s{fold.test_subject}-") for i in ids["test"])
        assert "rejected-1" not in {i for v in ids.values() for i in v}


def test_cli_smoke_writes_outputs_and_blocks(tmp_path: Path) -> None:
    index = _synthetic_index()
    columns = tuple(index[0])
    splits.write_csv_atomic(tmp_path / "window_index.csv", columns, index)
    summary = tmp_path / "audit_summary.json"
    summary.write_text(json.dumps({"output_sha256": {
        "window_index.csv": sha256_file(tmp_path / "window_index.csv")}}))
    args = ["--index", str(tmp_path / "window_index.csv"), "--audit-summary",
            str(summary), "--protocol", str(PROTOCOL_PATH), "--roster-out",
            str(tmp_path / "loso_folds.csv"), "--audit-dir", str(tmp_path / "audit")]
    assert splits.main(args) == 0
    roster = splits.read_csv(tmp_path / "loso_folds.csv")
    assert [int(r["validation_subject"]) for r in roster] == [
        REFERENCE_VALIDATION[s] for s in SUBJECTS]
    assert len(splits.read_csv(tmp_path / "audit" / splits.SUPPORT_FILE)) == 24
    assert splits.read_csv(tmp_path / "audit" / splits.CANDIDATE_FILE) == []

    # Index no longer matching the audit summary: refuse, write nothing new.
    blocked = tmp_path / "blocked"
    rows = [r for r in index if not r["window_id"].startswith("s103-")]
    splits.write_csv_atomic(tmp_path / "window_index.csv", columns, rows)
    args[-3], args[-1] = str(blocked / "loso_folds.csv"), str(blocked / "audit")
    assert splits.main(args) == 1
    # Matching hash but subject 103 has no windows: blocked, nothing written.
    summary.write_text(json.dumps({"output_sha256": {
        "window_index.csv": sha256_file(tmp_path / "window_index.csv")}}))
    assert splits.main(args) == 1
    assert not blocked.exists()


# --- Actual data ----------------------------------------------------------------

REFERENCE_TRAIN = {  # fold -> per-class train windows (activity order), by hand
    1: (698, 655, 694, 540, 167, 544, 553, 426, 378, 634, 887),
    2: (725, 684, 675, 481, 247, 573, 558, 421, 384, 662, 837),
    3: (720, 647, 682, 508, 279, 657, 642, 465, 393, 649, 860),
    4: (700, 659, 681, 556, 272, 549, 575, 413, 370, 655, 927),
    5: (713, 659, 671, 527, 174, 541, 529, 446, 405, 628, 839),
    6: (717, 664, 685, 493, 159, 558, 522, 438, 397, 644, 818),
    7: (687, 725, 676, 535, 263, 549, 534, 409, 383, 648, 905),
    8: (714, 680, 670, 505, 201, 555, 512, 450, 412, 645, 816),
}
REFERENCE_TRAIN_TOTAL = {1: 6176, 2: 6247, 3: 6502, 4: 6357,
                         5: 6132, 6: 6095, 7: 6314, 8: 6160}
REFERENCE_VALIDATION_MIN = {105: 62, 106: 55, 108: 47, 101: 60}
REFERENCE_TEST_CLASSES = {101: 11, 102: 11, 103: 8, 104: 10,
                          105: 11, 106: 11, 107: 11, 108: 11}


@pytest.fixture(scope="module")
def real_index() -> list[dict[str, str]]:
    return splits.read_csv(SAVED_INDEX)


def test_saved_index_matches_audit_and_support_matrix(real_index) -> None:
    recorded = json.loads(AUDIT_SUMMARY.read_text())["output_sha256"]
    assert recorded["window_index.csv"] == sha256_file(SAVED_INDEX)
    support = splits.class_support(real_index, PROTOCOL)
    matrix = {int(r["subject_id"]): tuple(int(r[f"activity_{a}"]) for a in ACTIVITIES)
              for r in splits.read_csv(SAVED_SUPPORT)}
    assert support == matrix
    assert sum(map(sum, support.values())) == 8437


def test_real_roster_needs_no_replacement(real_index) -> None:
    folds = splits.resolve_folds(real_index, PROTOCOL)
    support = splits.class_support(real_index, PROTOCOL)
    for f in folds:
        assert f.validation_subject == REFERENCE_VALIDATION[f.test_subject]
        assert not f.validation_replaced
        assert splits._pooled(support, f.train_subjects) == REFERENCE_TRAIN[f.fold]
        assert sum(REFERENCE_TRAIN[f.fold]) == REFERENCE_TRAIN_TOTAL[f.fold]
        assert min(support[f.validation_subject]) == REFERENCE_VALIDATION_MIN[
            f.validation_subject]
        assert sum(n > 0 for n in support[f.test_subject]) == REFERENCE_TEST_CLASSES[
            f.test_subject]


def test_real_window_ids_are_disjoint_and_complete(real_index) -> None:
    folds = splits.resolve_folds(real_index, PROTOCOL)
    eligible = {r["window_id"] for r in real_index if r["eligible"] == "1"}
    roster = {int(r["fold"]): r for r in splits.read_csv(SAVED_ROSTER)}
    tests_seen = set()
    for f in folds:
        ids = {role: set(v) for role, v in splits.fold_window_ids(real_index, f).items()}
        assert not ids["train"] & ids["validation"]
        assert not ids["train"] & ids["test"]
        assert not ids["validation"] & ids["test"]
        assert ids["train"] | ids["validation"] | ids["test"] == eligible
        for role in splits.ROLES:
            assert len(ids[role]) == int(roster[f.fold][f"n_{role}_windows"])
        tests_seen |= ids["test"]
    assert tests_seen == eligible   # every eligible window is tested exactly once


def test_saved_outputs_match_fresh_computation(real_index, tmp_path: Path) -> None:
    support = splits.class_support(real_index, PROTOCOL)
    folds = splits.resolve_from_support(support, PROTOCOL)
    splits.write_outputs(folds, support, PROTOCOL, tmp_path / "loso_folds.csv",
                         tmp_path / "audit")
    assert (tmp_path / "loso_folds.csv").read_bytes() == SAVED_ROSTER.read_bytes()
    for name in (splits.SUPPORT_FILE, splits.CANDIDATE_FILE):
        assert (tmp_path / "audit" / name).read_bytes() == (SAVED_SPLITS / name).read_bytes()
    assert PROTOCOL["paths"]["loso_folds_file"] == "configs/loso_folds.csv"
