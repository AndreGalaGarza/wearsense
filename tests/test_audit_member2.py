"""T29 (Member 2) audit: fault injection on a small hand-built run, plus real-run checks.

Each fault from PLAN T29 (duplicated or missing predicted IDs, mismatched class,
wrong fold normalizer, corrupted checkpoint) and several others are injected into
a clean two-fold fixture; the audit must report each one. Expected values are
written by hand, not produced by the code under test.
"""

from __future__ import annotations  # modern type hints

import copy  # independent copies of the fixture
import csv  # reading the committed run tables
import json  # reading committed manifests
from collections import Counter  # class-support counts
from pathlib import Path  # file paths

import numpy as np  # random test signals
import pytest  # test framework

from wearsense import audit_member2 as am  # module under test

FAMILIES = ["rf", "cnn", "lstm"]  # model families in protocol order
NEURAL = ["cnn", "lstm"]  # families with epoch histories
TIE = {m: [f"{m.upper()}-{i}" for i in (1, 2, 3)] for m in FAMILIES}  # configuration tie order
ACTIVITY = {0: 1, 3: 4, 10: 17}  # class code -> original activity (subset used here)
ROSTER = {  # two folds, hand-written
    1: {"test": 101, "validation": 102, "train": (103,), "n_train": 5, "n_validation": 1, "n_test": 2},  # fold 1
    2: {"test": 102, "validation": 101, "train": (103,), "n_train": 5, "n_validation": 2, "n_test": 1},  # fold 2
}
EXPECTED = {  # frozen eligible windows with labels
    "w1a": {"subject": 101, "activity_id": 1, "class_id": 0},  # lying, subject 101
    "w1b": {"subject": 101, "activity_id": 4, "class_id": 3},  # walking, subject 101
    "w2a": {"subject": 102, "activity_id": 17, "class_id": 10},  # ironing, subject 102
}
SCORES = {1: 0.5, 2: 0.9, 3: 0.7}  # validation F1 by configuration number: config 2 wins
HISTORY = {1: [0.2, 0.5, 0.4], 2: [0.3, 0.9, 0.8], 3: [0.7, 0.6, 0.5]}  # per-epoch F1; best epochs 2, 2, 1


def _world():
    """A clean, consistent two-fold run (fresh copy each call)."""
    keys = am.expected_keys(ROSTER, FAMILIES, TIE)  # 2 folds x 3 families x 3 configs = 18 keys
    runs, selection, epochs = [], [], []  # the three tables
    for f, m, c in keys:  # each fit
        n = int(c[-1])  # configuration number
        neural = m in NEURAL  # has a history?
        best = 2 if n != 3 else 1  # hand-worked best epoch from HISTORY
        runs.append({"fold": str(f), "family": m, "candidate_id": c, "status": "COMPLETE",  # identity and status
                     "train_subjects": "103", "validation_subject": str(ROSTER[f]["validation"]),  # people
                     "n_train": str(ROSTER[f]["n_train"]), "n_validation": str(ROSTER[f]["n_validation"]),  # window counts
                     "seed": "42", "epochs_run": "3" if neural else "1", "best_epoch": str(best) if neural else "",  # epochs
                     "best_validation_macro_f1": str(SCORES[n]), "fit_seconds": "1.5",  # score and runtime
                     "protocol_sha256": "P", "checkpoint_sha256": "abc" if neural else "",  # fingerprints
                     "error": "", "scientific_status": "primary"})  # clean primary fit
        selection.append({"fold": str(f), "family": m, "candidate_id": c,  # identity
                          "best_validation_macro_f1": str(SCORES[n]), "selected": str(n == 2)})  # config 2 chosen
        if neural:  # three epochs per neural fit
            epochs += [{"fold": str(f), "family": m, "candidate_id": c, "epoch": str(e + 1),  # epoch number
                        "validation_macro_f1": str(s)} for e, s in enumerate(HISTORY[n])]  # its score
    oof = [{"model": m, "fold": str(f), "test_subject": str(ROSTER[f]["test"]), "window_id": wid,  # identity
            "true_class": str(w["class_id"]), "pred_class": str(w["class_id"]),  # correct prediction
            "original_true_id": str(w["activity_id"]), "original_pred_id": str(w["activity_id"]),  # original IDs
            "selected_config": f"{m.upper()}-2"}  # chosen configuration
           for m in FAMILIES for f in ROSTER for wid, w in EXPECTED.items() if w["subject"] == ROSTER[f]["test"]]  # 3 x 3 rows
    chosen = {(f, m): f"{m.upper()}-2" for f in ROSTER for m in FAMILIES}  # hand-worked choices
    return {"keys": keys, "runs": runs, "selection": selection, "epochs": epochs, "oof": oof, "chosen": chosen}  # fixture


