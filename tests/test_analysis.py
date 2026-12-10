"""T30 tests: metrics from saved OOF predictions (REQ-026, REQ-027, REQ-028; T-METRIC-01..03)."""

from __future__ import annotations  # allow modern type hints on Python 3.11

import csv  # reading outputs and writing fixtures
import hashlib  # fixture manifest hashes
import json  # fixture manifest
import subprocess  # import-isolation check in a fresh interpreter
import sys  # path of the current interpreter
from collections import Counter  # plain-Python reference counts
from pathlib import Path  # file paths

import numpy as np  # row-sum checks
import pytest  # test framework
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_recall_fscore_support  # independent reference

from wearsense.analysis import AnalysisError, analyze, main, row_normalize  # code under test

REPO = Path(__file__).resolve().parents[1]  # repository root
PROTOCOL = REPO / "configs" / "protocol.json"  # real 11-class mapping
ACTIVITY = [1, 2, 3, 4, 5, 6, 7, 12, 13, 16, 17]  # class ID -> original activity ID (SPEC)
HEADER = ["model", "fold", "test_subject", "window_id", "true_class", "pred_class",  # OOF schema
          "original_true_id", "original_pred_id", "selected_config"]

# Hand fixture: participant 101 (fold 1) has true classes 0,0,0,1; participant 102 (fold 2) has 1,2.
TRUE = {101: [0, 0, 0, 1], 102: [1, 2]}  # true classes per participant
PRED = {"rf": {101: [0, 0, 1, 1], 102: [0, 2]},  # mixed errors (worked out below)
        "cnn": {101: [0, 0, 0, 1], 102: [1, 2]},  # perfect
        "lstm": {101: [10, 10, 10, 10], 102: [10, 10]}}  # everything into class 10, which no window has
CONFIG = {"rf": "RF-1", "cnn": "CNN-2", "lstm": "LSTM-3"}  # selected configuration per model


def _sha(path: Path) -> str:
    """Fingerprint for the fixture manifest."""
    return hashlib.sha256(path.read_bytes()).hexdigest()  # whole-file hash


def _rows(true=TRUE, pred=PRED) -> list[list]:
    """OOF rows for the hand fixture."""
    rows = []  # all rows
    for model in ("rf", "cnn", "lstm"):  # each model
        for fold, subject in enumerate(sorted(true), start=1):  # fold 1 -> 101, fold 2 -> 102
            for i, (t, p) in enumerate(zip(true[subject], pred[model][subject])):  # each window
                rows.append([model, fold, subject, f"Protocol/subject{subject}.dat:{200 * i}-{200 * i + 200}",  # identity
                             t, p, ACTIVITY[t], ACTIVITY[p], CONFIG[model]])  # labels and configuration
    return rows  # 18 rows


