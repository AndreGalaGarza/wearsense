"""T31 tests: paired participant comparisons and top confusions (REQ-032, REQ-033; T-METRIC-03)."""

from __future__ import annotations  # allow modern type hints on Python 3.11

import csv  # fixtures and outputs
import hashlib  # fixture manifest hash
import json  # fixture manifest
from collections import Counter  # plain-Python reference counts
from pathlib import Path  # file paths

import pytest  # test framework

from wearsense.analysis import analyze  # T30, to build realistic inputs
from wearsense.comparisons import (ComparisonError, compare, main, paired_by_subject,  # code under test
                                   rank_models, top_confusions)

REPO = Path(__file__).resolve().parents[1]  # repository root
PROTOCOL = REPO / "configs" / "protocol.json"  # real 11-class mapping
ACTIVITY = [1, 2, 3, 4, 5, 6, 7, 12, 13, 16, 17]  # class ID -> original activity ID
HEADER = ["model", "fold", "test_subject", "window_id", "true_class", "pred_class",  # OOF schema
          "original_true_id", "original_pred_id", "selected_config"]

# (true class, predicted class, how many windows) for the hand confusion fixture, all for participant 101.
# Pairs by original IDs: (1,2): 2+1 = 3; (3,4): 3+0 = 3; (12,17): 2+1 = 3; (5,6): 2 -> three-way tie at 3,
# broken by ascending original IDs -> (1,2), (3,4), (12,17); (5,6) is fourth and not reported.
HAND = [(0, 1, 2), (1, 0, 1), (2, 3, 3), (7, 10, 2), (10, 7, 1), (4, 5, 2), (5, 5, 10)]  # (5,5) is diagonal only


def _oof_rows(spec_by_subject: dict[int, list[tuple[int, int, int]]]) -> list[list]:
    """Identical OOF rows for rf, cnn and lstm from (true, pred, count) triples per participant."""
    rows = []  # all rows
    for model, config in (("rf", "RF-1"), ("cnn", "CNN-1"), ("lstm", "LSTM-1")):  # each model
        for fold, subject in enumerate(sorted(spec_by_subject), start=1):  # one fold per participant
            i = 0  # window counter
            for t, p, n in spec_by_subject[subject]:  # each block of windows
                for _ in range(n):  # n identical windows
                    rows.append([model, fold, subject, f"Protocol/subject{subject}.dat:{200 * i}-{200 * i + 200}",  # identity
                                 t, p, ACTIVITY[t], ACTIVITY[p], config])  # labels and configuration
                    i += 1  # next window
    return rows  # all models identical


def make_metrics(tmp_path: Path, spec_by_subject) -> Path:
    """Write an OOF table and manifest, run T30, return the metrics folder."""
    run = tmp_path / "run"  # run folder
    run.mkdir()  # create it
    rows = _oof_rows(spec_by_subject)  # OOF rows
    with open(run / "oof_predictions.csv", "w", newline="", encoding="utf-8") as handle:  # write the table
        writer = csv.writer(handle, lineterminator="\n")  # CSV writer
        writer.writerow(HEADER)  # header
        writer.writerows(rows)  # data
    selected = sorted({(int(r[1]), r[0], r[8]) for r in rows})  # (fold, model, configuration)
    (run / "manifest.json").write_text(json.dumps({  # matching manifest
        "status": "COMPLETE", "synthetic": False, "problems": [], "run_id": "fixture",  # clean run
        "tables_sha256": {"oof_predictions.csv": hashlib.sha256((run / "oof_predictions.csv").read_bytes()).hexdigest()},
        "models": [{"fold": f, "family": m, "selected": c} for f, m, c in selected]}), encoding="utf-8")  # selections
    analyze(run, PROTOCOL)  # T30 outputs
    return run / "metrics"  # T30 folder


def read(path: Path) -> list[dict[str, str]]:
    """Rows of an output CSV."""
    with open(path, newline="", encoding="utf-8") as handle:  # open it
        return list(csv.DictReader(handle))  # dictionaries


# ---------------------------------------------------------------- top confusions

def test_tie_and_order_follow_hand_counts(tmp_path: Path) -> None:
    metrics = make_metrics(tmp_path, {101: HAND, 102: [(0, 0, 1)]})  # second person only to have two
    compare(metrics)  # T31
    top = [r for r in read(metrics / "top_confusions.csv") if r["model"] == "rf"]  # rf rows
    assert [(r["activity_a"], r["activity_b"]) for r in top] == [("1", "2"), ("3", "4"), ("12", "17")]  # tie-break
    assert [r["combined"] for r in top] == ["3", "3", "3"]  # all tied
    assert [(r["count_a_as_b"], r["count_b_as_a"]) for r in top] == [("2", "1"), ("3", "0"), ("2", "1")]  # both directions
    assert [(r["support_a"], r["support_b"]) for r in top] == [("3", "1"), ("3", "0"), ("2", "1")]  # true windows per class
    assert float(top[0]["rate_a_as_b"]) == pytest.approx(2 / 3)  # 2 of 3 Lying windows called Sitting
    assert float(top[1]["rate_b_as_a"]) == 0.0  # class with no windows gives 0, not an error
    assert float(top[0]["share_of_model_errors"]) == pytest.approx(3 / 11)  # 11 off-diagonal windows in total


