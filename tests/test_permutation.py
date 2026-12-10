"""T32 tests: grouped RF channel permutation importance (REQ-031; T-IMP-01)."""

from __future__ import annotations  # allow modern type hints on Python 3.11

import csv  # reading outputs
import hashlib  # re-deriving permutation fingerprints
from pathlib import Path  # file paths

import numpy as np  # fixtures
import pytest  # test framework

from wearsense.config import load_protocol  # real protocol
from wearsense.features import channel_groups  # T14 grouping (checked here)
from wearsense.interpretation import (CAVEATS, InterpretationError, channel_importance, check_groups,  # code under test
                                      derive_permutation, main, permutation_sha256, permute_group, summarize)

REPO = Path(__file__).resolve().parents[1]  # repository root
PROTOCOL = load_protocol(REPO / "configs" / "protocol.json")  # frozen protocol
CHANNELS = [c["name"] for c in PROTOCOL["sensors"]["channels"]]  # 18 names
GROUPS = [(i, n, tuple(range(4 * i, 4 * i + 4))) for i, n in enumerate(CHANNELS)]  # independent expected grouping
LOCATION = {n: n.split("_")[0] for n in CHANNELS}  # hand / chest / ankle


class OneColumnModel:
    """Predicts class 1 when column ``col`` is positive, else 0 (depends on that column only)."""

    def __init__(self, col: int) -> None:
        self.col = col  # the only column used

    def predict(self, x: np.ndarray) -> np.ndarray:
        return (x[:, self.col] > 0).astype(np.int64)  # rule on one column


class WrongUnlessShuffled:
    """Wrong on the original column 0; right once column 0 is reordered (forces a negative delta)."""

    def __init__(self, x: np.ndarray, y: np.ndarray) -> None:
        self.original, self.y = x[:, 0].copy(), y  # remember the unpermuted column and the truth

    def predict(self, x: np.ndarray) -> np.ndarray:
        return (1 - self.y) if np.array_equal(x[:, 0], self.original) else self.y  # wrong, then right


