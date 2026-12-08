"""T22 (Member 2): strict-best epochs, early stopping, three-way selection, fit logs.

REQ-022 (best epoch), REQ-023 (validation-only configuration choice), REQ-024 (no
refit after selection), REQ-030 (complete fit and selection records).

Placement: PLAN names ``training.py``; ``HANDOFF_MEMBER2.md`` allows this separate
module so Member 1's shared file is not edited. ``training.run_epoch`` (T21) does
one epoch; this module decides which epoch is kept, when to stop and which
candidate wins. No function here accepts test windows, and nothing here fits or
steps a model after selection.
"""

from __future__ import annotations  # modern type hints on Python 3.11

import csv  # CSV writer for the fit logs
import io  # in-memory text buffer, written to disk atomically afterwards
import math  # isfinite and -inf
import time  # wall-clock fit duration
from collections.abc import Callable, Mapping, Sequence  # type hints for arguments
from dataclasses import dataclass  # immutable result record
from pathlib import Path  # file paths

from torch import nn  # model type for hints
from torch.utils.data import DataLoader  # loader type for hints

from wearsense import storage  # atomic writes, hashing, smoke-directory rule
from wearsense.config import Protocol  # validated, read-only study settings
from wearsense.training import EPOCH_COLUMNS, TrainingError, run_epoch  # T21 epoch loop and its schema

STATUSES = ("COMPLETE", "FAILED")  # a candidate either finished training or failed (SPEC 9)

# training_runs.csv: one row per attempted fit (72 in the primary run; SPEC 11, REQ-030).
TRAINING_RUN_COLUMNS = (
    "fold", "family", "candidate_id", "status",  # the fit key and its outcome
    "train_subjects", "validation_subject", "n_train", "n_validation",  # which people and how many windows were used
    "seed", "device",  # reproducibility settings
    "epochs_run", "best_epoch", "best_validation_macro_f1", "stop_reason",  # epoch outcome (RF: one fit, no epochs)
    "fit_seconds",  # wall-clock training time
    "config_sha256", "protocol_sha256", "checkpoint_sha256",  # what was fitted and the saved artifact
    "error", "scientific_status")  # failure message; primary or NON-SCIENTIFIC

# selection.csv: three rows per fold and family, exactly one marked selected (REQ-023).
SELECTION_COLUMNS = (
    "fold", "family", "candidate_id", "status",  # which candidate and whether it finished
    "best_validation_macro_f1", "best_epoch",  # its validation score and kept epoch (blank for RF)
    "selected", "family_status", "reason",  # winner flag, COMPLETE/INCOMPLETE for the fold-family, why
    "checkpoint_sha256")  # hash of the kept NN checkpoint (blank for RF)


class SelectionError(RuntimeError):
    """Incomplete or inconsistent candidate records, or a missing or changed checkpoint."""


# --- Epoch policy (REQ-022) ---------------------------------------------------

class EpochPolicy:
    """Tracks the best epoch: strict improvement only, patience, epoch cap."""

    def __init__(self, patience: int, max_epochs: int) -> None:  # protocol: patience 10, cap 60
        if patience < 1 or max_epochs < 1:  # both must be positive
            raise ValueError("patience and max_epochs must be at least 1")  # reject nonsense settings
        self.patience = patience  # non-improving epochs allowed before stopping
        self.max_epochs = max_epochs  # hard cap on epochs
        self.epoch = 0  # last epoch seen (0 = none yet)
        self.best_epoch: int | None = None  # epoch of the best score so far
        self.best_score = -math.inf  # best score so far; -inf so epoch 1 always counts as an improvement
        self.stale = 0  # consecutive epochs without a strict improvement
        self.stop_reason: str | None = None  # set once training must stop

    def update(self, epoch: int, score: float) -> bool:  # record one epoch; True if it is the new best
        if self.stop_reason is not None:  # no epochs after a stop decision
            raise SelectionError("training has already stopped")  # caller bug: refuse
        if epoch != self.epoch + 1 or epoch > self.max_epochs:  # epochs must arrive as 1, 2, 3, ... up to the cap
            raise SelectionError(f"epoch {epoch} out of order or past the cap")  # caller bug: refuse
        if not math.isfinite(score):  # NaN/Inf validation score
            raise TrainingError("nonfinite validation macro-F1")  # treated as a failed candidate (SPEC 9)
        self.epoch = epoch  # remember this epoch
        improved = score > self.best_score  # STRICT improvement only; an equal score keeps the earlier epoch
        if improved:  # new best
            self.best_epoch, self.best_score, self.stale = epoch, score, 0  # keep it and reset patience
        else:  # equal or worse
            self.stale += 1  # one more non-improving epoch
        if self.stale >= self.patience:  # 10 non-improving epochs in a row
            self.stop_reason = "patience"  # early stop
        elif epoch == self.max_epochs:  # reached epoch 60
            self.stop_reason = "max_epochs"  # cap stop
        return improved  # caller saves a checkpoint only when this is True