def test_diagonal_never_counts(tmp_path: Path) -> None:
    metrics = make_metrics(tmp_path, {101: [(5, 5, 50), (0, 1, 1)], 102: [(3, 3, 9)]})  # mostly correct
    compare(metrics)  # T31
    top = [r for r in read(metrics / "top_confusions.csv") if r["model"] == "rf"]  # rf rows
    assert len(top) == 1 and (top[0]["activity_a"], top[0]["activity_b"], top[0]["combined"]) == ("1", "2", "1")  # only real error
    assert all(r["activity_a"] != r["activity_b"] for r in read(metrics / "top_confusions.csv"))  # no diagonal pairs


def test_tie_break_uses_original_ids_not_row_order() -> None:
    names = ["A", "B", "C"]  # three made-up classes
    activity = [17, 2, 5]  # rows deliberately not in ascending original-ID order
    matrix = [[0, 1, 1], [0, 0, 0], [0, 0, 0]]  # pairs (17,2) and (17,5) both 1
    rows = [{"true_activity_id": str(a), "true_activity_name": n, "row_total": str(sum(m)),  # confusion CSV rows
             **{f"pred_{b}": str(v) for b, v in zip(activity, m)}} for a, n, m in zip(activity, names, matrix)]
    top = top_confusions(rows, "rf")  # rank them
    assert [(r["activity_a"], r["activity_b"]) for r in top] == [(2, 17), (5, 17)]  # ascending original IDs
    assert (top[0]["count_a_as_b"], top[0]["count_b_as_a"]) == (0, 1)  # direction kept after reordering


# ---------------------------------------------------------------- pairing, signs and ranking

def _subject_rows(scores: dict[str, list[float]], folds=(1, 2, 3)) -> list[dict[str, str]]:
    """by_subject.csv-like rows; participants 101-103 in folds 1-3."""
    return [{"model": m, "subject_id": str(101 + i), "fold": str(folds[i]),  # identity
             "macro_f1_supported": repr(v), "accuracy": repr(v / 2)}  # scores
            for m, values in scores.items() for i, v in enumerate(values)]  # one row per model and person


def test_paired_signs_and_outcomes() -> None:
    rows, summary = paired_by_subject(_subject_rows({"rf": [0.9, 0.5, 0.7], "cnn": [0.8, 0.6, 0.7],  # hand scores
                                                     "lstm": [0.1, 0.1, 0.1]}), ["rf", "cnn", "lstm"])
    rf_cnn = [r for r in rows if r["pair"] == "rf-cnn" and r["metric"] == "macro_f1_supported"]  # one pair
    assert [r["subject_id"] for r in rf_cnn] == [101, 102, 103]  # same people, fixed order
    assert [r["difference"] for r in rf_cnn] == pytest.approx([0.1, -0.1, 0.0])  # first minus second
    assert [r["outcome_first"] for r in rf_cnn] == ["win", "loss", "tie"]  # sign -> outcome
    s = next(x for x in summary if x["pair"] == "rf-cnn" and x["metric"] == "macro_f1_supported")  # its summary
    assert (s["wins_first"], s["losses_first"], s["ties"], s["n_participants"]) == (1, 1, 1, 3)  # counts
    assert s["median_difference"] == pytest.approx(0.0)  # middle of -0.1, 0, 0.1
    cnn_lstm = next(x for x in summary if x["pair"] == "cnn-lstm" and x["metric"] == "accuracy")  # another pair
    assert cnn_lstm["wins_first"] == 3 and cnn_lstm["min_difference"] == pytest.approx(0.25)  # accuracies 0.4/0.3/0.35 vs 0.05: smallest gap 0.3-0.05
    assert {x["pair"] for x in summary} == {"rf-cnn", "rf-lstm", "cnn-lstm"}  # all three pairs


@pytest.mark.parametrize("change,message", [
    (lambda r: r.pop(), "same participants"),  # one model lacks a person
    (lambda r: r[-1].update(fold="9"), "same participants and folds"),  # a person in another fold
    (lambda r: r.append(dict(r[0])), "appears twice"),  # duplicate person
])
def test_unmatched_people_are_refused(change, message) -> None:
    rows = _subject_rows({"rf": [0.9, 0.5, 0.7], "cnn": [0.8, 0.6, 0.7], "lstm": [0.1, 0.1, 0.1]})  # clean rows
    change(rows)  # break them
    with pytest.raises(ComparisonError, match=message):  # must refuse
        paired_by_subject(rows, ["rf", "cnn", "lstm"])  # try to pair