def _fits(w):
    return am.check_fits(w["runs"], w["keys"], ROSTER, "P", 42, NEURAL)  # fit-table problems


def _oof(w):
    return am.reconcile_oof(w["oof"], EXPECTED, ROSTER, w["chosen"], FAMILIES, ACTIVITY)[0]  # OOF problems


# ---------------------------------------------------------------- clean fixture passes

def test_clean_fixture_has_no_problems():
    w = _world()  # clean run
    assert _fits(w) == []  # fit table passes
    assert am.check_histories(w["epochs"], w["runs"], NEURAL) == []  # histories pass
    problems, chosen = am.check_selection(w["selection"], w["runs"], TIE)  # selection check
    assert problems == [] and chosen == w["chosen"]  # passes and recomputes the hand-worked choice
    assert _oof(w) == []  # OOF passes


def test_reconciliation_rows_and_support_are_hand_checked():
    w = _world()  # clean run
    _, recon, support = am.reconcile_oof(w["oof"], EXPECTED, ROSTER, w["chosen"], FAMILIES, ACTIVITY)  # reconcile
    assert [r["window_id"] for r in recon] == ["w1a", "w1b", "w2a"]  # one row per eligible window, subject order
    assert all(r["status"] == "OK" and r["rf_rows"] == r["cnn_rows"] == r["lstm_rows"] == 1 for r in recon)  # one prediction each
    assert support == {m: {0: 1, 3: 1, 10: 1} for m in FAMILIES}  # one window per class, per family


# ---------------------------------------------------------------- PLAN T29 faults

def test_duplicated_prediction_is_rejected():
    w = _world()  # clean run
    w["oof"].append(copy.deepcopy(w["oof"][0]))  # repeat one (model, window) key
    assert any("duplicate" in p for p in _oof(w))  # reported


def test_missing_prediction_is_rejected():
    w = _world()  # clean run
    w["oof"] = [r for r in w["oof"] if not (r["model"] == "cnn" and r["window_id"] == "w1b")]  # drop one CNN prediction
    problems = _oof(w)  # check
    assert any("cnn: 1 eligible windows missing" in p for p in problems)  # missing window reported
    assert any("window sets differ between rf and cnn" in p for p in problems)  # family inequality reported


def test_extra_window_is_rejected():
    w = _world()  # clean run
    extra = copy.deepcopy(w["oof"][0])  # copy a row
    extra["window_id"] = "not-eligible"  # window outside the frozen set
    w["oof"].append(extra)  # add it
    assert any("not in the frozen eligible set" in p for p in _oof(w))  # reported


def test_mismatched_class_is_rejected():
    w = _world()  # clean run
    w["oof"][0]["true_class"] = "3"  # wrong encoded label
    assert any("label 3/" in p for p in _oof(w))  # reported
    w = _world()  # fresh run
    w["oof"][0]["original_true_id"] = "4"  # wrong original label
    assert any("label" in p for p in _oof(w))  # reported


def test_labels_differing_between_families_are_rejected():
    w = _world()  # clean run
    row = next(r for r in w["oof"] if r["model"] == "lstm" and r["window_id"] == "w2a")  # one LSTM row
    row["true_class"], row["original_true_id"] = "0", "1"  # LSTM sees a different label
    problems = _oof(w)  # check
    assert any("labels differ between rf and lstm" in p for p in problems)  # reported
    assert any("lstm: class support differs" in p for p in problems)  # support no longer matches the audit