@dataclass(frozen=True)
class HistoryDecision:
    """What the policy decides for a whole score history."""

    best_epoch: int  # epoch kept
    best_score: float  # its validation macro-F1
    epochs_run: int  # epochs actually trained before stopping
    stop_reason: str  # "patience" or "max_epochs"
    saved_epochs: tuple[int, ...]  # epochs at which a checkpoint would be written


def scan_history(scores: Sequence[float], patience: int, max_epochs: int) -> HistoryDecision:
    """Apply the policy to a list of per-epoch validation scores (for audits and tests)."""
    policy = EpochPolicy(patience, max_epochs)  # fresh policy
    saved = []  # epochs that improved
    for epoch, score in enumerate(scores, start=1):  # epochs are numbered from 1
        if policy.update(epoch, score):  # strict improvement?
            saved.append(epoch)  # a checkpoint would be saved here
        if policy.stop_reason:  # policy says stop
            return HistoryDecision(policy.best_epoch, policy.best_score, epoch,  # report the decision;
                                   policy.stop_reason, tuple(saved))  # later scores are never looked at
    raise SelectionError("score history ended before a stopping rule was reached")  # an unfinished history is not a result


# --- One neural candidate (REQ-022, REQ-024) ----------------------------------

@dataclass(frozen=True)
class CandidateResult:
    """Outcome of training one (fold, family, candidate)."""

    fold: int  # fold number 1..8
    family: str  # "cnn" or "lstm"
    candidate_id: str  # e.g. "LSTM-2"
    status: str  # "COMPLETE" or "FAILED"
    epoch_rows: tuple[dict, ...]  # one row per completed epoch, EPOCH_COLUMNS
    best_epoch: int | None  # kept epoch (None if FAILED)
    best_validation_macro_f1: float | None  # its score (None if FAILED: no fabricated score)
    epochs_run: int  # completed epochs
    stop_reason: str  # "patience", "max_epochs" or "failed"
    fit_seconds: float  # wall-clock training time
    checkpoint: Mapping | None  # record of the saved best checkpoint, with "path" and "sha256"
    error: str = ""  # failure message, empty when COMPLETE


def train_candidate(model: nn.Module, train_loader: DataLoader, validation_loader: DataLoader,
                    optimizer, weights, protocol: Protocol, *, fold: int, family: str,
                    candidate_id: str,
                    save_checkpoint: Callable[[nn.Module, int], Mapping]) -> CandidateResult:
    """Train up to 60 epochs, keep the strict-best epoch, stop on patience, restore it.

    ``save_checkpoint(model, epoch)`` writes the checkpoint (normally a wrapper of
    ``storage.save_checkpoint``) and returns a record with ``path`` and ``sha256``.
    It is called only on a strict improvement. Only training and validation loaders
    are accepted; there is no test argument.
    """
    settings = protocol["training"]["nn"]  # epochs, patience and optimizer settings
    policy = EpochPolicy(settings["early_stopping_patience"], settings["max_epochs"])  # patience 10, cap 60
    rows: list[dict] = []  # per-epoch log rows
    best_state = None  # in-memory copy of the best weights
    checkpoint = None  # record of the best checkpoint on disk
    started = time.perf_counter()  # start the fit clock
    try:  # only TrainingError (nonfinite loss/logits/gradient/score) is caught; other errors propagate
        for epoch in range(1, policy.max_epochs + 1):  # epochs 1..60
            record = run_epoch(epoch, model, train_loader, validation_loader,  # T21: train one pass,
                               optimizer, weights, protocol)  # then score every validation window
            improved = policy.update(epoch, record.validation_macro_f1)  # strict-best and patience bookkeeping
            if improved:  # new best epoch
                checkpoint = dict(save_checkpoint(model, epoch))  # write it to disk now
                if not {"path", "sha256"} <= set(checkpoint):  # the record must identify the file
                    raise SelectionError("checkpoint record needs 'path' and 'sha256'")  # caller bug: refuse
                best_state = {k: v.detach().clone() for k, v in model.state_dict().items()}  # exact copy of these weights
            rows.append({"fold": fold, "family": family, "candidate_id": candidate_id,  # one log row per epoch
                         "epoch": epoch, "train_loss": record.train_loss,  # weighted training CE
                         "validation_loss": record.validation_loss,  # weighted validation CE (training weights)
                         "validation_macro_f1": record.validation_macro_f1,  # unweighted 11-class macro-F1
                         "seconds": record.seconds,  # epoch duration
                         "checkpoint_saved": improved,  # True only on strict improvement
                         "stop_reason": policy.stop_reason or ""})  # filled on the last epoch only
            if policy.stop_reason:  # patience or cap reached
                break  # no further epochs
    except TrainingError as error:  # the candidate failed: record it, do not invent a score
        return CandidateResult(fold, family, candidate_id, "FAILED", tuple(rows), None, None,  # keep the epochs that did finish
                               len(rows), "failed", time.perf_counter() - started, None,  # no checkpoint is usable
                               str(error))  # keep the diagnostic message
    model.load_state_dict(best_state)  # restore the best epoch's weights, not the last epoch's
    model.eval()  # leave the model in evaluation mode; no optimizer step happens after this
    return CandidateResult(fold, family, candidate_id, "COMPLETE", tuple(rows),  # successful candidate
                           policy.best_epoch, policy.best_score, len(rows), policy.stop_reason,  # kept epoch, score, how it stopped
                           time.perf_counter() - started, checkpoint)  # duration and checkpoint record