def make_run(folder: Path, rows: list[list], **manifest_changes) -> Path:
    """Write an OOF table and a matching manifest into ``folder``."""
    folder.mkdir(parents=True, exist_ok=True)  # create the run folder
    oof = folder / "oof_predictions.csv"  # OOF table path
    with open(oof, "w", newline="", encoding="utf-8") as handle:  # write the table
        writer = csv.writer(handle, lineterminator="\n")  # CSV writer
        writer.writerow(HEADER)  # header
        writer.writerows(rows)  # data
    folds = sorted({(int(r[1]), r[0], r[8]) for r in rows})  # (fold, model, configuration) seen
    manifest = {"status": "COMPLETE", "synthetic": False, "problems": [], "run_id": "fixture",  # clean run
                "tables_sha256": {"oof_predictions.csv": _sha(oof)},  # matching hash
                "models": [{"fold": f, "family": m, "selected": c} for f, m, c in folds]}  # selections
    manifest.update(manifest_changes)  # optional changes for failure tests
    (folder / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")  # write it
    return folder  # run folder


def read(path: Path) -> list[dict[str, str]]:
    """Rows of an output CSV."""
    with open(path, newline="", encoding="utf-8") as handle:  # open it
        return list(csv.DictReader(handle))  # dictionaries


@pytest.fixture()
def hand(tmp_path: Path) -> Path:
    """Hand fixture analysed once; returns the metrics folder."""
    run = make_run(tmp_path / "run", _rows())  # write inputs
    analyze(run, PROTOCOL)  # score them
    return run / "metrics"  # outputs


# ---------------------------------------------------------------- hand-worked values

def test_pooled_matches_hand_arithmetic(hand: Path) -> None:
    pooled = {r["model"]: r for r in read(hand / "pooled.csv")}  # one row per model
    # rf pooled: class 0 TP=2 FP=1 FN=1 -> 2/3; class 1 TP=1 FP=1 FN=1 -> 1/2; class 2 TP=1 -> 1; 8 others 0.
    assert float(pooled["rf"]["macro_f1_fixed11"]) == pytest.approx((2 / 3 + 1 / 2 + 1) / 11)  # 13/66
    assert float(pooled["rf"]["accuracy"]) == pytest.approx(4 / 6)  # 4 of 6 correct
    assert float(pooled["cnn"]["macro_f1_fixed11"]) == pytest.approx(3 / 11)  # 3 perfect classes of 11
    assert float(pooled["lstm"]["macro_f1_fixed11"]) == 0.0  # no correct prediction
    assert {r["n_windows"] for r in pooled.values()} == {"6"}  # every model scored on 6 windows
    assert {r["n_classes_scored"] for r in pooled.values()} == {"11"}  # fixed 11-class denominator


def test_class_counts_match_hand_counts(hand: Path) -> None:
    rows = {(r["model"], int(r["class_id"])): r for r in read(hand / "by_class.csv")}  # by model and class
    c0 = rows[("rf", 0)]  # rf, class 0 (Lying)
    assert (c0["tp"], c0["fp"], c0["fn"], c0["support"]) == ("2", "1", "1", "3")  # hand counts
    assert float(c0["f1"]) == pytest.approx(2 / 3)  # 2TP / (2TP + FP + FN)
    assert c0["activity_id"] == "1" and c0["activity_name"] == "Lying"  # mapping carried through
    c10 = rows[("lstm", 10)]  # lstm predicted class 10 although no window has it
    assert (c10["support"], c10["predicted"], c10["fp"], c10["zero_support"]) == ("0", "6", "6", "1")  # counts and flag
    assert (float(c10["precision"]), float(c10["recall"]), float(c10["f1"])) == (0.0, 0.0, 0.0)  # zero division -> 0
    assert [int(r["activity_id"]) for r in read(hand / "by_class.csv") if r["model"] == "rf"] == ACTIVITY  # original order


def test_subject_scores_use_supported_classes_only(hand: Path) -> None:
    rows = {(r["model"], int(r["subject_id"])): r for r in read(hand / "by_subject.csv")}  # by model and subject
    s101, s102 = rows[("rf", 101)], rows[("rf", 102)]  # rf participants
    # 101: class 0 TP=2 FP=0 FN=1 -> 4/5; class 1 TP=1 FP=1 FN=0 -> 2/3; mean over 2 present classes.
    assert float(s101["macro_f1_supported"]) == pytest.approx((4 / 5 + 2 / 3) / 2)  # 11/15
    assert float(s101["accuracy"]) == pytest.approx(3 / 4)  # 3 of 4 correct
    # 102: class 0 is absent (excluded) though predicted once; class 1 F1 0; class 2 F1 1.
    assert float(s102["macro_f1_supported"]) == pytest.approx(1 / 2)  # mean of 0 and 1
    assert (s102["present_class_ids"], s102["present_class_counts"], s102["n_present_classes"]) == ("1;2", "1;1", "2")  # listed
    assert [s102[f"present_c{c}"] for c in range(11)] == ["0", "1", "1"] + ["0"] * 8  # 11 flags
    assert s101["fold"] == "1" and s102["fold"] == "2"  # folds carried through


def test_pooled_is_not_the_mean_of_subject_scores(hand: Path) -> None:
    pooled = float(next(r for r in read(hand / "pooled.csv") if r["model"] == "rf")["macro_f1_fixed11"])  # primary score
    subjects = [float(r["macro_f1_supported"]) for r in read(hand / "by_subject.csv") if r["model"] == "rf"]  # secondary
    assert pooled == pytest.approx(13 / 66)  # concatenated, fixed 11
    assert np.mean(subjects) == pytest.approx((11 / 15 + 1 / 2) / 2)  # 37/60
    assert pooled != pytest.approx(np.mean(subjects))  # no substitution


def test_confusion_matrices_sum_flag_and_normalize(hand: Path) -> None:
    for model in ("rf", "cnn", "lstm"):  # each model
        raw = read(hand / f"confusion_{model}_raw.csv")  # counts
        norm = read(hand / f"confusion_{model}_normalized.csv")  # proportions
        cells = [[float(r[f"pred_{a}"]) for a in ACTIVITY] for r in raw]  # 11x11 counts
        props = np.array([[float(r[f"pred_{a}"]) for a in ACTIVITY] for r in norm])  # 11x11 proportions
        assert len(raw) == len(norm) == 11 and sum(map(sum, cells)) == 6  # shape and total = OOF count
        assert [int(r["true_activity_id"]) for r in raw] == ACTIVITY  # original activity order
        for i, row in enumerate(raw):  # each true class
            empty = int(row["row_total"]) == 0  # zero support
            assert row["zero_support_row"] == norm[i]["zero_support_row"] == str(int(empty))  # flagged in both files
            if empty:  # zero-support row
                assert (props[i] == 0).all()  # all zero, never NaN
            else:  # supported row
                assert props[i].sum() == pytest.approx(1.0)  # proportions add to one
        assert np.isfinite(props).all()  # no NaN or Inf anywhere
    rf = read(hand / "confusion_rf_raw.csv")  # rf counts
    assert rf[0]["pred_1"] == "2" and rf[0]["pred_2"] == "1" and rf[1]["pred_1"] == "1"  # hand cells (true Lying/Sitting)


def test_row_normalize_never_divides_by_zero() -> None:
    matrix = np.zeros((11, 11), dtype=np.int64)  # all empty
    matrix[0, 3] = 4  # one nonempty row
    out = row_normalize(matrix)  # proportions
    assert out[0, 3] == 1.0 and out[1:].sum() == 0 and np.isfinite(out).all()  # exact, zero, finite


# ---------------------------------------------------------------- independent reference on random data

@pytest.mark.parametrize("seed", range(5))
def test_agrees_with_scikit_learn(tmp_path: Path, seed: int) -> None:
    rng = np.random.default_rng(seed)  # reproducible random labels
    subjects = [101, 102, 103]  # three participants
    true = {s: rng.integers(0, 9, 40).tolist() for s in subjects}  # classes 9-10 never true (zero support)
    pred = {m: {s: rng.integers(0, 11, 40).tolist() for s in subjects} for m in ("rf", "cnn", "lstm")}  # random predictions
    run = make_run(tmp_path / "run", _rows(true, pred))  # write inputs
    analyze(run, PROTOCOL)  # score them
    pooled = {r["model"]: r for r in read(run / "metrics" / "pooled.csv")}  # outputs
    labels = list(range(11))  # fixed labels
    for m in ("rf", "cnn", "lstm"):  # each model
        t = sum((true[s] for s in subjects), [])  # concatenated truth
        p = sum((pred[m][s] for s in subjects), [])  # concatenated predictions
        assert float(pooled[m]["macro_f1_fixed11"]) == pytest.approx(  # pooled macro-F1
            f1_score(t, p, labels=labels, average="macro", zero_division=0))
        assert float(pooled[m]["accuracy"]) == pytest.approx(accuracy_score(t, p))  # pooled accuracy
        prec, rec, f1, sup = precision_recall_fscore_support(t, p, labels=labels, zero_division=0)  # per class
        rows = [r for r in read(run / "metrics" / "by_class.csv") if r["model"] == m]  # outputs
        for c in labels:  # each class
            assert (float(rows[c]["precision"]), float(rows[c]["recall"]), float(rows[c]["f1"])) == pytest.approx(
                (prec[c], rec[c], f1[c]))  # same scores
            assert int(rows[c]["support"]) == sup[c]  # same support
        raw = read(run / "metrics" / f"confusion_{m}_raw.csv")  # counts
        assert [[int(r[f"pred_{a}"]) for a in ACTIVITY] for r in raw] == confusion_matrix(t, p, labels=labels).tolist()  # same matrix
        for r in read(run / "metrics" / "by_subject.csv"):  # participant rows
            if r["model"] != m:  # other model
                continue  # skip
            s = int(r["subject_id"])  # participant
            present = sorted(set(true[s]))  # classes in this participant's truth
            assert float(r["macro_f1_supported"]) == pytest.approx(  # supported-class macro-F1
                f1_score(true[s], pred[m][s], labels=present, average="macro", zero_division=0))
            assert float(r["accuracy"]) == pytest.approx(accuracy_score(true[s], pred[m][s]))  # accuracy


# ---------------------------------------------------------------- refusals

def _edit(rows: list[list], index: int, column: int, value) -> list[list]:
    """Copy of the rows with one cell changed."""
    rows = [list(r) for r in rows]  # deep enough copy
    rows[index][column] = value  # change one cell
    return rows  # edited rows


@pytest.mark.parametrize("rows,message", [
    (_rows() + [_rows()[0]], "duplicate"),  # repeated (model, window)
    (_edit(_rows(), 0, 6, 2), "inconsistent with the 11-class mapping"),  # true activity ID wrong for class 0
    (_edit(_rows(), 0, 5, 11), "inconsistent with the 11-class mapping"),  # predicted class outside 0..10
    (_edit(_rows(), 0, 0, "svm"), "unknown model"),  # model not in the protocol
    ([r for r in _rows() if r[0] != "lstm"], "no predictions for model lstm"),  # a whole model missing
    ([r for i, r in enumerate(_rows()) if i != 13], "different windows"),  # lstm lacks one window
    (_edit(_edit(_rows(), 6, 4, 1), 6, 6, 2), "disagree on fold, subject or true label"),  # cnn label differs
    (_edit(_rows(), 0, 2, 102), "in folds"),  # one participant spread over two folds
])
def test_bad_oof_is_refused(tmp_path: Path, rows: list[list], message: str) -> None:
    run = make_run(tmp_path / "run", rows)  # write the broken inputs
    with pytest.raises(AnalysisError, match=message):  # must refuse with a clear reason
        analyze(run, PROTOCOL)  # try to score
    assert not (run / "metrics").exists()  # nothing written


def test_configuration_must_match_manifest(tmp_path: Path) -> None:
    run = make_run(tmp_path / "run", _edit(_rows(), 0, 8, "RF-2"))  # one rf row from another configuration
    with pytest.raises(AnalysisError, match="manifest selected"):  # mixed configurations refused
        analyze(run, PROTOCOL)  # try to score


@pytest.mark.parametrize("changes,message", [
    ({"status": "INCOMPLETE"}, "not a clean primary run"),  # unfinished run
    ({"synthetic": True}, "not a clean primary run"),  # smoke output
    ({"problems": ["fit failed"]}, "not a clean primary run"),  # recorded problems
    ({"tables_sha256": {"oof_predictions.csv": "0" * 64}}, "differs from the hash"),  # edited OOF table
])
def test_unverified_run_is_refused(tmp_path: Path, changes: dict, message: str) -> None:
    run = make_run(tmp_path / "run", _rows(), **changes)  # write inputs with a bad manifest
    with pytest.raises(AnalysisError, match=message):  # must refuse
        analyze(run, PROTOCOL)  # try to score


def test_cli_refuses_missing_inputs_with_exit_1(tmp_path: Path, capsys) -> None:
    assert main(["--out", str(tmp_path / "nothing"), "--protocol", str(PROTOCOL)]) == 1  # nonzero exit
    assert capsys.readouterr().err.startswith("error: analyze refused:")  # clear message


# ---------------------------------------------------------------- reproducibility and isolation

def test_outputs_regenerate_byte_for_byte(tmp_path: Path) -> None:
    run = make_run(tmp_path / "run", _rows())  # inputs
    first = analyze(run, PROTOCOL)["outputs_sha256"]  # first pass
    second = analyze(run, PROTOCOL, tmp_path / "again")["outputs_sha256"]  # second pass, other folder
    assert first == second and len(first) == 9  # 3 tables + 6 matrices, identical bytes


def test_needs_no_raw_data_or_training_stack(tmp_path: Path) -> None:
    run = make_run(tmp_path / "run", _rows())  # inputs
    code = ("import sys\nfrom wearsense.analysis import main\n"  # fresh interpreter
            "rc = main(['--out', sys.argv[1], '--protocol', sys.argv[2]])\n"  # run the command
            "bad = [n for n in ('torch', 'joblib', 'wearsense.preflight', 'wearsense.data', 'wearsense.runner') "
            "if n in sys.modules]\nprint(rc, bad)\n")  # modules that would mean training or raw-data access
    result = subprocess.run([sys.executable, "-c", code, str(run), str(PROTOCOL)], cwd=REPO,  # run it
                            capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stderr  # interpreter ran
    assert result.stdout.strip().splitlines()[-1] == "0 []"  # success, nothing loaded


# ---------------------------------------------------------------- the saved primary run

@pytest.mark.skipif(not (REPO / "results" / "manifest.json").is_file(), reason="no saved primary run")
def test_saved_primary_run_reconciles(tmp_path: Path) -> None:
    out = analyze(REPO / "results", PROTOCOL, tmp_path / "metrics")  # score the real OOF into a temp folder
    with open(REPO / "results" / "oof_predictions.csv", newline="", encoding="utf-8") as handle:  # read it directly
        oof = list(csv.DictReader(handle))  # all rows
    n_eligible = 8437  # eligible windows (preflight, G3)
    assert len(oof) == 3 * n_eligible  # 25,311 rows
    for m in ("rf", "cnn", "lstm"):  # each model
        t = [int(r["true_class"]) for r in oof if r["model"] == m]  # concatenated truth
        p = [int(r["pred_class"]) for r in oof if r["model"] == m]  # concatenated predictions
        assert out["pooled"][m]["n_windows"] == n_eligible  # every eligible window once
        assert out["pooled"][m]["macro_f1_fixed11"] == pytest.approx(  # independent pooled macro-F1
            f1_score(t, p, labels=list(range(11)), average="macro", zero_division=0), abs=1e-12)
        raw = read(tmp_path / "metrics" / f"confusion_{m}_raw.csv")  # counts
        assert sum(int(r["row_total"]) for r in raw) == n_eligible  # matrix sums to OOF count
    pairs = Counter((r["true_class"], r["pred_class"]) for r in oof if r["model"] == "rf")  # plain counts
    tp = pairs[("0", "0")]  # rf class 0 correct
    fp = sum(n for (a, b), n in pairs.items() if b == "0" and a != "0")  # predicted 0, truly other
    fn = sum(n for (a, b), n in pairs.items() if a == "0" and b != "0")  # truly 0, predicted other
    row = next(r for r in read(tmp_path / "metrics" / "by_class.csv") if r["model"] == "rf" and r["class_id"] == "0")  # output
    assert (int(row["tp"]), int(row["fp"]), int(row["fn"])) == (tp, fp, fn)  # same counts
    assert float(row["f1"]) == pytest.approx(2 * tp / (2 * tp + fp + fn))  # SPEC 8.5 formula