def test_inconsistent_prediction_code_is_rejected():
    w = _world()  # clean run
    w["oof"][0]["original_pred_id"] = "17"  # original ID does not match pred_class 0
    assert any("invalid or inconsistent" in p for p in _oof(w))  # reported
    w = _world()  # fresh run
    w["oof"][0]["pred_class"] = "11"  # outside 0..10
    assert any("invalid or inconsistent" in p for p in _oof(w))  # reported


def test_prediction_from_wrong_configuration_or_fold_is_rejected():
    w = _world()  # clean run
    w["oof"][0]["selected_config"] = "RF-1"  # not the chosen configuration
    assert any("is not the chosen one" in p for p in _oof(w))  # reported
    w = _world()  # fresh run
    w["oof"][0]["fold"] = "2"  # subject 101 is tested in fold 1
    assert any("fold/subject" in p for p in _oof(w))  # reported


def _scaler(fold=1):
    e = ROSTER[fold]  # roster entry
    return {"fold": fold, "test_subject": e["test"], "fitted_subjects": list(e["train"]), "n_windows": e["n_train"],  # identity
            "channels": ["a", "b"], "mean": [0.0, 1.0], "std": [2.0, 0.0], "scale": [2.0, 1.0],  # parameters (b constant)
            "zero_variance": [False, True]}  # constant-channel flags


SETTINGS = {"zero_variance_threshold": 1e-12, "zero_variance_scale": 1.0}  # protocol scale rule


def test_clean_scaler_passes():
    assert am.check_normalizer(_scaler(), 1, ROSTER[1], ["a", "b"], SETTINGS) == []  # no problems


def test_wrong_fold_normalizer_is_rejected():
    record = _scaler(2)  # fold 2's scaler
    problems = am.check_normalizer(record, 1, ROSTER[1], ["a", "b"], SETTINGS)  # checked as fold 1's
    assert any("records fold 2" in p for p in problems)  # wrong fold reported
    record = _scaler()  # fold 1 scaler
    record["fitted_subjects"] = [101]  # fitted on the test subject
    assert any("fitted on [101]" in p for p in am.check_normalizer(record, 1, ROSTER[1], ["a", "b"], SETTINGS))  # leakage reported


def test_broken_scaler_values_are_rejected():
    record = _scaler()  # clean scaler
    record["scale"] = [2.0, 0.0]  # zero-variance rule not applied
    problems = am.check_normalizer(record, 1, ROSTER[1], ["a", "b"], SETTINGS)  # check
    assert any("zero-variance rule" in p for p in problems) and any("nonpositive" in p for p in problems)  # both reported
    record = _scaler()  # clean scaler
    record["mean"] = [float("nan"), 1.0]  # nonfinite mean
    assert any("nonfinite" in p for p in am.check_normalizer(record, 1, ROSTER[1], ["a", "b"], SETTINGS))  # reported


def test_corrupted_or_missing_checkpoint_is_rejected(tmp_path):
    path = tmp_path / "model.pt"  # stand-in artifact
    path.write_bytes(b"weights" * 100)  # original bytes
    digest = am.sha256(path)  # recorded fingerprint
    assert am.artifact_hash_status(path, digest) == "MATCH"  # intact file passes
    data = bytearray(path.read_bytes())  # copy the bytes
    data[10] ^= 0xFF  # flip one byte
    path.write_bytes(bytes(data))  # corrupt the file
    assert am.artifact_hash_status(path, digest) == "MISMATCH"  # corruption detected
    assert am.artifact_hash_status(tmp_path / "absent.pt", digest) == "MISSING"  # absence detected


# ---------------------------------------------------------------- fit, history and selection faults

@pytest.mark.parametrize("field, value, message", [  # one injected fault per case
    ("status", "FAILED", "status FAILED"),  # failed fit
    ("fit_seconds", "-1", "invalid runtime"),  # negative runtime
    ("best_validation_macro_f1", "nan", "invalid validation macro-F1"),  # nonfinite score
    ("train_subjects", "101", "training subjects"),  # test subject used for training
    ("validation_subject", "103", "validation subject"),  # wrong validation person
    ("seed", "7", "seed 7"),  # wrong seed
    ("protocol_sha256", "Q", "protocol hash"),  # other protocol
    ("scientific_status", "NON-SCIENTIFIC", "scientific_status"),  # synthetic fit
])
def test_fit_row_faults_are_rejected(field, value, message):
    w = _world()  # clean run
    w["runs"][0][field] = value  # inject the fault into the first fit
    assert any(message in p for p in _fits(w))  # reported


