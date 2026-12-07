# Handoff to Member 2 (LSTM, selection) — 2026-12-07

Prepared by Member 1 with Claude Code. Nothing here is Member 2 approved.
No primary model has been fitted and the protocol is not frozen.

## Get the code

Branch `member1/cnn` (contains `main` at `b2356b7` plus the commits below). Work on your own branch from it:

```bash
git clone https://github.com/AndreGalaGarza/wearsense.git && cd wearsense
git switch member1/cnn && git switch -c member2/lstm
# setup: see README (Python 3.11, requirements.txt, PAMAP2 under data/)
python -m wearsense preflight      # expect PASS, 8437 of 9414 windows
python -m pytest -q                # 506 tests; 10 to 25 minutes on a 2-core laptop
```

| Commit | Content |
|---|---|
| `2bd2001` | Restored ownership recorded (CLAUDE.md, experiment log) |
| `cd50298` | T18 CNN |
| `5ecf83a`, `860cc27` | T20 (my part), T21 shared loop, single-thread determinism |
| `dc5de4b`, `4b0fbff` | T24 independent parts; scaler source hashes |

## Your tasks and where they go

- **T19**: `make_lstm(candidate_id, protocol) -> nn.Module` in the LSTM section of `wearsense/models.py`; `tests/test_lstm.py`. Input float32 `[B,200,18]`, raw logits `[B,11]`.
- **T22**: epoch stopping, strict-best checkpoint, three-way selection, `training_runs.csv` / `selection.csv`. Append a clearly marked section to `wearsense/training.py` or add `wearsense/selection.py`.
- Also yours per PLAN: T28–T32, and T29 lead.
- Shared files (`models.py`, `training.py`): please do not edit my sections without telling me.

## Interfaces to call

```python
# models.py
model_inputs(signals[N,200,18], "cnn"|"lstm") -> float32 tensor   # cnn [N,18,200], lstm [N,200,18]
make_cnn(candidate_id, protocol)                                  # "CNN-1".."CNN-3"

# training.py
class_weights(train_labels) -> float32[11]          # six training subjects only
seed_everything(42) -> dict                         # call BEFORE constructing each model; record the dict
make_loader(inputs, labels, protocol, train=bool, seed=42) -> DataLoader
make_optimizer(model, protocol) -> Adam
run_epoch(epoch, model, train_loader, val_loader, optimizer, weights, protocol) -> EpochRecord
    # .epoch .train_loss .validation_loss .validation_macro_f1 .seconds ; epoch is 1..60
evaluate(model, loader, weights) -> Evaluation(.loss, .macro_f1, .predictions)
predict(model, inputs, batch_size=64) -> int array
EPOCH_COLUMNS   # you fill checkpoint_saved and stop_reason
TrainingError   # nonfinite loss/logits/gradient: record the candidate as FAILED

# storage.py
save_checkpoint(path, model, family=, candidate_id=, fold=, epoch=, seed=, scaler_sha256=, synthetic=False) -> record
load_checkpoint(path, make_model(candidate_id), fold, scaler_sha256) -> (model, record)
FitLedger(directory, run_id).record(key, "INCOMPLETE"|"COMPLETE"|"FAILED", artifacts=(), **fields)
FitLedger(...).is_complete(key) ; expected_fit_keys(protocol)      # key = (fold, family, candidate_id), 72 total
build_snapshot(repo_root, data_root, subjects) ; snapshot_mismatches(a, b) ; write_freeze(...)

# data side (T01-T17)
preflight.run_preflight(data_root, out, protocol_path) -> (cohort, folds, manifest)
normalization.fit_normalizer / apply_normalizer / load_normalizer(scaler_path(dir, fold), fold)
rf.fit_and_select(x_train, y_train, x_val, y_val, protocol) -> (model, records, winner, reason)
evaluation.macro_f1 / per_class / subject_scores / confusion_matrix
synthetic.write_cohort(smoke_dir, protocol)         # NON-SCIENTIFIC fixtures
```

Typical fold use: windows by role → `fit_normalizer(train)` → `apply_normalizer` → `model_inputs` → loaders.
T22 selection rules: strict `>` improvement, earliest best epoch, patience 10, max 60, config ties in `protocol["selection"]["config_tie_order"]`, no refit.

## Integration requirements

1. Use the shared loop; no separate LSTM training or preprocessing code.
2. `tests/test_training.py` uses a stand-in for the LSTM layout. Rerun it with the real LSTM, and add the LSTM to the real-batch loss/gradient test (SPEC 10.3 item 4, done for CNN only).
3. Check LSTM repeatability (`tests/test_loss_seed.py` pattern). Determinism is verified for the CNN only.

## Please review

- **T20 statistics** (class weights) — yours to check per PLAN.
- Seeding point: `seed_everything(42)` before each candidate's construction.
- Neural training uses **1 CPU thread**: 2 threads gave non-identical seeded CNN runs.
- Work done while you were recorded inactive, on tasks PLAN gives to you or shares: **T11** (fold roster), **T14**, **T15** (metrics), **T16**, **T17**. It is AI-assisted, tested, and not reviewed by you. Keep, change or replace by agreement.
- T21 cross-review and T24 provenance validation.

## Decisions we need together

- **Which machine runs the 72 fits.** The freeze snapshot records Python, machine and package versions. Runs split across machines must be planned and disclosed.
- Who writes T23 and T25 (both shared).
- G5: both of us approve before `write_freeze`; then primary training.

## Open

T19, T22 (yours). T20/T21 final acceptance needs T19. T23, T25 blocked on T19+T22. T24 is partial: `results/manifest.json` assembly, runner wiring and rerun/version rules remain.
