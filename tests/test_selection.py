"""T22 strict-best epochs, early stopping, three-way selection and fit logs.

REQ-022, REQ-023, REQ-024, REQ-030. Synthetic tensors and scripted scores only;
mini-fits are NON-SCIENTIFIC and written under a temporary ``smoke`` directory.
"""

from __future__ import annotations  # modern type hints

import csv  # read back the written logs
import inspect  # look at function signatures (no test argument)
import math  # nan / inf
from pathlib import Path  # checkpoint files
from types import SimpleNamespace  # lightweight fold description for checkpoints

import numpy as np  # synthetic data and random score histories
import pytest  # test runner
import torch  # tensors, optimizer spy
from sklearn.ensemble import RandomForestClassifier  # refit spy target
from torch import nn  # tiny scripted model

from wearsense import rf, selection, storage  # module under test plus RF selection and checkpoint storage
from wearsense.models import make_cnn, make_lstm, model_inputs  # real CNN/LSTM factories
from wearsense.selection import (EPOCH_COLUMNS, SELECTION_COLUMNS, TRAINING_RUN_COLUMNS,  # schemas
                                 CandidateResult, EpochPolicy, SelectionError, choose_candidate,  # policy and selection
                                 expected_keys_for_fold, fit_key_problems, rf_results, scan_history,  # key checks
                                 select_family, train_candidate, training_run_row, write_log_csv)  # training and logs
from wearsense.training import (EpochRecord, TrainingError, class_weights, evaluate,  # T20/T21 pieces
                                make_loader, make_optimizer, seed_everything)

PATIENCE, CAP = 10, 60  # protocol values, written out independently
FOLD = SimpleNamespace(fold=1, train_subjects=(101, 102, 103, 104, 105, 106),  # a synthetic fold identity
                       validation_subject=107, test_subject=108)  # (no test windows are ever built)


def _reference(scores, patience=PATIENCE, cap=CAP):
    """Independent rule: best = FIRST epoch with the prefix maximum; stop when
    (epoch - best epoch) reaches patience, or at the cap. Returns (best, stop, reason)."""
    for epoch in range(1, len(scores) + 1):  # walk the history
        prefix = list(scores[:epoch])  # scores seen so far
        best = 1 + prefix.index(max(prefix))  # earliest epoch holding the maximum (ties keep the earliest)
        if epoch - best >= patience:  # that many epochs since the last strict improvement
            return best, epoch, "patience"  # early stop
        if epoch == cap:  # epoch 60
            return best, epoch, "max_epochs"  # cap stop
    return None  # history too short to decide


def _strict_flags(scores):  # independent "would save a checkpoint" flags
    return [i == 0 or s > max(scores[:i]) for i, s in enumerate(scores)]  # strictly above everything before


# --- Epoch policy: scripted histories ----------------------------------------

def test_protocol_constants(protocol) -> None:  # the policy reads the approved settings
    nn_settings = protocol["training"]["nn"]  # NN training block
    assert (nn_settings["early_stopping_patience"], nn_settings["max_epochs"]) == (PATIENCE, CAP)  # 10 and 60
    assert protocol["selection"]["epoch_improvement"] == "strictly_greater"  # strict >
    assert protocol["selection"]["epoch_tie"] == "earliest_epoch"  # earliest tied epoch wins
    assert protocol["selection"]["retrain_after_selection"] is False  # no refit (REQ-024)


def test_strict_improvement_and_earliest_tie() -> None:  # equality never replaces the earlier best
    scores = [0.5, 0.6, 0.6, 0.7, 0.7, 0.65] + [0.7] * 10  # ties at 0.6 and at 0.7
    d = scan_history(scores, PATIENCE, CAP)  # policy decision
    assert d.best_epoch == 4 and d.best_score == 0.7  # first 0.7 (epoch 4), not a later equal one
    assert d.saved_epochs == (1, 2, 4)  # checkpoints only on strict improvements
    assert d.epochs_run == 14 and d.stop_reason == "patience"  # epochs 5..14 = 10 non-improving (ties count)