def test_missing_duplicated_and_unplanned_fit_keys_are_rejected():
    w = _world()  # clean run
    w["runs"].append(copy.deepcopy(w["runs"][0]))  # duplicate key
    w["runs"].pop(5)  # remove another key
    extra = copy.deepcopy(w["runs"][1])  # copy a row
    extra["candidate_id"] = "RF-4"  # configuration outside the grid
    w["runs"].append(extra)  # add it
    problems = _fits(w)  # check
    assert any("duplicated" in p for p in problems)  # duplicate reported
    assert any("missing" in p for p in problems)  # missing key reported
    assert any("not planned" in p for p in problems)  # unplanned key reported


def test_best_epoch_tie_uses_earliest_epoch():
    assert am.best_epoch([(1, 0.4), (2, 0.6), (3, 0.6)]) == (2, 0.6)  # tie at 0.6: epoch 2 kept
    assert am.best_epoch([(3, 0.1), (1, 0.1), (2, 0.05)]) == (1, 0.1)  # order-independent, earliest wins


def test_history_faults_are_rejected():
    w = _world()  # clean run
    w["runs"][3]["best_epoch"] = "3"  # first CNN fit claims the wrong best epoch
    assert any("best epoch 2" in p for p in am.check_histories(w["epochs"], w["runs"], NEURAL))  # reported
    w = _world()  # fresh run
    w["epochs"] = [e for e in w["epochs"] if not (e["candidate_id"] == "LSTM-1" and e["fold"] == "1")]  # drop a history
    assert any("missing" in p for p in am.check_histories(w["epochs"], w["runs"], NEURAL))  # reported
    w = _world()  # fresh run
    w["epochs"][1]["epoch"] = "5"  # gap in the epoch numbers
    assert any("not consecutive" in p for p in am.check_histories(w["epochs"], w["runs"], NEURAL))  # reported


def test_selection_faults_are_rejected():
    w = _world()  # clean run
    for s in w["selection"]:  # fold 1 RF: mark configuration 3 instead of 2
        if (s["fold"], s["family"]) == ("1", "rf"):  # rows of that unit
            s["selected"] = str(s["candidate_id"] == "RF-3")  # wrong choice
    assert any("marked RF-3, rules choose RF-2" in p for p in am.check_selection(w["selection"], w["runs"], TIE)[0])  # reported
    w = _world()  # fresh run
    w["selection"][0]["selected"] = "True"  # two marked in fold 1 RF
    assert any("2 candidates marked" in p for p in am.check_selection(w["selection"], w["runs"], TIE)[0])  # reported


def test_configuration_tie_goes_to_the_earlier_configuration():
    w = _world()  # clean run
    for r in w["runs"]:  # make RF-1 and RF-2 tie in fold 1
        if (r["fold"], r["candidate_id"]) == ("1", "RF-1"):  # fold 1 RF-1
            r["best_validation_macro_f1"] = str(SCORES[2])  # same score as RF-2
    assert am.select_independently(w["runs"], TIE)[(1, "rf")] == "RF-1"  # earlier configuration wins


# ---------------------------------------------------------------- feature and scaler recomputation

def test_independent_rf_features_match_run_features():
    from wearsense.features import extract_rf_features  # the run's feature code
    rng = np.random.default_rng(0)  # fixed random source
    x = rng.normal(size=(5, 200, 18)).astype(np.float32)  # five random normalized windows
    mine = am.rf_features(x)  # independent features
    assert mine.shape == (5, 72) and mine.dtype == np.float32  # 72 float32 features
    assert np.allclose(mine, extract_rf_features(x), atol=1e-6)  # agree with the run's code
    assert mine[0, 4 * 7 + 2] == x[0, :, 7].min()  # channel 7 minimum sits at column 30 (channel-then-statistic)