def test_ranking_uses_pooled_f1_and_shares_ties() -> None:
    pooled = [{"model": "rf", "macro_f1_fixed11": "0.7", "accuracy": "0.6"},  # lower F1, higher accuracy than cnn
              {"model": "cnn", "macro_f1_fixed11": "0.8", "accuracy": "0.5"},
              {"model": "lstm", "macro_f1_fixed11": "0.7", "accuracy": "0.9"}]  # tied with rf on F1
    ranked = rank_models(pooled)  # rank
    assert [(r["rank"], r["model"]) for r in ranked] == [(1, "cnn"), (2, "lstm"), (2, "rf")]  # F1 only; tie shared
    assert ranked[0]["note"] == "best observed under this protocol" and not ranked[1]["note"]  # REQ-033 wording


# ---------------------------------------------------------------- provenance and wording

def test_edited_t30_file_is_refused(tmp_path: Path) -> None:
    metrics = make_metrics(tmp_path, {101: HAND, 102: [(0, 0, 1)]})  # clean inputs
    with open(metrics / "pooled.csv", "a", encoding="utf-8") as handle:  # edit a T30 output
        handle.write("\n")  # one extra byte
    with pytest.raises(ComparisonError, match="differs from the hash"):  # must refuse
        compare(metrics)  # try to compare
    assert main(["--metrics-dir", str(tmp_path / "missing")]) == 1  # CLI refuses missing inputs


def test_outputs_have_no_significance_claims(tmp_path: Path) -> None:
    metrics = make_metrics(tmp_path, {101: HAND, 102: [(0, 0, 1)]})  # inputs
    out = compare(metrics)  # T31
    headers = " ".join(" ".join(read(metrics / n)[0]) for n in out["outputs_sha256"] if n.endswith(".csv"))  # all columns
    assert "p_value" not in headers and "significan" not in headers  # no test statistics
    text = (metrics / "comparison_notes.md").read_text(encoding="utf-8").lower()  # notes
    assert "statistically significant" not in text and "p-value" not in text and "p =" not in text  # no claims
    assert "hypotheses, not established causes" in text and "best observed under this protocol" in text  # required wording
    again = compare(metrics, tmp_path / "again")  # regenerate elsewhere
    assert {k: v for k, v in again["outputs_sha256"].items()} == out["outputs_sha256"]  # byte-identical


# ---------------------------------------------------------------- the saved primary run

@pytest.mark.skipif(not (REPO / "results" / "manifest.json").is_file(), reason="no saved primary run")
def test_saved_primary_run_traceable(tmp_path: Path) -> None:
    analyze(REPO / "results", PROTOCOL, tmp_path / "m")  # T30 into a temp folder
    compare(tmp_path / "m")  # T31
    with open(REPO / "results" / "oof_predictions.csv", newline="", encoding="utf-8") as handle:  # raw OOF
        oof = list(csv.DictReader(handle))  # all rows
    subjects = sorted({int(r["test_subject"]) for r in oof})  # held-out people
    paired = read(tmp_path / "m" / "paired_by_subject.csv")  # T31 output
    for pair in ("rf-cnn", "rf-lstm", "cnn-lstm"):  # every pair
        for metric in ("macro_f1_supported", "accuracy"):  # both scores
            rows = [r for r in paired if r["pair"] == pair and r["metric"] == metric]  # its rows
            assert [int(r["subject_id"]) for r in rows] == subjects and len(subjects) == 8  # same eight people
            for r in rows:  # sign convention
                assert float(r["difference"]) == float(r["score_first"]) - float(r["score_second"])  # first minus second
    for model in ("rf", "cnn", "lstm"):  # independent top-3 by brute force over the raw OOF
        pairs = Counter((int(r["original_true_id"]), int(r["original_pred_id"])) for r in oof if r["model"] == model)  # directed counts
        support = Counter(int(r["original_true_id"]) for r in oof if r["model"] == model)  # true windows per activity
        unordered = Counter()  # combined counts
        for (a, b), n in pairs.items():  # each directed cell
            if a != b:  # off-diagonal only
                unordered[(min(a, b), max(a, b))] += n  # add to the unordered pair
        expected = sorted(unordered.items(), key=lambda kv: (-kv[1], kv[0]))[:3]  # largest, then ascending IDs
        got = [r for r in read(tmp_path / "m" / "top_confusions.csv") if r["model"] == model]  # T31 output
        assert [((int(r["activity_a"]), int(r["activity_b"])), int(r["combined"])) for r in got] == expected  # same pairs
        for r in got:  # directions and supports
            a, b = int(r["activity_a"]), int(r["activity_b"])  # original IDs
            assert (int(r["count_a_as_b"]), int(r["count_b_as_a"])) == (pairs[(a, b)], pairs[(b, a)])  # both directions
            assert (int(r["support_a"]), int(r["support_b"])) == (support[a], support[b])  # supports
