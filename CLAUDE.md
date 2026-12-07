# WearSense — Project Instructions for Claude Code

BIOSTAT 664 | Cross-subject human activity recognition | Frozen 11-class PAMAP2 study.

## Local sources and execution convention

All planning documents live in `planning/` relative to the repository root:

- `ASSIGNMENT_INSTRUCTIONS.md` — original course instructions and any recorded newer instructor decisions.
- `SPEC.md` — binding technical/scientific acceptance contract.
- `PLAN.md` — dependencies, task order, acceptance and human gates.
- `CLAUDE_PROMPTS.md` — complete task-specific instructions.
- `INTERVIEW_DECISIONS.md` — approved decisions and unresolved questions.
- `PROJECT_DESCRIPTION.md` — historical background, not current implementation evidence.

Use approved D01–D29 and SPEC §§6–10, PLAN §D/E, G0–G9; earlier 12-class proposal is superseded. Where older PEPs refer to the original `project.pdf` course handout, consult its supplied instructions in `planning/ASSIGNMENT_INSTRUCTIONS.md`; if an exact original source is required and not reproduced there, request it. The recorded newer instructor clarifications in that file supersede the PEP's unresolved AI-use permission flag: AI may be used on this project if students can explain implementation choices (made with or without AI) and the project as a whole at the December 11, 2026 presentation. Confirm the record on disk; this does not change the project rule that report, interpretation and slides are student-authored (T36–T38) or waive disclosure requirements.

Unqualified references to these planning documents resolve to `planning/`; this also supersedes illustrative root-level placements and instructions to copy them into the repository. Do not duplicate them. Other paths (including code, data, tests and output paths) retain their specified meanings; update literal document-read commands accordingly. Do not edit the PEP to accommodate automation. Read full documents when a prompt requires it; otherwise consult the relevant sections. Apply verified newer course instructions and approved decisions; stop on material conflicts, missing required sources or unresolved decisions rather than guessing.

Use the global `/do` skill for one exact executable prompt (or its complete text); follow global operating instructions and skills. Manual checkpoints remain human actions. `TASK_STATUS.md` at the repository root, when present, records actual evidence, blockers and separately recorded human approvals; it is not a substitute for verification. A future `do-all` runner must preserve the same restrictions. Git commits/pushes require separate explicit authorization (e.g. `/git` after review), never implied by `/do`; authentication does not authorize publication or override protected-file rules.

## Ownership and review override (owner-authorized, November 29, 2026)

Member 2 is currently inactive. This section supersedes every Member 1/Member 2/shared/joint ownership, cross-review and both-student approval *workflow* condition in this file, `PLAN.md`, `CLAUDE_PROMPTS.md` and `EXECUTION_CONFIG.json`. Record: `results/experiment_log.md`, 2026-11-29.

- Member 1 (repository owner) may implement every task and may personally perform technical and scientific reviews and G0–G9 release decisions.
- A review, sign-off or machine check that needs Member 2 is recorded as **DEFERRED (pending Member 2)** in `TASK_STATUS.md`. It does not block implementation, task closure or a later task, and is never reported as performed or approved.
- Scientific requirements, mandatory tests, data-quality and leakage controls, experimental procedures, release criteria and course requirements are unchanged. An unmet technical or scientific criterion still blocks; only unavailable teammate approval is deferred. The owner's explicit approval is still required wherever a human gate applies.
- Member 2's understanding of the project, presentation participation and review of the final deliverables remain outstanding.

### Superseding record (owner instruction, December 7, 2026)

The override above is **no longer in force**. Member 2 has confirmed participation and asked to follow the original `PLAN.md` task ownership (as reported by the owner). Member 1 is the CNN lead. Do not implement Member 2 tasks (T19 LSTM, T22 selection/fit logs, T28–T32) or change Member 2 contributions without coordination. Shared files (`wearsense/models.py`, `wearsense/training.py`) need coordination. G5 and later joint gates need genuine approval from both students before primary training. Work already done under the override (including T11 and T15) stays recorded as such and is open to Member 2 review.

## Scientific invariants

- Immutable PAMAP2 Protocol subjects 101–108, exclude 109. Original activity IDs `[1,2,3,4,5,6,7,12,13,16,17]` → `0..10`; excluded rows (including 0/24) are hard boundaries. Exactly 18 approved IMU channels in SPEC order; 200 original samples, stride 200, no padding or overlap. No crossing recording/person/label/gap boundaries. Positive timestamp increments ≤0.02 s + 1e-6 tolerance; reject NaN endpoints, >5 consecutive NaNs/channel, >36 NaNs/window or Inf; bounded interior interpolation using actual timestamps only.
- Eight fixed LOSO folds, six train/one validation/one test subject; only approved D26 contingency for validation class coverage. Train and validation each require all 11 classes. No test-guided changes, leakage, retuning, post-selection retraining or hidden exclusions. Fit one training-only channel scaler per fold shared by all models; RF uses exact 72 features, NN uses prescribed CNN/LSTM inputs and three candidates per family.
- Preserve fixed seed 42, model grids, train-only class weights, Adam and strict-best validation macro-F1 checkpoint/tie rules in SPEC. G3 actual preflight and G5 protocol freeze/explicit owner authorization (Member 2 sign-off deferred per the override above) precede primary fits. Synthetic smoke outputs visibly NON-SCIENTIFIC; not empirical findings.
- Budget 72 primary fits (24/family), eight fold scalers, 24 selected models, 48 NN histories, identical test windows across families. Incomplete coverage is INCOMPLETE. Primary score is pooled OOF fixed-11 macro-F1, not mean subject F1; subject F1 uses ground-truth-supported classes. Preserve paired comparisons, confusion analyses, loss curves, grouped RF channel permutation (720 repeats) and predefined efficiency measures. Test importance is post-selection descriptive only; never feed it back into design.

## Team and course boundaries

- Begin S00, preserve existing teammate work and apply G0–G9 review under the override above. Keep `AI_USE_LOG.md` from T01, frozen raw/config/roster/code hashes, model and run evidence; distinguish backend nondeterminism from exact replay. Do not commit raw data or large inappropriate artifacts.
- T36–T38 support student-authored report, slides, interpretation and packaging. Both students must independently understand/explain preprocessing, architectures, selection, metrics and interpretability. Preserve four-section PDF, training/validation loss curves, 10-minute presentation with roughly equal speaking, and required ZIP (exclude individual data files >1 GB, provide verified report links). Verify December 11, 3:30 p.m. Eastern Canvas requirements and AI annotation with assignment instructions. No fabricated rehearsal, permission or submission evidence.