# --- Three-way selection (REQ-023, REQ-024) -----------------------------------

def choose_candidate(scores: Mapping[str, float], order: Sequence[str]) -> tuple[str, str]:
    """(winner, reason): highest score; exact ties go to the earliest (simplest) in ``order``."""
    if not scores or set(scores) - set(order):  # need at least one known candidate
        raise SelectionError("scores must name candidates from the tie order")  # unknown IDs are refused
    if not all(math.isfinite(s) for s in scores.values()):  # every score must be a real number
        raise SelectionError("nonfinite validation score")  # never select on NaN/Inf
    best = max(scores.values())  # highest validation macro-F1
    tied = [c for c in order if c in scores and scores[c] == best]  # all candidates with exactly that score, simplest first
    reason = ("highest validation macro-F1" if len(tied) == 1  # clear winner
              else f"exact tie among {', '.join(tied)}; simplest configuration")  # same wording as rf.select_candidate
    return tied[0], reason  # simplest of the tied candidates


def rf_results(fold: int, records: Sequence[Mapping]) -> list[dict]:
    """Convert ``rf.fit_and_select`` records into the common result form (RF: one fit, no epochs)."""
    return [{"fold": fold, "family": "rf", "candidate_id": r["candidate_id"],  # identify the fit
             "status": "COMPLETE", "best_validation_macro_f1": r["validation_macro_f1"],  # its single validation score
             "best_epoch": None, "checkpoint": None, "error": ""}  # RF has no epochs or NN checkpoint
            for r in records]  # one entry per RF candidate


def _as_mapping(result) -> Mapping:  # accept a CandidateResult or a plain mapping
    return result.__dict__ if isinstance(result, CandidateResult) else result  # dataclass fields as a mapping