def test_epoch_one_winner() -> None:  # the first epoch can be the best
    d = scan_history([0.9] + [0.9, 0.3] * 5, PATIENCE, CAP)  # nothing beats epoch 1
    assert (d.best_epoch, d.epochs_run, d.saved_epochs) == (1, 11, (1,))  # stops after 10 more epochs
    d = scan_history([0.0] * 11, PATIENCE, CAP)  # all zero scores
    assert (d.best_epoch, d.best_score, d.saved_epochs) == (1, 0.0, (1,))  # epoch 1 still counts as the first best


def test_patience_resets_only_on_strict_improvement() -> None:  # patience counter rules
    scores = [0.5] + [0.4] * 9 + [0.6] + [0.1] * 10  # improvement exactly at the 10th epoch after the best
    d = scan_history(scores, PATIENCE, CAP)  # decision
    assert (d.best_epoch, d.epochs_run) == (11, 21)  # 9 stale epochs did not stop; reset at 11; stop at 21
    d = scan_history([0.5] * 11, PATIENCE, CAP)  # equal scores only
    assert (d.best_epoch, d.epochs_run, d.stop_reason) == (1, 11, "patience")  # equality increments the counter


def test_epoch_cap() -> None:  # never more than 60 epochs
    rising = [i / 100 for i in range(1, 61)]  # strictly improving every epoch
    d = scan_history(rising, PATIENCE, CAP)  # decision
    assert (d.best_epoch, d.epochs_run, d.stop_reason) == (60, 60, "max_epochs")  # cap reached
    slow = [0.0] * 60  # placeholder
    for i in range(60):  # improve every 9th epoch, so patience never triggers
        slow[i] = (i // 9) / 10  # flat for 9 epochs, then a step up
    d = scan_history(slow, PATIENCE, CAP)  # decision
    assert (d.best_epoch, d.epochs_run, d.stop_reason) == (55, 60, "max_epochs")  # last improvement at epoch 55
    policy = EpochPolicy(PATIENCE, CAP)  # fresh policy
    for epoch in range(1, 61):  # run to the cap
        policy.update(epoch, epoch / 100)  # always improving
    with pytest.raises(SelectionError):  # no 61st epoch
        policy.update(61, 1.0)  # refused


def test_policy_rejects_bad_input() -> None:  # invalid histories fail loudly
    policy = EpochPolicy(PATIENCE, CAP)  # fresh policy
    with pytest.raises(SelectionError):  # epochs must start at 1
        policy.update(2, 0.5)  # skipped epoch 1
    with pytest.raises(TrainingError):  # a NaN score is a failed candidate
        policy.update(1, math.nan)  # nonfinite
    with pytest.raises(SelectionError):  # a history that never reaches a stop is not a decision
        scan_history([0.1, 0.2], PATIENCE, CAP)  # too short


def test_policy_matches_independent_rule_on_random_histories() -> None:  # 500 random histories with many ties
    rng = np.random.default_rng(22)  # reproducible
    for _ in range(500):  # many cases
        scores = np.round(rng.uniform(0, 1, size=60), 1).tolist()  # one decimal place -> frequent exact ties
        best, stop, reason = _reference(scores)  # independent answer
        d = scan_history(scores, PATIENCE, CAP)  # module's answer
        assert (d.best_epoch, d.epochs_run, d.stop_reason) == (best, stop, reason)  # identical
        assert list(d.saved_epochs) == [e for e, f in enumerate(_strict_flags(scores[:stop]), 1) if f]  # same save epochs


# --- train_candidate with a scripted epoch loop -----------------------------

class _Tiny(nn.Module):  # one-parameter stand-in so the restored epoch can be read off the weight
    def __init__(self) -> None:
        super().__init__()  # register parameters
        self.w = nn.Parameter(torch.zeros(1))  # set to the epoch number by the fake loop


def _scripted(monkeypatch, scores):  # replace run_epoch with a script of validation scores
    def fake(epoch, model, *_args):  # same call shape as training.run_epoch
        with torch.no_grad():  # direct weight edit
            model.w.fill_(float(epoch))  # weights now identify the epoch
        if scores[epoch - 1] is None:  # scripted failure
            raise TrainingError("nonfinite loss")  # as run_epoch would raise
        return EpochRecord(epoch, 1.0, 1.0, scores[epoch - 1], 0.01)  # scripted validation macro-F1
    monkeypatch.setattr(selection, "run_epoch", fake)  # train_candidate now uses the script


def _run_scripted(protocol, saves):  # call train_candidate on the tiny model
    model = _Tiny()  # fresh model
    return model, train_candidate(model, None, None, None, None, protocol, fold=1, family="lstm",  # loaders unused by the script
                                  candidate_id="LSTM-1",
                                  save_checkpoint=lambda m, e: (saves.append(e),  # record each save
                                                                {"path": "x", "sha256": "y"})[1])  # minimal record


def test_best_state_is_restored_not_last(monkeypatch, protocol) -> None:  # last epoch is not mistaken for best
    scores = [0.2, 0.5, 0.5, 0.4] + [0.5] * 8  # best first reached at epoch 2
    _scripted(monkeypatch, scores)  # install the script
    saves = []  # epochs where a checkpoint was written
    model, result = _run_scripted(protocol, saves)  # train
    assert result.status == "COMPLETE" and result.stop_reason == "patience"  # stopped early
    assert (result.best_epoch, result.best_validation_macro_f1, result.epochs_run) == (2, 0.5, 12)  # 2 + 10
    assert saves == [1, 2]  # saved only on strict improvements
    assert model.w.item() == 2.0  # weights restored to epoch 2, although epoch 12 ran last
    assert not model.training  # left in eval mode
    assert [r["checkpoint_saved"] for r in result.epoch_rows] == _strict_flags(scores)  # per-epoch flags
    assert [r["stop_reason"] for r in result.epoch_rows] == [""] * 11 + ["patience"]  # reason only on the last row
    assert all(set(r) == set(EPOCH_COLUMNS) for r in result.epoch_rows)  # rows follow the T21 schema


def test_cap_stop_restores_epoch_60(monkeypatch, protocol) -> None:  # still improving at the cap
    _scripted(monkeypatch, [i / 100 for i in range(1, 61)])  # improves every epoch
    saves = []  # save log
    model, result = _run_scripted(protocol, saves)  # train
    assert (result.epochs_run, result.best_epoch, result.stop_reason) == (60, 60, "max_epochs")  # cap
    assert model.w.item() == 60.0 and len(saves) == 60  # epoch-60 weights, saved every epoch


@pytest.mark.parametrize("scores, message", [([0.3, 0.4, None], "nonfinite loss"),  # loss blows up at epoch 3
                                             ([0.3, math.nan], "nonfinite validation")])  # NaN score at epoch 2
def test_failed_candidate_is_recorded_not_scored(monkeypatch, protocol, scores, message) -> None:
    _scripted(monkeypatch, scores)  # scripted failure
    saves = []  # save log
    _, result = _run_scripted(protocol, saves)  # train
    assert result.status == "FAILED" and result.stop_reason == "failed"  # explicit failure
    assert result.best_validation_macro_f1 is None and result.best_epoch is None  # no fabricated score
    assert result.checkpoint is None and message in result.error  # no usable checkpoint; diagnostic kept
    assert len(result.epoch_rows) == sum(s is not None and not (isinstance(s, float) and math.isnan(s))  # completed
                                         for s in scores)  # epochs are kept for diagnosis


# --- Three-way selection -------------------------------------------------------

def _nn_result(tmp_path, cid, score, *, status="COMPLETE", family="lstm", fold=1):  # a result with a real file
    if status == "FAILED":  # failed: no score, no checkpoint
        return {"fold": fold, "family": family, "candidate_id": cid, "status": "FAILED",
                "best_validation_macro_f1": None, "best_epoch": None, "checkpoint": None,
                "error": "nonfinite loss"}
    path = tmp_path / f"{family}_{cid}.pt"  # checkpoint file
    path.write_bytes(cid.encode())  # any content
    return {"fold": fold, "family": family, "candidate_id": cid, "status": status,
            "best_validation_macro_f1": score, "best_epoch": 3, "error": "",
            "checkpoint": {"path": str(path), "sha256": storage.file_sha256(path)}}  # its true hash


@pytest.mark.parametrize("scores, winner, tie", [  # (LSTM-1, LSTM-2, LSTM-3) scores
    ((0.5, 0.7, 0.6), "LSTM-2", False),  # clear winner
    ((0.6, 0.6, 0.6), "LSTM-1", True),  # three-way exact tie -> simplest
    ((0.5, 0.7, 0.7), "LSTM-2", True),  # tie between 2 and 3 -> LSTM-2
    ((0.7, 0.2, 0.7), "LSTM-1", True),  # tie between 1 and 3 -> LSTM-1
])
def test_selection_highest_score_then_simplest(tmp_path, protocol, scores, winner, tie) -> None:
    ids = ["LSTM-1", "LSTM-2", "LSTM-3"]  # simplest first
    results = [_nn_result(tmp_path, c, s) for c, s in zip(ids, scores)]  # three results
    rows = select_family(results[::-1], "lstm", protocol)  # input order must not matter
    assert [r["candidate_id"] for r in rows] == ids and all(set(r) == set(SELECTION_COLUMNS) for r in rows)  # schema
    assert [r["candidate_id"] for r in rows if r["selected"]] == [winner]  # exactly one winner
    assert [r["best_validation_macro_f1"] for r in rows] == list(scores)  # losing scores kept
    assert all(r["family_status"] == "COMPLETE" for r in rows)  # fold-family complete
    win = next(r for r in rows if r["selected"])  # winning row
    assert ("exact tie" in win["reason"]) == tie  # tie reason only on a tie
    for r in rows:  # every loser has a reason
        if not r["selected"]:
            expected = ("exact tie" if r["best_validation_macro_f1"] == max(scores) else "lower")  # why it lost
            assert expected in r["reason"]


def test_rf_selection_agrees_with_t16(protocol) -> None:  # RF uses one score per candidate, same rule as T16
    rng = np.random.default_rng(16)  # reproducible
    for _ in range(200):  # random score triples, many tied
        records = [{"candidate_id": c, "validation_macro_f1": float(s)}  # rf.fit_and_select-style records
                   for c, s in zip(["RF-1", "RF-2", "RF-3"], np.round(rng.uniform(0, 1, 3), 1))]
        rows = select_family(rf_results(2, records), "rf", protocol)  # T22 selection
        winner = next(r["candidate_id"] for r in rows if r["selected"])  # its winner
        assert (winner, next(r["reason"] for r in rows if r["selected"])) == \
            rf.select_candidate(records, protocol)  # same winner and reason as T16
        assert all(r["best_epoch"] is None and r["checkpoint_sha256"] == "" for r in rows)  # no epochs for RF


def test_failed_candidates_are_explicit(tmp_path, protocol) -> None:  # failures are shown, never silently dropped
    results = [_nn_result(tmp_path, "LSTM-1", 0.4), _nn_result(tmp_path, "LSTM-2", None, status="FAILED"),
               _nn_result(tmp_path, "LSTM-3", 0.3)]  # one failure
    rows = select_family(results, "lstm", protocol)  # selection among the completed ones
    assert [r["selected"] for r in rows] == [True, False, False]  # LSTM-1 wins
    assert "FAILED and excluded: LSTM-2" in rows[0]["reason"]  # failure named in the winning reason
    assert rows[1]["status"] == "FAILED" and rows[1]["reason"].startswith("FAILED")  # failed row kept
    failed = [_nn_result(tmp_path, c, None, status="FAILED") for c in ["LSTM-1", "LSTM-2", "LSTM-3"]]  # all fail
    rows = select_family(failed, "lstm", protocol)  # no winner possible
    assert not any(r["selected"] for r in rows)  # nothing selected
    assert {r["family_status"] for r in rows} == {"INCOMPLETE"}  # fold-family INCOMPLETE (SPEC 9)


def test_selection_refuses_bad_records(tmp_path, protocol) -> None:  # every integrity problem raises
    good = [_nn_result(tmp_path, c, 0.5) for c in ["LSTM-1", "LSTM-2", "LSTM-3"]]  # valid set
    with pytest.raises(SelectionError):  # only two candidates
        select_family(good[:2], "lstm", protocol)
    with pytest.raises(SelectionError):  # duplicate candidate
        select_family([good[0], good[0], good[2]], "lstm", protocol)
    with pytest.raises(SelectionError):  # a CNN candidate in an LSTM selection
        select_family(good[:2] + [{**good[2], "candidate_id": "CNN-3"}], "lstm", protocol)
    with pytest.raises(SelectionError):  # mixed folds
        select_family(good[:2] + [{**good[2], "fold": 2}], "lstm", protocol)
    with pytest.raises(SelectionError):  # a FAILED candidate carrying a score
        select_family(good[:2] + [{**good[2], "status": "FAILED"}], "lstm", protocol)
    for bad in (math.nan, math.inf, 1.5, None):  # nonfinite, out of range or missing score
        with pytest.raises(SelectionError):
            select_family(good[:2] + [{**good[2], "best_validation_macro_f1": bad}], "lstm", protocol)
    Path(good[2]["checkpoint"]["path"]).unlink()  # delete a kept checkpoint
    with pytest.raises(SelectionError, match="missing"):  # missing checkpoint
        select_family(good, "lstm", protocol)
    Path(good[2]["checkpoint"]["path"]).write_bytes(b"changed")  # file back, but different content
    with pytest.raises(SelectionError, match="changed"):  # hash mismatch
        select_family(good, "lstm", protocol)
    with pytest.raises(SelectionError):  # choose_candidate refuses unknown IDs
        choose_candidate({"LSTM-9": 0.5}, ["LSTM-1", "LSTM-2", "LSTM-3"])


def test_no_test_argument_anywhere() -> None:  # test data cannot enter these functions (REQ-023)
    for function in (train_candidate, select_family, choose_candidate, scan_history,  # every entry point
                     training_run_row, rf_results):
        assert not any("test" in name for name in inspect.signature(function).parameters)  # no test parameter


# --- Fit keys and logs --------------------------------------------------------

def test_three_keys_per_family_and_72_overall(protocol) -> None:  # REQ-030 key accounting
    fold_keys = expected_keys_for_fold(protocol, 3)  # one fold
    assert len(fold_keys) == 9  # three families x three candidates
    for family in ("rf", "cnn", "lstm"):  # each family
        assert len([k for k in fold_keys if k[1] == family]) == 3  # exactly three keys
    rows = [{"fold": f, "family": fam, "candidate_id": c} for f, fam, c in fold_keys]  # a complete fold log
    assert fit_key_problems(rows, fold_keys) == []  # nothing missing
    assert fit_key_problems(rows[1:], fold_keys) == [f"missing {fold_keys[0]}"]  # a dropped fit is reported
    assert fit_key_problems(rows + rows[:1], fold_keys) == [f"duplicate {fold_keys[0]}"]  # a repeated fit is reported
    every = storage.expected_fit_keys(protocol)  # the 72 planned keys (T24)
    assert len(every) == len(set(every)) == 72  # 8 folds x 9
    full = [{"fold": f, "family": fam, "candidate_id": c} for f in range(1, 9)
            for _, fam, c in expected_keys_for_fold(protocol, f)]  # the same keys built fold by fold
    assert fit_key_problems(full, every) == []  # agree exactly
    extra = full + [{"fold": 9, "family": "rf", "candidate_id": "RF-1"}]  # a fit outside the plan
    assert fit_key_problems(extra, every) == ["unexpected (9, 'rf', 'RF-1')"]  # reported


def test_log_writer_schema_and_smoke_rule(tmp_path) -> None:  # CSV schema is exact; synthetic stays in smoke/
    rows = [{"a": 1, "b": 0.1, "c": None}]  # one row
    target = tmp_path / "smoke" / "log.csv"  # allowed synthetic location
    write_log_csv(target, ("a", "b", "c"), rows, synthetic=True)  # write
    with open(target, newline="") as handle:  # read back
        assert list(csv.reader(handle)) == [["a", "b", "c"], ["1", "0.1", ""]]  # header, values, blank for None
    with pytest.raises(SelectionError):  # synthetic outside smoke/
        write_log_csv(tmp_path / "log.csv", ("a", "b", "c"), rows, synthetic=True)
    with pytest.raises(SelectionError):  # missing field
        write_log_csv(target, ("a", "b", "c", "d"), rows, synthetic=True)


# --- Real synthetic mini-fits (acceptance: fake rules == real fits) -----------

def _data(seed, per_class):  # easy synthetic windows: each class raises one channel
    rng = np.random.default_rng(seed)  # reproducible
    labels = np.repeat(np.arange(11), per_class)  # every class present
    signals = rng.normal(size=(len(labels), 200, 18)).astype(np.float32)  # noise [N, 200, 18]
    signals[np.arange(len(labels)), :, labels] += 1.5  # class c lifts channel c
    return signals, labels  # windows and labels


@pytest.fixture(scope="module")
def mini_fits(tmp_path_factory, protocol):  # train all six NN candidates once (NON-SCIENTIFIC)
    smoke = tmp_path_factory.mktemp("t22") / "smoke"  # synthetic outputs only under smoke/
    x_train, y_train = _data(0, 6)  # 66 training windows
    x_val, y_val = _data(1, 3)  # 33 validation windows; no test windows are created
    weights = class_weights(y_train)  # training-only class weights (T20)
    out = {}  # family -> list of (result, model, val_loader, n_steps)
    for family, make in (("cnn", make_cnn), ("lstm", make_lstm)):  # both neural families
        out[family] = []  # results for this family
        for cid in protocol["selection"]["config_tie_order"][family]:  # three candidates, simplest first
            seed_everything(42)  # documented seeding point: before building the model
            model = make(cid, protocol)  # fresh model
            train_loader = make_loader(model_inputs(x_train, family), y_train, protocol, train=True, seed=42)
            val_loader = make_loader(model_inputs(x_val, family), y_val, protocol, train=False)
            optimizer = make_optimizer(model, protocol)  # Adam (T21)
            steps = []  # optimizer-step spy
            original = optimizer.step  # real step
            optimizer.step = lambda *a, **k: (steps.append(1), original(*a, **k))[1]  # count every step
            path = smoke / f"{family}_{cid}.pt"  # checkpoint location

            def save(m, epoch, path=path, family=family, cid=cid):  # real checkpoint writer (T24)
                record = storage.save_checkpoint(path, m, family=family, candidate_id=cid, fold=FOLD,
                                                 epoch=epoch, seed=42, scaler_sha256="0" * 64,
                                                 synthetic=True)  # NON-SCIENTIFIC checkpoint
                return {**record, "path": str(path)}  # add the path for selection checks
            result = train_candidate(model, train_loader, val_loader, optimizer, weights, protocol,
                                     fold=1, family=family, candidate_id=cid, save_checkpoint=save)
            out[family].append((result, model, val_loader, weights, len(steps), len(train_loader), make))
    return out, smoke  # everything the checks below need


@pytest.mark.parametrize("family", ["cnn", "lstm"])
def test_mini_fits_follow_the_rules(mini_fits, protocol, family) -> None:  # per-candidate checks
    fits, _ = mini_fits  # trained candidates
    for result, model, val_loader, weights, n_steps, n_batches, make in fits[family]:  # each candidate
        assert result.status == "COMPLETE"  # trained without failure
        scores = [r["validation_macro_f1"] for r in result.epoch_rows]  # its real validation history
        best, stop, reason = _reference(scores)  # independent rule applied to the real history
        assert (result.best_epoch, result.epochs_run, result.stop_reason) == (best, stop, reason)  # same decision
        assert result.best_validation_macro_f1 == scores[best - 1]  # score of the kept epoch
        assert [r["checkpoint_saved"] for r in result.epoch_rows] == _strict_flags(scores)  # saved only on strict gains
        assert n_steps == result.epochs_run * n_batches  # no optimizer step beyond the trained epochs (no refit)
        again = evaluate(model, val_loader, weights).macro_f1  # re-score the restored model on validation
        assert again == result.best_validation_macro_f1  # restored weights are the best epoch's weights
        loaded, record = storage.load_checkpoint(result.checkpoint["path"], lambda c: make(c, protocol),
                                                 FOLD, "0" * 64)  # reload the saved checkpoint from disk
        assert record["epoch"] == result.best_epoch  # the file holds the best epoch
        assert all(torch.equal(a, b) for a, b in zip(loaded.state_dict().values(),
                                                     model.state_dict().values()))  # identical weights


@pytest.mark.parametrize("family", ["cnn", "lstm"])
def test_mini_fit_winner_matches_rule_without_refit(mini_fits, protocol, monkeypatch, family) -> None:
    fits, _ = mini_fits  # trained candidates
    results = [f[0] for f in fits[family]]  # their results
    scores = {r.candidate_id: r.best_validation_macro_f1 for r in results}  # best validation scores
    order = list(protocol["selection"]["config_tie_order"][family])  # simplest first
    expected = max(order, key=lambda c: (scores[c], -order.index(c)))  # independent rule: highest, then simplest

    def forbidden(*_a, **_k):  # any training or fitting during selection fails the test
        raise AssertionError("model training or refit during selection")
    monkeypatch.setattr(torch.optim.Adam, "step", forbidden)  # no optimizer step
    monkeypatch.setattr(nn.Module, "train", forbidden)  # no switch back to training mode
    monkeypatch.setattr(RandomForestClassifier, "fit", forbidden)  # no RF fit
    monkeypatch.setattr(selection, "run_epoch", forbidden)  # no epoch run
    rows = select_family(results, family, protocol)  # selection runs with all of the above forbidden
    assert [r["candidate_id"] for r in rows if r["selected"]] == [expected]  # same winner as the rule


def test_mini_fit_logs(mini_fits, protocol) -> None:  # the three logs are written with exact schemas
    fits, smoke = mini_fits  # trained candidates and smoke directory
    nn_results = [f[0] for family in ("cnn", "lstm") for f in fits[family]]  # six NN results
    rf_rows = rf_results(1, [{"candidate_id": c, "validation_macro_f1": 0.5}  # scripted RF scores
                             for c in ("RF-1", "RF-2", "RF-3")])  # (RF fitting itself is T16)
    runs = [training_run_row(r, train_subjects=FOLD.train_subjects,  # one row per fit
                             validation_subject=FOLD.validation_subject, n_train=66, n_validation=33,
                             seed=42, device="cpu", protocol=protocol, synthetic=True,
                             fit_seconds=getattr(r, "fit_seconds", 0.0))
            for r in [*rf_rows, *nn_results]]
    assert fit_key_problems(runs, expected_keys_for_fold(protocol, 1)) == []  # nine keys, three per family
    assert all(row["scientific_status"] == "NON-SCIENTIFIC" for row in runs)  # labeled synthetic
    assert len({row["config_sha256"] for row in runs}) == 9  # every candidate has its own config hash
    selections = [row for family, results in (("rf", rf_rows), ("cnn", [f[0] for f in fits["cnn"]]),
                                              ("lstm", [f[0] for f in fits["lstm"]]))
                  for row in select_family(results, family, protocol)]  # nine selection rows
    epochs = [row for r in nn_results for row in r.epoch_rows]  # all epoch rows
    for name, columns, rows in (("training_runs.csv", TRAINING_RUN_COLUMNS, runs),  # write all three logs
                                ("selection.csv", SELECTION_COLUMNS, selections),
                                ("epochs.csv", EPOCH_COLUMNS, epochs)):
        write_log_csv(smoke / name, columns, rows, synthetic=True)  # under smoke/
        with open(smoke / name, newline="") as handle:  # read back
            table = list(csv.DictReader(handle))  # parsed rows
        assert tuple(table[0]) == tuple(columns) and len(table) == len(rows)  # exact header and row count
    assert sum(row["selected"] for row in selections) == 3  # one winner per family
    with pytest.raises(SelectionError):  # five training subjects are not a valid fold
        training_run_row(nn_results[0], train_subjects=FOLD.train_subjects[:5], validation_subject=107,
                         n_train=1, n_validation=1, seed=42, device="cpu", protocol=protocol,
                         fit_seconds=1.0)
    with pytest.raises(SelectionError):  # negative runtime
        training_run_row(nn_results[0], train_subjects=FOLD.train_subjects, validation_subject=107,
                         n_train=1, n_validation=1, seed=42, device="cpu", protocol=protocol,
                         fit_seconds=-1.0)
    assert isinstance(nn_results[0], CandidateResult)  # results are the immutable record type
