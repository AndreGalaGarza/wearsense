> **SUPERSEDED 2026-12-08.** G5 was approved verbally by both students for release `066cfe4` (see `results/experiment_log.md`). The GitHub-comment procedure below was not used.

# G5 approval request — launch the 72 primary fits

Release commit: the 12-character ID sent with this request (branch `integration/primary`).

## What is being released
- Protocol `configs/protocol.json` (unchanged) and roster `configs/loso_folds.csv`: 11 classes, subjects 101–108, 8 LOSO folds (6/1/1), seed 42, 3 configurations each for RF, CNN, LSTM = 72 fits.
- Real preflight: PASS, 8,437 eligible of 9,414 candidate windows.
- Runner `wearsense/runner.py` (T25), synthetic 8-fold rehearsal (T23/T25): 72 fits, 24 selections, identical test windows.

## Please look at
1. `wearsense/runner.py`, `tests/test_full_smoke.py` (new shared T23/T25 code, written by Claude Code, not yet reviewed by either student).
2. New since Member 2's T20/T21 review: `training.py` flushes denormal floats to zero (LSTM about 15x faster) and logs each epoch. Neural training stays on 1 CPU thread.
3. T22 interpretations (Member 1 is the PLAN reviewer): with a partial candidate failure, select among completed candidates and name the failed ones; patience reached at epoch 60 is recorded as `patience`. `selection.py` stays a separate module.
4. Interruption rule: a finished fit is never repeated; an interrupted candidate restarts from epoch 1 with the same seed.

## Compute plan
- All 72 fits, **including Member 2's T28 LSTM fits**, run once, one after another, on Member 1's laptop (i7-8665U, CPU only). Nobody else runs primary fits.
- Estimate from random-data timing: about 3 h at 30 epochs per neural fit, about 6 h at the 60-epoch maximum. Actual epoch counts are unknown.
- Member 2 keeps ownership of reviewing T28 outputs and of T29–T32.
- AI use: instructor permits AI-written code the students can explain (reported by Member 1, Dec 8). Report disclosure format is still undecided.

## What your approval means
Post a comment on pull request #1, **from your own GitHub account**, whose first line is exactly:

    G5 APPROVE <release commit ID>

By posting it you state that:
- you have reviewed the preflight, roster, code, estimate and plan above and approve freezing and launching;
- **Member 1:** also that you accept T22 as reviewed, and your earlier data-stage reviews (G1, G2) are done;
- **Member 2:** also that you agree to T28 running on Member 1's laptop and accept the denormal-flush change.

If you do not agree with any line, do not post it; post `G5 HOLD <release commit ID>` with the reason.
Training starts automatically within about 2 minutes of the second approval.