def select_family(results: Sequence, family: str, protocol: Protocol) -> list[dict]:
    """selection.csv rows for one fold and family: three candidates, at most one selected.

    Takes only already-finished results (scores and checkpoint records); it cannot
    train, refit or see test data. Raises if a candidate is missing, duplicated,
    unknown, inconsistent, or if a completed NN candidate's checkpoint is missing or
    changed. If every candidate FAILED, no winner is chosen and the fold-family is
    INCOMPLETE (SPEC 9).
    """
    order = list(protocol["selection"]["config_tie_order"][family])  # e.g. LSTM-1, LSTM-2, LSTM-3 (simplest first)
    items = [_as_mapping(r) for r in results]  # uniform access
    ids = [r["candidate_id"] for r in items]  # candidate IDs supplied
    if sorted(ids) != sorted(order):  # exactly one result per approved candidate
        raise SelectionError(f"{family}: need exactly one result for each of {order}, got {ids}")  # no silent omission
    if len({r["fold"] for r in items}) != 1 or any(r["family"] != family for r in items):  # all from one fold and family
        raise SelectionError("results mix folds or families")  # refuse mixed inputs
    by_id = {r["candidate_id"]: r for r in items}  # look up by candidate
    completed = {}  # candidate -> score, for COMPLETE candidates only
    for cid in order:  # check every candidate
        r = by_id[cid]  # its result
        if r["status"] not in STATUSES:  # only COMPLETE or FAILED
            raise SelectionError(f"{cid}: unknown status {r['status']!r}")  # refuse
        score = r["best_validation_macro_f1"]  # its validation score
        if r["status"] == "FAILED":  # failed candidates carry no score
            if score is not None:  # a failed fit with a score would be fabricated
                raise SelectionError(f"{cid}: FAILED candidate must not carry a score")  # refuse
            continue  # excluded from the comparison, but still reported below
        if score is None or not math.isfinite(score) or not 0 <= score <= 1:  # macro-F1 must be a real number in [0, 1]
            raise SelectionError(f"{cid}: invalid validation score {score!r}")  # refuse
        if family != "rf":  # neural candidates must have their kept checkpoint
            checkpoint = r["checkpoint"]  # record written during training
            if (not checkpoint or not isinstance(r["best_epoch"], int)  # need a record and a kept epoch
                    or not Path(checkpoint["path"]).is_file()):  # and the file itself
                raise SelectionError(f"{cid}: best checkpoint is missing")  # SPEC 9: selected checkpoint absent
            if storage.file_sha256(checkpoint["path"]) != checkpoint["sha256"]:  # file must be unchanged since saving
                raise SelectionError(f"{cid}: checkpoint changed after it was saved")  # refuse tampered or partial files
        completed[cid] = score  # eligible for selection
    fold = items[0]["fold"]  # fold number for the rows
    failed = [c for c in order if by_id[c]["status"] == "FAILED"]  # failed candidates, simplest first
    if completed:  # at least one finished candidate
        winner, reason = choose_candidate(completed, order)  # validation-only choice
        if failed:  # say which candidates could not compete
            reason += f"; FAILED and excluded: {', '.join(failed)}"  # explicit, not silent
        family_status = "COMPLETE"  # this fold-family has a selected model
    else:  # every candidate failed
        winner, reason, family_status = None, "all candidates FAILED", "INCOMPLETE"  # no winner (SPEC 9)
    rows = []  # one row per candidate
    for cid in order:  # simplest first
        r = by_id[cid]  # its result
        score = r["best_validation_macro_f1"]  # its score (None if failed)
        if cid == winner:  # the selected candidate
            why = reason  # winning reason
        elif r["status"] == "FAILED":  # failed candidate
            why = f"FAILED: {r.get('error', '')}"  # its failure message
        elif winner is not None and score == completed[winner]:  # same score as the winner
            why = "not selected: exact tie, simpler configuration preferred"  # lost on the tie order
        else:  # lower score
            why = "not selected: lower validation macro-F1"  # lost on score
        rows.append({"fold": fold, "family": family, "candidate_id": cid,  # identify the candidate
                     "status": r["status"], "best_validation_macro_f1": score,  # losing scores are kept too
                     "best_epoch": r["best_epoch"], "selected": cid == winner,  # kept epoch and winner flag
                     "family_status": family_status, "reason": why,  # outcome for the fold-family and why
                     "checkpoint_sha256": (r["checkpoint"] or {}).get("sha256", "")})  # hash of the kept NN checkpoint
    return rows  # three rows


# --- Fit records (REQ-030) ----------------------------------------------------

def _plain(value):  # read-only protocol values -> plain JSON values, for hashing
    if isinstance(value, Mapping):  # mapping (protocol objects are read-only mappings)
        return {k: _plain(v) for k, v in value.items()}  # plain dict
    if isinstance(value, (list, tuple)):  # sequences (protocol lists are tuples)
        return [_plain(v) for v in value]  # plain list
    return value  # numbers, strings, booleans, None


def config_sha256(protocol: Protocol, family: str, candidate_id: str) -> str:
    """Hash of everything that defines this candidate's fit: its architecture and training settings."""
    model = _plain(protocol["models"][family])  # the family's settings
    candidate = [c for c in model.pop("candidates") if c["id"] == candidate_id]  # only this candidate's entry
    if len(candidate) != 1:  # must exist exactly once
        raise SelectionError(f"unknown {family} candidate {candidate_id!r}")  # refuse
    training = _plain(protocol["training"]) if family != "rf" else None  # NN optimizer/epoch settings (RF has none)
    return storage.canonical_digest({"family": family, "model": model,  # canonical JSON hash of the family settings,
                                     "candidate": candidate[0], "training": training})  # the candidate and training settings