def test_scaler_recomputation_by_hand():
    signals = np.array([[[1.0, 5.0], [3.0, 5.0]]])  # one window, two time steps, two channels
    mean, std = am.recompute_scaler(signals, {"std_ddof": 0})  # recompute
    assert mean.tolist() == [2.0, 5.0] and std.tolist() == [1.0, 0.0]  # hand-worked values


# ---------------------------------------------------------------- committed real-run evidence

RESULTS = Path("results")  # committed run tables
WINDOW_INDEX = RESULTS / "preprocessing" / "window_index.csv"  # frozen window audit


def _rows(path):
    with open(path, newline="", encoding="utf-8") as handle:  # open the table
        return list(csv.DictReader(handle))  # rows as dictionaries


@pytest.mark.skipif(not (RESULTS / "oof_predictions.csv").is_file(), reason="primary run tables absent")
def test_real_support_recomputed_from_frozen_audit_equals_oof():
    eligible = [r for r in _rows(WINDOW_INDEX) if r["eligible"] == "1"]  # frozen eligible windows
    oof = _rows(RESULTS / "oof_predictions.csv")  # saved predictions
    assert len(eligible) == 8437 and len(oof) == 3 * 8437  # totals from the G3 preflight
    support = Counter(r["class_id"] for r in eligible)  # class support from the frozen audit
    for m in FAMILIES:  # each family
        assert Counter(r["true_class"] for r in oof if r["model"] == m) == support  # same class support
    roster = am.fold_roster(_rows(Path("configs/loso_folds.csv")))  # frozen roster
    per_subject = Counter(int(r["subject_id"]) for r in eligible)  # windows per participant
    assert all(per_subject[e["test"]] == e["n_test"] for e in roster.values())  # roster test counts agree


DATA = Path("data/PAMAP2_Dataset/Protocol/subject101.dat")  # raw data present?
MODELS = RESULTS / "primary" / "ff1a7a24e9cd4f56" / "models" / "fold1_rf_selected.joblib"  # RF models present?


@pytest.mark.skipif(not (DATA.is_file() and MODELS.is_file()), reason="raw data or RF models absent")
def test_real_run_audit_finds_no_problems():
    report = am.audit_run(RESULTS, Path("data/PAMAP2_Dataset"), Path("configs/protocol.json"),  # full audit
                          Path("configs/loso_folds.csv"), WINDOW_INDEX)  # frozen inputs
    assert report["problems"] == []  # nothing missing or inconsistent
    assert report["counts"]["fit_keys"] == 72 and report["counts"]["nn_histories"] == 48  # planned counts
    assert report["counts"]["oof_rows"] == 25311 and report["counts"]["eligible_windows"] == 8437  # OOF coverage
    rf = [r for r in report["_artifacts"] if r["family"] == "rf"]  # RF artifact rows
    assert len(rf) == 8 and all(r["status"] == "PASS" for r in rf)  # all eight reproduce their predictions
    neural = [r for r in report["_artifacts"] if r["family"] in NEURAL]  # CNN/LSTM artifact rows
    assert len(neural) == 16  # one per fold and network family
    present = [r for r in neural if r["status"] != "NOT_AVAILABLE"]  # checkpoints on this machine
    assert all(r["status"] == "PASS" and r["reproduced_saved_predictions"] == r["n_test_windows"]  # exact replay
               for r in present)


# ---------------------------------------------------------------- neural checkpoint reload

