# Handoff to Member 1 (CNN, training loop) — 2026-12-08

Prepared by Member 2 with Claude Code. Nothing here is Member 1 approved.
No primary model has been fitted and the protocol is not frozen.

## Get the code

Branch `member2/lstm` (contains `member1/cnn` at `d7a17f3` plus the commits below). Open as PR #1 into `member1/cnn`.

```bash
git fetch origin && git switch member2/lstm
# setup: see README (Python 3.11, requirements.txt, PAMAP2 under data/)
python -m wearsense preflight      # expect PASS, 8437 of 9414 windows
python -m pytest -q                # last full run with real data: 518 passed, 1 skipped (after T19)
```

The full suite has not been rerun with real data since T22 and `tests/test_lstm_training.py` added 36 tests. Member 2 runs everything in a Linux container (`wearsense-dev:py3.11.18`, the same pinned wheels; Intel Mac has no `torch 2.15.0+cpu` wheel). The container runs as root, so `tests/test_inventory.py:83` always skips there.

| Commit | Content |
|---|---|
| `65b1bf8` | T19 LSTM (LSTM section of `models.py`, `tests/test_lstm.py`) |
| `6f0df05` | T22 epoch selection, three-way selection, fit logs (`selection.py`, `tests/test_selection.py`) |
| `99d89cf` | Member 2 environment, data check, T19 review, T22 evidence (log) |
| `a0ed9ec` | Member 2 review of T11–T17; G3 and G4 PASS (log) |
| `5e475f4` | T20/T21 Member 2 review PASS; LSTM integration tests (`tests/test_lstm_training.py`) |

## Your tasks and where they go

- **T22 review**: yours per PLAN (Member 2 + Member 1).
- **T24** (yours with Member 2): `results/manifest.json` assembly, runner wiring and rerun/version rules remain (your handoff).
- **T27**: 24 primary CNN fits, after T25 and G5.
- **T33** lead (efficiency), with Member 2.
- Shared with Member 2: T23, T25, T26, T29, T34–T38.
- Member 2 keeps T28 (LSTM fits), T29 lead and T30–T32.
- Shared files: I added only the LSTM section of `models.py` (CNN section unchanged). `training.py`, `storage.py`, `rf.py`, `configs/` and `planning/` are unchanged by me. Please tell me before editing `selection.py` or my test files.

## Interfaces to call

```python
# models.py
make_lstm(candidate_id, protocol) -> SensorLSTM      # "LSTM-1".."LSTM-3"; input float32 [B,200,18], raw logits [B,11]
                                                     # call seed_everything(42) first, as for make_cnn

# selection.py
train_candidate(model, train_loader, val_loader, optimizer, weights, protocol,
                fold=, family=, candidate_id=, save_checkpoint=callable(model, epoch) -> record)
    -> CandidateResult   # .status .best_epoch .best_validation_macro_f1 .epochs_run .stop_reason
                         # .fit_seconds .checkpoint .epoch_rows .error
    # calls your run_epoch; strict > improvement, earliest best kept, patience 10, cap 60;
    # checkpoint only on strict improvement; restores best weights; TrainingError -> FAILED, no score
choose_candidate(scores, order) -> (winner, reason)          # exact ties -> simplest in order
rf_results(fold, rf_records) -> list[dict]                   # rf.fit_and_select records -> common form
select_family(results, family, protocol) -> list[dict]       # selection.csv rows for one fold and family
training_run_row(result, train_subjects=, validation_subject=, n_train=, n_validation=,
                 seed=, device=, fit_seconds=, protocol=, synthetic=False) -> dict
config_sha256(protocol, family, candidate_id) -> str
expected_keys_for_fold(protocol, fold) -> list[(fold, family, candidate_id)]   # 9 per fold
fit_key_problems(rows, expected) -> list[str]                # empty means complete
write_log_csv(path, columns, rows, synthetic=False)          # exact schema; synthetic only under smoke/
scan_history(scores, patience, max_epochs) -> HistoryDecision   # audits and tests
TRAINING_RUN_COLUMNS, SELECTION_COLUMNS
SelectionError   # bad inputs to selection (missing, duplicate or unknown candidates, changed checkpoints)
```

Typical fold use: per candidate `seed_everything(42)` → `make_cnn`/`make_lstm` → loaders → `train_candidate` → after three candidates `select_family` → `training_run_row` per fit → `write_log_csv`.
Selection rules (unchanged from your handoff): strict `>` improvement, earliest best epoch, patience 10, max 60, config ties in `protocol["selection"]["config_tie_order"]`, no refit.

## Integration requirements

1. Train every NN candidate through `train_candidate`; no separate epoch loop in the runner. Pass a `save_checkpoint` wrapper of `storage.save_checkpoint`.
2. `train_candidate` restores the best weights from an in-memory copy (verified identical to the saved checkpoint). Before test inference (T25), reload the selected checkpoint from disk with `storage.load_checkpoint`.
3. Before G6, check `training_runs.csv` with `fit_key_problems` against `storage.expected_fit_keys(protocol)`.
4. Run preflight again before the freeze: `results/preflight_manifest.json` code hashes do not yet include `selection.py` or the new tests.

## Please review

- **T22** (yours per PLAN): `wearsense/selection.py`, `tests/test_selection.py`. Two interpretations need your view: on a partial candidate failure, selection uses the completed candidates and names the FAILED ones in the reason (SPEC §9 states only the all-failed case: fold-family INCOMPLETE); patience reached exactly at epoch 60 is recorded as `patience`.
- Whether `selection.py` should move into `training.py`. I kept it separate so your file stays untouched.
- The LSTM section I added to `models.py` (shared file) and `tests/test_lstm_training.py` (your shared-loop checks rerun with the real LSTM, LSTM repeatability, LSTM in the SPEC 10.3 item 4 real-batch check).
- T19 was approved by me as owner without your cross-review, by my choice. Review it if you want PLAN's usual cross-check.
- My recorded decisions (experiment log, 2026-12-08): T11–T17 approved, **G3 PASS**, **G4 PASS**, **T20/T21 PASS**, and your 1-CPU-thread convention accepted. The earlier CONDITIONAL G4 sequencing for T19/T22 is therefore cleared.

## Decisions we need together

- **Which machine runs the 72 fits.** The freeze snapshot records Python, machine and package versions. Runs split across machines must be planned and disclosed.
- Who writes T23 and T25 (both shared).
- G5: both of us approve before `write_freeze`; then primary training.

## Open

T22 review and the `selection.py` placement (yours). T24 provenance validation (mine, still to do). T24 remaining parts as above. T23 and T25 no longer wait on T19/T22 code, but T22 is not accepted until your review. G5 needs both of us. AI attribution and disclosure rules: to confirm with the instructor.