def training_run_row(result, *, train_subjects: Sequence[int], validation_subject: int,
                     n_train: int, n_validation: int, seed: int, device: str,
                     fit_seconds: float, protocol: Protocol, synthetic: bool = False) -> dict:
    """One training_runs.csv row for a finished or failed fit (RF or NN)."""
    r = _as_mapping(result)  # uniform access
    if r["status"] not in STATUSES or fit_seconds < 0:  # status must be known, runtime nonnegative (REQ-030)
        raise SelectionError("invalid status or negative fit time")  # refuse
    if len(train_subjects) != 6 or validation_subject in train_subjects:  # six training people, a separate validation person (REQ-024)
        raise SelectionError("need six training subjects and a separate validation subject")  # refuse
    return {"fold": r["fold"], "family": r["family"], "candidate_id": r["candidate_id"],  # the fit key
            "status": r["status"],  # COMPLETE or FAILED
            "train_subjects": ";".join(str(s) for s in train_subjects),  # e.g. "101;102;104;105;106;107"
            "validation_subject": validation_subject, "n_train": n_train, "n_validation": n_validation,  # who and how many windows
            "seed": seed, "device": device,  # reproducibility settings
            "epochs_run": r.get("epochs_run", 1 if r["family"] == "rf" else 0),  # RF counts as one fit
            "best_epoch": r["best_epoch"],  # kept epoch (None for RF or a failure)
            "best_validation_macro_f1": r["best_validation_macro_f1"],  # None for a failure
            "stop_reason": r.get("stop_reason", "single_fit" if r["family"] == "rf" else ""),  # how training ended
            "fit_seconds": fit_seconds,  # wall-clock time
            "config_sha256": config_sha256(protocol, r["family"], r["candidate_id"]),  # what was fitted
            "protocol_sha256": getattr(protocol, "sha256", ""),  # whole-protocol hash
            "checkpoint_sha256": (r["checkpoint"] or {}).get("sha256", ""),  # saved NN checkpoint
            "error": r.get("error", ""),  # failure message
            "scientific_status": "NON-SCIENTIFIC" if synthetic else "primary"}  # synthetic rows are labeled


def expected_keys_for_fold(protocol: Protocol, fold: int) -> list[tuple[int, str, str]]:
    """The nine (fold, family, candidate) keys of one fold: three per family."""
    return [(fold, family, c["id"])  # one key per candidate
            for family in protocol["fit_budget"]["model_families"]  # rf, cnn, lstm
            for c in protocol["models"][family]["candidates"]]  # its three candidates


def fit_key_problems(rows: Sequence[Mapping], expected: Sequence[tuple[int, str, str]]) -> list[str]:
    """Missing, duplicated or unexpected (fold, family, candidate) keys; empty list means complete."""
    keys = [(r["fold"], r["family"], r["candidate_id"]) for r in rows]  # keys present in the log
    problems = [f"duplicate {k}" for k in sorted(set(keys)) if keys.count(k) > 1]  # a fit logged twice
    problems += [f"missing {k}" for k in expected if k not in keys]  # a planned fit with no record (never silent)
    problems += [f"unexpected {k}" for k in sorted(set(keys) - set(expected))]  # a fit outside the plan
    return problems  # empty when the log matches the plan exactly


def _cell(value) -> str:  # one CSV cell
    if value is None:  # missing value
        return ""  # blank cell
    if isinstance(value, float):  # floats
        return repr(value)  # full precision, round-trips exactly
    return str(value)  # everything else as text (True/False for booleans)


def write_log_csv(path: str | Path, columns: Sequence[str], rows: Sequence[Mapping], *,
                  synthetic: bool = False) -> None:
    """Write rows with exactly ``columns``, atomically. Synthetic logs only under ``smoke/``."""
    path = Path(path)  # target file
    if synthetic and storage.SMOKE_DIR_NAME not in path.resolve().parts:  # NON-SCIENTIFIC output must stay apart
        raise SelectionError("synthetic logs must be written under a smoke directory")  # refuse primary paths
    for row in rows:  # every row must match the schema exactly
        if set(row) != set(columns):  # no missing or extra fields
            raise SelectionError(f"row fields {sorted(row)} do not match the schema")  # refuse
    buffer = io.StringIO()  # build the CSV in memory
    writer = csv.writer(buffer, lineterminator="\n")  # Unix line endings
    writer.writerow(columns)  # header
    for row in rows:  # data rows
        writer.writerow([_cell(row[c]) for c in columns])  # in schema order
    text = buffer.getvalue().encode("utf-8")  # bytes to write
    storage.write_bytes_atomic(path, lambda handle: handle.write(text))  # temporary file, then replace


__all__ = ["EPOCH_COLUMNS", "SELECTION_COLUMNS", "TRAINING_RUN_COLUMNS", "CandidateResult",  # public names
           "EpochPolicy", "HistoryDecision", "SelectionError", "choose_candidate",
           "config_sha256", "expected_keys_for_fold", "fit_key_problems", "rf_results",
           "scan_history", "select_family", "train_candidate", "training_run_row",
           "write_log_csv"]