def _neural_case(tmp_path, family="cnn", epoch=3):
    """Small real network saved with the run's checkpoint code, plus its inputs and predictions."""
    from types import SimpleNamespace  # minimal fold object

    from wearsense import storage  # checkpoint writer
    from wearsense.config import load_protocol  # protocol object
    from wearsense.models import make_cnn, make_lstm, model_inputs  # architectures
    from wearsense.training import predict  # CPU inference

    protocol = load_protocol(Path("configs/protocol.json"))  # frozen protocol
    candidate = f"{family.upper()}-1"  # smallest configuration
    model = {"cnn": make_cnn, "lstm": make_lstm}[family](candidate, protocol)  # random weights
    fold = SimpleNamespace(fold=1, test_subject=101, validation_subject=102, train_subjects=(103,))  # fold identity
    scaler = tmp_path / "fold_101.json"  # stand-in scaler file
    scaler.write_text('{"fold": 1}', encoding="utf-8")  # any content; only its hash matters
    path = tmp_path / f"fold1_{candidate}.pt"  # checkpoint path
    storage.save_checkpoint(path, model, family=family, candidate_id=candidate, fold=fold, epoch=epoch,  # save it
                            seed=42, scaler_sha256=am.sha256(scaler))
    x = np.random.default_rng(0).normal(size=(6, 200, 18)).astype(np.float32)  # six normalized windows
    saved = predict(model, model_inputs(x, family))  # what the run would have saved
    entry = {"test": 101, "train": (103,)}  # roster entry
    expected = {"candidate": candidate, "seed": 42, "best_epoch": epoch}  # what the record must say
    return path, family, entry, scaler, x, saved, expected  # everything neural_reload needs


@pytest.mark.parametrize("family", NEURAL)
def test_neural_reload_reproduces_saved_predictions(tmp_path, family):
    path, fam, entry, scaler, x, saved, expected = _neural_case(tmp_path, family)  # clean case
    row, problems = am.neural_reload(path, fam, 1, entry, scaler, Path("configs/protocol.json"), x, saved, expected)  # reload
    assert problems == [] and row["status"] == "PASS" and row["reproduced_saved_predictions"] == 6  # exact replay


def test_neural_reload_counts_changed_predictions(tmp_path):
    path, fam, entry, scaler, x, saved, expected = _neural_case(tmp_path)  # clean case
    changed = saved.copy()  # saved predictions
    changed[0] = (changed[0] + 1) % 11  # one window disagrees
    row, problems = am.neural_reload(path, fam, 1, entry, scaler, Path("configs/protocol.json"), x, changed, expected)  # reload
    assert row["status"] == "FAIL" and row["reproduced_saved_predictions"] == 5  # counted, not hidden
    assert any("reproduces 5/6" in p for p in problems)  # clear message


def test_corrupted_checkpoint_is_refused_on_reload(tmp_path):
    path, fam, entry, scaler, x, saved, expected = _neural_case(tmp_path)  # clean case
    data = bytearray(path.read_bytes())  # checkpoint bytes
    data[-20] ^= 0xFF  # flip one byte
    path.write_bytes(bytes(data))  # corrupt it
    row, problems = am.neural_reload(path, fam, 1, entry, scaler, Path("configs/protocol.json"), x, saved, expected)  # reload
    assert row["status"] == "FAIL" and "hash mismatch" in problems[0]  # refused before loading


@pytest.mark.parametrize("change, message", [
    (lambda e, s: e.update(test=102), "different fold"),  # checkpoint from another fold
    (lambda e, s: s.write_text('{"fold": 2}', encoding="utf-8"), "different scaler"),  # other fold's scaler
])
def test_wrong_fold_or_scaler_is_refused_on_reload(tmp_path, change, message):
    path, fam, entry, scaler, x, saved, expected = _neural_case(tmp_path)  # clean case
    entry = dict(entry)  # copy before changing
    change(entry, scaler)  # inject the fault
    row, problems = am.neural_reload(path, fam, 1, entry, scaler, Path("configs/protocol.json"), x, saved, expected)  # reload
    assert row["status"] == "FAIL" and message in problems[0]  # refused with the reason


@pytest.mark.parametrize("field, value", [("best_epoch", 4), ("candidate", "CNN-2"), ("seed", 7)])
def test_checkpoint_record_must_match_the_audit(tmp_path, field, value):
    path, fam, entry, scaler, x, saved, expected = _neural_case(tmp_path)  # clean case
    expected = {**expected, field: value}  # the audit expects something else
    row, problems = am.neural_reload(path, fam, 1, entry, scaler, Path("configs/protocol.json"), x, saved, expected)  # reload
    assert row["status"] == "FAIL" and any("checkpoint record" in p for p in problems)  # disagreement reported