def _data(n: int = 40, seed: int = 0) -> tuple[np.ndarray, np.ndarray]:
    """[n, 72] features where column 4 (channel 1 mean) decides the class."""
    rng = np.random.default_rng(seed)  # reproducible fixture
    y = np.array([0, 1] * (n // 2), dtype=np.int64)  # balanced classes
    x = rng.normal(size=(n, 72)).astype(np.float32)  # noise in every column
    x[:, 4] = np.where(y == 1, 1.0, -1.0)  # channel 1 mean carries the label
    return x, y  # features and labels


# ---------------------------------------------------------------- permutation mechanics

def test_one_shared_permutation_moves_exactly_four_columns() -> None:
    x = np.arange(10 * 72, dtype=np.float32).reshape(10, 72)  # every cell distinct
    perm = derive_permutation(42, 101, 3, 0, 10)  # channel 3 -> columns 12..15
    out = permute_group(x, (12, 13, 14, 15), perm)  # shuffle that channel
    np.testing.assert_array_equal(out[:, 12:16], x[perm, 12:16])  # same row order for all four columns
    for i in range(10):  # each row's four values come from one source row
        assert len({int(v) // 72 for v in out[i, 12:16]}) == 1  # one source row per output row
    others = [c for c in range(72) if c not in (12, 13, 14, 15)]  # the other 68 columns
    np.testing.assert_array_equal(out[:, others], x[:, others])  # untouched
    assert len(others) == 68 and not np.array_equal(out, x)  # 68 kept, something moved
    np.testing.assert_array_equal(x, np.arange(10 * 72, dtype=np.float32).reshape(10, 72))  # input not modified


def test_permutation_derivation_is_fixed_and_distinct() -> None:
    a = derive_permutation(42, 101, 0, 0, 500)  # one key
    np.testing.assert_array_equal(a, np.random.default_rng([42, 101, 0, 0]).permutation(500))  # documented rule
    np.testing.assert_array_equal(a, derive_permutation(42, 101, 0, 0, 500))  # repeatable
    assert sorted(a.tolist()) == list(range(500))  # a true permutation
    others = [derive_permutation(42, s, c, r, 500) for s, c, r in ((102, 0, 0), (101, 1, 0), (101, 0, 1))]  # neighbours
    assert all(not np.array_equal(a, b) for b in others)  # each key gives its own permutation
    assert permutation_sha256(a) == hashlib.sha256(a.astype(np.int64).tobytes()).hexdigest()  # fingerprint rule


def test_feature_grouping_matches_protocol_layout() -> None:
    groups = channel_groups(PROTOCOL)  # Member 1's grouping
    check_groups(groups, CHANNELS, 4)  # passes the independent check
    assert {n: tuple(c) for _, n, c in GROUPS} == {n: tuple(v) for n, v in groups.items()}  # same as 4c..4c+3
    broken = dict(groups)  # copy
    broken[CHANNELS[0]], broken[CHANNELS[1]] = groups[CHANNELS[1]], groups[CHANNELS[0]]  # swap two channels
    with pytest.raises(InterpretationError):  # must be caught
        check_groups(broken, CHANNELS, 4)  # wrong grouping


# ---------------------------------------------------------------- scores and deltas

def test_only_the_used_channel_shows_a_drop() -> None:
    x, y = _data()  # channel 1 decides the class
    baseline, pred, rows = channel_importance(OneColumnModel(4), x, y, GROUPS, 101, 42, 5)  # 90 repeats
    assert baseline == 1.0 and np.array_equal(pred, y)  # perfect before permuting
    for r in rows:  # each repeat
        if r["channel_id"] == 1:  # the used channel
            assert r["delta"] > 0 and r["delta"] == r["baseline_macro_f1"] - r["permuted_macro_f1"]  # drop, signed rule
        else:  # unused channels
            assert r["delta"] == 0.0  # exactly nothing changes
    assert len(rows) == 18 * 5 and all(r["n_rows_moved"] > 0 for r in rows)  # 90 rows, no identity permutation


def test_negative_deltas_are_kept() -> None:
    x, y = _data()  # fixture
    baseline, _, rows = channel_importance(WrongUnlessShuffled(x, y), x, y, GROUPS, 101, 42, 2)  # wrong until shuffled
    assert baseline == 0.0  # every baseline prediction wrong
    ch0 = [r["delta"] for r in rows if r["channel_id"] == 0]  # channel 0 permuted -> all right
    assert ch0 == [-1.0, -1.0]  # negative, not clipped to zero
    assert all(r["delta"] == 0.0 for r in rows if r["channel_id"] != 0)  # others unchanged


def test_baseline_uses_supported_classes_only() -> None:
    x, y = _data()  # classes 0 and 1 only
    baseline, _, _ = channel_importance(OneColumnModel(4), x, y, GROUPS[:1], 101, 42, 1)  # perfect predictions
    assert baseline == 1.0  # mean over the 2 present classes, not 2/11


# ---------------------------------------------------------------- 720 records and summaries

def _repeats(n_repeats: int = 5) -> list[dict]:
    """Repeat rows for 8 participants from the stub model, tagged like the real run."""
    rows = []  # all repeats
    for fold, subject in enumerate(range(101, 109), start=1):  # eight participants
        x, y = _data(seed=fold)  # different data per person
        _, _, rs = channel_importance(OneColumnModel(4), x, y, GROUPS, subject, 42, n_repeats)  # 90 each
        rows += [{"fold": fold, "test_subject": subject, **r} for r in rs]  # tag them
    return rows  # 720 rows


def test_full_design_gives_720_unique_records() -> None:
    rows = _repeats()  # 8 x 18 x 5
    keys = {(r["test_subject"], r["channel_id"], r["repeat"]) for r in rows}  # identities
    assert len(rows) == len(keys) == 720  # unique and complete
    assert len({r["permutation_sha256"] for r in rows}) == 720  # every permutation distinct
    cell, channel, location = summarize(rows, LOCATION)  # summaries
    assert (len(cell), len(channel), len(location)) == (144, 18, 3)  # sizes


def test_summaries_weight_participants_equally() -> None:
    rows = []  # hand-made deltas: participant 101 has c/100 for channel c, participant 102 has 0
    for subject, fold in ((101, 1), (102, 2)):  # two people
        for c, name in enumerate(CHANNELS):  # each channel
            for rep, extra in ((0, 0.0), (1, 0.02)):  # two repeats differing by 0.02
                d = (c / 100 + extra) if subject == 101 else 0.0  # delta
                rows.append({"fold": fold, "test_subject": subject, "channel_id": c, "channel": name,  # identity
                             "repeat": rep, "delta": d})  # value
    cell, channel, location = summarize(rows, LOCATION)  # summaries
    c5 = next(r for r in cell if r["test_subject"] == 101 and r["channel_id"] == 5)  # one cell
    assert c5["mean_delta"] == pytest.approx(0.06) and c5["sd_delta"] == pytest.approx(0.02 / np.sqrt(2))  # mean and SD
    ch5 = next(r for r in channel if r["channel_id"] == 5)  # channel 5 across people
    assert ch5["mean_of_subject_means"] == pytest.approx((0.06 + 0.0) / 2)  # equal weights
    assert (ch5["n_subjects_positive"], ch5["n_subjects_zero_or_negative"]) == (1, 1)  # counts
    hand = next(r for r in location if r["location"] == "hand")  # hand = channels 0-5
    assert hand["mean_across_subjects"] == pytest.approx(((0.025 + 0.01) + 0.0) / 2)  # mean of six, then of people
    assert hand["n_channels"] == 6 and "NOT a whole-location" in hand["summary_type"]  # labelled honestly
    assert [r["location"] for r in location] == ["hand", "chest", "ankle"]  # protocol order


def test_caveats_are_noncausal() -> None:
    text = " ".join(CAVEATS).lower()  # all caveats
    assert "not a causal" in text and "correlated" in text and "no location's channels were permuted" in text  # required
    assert "did not and cannot influence" in text  # no feedback into design


def test_cli_refuses_missing_run(tmp_path: Path, capsys) -> None:
    assert main(["--out", str(tmp_path / "none"), "--out-dir", str(tmp_path / "o")]) == 1  # nonzero exit
    assert capsys.readouterr().err.startswith("error: importance refused:")  # clear message


# ---------------------------------------------------------------- the saved primary run

MODELS = REPO / "results" / "primary" / "ff1a7a24e9cd4f56" / "models"  # extracted RF artifacts (gitignored)
DATA = REPO / "data" / "PAMAP2_Dataset" / "Protocol"  # raw data (read-only)


@pytest.mark.skipif(not (MODELS / "fold1_rf_selected.joblib").is_file() or not DATA.is_dir(),
                    reason="RF models or raw data not available")
def test_saved_primary_run(tmp_path: Path) -> None:
    assert main(["--out", str(REPO / "results"), "--out-dir", str(tmp_path)]) == 0  # full T32 run
    with open(tmp_path / "rf_permutation_repeats.csv", newline="", encoding="utf-8") as handle:  # repeats
        rows = list(csv.DictReader(handle))  # 720 rows
    with open(tmp_path / "rf_permutation_baselines.csv", newline="", encoding="utf-8") as handle:  # baselines
        base = list(csv.DictReader(handle))  # 8 rows
    with open(REPO / "results" / "oof_predictions.csv", newline="", encoding="utf-8") as handle:  # saved OOF
        oof = [r for r in csv.DictReader(handle) if r["model"] == "rf"]  # RF rows
    assert len(rows) == 720 and len({(r["test_subject"], r["channel_id"], r["repeat"]) for r in rows}) == 720  # complete
    assert len(base) == 8 and all(b["matches_oof"] == "True" for b in base)  # baselines reproduce OOF
    for b in base:  # independent baseline from the OOF CSV with scikit-learn
        from sklearn.metrics import f1_score  # reference implementation
        mine = [r for r in oof if r["test_subject"] == b["test_subject"]]  # this participant
        t, p = [int(r["true_class"]) for r in mine], [int(r["pred_class"]) for r in mine]  # labels
        assert float(b["baseline_macro_f1"]) == pytest.approx(  # supported-class macro-F1
            f1_score(t, p, labels=sorted(set(t)), average="macro", zero_division=0), abs=1e-12)
        assert int(b["n_windows"]) == len(mine)  # same windows
    for r in rows[::97]:  # spot-check that permutations re-derive from their stored key
        n = int(r["n_windows"])  # rows in that participant
        s, c, k = int(r["test_subject"]), int(r["channel_id"]), int(r["repeat"])  # key
        assert r["permutation_sha256"] == permutation_sha256(derive_permutation(42, s, c, k, n))  # same permutation
        assert float(r["delta"]) == float(r["baseline_macro_f1"]) - float(r["permuted_macro_f1"])  # signed rule
