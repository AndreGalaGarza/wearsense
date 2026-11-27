# CLAUDE_PROMPTS.md — WearSense sequential Claude Code implementation prompts

**Project:** BIOSTAT 664 — WearSense: Cross-Subject Human Activity Recognition Using Deep Learning  
**Source baseline:** `PLAN.md` (November 20, 2026); `SPEC.md` (November 20, 2026); `INTERVIEW_DECISIONS.md`; `PROJECT_DESCRIPTION.md`.  
**Purpose:** Copy **one prompt block at a time** into Claude Code. Approve and record completion before sending the next; do not batch these prompts into one coding request.  
**Status:** Implementation instructions, **not** assertions that any task, dataset quality gate, model, test, or deliverable is complete.  
**Official course submission:** Friday, **December 11, 2026, 3:30 p.m. Eastern Time**, via Canvas. The suggested intermediate dates in `PLAN.md` are not official deadlines. `project.pdf` is an instructor assignment handout, **not a point-by-point scoring rubric**; if a newer scoring rubric exists, inspect it and apply it, otherwise mark rubric-specific criteria **TO CONFIRM WITH INSTRUCTOR**.

## Governing rules for using this document

`SPEC.md` is the binding technical contract for the 11-class, 18-channel, eight-subject PAMAP2 experiment; `PLAN.md` governs task order; `INTERVIEW_DECISIONS.md` holds owner-approved decisions; newer instructor directions override all course-policy assumptions. The earlier 12-class proposal is superseded. No test score, dataset count, fit, approval, or permission may be reported as observed without evidence.

Before adopting Claude Code work in a graded submission, **TO CONFIRM WITH INSTRUCTOR**: whether the requested AI coding assistance is permitted, what restrictions apply to submitted code, and how AI assistance should be cited/annotated. Keep `AI_USE_LOG.md` from T01. The scientific report, interpretations, and presentation are **student-authored and independently verified**; prompts T36–T38 default to auditing and packaging student work, not ghostwriting graded prose or slides. No agent may claim Canvas submission or a human rehearsal/approval occurred.

The expected fixed primary study is 101–108 (109 excluded), original class IDs `[1,2,3,4,5,6,7,12,13,16,17]` encoded `0..10`, 18 selected IMU channels, deterministic 200-sample windows/stride 200, timestamp-gap 0.02 s with 1e-6 comparison tolerance, strict bounded window-local interpolation, frozen 6/1/1 LOSO assignments, fold-training-only normalization, RF/CNN/LSTM grids, and **72 planned fits**. Student G3/G5 approval is required before primary fits. Synthetic examples belong only in visibly **NON-SCIENTIFIC** `results/smoke/` and never count as empirical outcomes.

**Operating convention:** Each prompt provides its own before/after checklist. Pause at each completed task for human approval; `G0`–`G9` are explicit student release decisions, never automated assertions. Review teammate-owned files before editing, use planned file names only if applicable to the inspected repository, and never overwrite completed or frozen material. Store command output, changes, hashes, and human review status in the project log.

## Ordered index of copyable prompts

| Order | Prompt | PLAN.md mapping | Human review / purpose |
|---:|---|---|---|
| 0 | [S00 — Initial Claude Code setup](#s00--initial-claude-code-setup) | Precedes T01 | Repository-only inspection; approve next task |
| 1 | [T01 — Establish compatible environment, repository hygiene, and AI-use record](#t01--establish-compatible-environment-repository-hygiene-and-ai-use-record) | **T01** | G0 — approve before continuing |
| 2 | [T02 — Encode and validate the single immutable protocol configuration](#t02--encode-and-validate-the-single-immutable-protocol-configuration) | **T02** | G1 — approve before continuing |
| 3 | [T03 — Build thin CLI, status and synthetic-fixture scaffolding](#t03--build-thin-cli-status-and-synthetic-fixture-scaffolding) | **T03** | G1 — approve before continuing |
| 4 | [T04 — Inventory and hash the immutable original Protocol files](#t04--inventory-and-hash-the-immutable-original-protocol-files) | **T04** | G1 — approve before continuing |
| 5 | [T05 — Parse schema, 18 channels, and 11-class labels](#t05--parse-schema-18-channels-and-11-class-labels) | **T05** | G1 — approve before continuing |
| 6 | [T06 — Detect timestamp, label, and recording segmentation boundaries](#t06--detect-timestamp-label-and-recording-segmentation-boundaries) | **T06** | G2 — approve before continuing |
| 7 | [T07 — Construct canonical nonoverlapping 200-sample windows](#t07--construct-canonical-nonoverlapping-200-sample-windows) | **T07** | G2 — approve before continuing |
| 8 | [T08 — Implement nonfinite/missingness eligibility and reason codes](#t08--implement-nonfinitemissingness-eligibility-and-reason-codes) | **T08** | G2 — approve before continuing |
| 9 | [T09 — Fill eligible internal gaps with timestamp-aware linear interpolation](#t09--fill-eligible-internal-gaps-with-timestamp-aware-linear-interpolation) | **T09** | G2 — approve before continuing |
| 10 | [T10 — Reconcile the actual source-to-clean audit and save waveforms](#t10--reconcile-the-actual-source-to-clean-audit-and-save-waveforms) | **T10** | G2 — approve before continuing |
| 11 | [T11 — Resolve the fixed LOSO roster and D26 validation contingency](#t11--resolve-the-fixed-loso-roster-and-d26-validation-contingency) | **T11** | G3 — approve before continuing |
| 12 | [T12 — Complete actual-data preflight and independent data-quality gate](#t12--complete-actual-data-preflight-and-independent-data-quality-gate) | **T12** | G3 — approve before continuing |
| 13 | [T13 — Implement one training-only fold normalizer](#t13--implement-one-training-only-fold-normalizer) | **T13** | G4 — approve before continuing |
| 14 | [T14 — Extract the exact ordered 72-feature RF representation](#t14--extract-the-exact-ordered-72-feature-rf-representation) | **T14** | G4 — approve before continuing |
| 15 | [T15 — Implement fixed-label scoring and supported-class scoring primitives](#t15--implement-fixed-label-scoring-and-supported-class-scoring-primitives) | **T15** | G4 — approve before continuing |
| 16 | [T16 — Implement RF candidate fitting and validation-only selection](#t16--implement-rf-candidate-fitting-and-validation-only-selection) | **T16** | G4 — approve before continuing |
| 17 | [T17 — Demonstrate the earliest synthetic RF end-to-end vertical slice](#t17--demonstrate-the-earliest-synthetic-rf-end-to-end-vertical-slice) | **T17** | G4 — approve before continuing |
| 18 | [T18 — Implement and verify the three exact 1D CNN architectures](#t18--implement-and-verify-the-three-exact-1d-cnn-architectures) | **T18** | G5 — approve before continuing |
| 19 | [T19 — Implement and verify the three exact standalone LSTM architectures](#t19--implement-and-verify-the-three-exact-standalone-lstm-architectures) | **T19** | G5 — approve before continuing |
| 20 | [T20 — Implement training-only class weights and candidate seeding](#t20--implement-training-only-class-weights-and-candidate-seeding) | **T20** | G5 — approve before continuing |
| 21 | [T21 — Implement the shared NN train/evaluate epoch machinery](#t21--implement-the-shared-nn-trainevaluate-epoch-machinery) | **T21** | G5 — approve before continuing |
| 22 | [T22 — Implement strict-best checkpointing, three-way selection, and fit logs](#t22--implement-strict-best-checkpointing-three-way-selection-and-fit-logs) | **T22** | G5 — approve before continuing |
| 23 | [T23 — Run a CPU-only synthetic three-model end-to-end smoke](#t23--run-a-cpu-only-synthetic-three-model-end-to-end-smoke) | **T23** | G5 — approve before continuing |
| 24 | [T24 — Implement robust model serialization, manifests, freeze, and correction rules](#t24--implement-robust-model-serialization-manifests-freeze-and-correction-rules) | **T24** | G5 — approve before continuing |
| 25 | [T25 — Wire the primary runner, final pre-test gate, and OOF writers](#t25--wire-the-primary-runner-final-pre-test-gate-and-oof-writers) | **T25** | G5 — approve before continuing |
| 26 | [T26 — Execute and verify all eight RF primary folds](#t26--execute-and-verify-all-eight-rf-primary-folds) | **T26** | G6 — approve before continuing |
| 27 | [T27 — Execute and verify all eight CNN primary folds](#t27--execute-and-verify-all-eight-cnn-primary-folds) | **T27** | G6 — approve before continuing |
| 28 | [T28 — Execute and verify all eight LSTM primary folds](#t28--execute-and-verify-all-eight-lstm-primary-folds) | **T28** | G6 — approve before continuing |
| 29 | [T29 — Audit 72 fits, OOF completeness, selected artifacts, and run status](#t29--audit-72-fits-oof-completeness-selected-artifacts-and-run-status) | **T29** | G6 — approve before continuing |
| 30 | [T30 — Recompute pooled, subject, class and confusion metrics from OOF](#t30--recompute-pooled-subject-class-and-confusion-metrics-from-oof) | **T30** | G7 — approve before continuing |
| 31 | [T31 — Derive paired participant comparisons and top activity-pair confusions](#t31--derive-paired-participant-comparisons-and-top-activity-pair-confusions) | **T31** | G7 — approve before continuing |
| 32 | [T32 — Compute five-repeat grouped RF sensor-channel permutation importance](#t32--compute-five-repeat-grouped-rf-sensor-channel-permutation-importance) | **T32** | G7 — approve before continuing |
| 33 | [T33 — Record and summarize predefined training, inference and model-size costs](#t33--record-and-summarize-predefined-training-inference-and-model-size-costs) | **T33** | G7 — approve before continuing |
| 34 | [T34 — Render only traceable report-ready plots and tables](#t34--render-only-traceable-report-ready-plots-and-tables) | **T34** | G7 — approve before continuing |
| 35 | [T35 — Reproduce, regression-test and document the complete workflow in a clean environment](#t35--reproduce-regression-test-and-document-the-complete-workflow-in-a-clean-environment) | **T35** | G8 — approve before continuing |
| 36 | [T36 — Prepare and scientifically review the four-section PDF report](#t36--prepare-and-scientifically-review-the-four-section-pdf-report) | **T36** | G9 — approve before continuing |
| 37 | [T37 — Prepare, rehearse, and cross-review the 10-minute group presentation](#t37--prepare-rehearse-and-cross-review-the-10-minute-group-presentation) | **T37** | G9 — approve before continuing |
| 38 | [T38 — Final package, AI-use compliance and submission-readiness audit](#t38--final-package-ai-use-compliance-and-submission-readiness-audit) | **T38** | G9 — approve before continuing |
| 39 | [V01 — Full-pipeline integration review](#v01--full-pipeline-integration-review) | T17, T23, T25, T29 (verification, not new task) | G5/G6 |
| 40 | [V02 — End-to-end and negative-path verification](#v02--end-to-end-and-negative-path-verification) | T12, T23–T25, T35 (verification, not new task) | G8 |
| 41 | [V03 — Independent scientific and statistical audit](#v03--independent-scientific-and-statistical-audit) | T10–T15, T29–T33 (verification, not new task) | G7/G8 |
| 42 | [V04 — Clean reproduction and documentation inspection](#v04--clean-reproduction-and-documentation-inspection) | T01–T03, T24–T25, T35 (verification, not new task) | G8 |
| 43 | [V05 — Demonstration-output and submission-artifact inspection](#v05--demonstration-output-and-submission-artifact-inspection) | T30–T38 (verification, not new task) | G9 |
| 44 | [V06 — Final project verification and requirement-coverage verdict](#v06--final-project-verification-and-requirement-coverage-verdict) | T01–T38 / REQ-001–045 (verification, not new task) | G9 |
| As needed | [R01 — Recovery and revision](#r01--recovery-and-revision) | Any blocked/failing task | Re-review affected gate |

## Section 1 — Initial Claude Code setup

### S00 — Initial Claude Code setup

```text
You are beginning the WearSense software-engineering workflow. This prompt is INSPECTION AND PLANNING ONLY; do not implement T01 or later tasks yet.

1. Inspect the repository root, branch/worktree status, staged and unstaged changes, file tree, tests, packages, existing source/data/results, and any teammate-owned or completed work. Do not treat an absent module as proof the repository is empty. Read CLAUDE.md if it exists, plus SPEC.md, PLAN.md, INTERVIEW_DECISIONS.md, and relevant PROJECT_DESCRIPTION.md sections. Prefer newer instructor decisions over older proposal text. Check whether the data are actually present; never invent or download them without approval.
2. Identify established conventions, Python environment and dependencies, import/package paths, CLI/tests, scientific constants, protected raw/generated files, active task ownership, and gaps relative to the next uncompleted PLAN.md task. Note any mismatch rather than silently resolving it.
3. Confirm the next eligible task ID, its SPEC requirement IDs, dependencies, expected outputs/tests, owner/reviewer, and applicable G0–G9 review gate. Report why earlier tasks are complete or still blocking based on actual evidence. Do not automatically mark tasks as done.
4. Propose *only necessary* repository setup for that next task, preserving existing work. If CLAUDE.md would help, propose a short, reviewable CLAUDE.md or diff that captures authority order, 11-class study rules, one-task-at-a-time scope, protected paths, test/log commands, teammate ownership, human sign-offs, and the no-test-guided-change policy. Do NOT create/edit CLAUDE.md until I explicitly approve.
5. Flag the unresolved instructor AI-use permission and disclosure requirements as TO CONFIRM WITH INSTRUCTOR; do not assume agent-authored submission materials are allowed. No report, slides, modeling, data preprocessing or unrelated features now.

Reply with: repository findings; relevant files and detected worktree changes; dependency/convention inventory; next task and its preconditions; a minimal proposed change plan; CLAUDE.md recommendation/diff if warranted; tests that should later validate the task; unresolved questions/blockers; and a clear REQUEST FOR HUMAN APPROVAL. No modifications, commits, model fitting, or next-task execution.
```

## Section 2 — Implementation prompts for every PLAN.md task

Each block is standalone. Its task-specific scope/acceptance derives from the same-numbered task in `PLAN.md` §D. `SPEC.md` §7 (REQ IDs), §§6–10 (scientific details/tests), and `PLAN.md` §E (G gates) remain authoritative when the prompt is pasted into Claude Code. The task's named paths are established *planned* locations, not authorization to overwrite an existing repository convention without inspection.

### T01 — Establish compatible environment, repository hygiene, and AI-use record

```text
TASK T01 — Establish compatible environment, repository hygiene, and AI-use record
Authoritative references: SPEC.md (REQ-038, REQ-039, REQ-044.); PLAN.md §D T01 and §E; INTERVIEW_DECISIONS.md where relevant. Use the finalized 11-class contract, not the superseded proposal.

1. OBJECTIVE / SCIENTIFIC PURPOSE
Make local Python/WSL execution and source governance dependable before editing analysis code. The deliverable must be an independently verifiable contribution to the cross-subject comparison, not an overall project rewrite.

2. REQUIREMENT TRACEABILITY
REQ-038, REQ-039, REQ-044. Locate each cited requirement's acceptance statement in SPEC.md §7 and confirm the expected evidence before editing.

3. PRECONDITIONS / OWNERSHIP
None. **Owner:** Member 1, reviewed by Member 2. Verify predecessor outputs and their student reviews; do not begin if an applicable hard gate is blocked. Inspect current files before changing the planned paths.

4. EXACT IMPLEMENTATION
Confirm actual Python 3.10 compatibility; replace any incompatible audit-only pins with **one tested, fully pinned** `requirements.txt` containing PyTorch, NumPy, pandas, scikit-learn, joblib, Matplotlib, pytest; document CPU/CUDA install variant, `pip freeze`, `.gitignore` for raw/generated data, and initialize `AI_USE_LOG.md`/experiment decision log. Resolve AI-assistance permission with instructor before using agent-authored material in grading.

5. CODE CHANGES / SAVED OUTPUTS
`requirements.txt`, `.gitignore`, initial `README.md`, `AI_USE_LOG.md`, environment record. Use these PLAN.md paths if consistent with the inspected repository; otherwise identify existing equivalents and explain the minimal mapping. Preserve stable schemas, hashes and metadata as applicable.

6. AUTOMATED TESTS TO ADD AND RUN
Clean virtualenv package imports; `python -m pytest --version`; `torch` forward/backward scalar test; verify actual pinned versions, not guessed ones. Write or extend focused pytest checks with independent reference values; run the relevant regression tests. Include failure-path/edge-case fixtures and a smoke command when the task has an executable interface.

7. INDEPENDENT SCIENTIFIC / STATISTICAL CHECK
Validate that the numerical/PyTorch/scikit-learn stack imports and computes gradients in the actual documented interpreter; distinguish environment readiness from any scientific pipeline result. Check that raw inputs and generated artifacts are ignored rather than mutated. The AI-policy question is a human gate, not a command-line assertion.

8. EXPLICIT ACCEPTANCE CRITERIA
A second team member can recreate the environment from documented commands; open policy questions have owners/status. **Effort:** Medium. **Risk:** PyTorch build/version mismatch; **gate G0**. Additionally: Report the exact interpreter, resolved pins, tested import/backward output and permission status; environment replication remains a human check. Never substitute a target predictive score or a synthetic result for these objective criteria.

9. CONSTRAINTS / OUT OF SCOPE
Do not imply Claude Code use is permitted for graded submitted work without instructor confirmation; record TO CONFIRM WITH INSTRUCTOR. Do not change data/model settings. Maintain the raw-data read-only rule, no participant/test leakage, no opportunistic extra model fits, and no unapproved change to frozen scientific constants. If implementation conflicts with SPEC.md, stop and present the precise contradiction.

10. REQUIRED WORKFLOW BEFORE AND AFTER CHANGES
Before changes: inspect relevant existing code, tests, git/worktree state and SPEC.md/PLAN.md; confirm dependencies and acceptance criteria; prefer the smallest maintainable change; preserve teammate-owned or completed components. If a proposed implementation contradicts SPEC.md, STOP, describe the conflict, and request a reviewed decision instead of silently changing requirements. Do not add unrelated features or unnecessary dependencies.
After changes: add focused tests; run them and relevant regressions, edge cases, and a smoke test when applicable; report exact executed commands with pass/fail output and distinguish UNEXECUTED from PASSED. Do not claim any unrun test passed. Summarize files modified, assumptions, limitations, follow-up documentation, reproducibility evidence and hash/paths. Do not modify unrelated code, auto-commit, or start the next task.

11. REQUIRED COMPLETION REPORT AND STOP
Provide (a) task ID/status, (b) files changed, (c) exact test/smoke commands and their observed results, (d) independent scientific check and numerical evidence, (e) produced outputs and provenance/hashes, (f) assumptions, exceptions, unexecuted tests and blockers, (g) docs/AI-use log changes required, (h) next task ID as a recommendation only. Human checkpoint: G0; record PASS / BLOCKED / CONDITIONAL, reviewer and checked artifact hashes. CONDITIONAL never overrides a P0 blocker. STOP and wait for student approval; do not begin the next task.
```

### T02 — Encode and validate the single immutable protocol configuration

```text
TASK T02 — Encode and validate the single immutable protocol configuration
Authoritative references: SPEC.md (REQ-001, REQ-036.); PLAN.md §D T02 and §E; INTERVIEW_DECISIONS.md where relevant. Use the finalized 11-class contract, not the superseded proposal.

1. OBJECTIVE / SCIENTIFIC PURPOSE
Make all approved methodological constants explicit and schema-checked. The deliverable must be an independently verifiable contribution to the cross-subject comparison, not an overall project rewrite.

2. REQUIREMENT TRACEABILITY
REQ-001, REQ-036. Locate each cited requirement's acceptance statement in SPEC.md §7 and confirm the expected evidence before editing.

3. PRECONDITIONS / OWNERSHIP
T01. **Owner:** Member 1; joint sign-off. Verify predecessor outputs and their student reviews; do not begin if an applicable hard gate is blocked. Inspect current files before changing the planned paths.

4. EXACT IMPLEMENTATION
Populate `configs/protocol.json` with exact cohort/classes/sensors/indices, timestamp and missingness rules, 200/200 windowing, initial roster, 72-fit grids, loss/optimizer/early-stop/tie rules, seed, scoring/importance/timing conventions. Implement `load_protocol` with strict required-key/type/range and cross-field validation and SHA-256 hash. Record engineering conventions separately from instructor mandates.

5. CODE CHANGES / SAVED OUTPUTS
`configs/protocol.json`, `wearsense/config.py`, `tests/test_config.py`. Use these PLAN.md paths if consistent with the inspected repository; otherwise identify existing equivalents and explain the minimal mapping. Preserve stable schemas, hashes and metadata as applicable.

6. AUTOMATED TESTS TO ADD AND RUN
Reject missing, changed, unexpected, incompatible fields; assert `K=11,C=18,T=200,seed=42`, exact original ID and config grids; stable canonical hash. Write or extend focused pytest checks with independent reference values; run the relevant regression tests. Include failure-path/edge-case fixtures and a smoke command when the task has an executable interface.

7. INDEPENDENT SCIENTIFIC / STATISTICAL CHECK
Cross-check the protocol against SPEC.md §§1,6,8 and D01–D29: K=11, C=18, T=200/stride=200, cohort 101–108, seed 42, 0.02 s+1e-6 continuity tolerance, 72 fits, 11-class metrics and validation-only selection. Fail rather than silently fall back to earlier 12-class proposal defaults.

8. EXPLICIT ACCEPTANCE CRITERIA
Every primary scientific constant is retrievable from one validated config and invalid configurations fail nonzero. **Effort:** Medium. **Risk:** Silent defaults or 12-class legacy settings; **G1**. Additionally: A canonical config hash and regression tests prove no missing/unknown fields or inconsistent constants. Never substitute a target predictive score or a synthetic result for these objective criteria.

9. CONSTRAINTS / OUT OF SCOPE
Treat constants as binding; no new defaults, proposed alternate classes or parameter sweeps. Maintain the raw-data read-only rule, no participant/test leakage, no opportunistic extra model fits, and no unapproved change to frozen scientific constants. If implementation conflicts with SPEC.md, stop and present the precise contradiction.

10. REQUIRED WORKFLOW BEFORE AND AFTER CHANGES
Before changes: inspect relevant existing code, tests, git/worktree state and SPEC.md/PLAN.md; confirm dependencies and acceptance criteria; prefer the smallest maintainable change; preserve teammate-owned or completed components. If a proposed implementation contradicts SPEC.md, STOP, describe the conflict, and request a reviewed decision instead of silently changing requirements. Do not add unrelated features or unnecessary dependencies.
After changes: add focused tests; run them and relevant regressions, edge cases, and a smoke test when applicable; report exact executed commands with pass/fail output and distinguish UNEXECUTED from PASSED. Do not claim any unrun test passed. Summarize files modified, assumptions, limitations, follow-up documentation, reproducibility evidence and hash/paths. Do not modify unrelated code, auto-commit, or start the next task.

11. REQUIRED COMPLETION REPORT AND STOP
Provide (a) task ID/status, (b) files changed, (c) exact test/smoke commands and their observed results, (d) independent scientific check and numerical evidence, (e) produced outputs and provenance/hashes, (f) assumptions, exceptions, unexecuted tests and blockers, (g) docs/AI-use log changes required, (h) next task ID as a recommendation only. Human checkpoint: G1; record PASS / BLOCKED / CONDITIONAL, reviewer and checked artifact hashes. CONDITIONAL never overrides a P0 blocker. STOP and wait for student approval; do not begin the next task.
```

### T03 — Build thin CLI, status and synthetic-fixture scaffolding

```text
TASK T03 — Build thin CLI, status and synthetic-fixture scaffolding
Authoritative references: SPEC.md (REQ-011, REQ-038, REQ-039.); PLAN.md §D T03 and §E; INTERVIEW_DECISIONS.md where relevant. Use the finalized 11-class contract, not the superseded proposal.

1. OBJECTIVE / SCIENTIFIC PURPOSE
Establish observable command contracts without implementing models prematurely. The deliverable must be an independently verifiable contribution to the cross-subject comparison, not an overall project rewrite.

2. REQUIREMENT TRACEABILITY
REQ-011, REQ-038, REQ-039. Locate each cited requirement's acceptance statement in SPEC.md §7 and confirm the expected evidence before editing.

3. PRECONDITIONS / OWNERSHIP
T01–T02. **Owner:** Member 1. Verify predecessor outputs and their student reviews; do not begin if an applicable hard gate is blocked. Inspect current files before changing the planned paths.

4. EXACT IMPLEMENTATION
Create `wearsense/__main__.py` for `preflight`, `run`, `analyze`, with `argparse` and `--help`, explicit failure for unimplemented/unmet actions, no notebook dependency; add test utility to generate 54-column synthetic rows/recordings, with synthetic-output isolation. Start status/manifest writing in `storage.py` (full freeze added T24).

5. CODE CHANGES / SAVED OUTPUTS
package entry point, CLI tests, `tests/fixtures/` or fixture builders, `results/smoke/` convention. Use these PLAN.md paths if consistent with the inspected repository; otherwise identify existing equivalents and explain the minimal mapping. Preserve stable schemas, hashes and metadata as applicable.

6. AUTOMATED TESTS TO ADD AND RUN
Help/argument behavior; errors return nonzero with actionable messages; `run` refuses absent PASS preflight; no model fitting in `preflight`. Write or extend focused pytest checks with independent reference values; run the relevant regression tests. Include failure-path/edge-case fixtures and a smoke command when the task has an executable interface.

7. INDEPENDENT SCIENTIFIC / STATISTICAL CHECK
Verify the synthetic fixtures are distinguishable from original PAMAP2 and never populate primary prediction or metric paths. A preflight stub must never report PASS without executing all quality checks or import/launch training code.

8. EXPLICIT ACCEPTANCE CRITERIA
Public command paths exist and cannot falsely claim a completed run. **Effort:** Small. **Risk:** Overbuilt CLI; keep standard-library only; **G1**. Additionally: Every public command displays useful help and fails nonzero when incomplete; no false PASS. Never substitute a target predictive score or a synthetic result for these objective criteria.

9. CONSTRAINTS / OUT OF SCOPE
Scaffold only: no real preflight PASS, training runner, model implementations or interactive notebook requirement. Maintain the raw-data read-only rule, no participant/test leakage, no opportunistic extra model fits, and no unapproved change to frozen scientific constants. If implementation conflicts with SPEC.md, stop and present the precise contradiction.

10. REQUIRED WORKFLOW BEFORE AND AFTER CHANGES
Before changes: inspect relevant existing code, tests, git/worktree state and SPEC.md/PLAN.md; confirm dependencies and acceptance criteria; prefer the smallest maintainable change; preserve teammate-owned or completed components. If a proposed implementation contradicts SPEC.md, STOP, describe the conflict, and request a reviewed decision instead of silently changing requirements. Do not add unrelated features or unnecessary dependencies.
After changes: add focused tests; run them and relevant regressions, edge cases, and a smoke test when applicable; report exact executed commands with pass/fail output and distinguish UNEXECUTED from PASSED. Do not claim any unrun test passed. Summarize files modified, assumptions, limitations, follow-up documentation, reproducibility evidence and hash/paths. Do not modify unrelated code, auto-commit, or start the next task.

11. REQUIRED COMPLETION REPORT AND STOP
Provide (a) task ID/status, (b) files changed, (c) exact test/smoke commands and their observed results, (d) independent scientific check and numerical evidence, (e) produced outputs and provenance/hashes, (f) assumptions, exceptions, unexecuted tests and blockers, (g) docs/AI-use log changes required, (h) next task ID as a recommendation only. Human checkpoint: G1; record PASS / BLOCKED / CONDITIONAL, reviewer and checked artifact hashes. CONDITIONAL never overrides a P0 blocker. STOP and wait for student approval; do not begin the next task.
```

### T04 — Inventory and hash the immutable original Protocol files

```text
TASK T04 — Inventory and hash the immutable original Protocol files
Authoritative references: SPEC.md (REQ-002.); PLAN.md §D T04 and §E; INTERVIEW_DECISIONS.md where relevant. Use the finalized 11-class contract, not the superseded proposal.

1. OBJECTIVE / SCIENTIFIC PURPOSE
Verify the actual data source before reading predictive columns. The deliverable must be an independently verifiable contribution to the cross-subject comparison, not an overall project rewrite.

2. REQUIREMENT TRACEABILITY
REQ-002. Locate each cited requirement's acceptance statement in SPEC.md §7 and confirm the expected evidence before editing.

3. PRECONDITIONS / OWNERSHIP
T02–T03. **Owner:** Member 1. Verify predecessor outputs and their student reviews; do not begin if an applicable hard gate is blocked. Inspect current files before changing the planned paths.

4. EXACT IMPLEMENTATION
Enumerate *only* `subject101.dat`…`subject108.dat` under `Protocol/`; validate existence, readability and nonzero size; collect relative filenames, sizes, SHA-256, UCI source/DOI and known acquisition information. Do not modify raw files, import Optional sessions, or include 109 as primary input.

5. CODE CHANGES / SAVED OUTPUTS
`wearsense/data.py` inventory, `results/data_audit/source_manifest.csv` or JSON, `tests/test_inventory.py`. Use these PLAN.md paths if consistent with the inspected repository; otherwise identify existing equivalents and explain the minimal mapping. Preserve stable schemas, hashes and metadata as applicable.

6. AUTOMATED TESTS TO ADD AND RUN
Inject missing/empty/unreadable source and extra 109/Optional trees; selected inventory must remain exactly eight; compare hashes before and after later preflight. Write or extend focused pytest checks with independent reference values; run the relevant regression tests. Include failure-path/edge-case fixtures and a smoke command when the task has an executable interface.

7. INDEPENDENT SCIENTIFIC / STATISTICAL CHECK
Confirm only original Protocol subjects 101–108 are selected, with source attribution, sizes and SHA-256 checksums; test that changes in real files are detected. Do not substitute exploratory EDA counts or assumed acquired dates for measured source inventory.

8. EXPLICIT ACCEPTANCE CRITERIA
Eight authentic selected input files and origin are auditable, or preflight blocks explicitly. **Effort:** Small. **Risk:** Missing local data or documentation; **G1**. Additionally: Exactly eight authentic primary file hashes are saved, or the data-preflight is blocked with a reason. Never substitute a target predictive score or a synthetic result for these objective criteria.

9. CONSTRAINTS / OUT OF SCOPE
Do not download/replace raw files silently, ingest Optional, or treat subject 109 as model data. Maintain the raw-data read-only rule, no participant/test leakage, no opportunistic extra model fits, and no unapproved change to frozen scientific constants. If implementation conflicts with SPEC.md, stop and present the precise contradiction.

10. REQUIRED WORKFLOW BEFORE AND AFTER CHANGES
Before changes: inspect relevant existing code, tests, git/worktree state and SPEC.md/PLAN.md; confirm dependencies and acceptance criteria; prefer the smallest maintainable change; preserve teammate-owned or completed components. If a proposed implementation contradicts SPEC.md, STOP, describe the conflict, and request a reviewed decision instead of silently changing requirements. Do not add unrelated features or unnecessary dependencies.
After changes: add focused tests; run them and relevant regressions, edge cases, and a smoke test when applicable; report exact executed commands with pass/fail output and distinguish UNEXECUTED from PASSED. Do not claim any unrun test passed. Summarize files modified, assumptions, limitations, follow-up documentation, reproducibility evidence and hash/paths. Do not modify unrelated code, auto-commit, or start the next task.

11. REQUIRED COMPLETION REPORT AND STOP
Provide (a) task ID/status, (b) files changed, (c) exact test/smoke commands and their observed results, (d) independent scientific check and numerical evidence, (e) produced outputs and provenance/hashes, (f) assumptions, exceptions, unexecuted tests and blockers, (g) docs/AI-use log changes required, (h) next task ID as a recommendation only. Human checkpoint: G1; record PASS / BLOCKED / CONDITIONAL, reviewer and checked artifact hashes. CONDITIONAL never overrides a P0 blocker. STOP and wait for student approval; do not begin the next task.
```

### T05 — Parse schema, 18 channels, and 11-class labels

```text
TASK T05 — Parse schema, 18 channels, and 11-class labels
Authoritative references: SPEC.md (REQ-003, REQ-004, REQ-005.); PLAN.md §D T05 and §E; INTERVIEW_DECISIONS.md where relevant. Use the finalized 11-class contract, not the superseded proposal.

1. OBJECTIVE / SCIENTIFIC PURPOSE
Create a single trustworthy row-level input contract for every downstream consumer. The deliverable must be an independently verifiable contribution to the cross-subject comparison, not an overall project rewrite.

2. REQUIREMENT TRACEABILITY
REQ-003, REQ-004, REQ-005. Locate each cited requirement's acceptance statement in SPEC.md §7 and confirm the expected evidence before editing.

3. PRECONDITIONS / OWNERSHIP
T04. **Owner:** Member 1; Member 2 cross-checks mapping against PAMAP2 readme. Verify predecessor outputs and their student reviews; do not begin if an applicable hard gate is blocked. Inspect current files before changing the planned paths.

4. EXACT IMPLEMENTATION
Parse whitespace-delimited 54 fields and preserve row indices, timestamp, original activity and selected 18 channels. Map original IDs `[1,2,3,4,5,6,7,12,13,16,17]` to `0..10`; excluded rows remain *boundaries*. Fixed 0-based sensor indices: `[4,5,6,10,11,12,21,22,23,27,28,29,38,39,40,44,45,46]`. Reject malformed schema/timestamp/nonintegral IDs; keep allowed sensor NaNs for later screening; log invalid selected-channel Inf.

5. CODE CHANGES / SAVED OUTPUTS
typed row/record structures, channel/label mapping, parsing tests. Use these PLAN.md paths if consistent with the inspected repository; otherwise identify existing equivalents and explain the minimal mapping. Preserve stable schemas, hashes and metadata as applicable.

6. AUTOMATED TESTS TO ADD AND RUN
Sentinel 54-field row proves exact order and no HR/label/ID/timestamp features; invalid 53/55 fields, malformed floats or labels fail with file/row; 0, 24, other IDs excluded without erasing boundary positions. Write or extend focused pytest checks with independent reference values; run the relevant regression tests. Include failure-path/edge-case fixtures and a smoke command when the task has an executable interface.

7. INDEPENDENT SCIENTIFIC / STATISTICAL CHECK
Check the selected 0-based column indices [4,5,6,10,11,12,21,22,23,27,28,29,38,39,40,44,45,46] against PAMAP2 documentation and a sentinel row. Original activities 1,2,3,4,5,6,7,12,13,16,17 map to 0..10; excluded row positions must still split activity runs.

8. EXPLICIT ACCEPTANCE CRITERIA
Independent raw-row mapping checks and inverse 11-class labels pass. **Effort:** Medium. **Risk:** Positional misalignment; **G1**. Additionally: One parsed sentinel row produces exact 18 channels and inverse 11 labels, invalid rows fail with source position. Never substitute a target predictive score or a synthetic result for these objective criteria.

9. CONSTRAINTS / OUT OF SCOPE
No independent feature engineering, resampling, row deletion before segmentation, or reinterpretation of the channel schema. Maintain the raw-data read-only rule, no participant/test leakage, no opportunistic extra model fits, and no unapproved change to frozen scientific constants. If implementation conflicts with SPEC.md, stop and present the precise contradiction.

10. REQUIRED WORKFLOW BEFORE AND AFTER CHANGES
Before changes: inspect relevant existing code, tests, git/worktree state and SPEC.md/PLAN.md; confirm dependencies and acceptance criteria; prefer the smallest maintainable change; preserve teammate-owned or completed components. If a proposed implementation contradicts SPEC.md, STOP, describe the conflict, and request a reviewed decision instead of silently changing requirements. Do not add unrelated features or unnecessary dependencies.
After changes: add focused tests; run them and relevant regressions, edge cases, and a smoke test when applicable; report exact executed commands with pass/fail output and distinguish UNEXECUTED from PASSED. Do not claim any unrun test passed. Summarize files modified, assumptions, limitations, follow-up documentation, reproducibility evidence and hash/paths. Do not modify unrelated code, auto-commit, or start the next task.

11. REQUIRED COMPLETION REPORT AND STOP
Provide (a) task ID/status, (b) files changed, (c) exact test/smoke commands and their observed results, (d) independent scientific check and numerical evidence, (e) produced outputs and provenance/hashes, (f) assumptions, exceptions, unexecuted tests and blockers, (g) docs/AI-use log changes required, (h) next task ID as a recommendation only. Human checkpoint: G1; record PASS / BLOCKED / CONDITIONAL, reviewer and checked artifact hashes. CONDITIONAL never overrides a P0 blocker. STOP and wait for student approval; do not begin the next task.
```

### T06 — Detect timestamp, label, and recording segmentation boundaries

```text
TASK T06 — Detect timestamp, label, and recording segmentation boundaries
Authoritative references: SPEC.md (REQ-006.); PLAN.md §D T06 and §E; INTERVIEW_DECISIONS.md where relevant. Use the finalized 11-class contract, not the superseded proposal.

1. OBJECTIVE / SCIENTIFIC PURPOSE
Prevent discontinuous or mixed-activity signals entering windows. The deliverable must be an independently verifiable contribution to the cross-subject comparison, not an overall project rewrite.

2. REQUIREMENT TRACEABILITY
REQ-006. Locate each cited requirement's acceptance statement in SPEC.md §7 and confirm the expected evidence before editing.

3. PRECONDITIONS / OWNERSHIP
T05. **Owner:** Member 1. Verify predecessor outputs and their student reviews; do not begin if an applicable hard gate is blocked. Inspect current files before changing the planned paths.

4. EXACT IMPLEMENTATION
Partition original-row sequences into contiguous allowed-label runs at any file/subject/activity/excluded-row boundary or nonpositive / `>0.02+1e-6 s` adjacent gap. Track timestamp histogram and discontinuities per recording; do not bridge deleted rows or repair timestamps.

5. CODE CHANGES / SAVED OUTPUTS
segmentation function, per-file segment and gap audit, `tests/test_segments.py`. Use these PLAN.md paths if consistent with the inspected repository; otherwise identify existing equivalents and explain the minimal mapping. Preserve stable schemas, hashes and metadata as applicable.

6. AUTOMATED TESTS TO ADD AND RUN
Synthetic label 0/24 transitions, duplicate/reversed timestamps, 0.0200005/0.020002 s gaps, file boundaries; no run crosses an invalid step. Inspect real-data gap distributions before treating threshold as feasible. Write or extend focused pytest checks with independent reference values; run the relevant regression tests. Include failure-path/edge-case fixtures and a smoke command when the task has an executable interface.

7. INDEPENDENT SCIENTIFIC / STATISTICAL CHECK
Check actual timestamp-step distribution and resulting segmentation count, especially around activity 0/24 and gaps near 0.02 seconds. A severe fragmentation finding is an evidence-based human pre-training review, not permission to relax a threshold automatically.

8. EXPLICIT ACCEPTANCE CRITERIA
Segments preserve source row order and every potential discontinuity is accounted for. **Effort:** Medium. **Risk:** The 0.02-s rule may fragment actual data; **G2 hard stop**, no automated threshold relaxation. Additionally: All run splits obey label/record/time boundaries and a real timestamp feasibility audit is available. Never substitute a target predictive score or a synthetic result for these objective criteria.

9. CONSTRAINTS / OUT OF SCOPE
No auto-adjustment of 0.02-s threshold or merging across excluded rows; stop for G2 if real data are infeasible. Maintain the raw-data read-only rule, no participant/test leakage, no opportunistic extra model fits, and no unapproved change to frozen scientific constants. If implementation conflicts with SPEC.md, stop and present the precise contradiction.

10. REQUIRED WORKFLOW BEFORE AND AFTER CHANGES
Before changes: inspect relevant existing code, tests, git/worktree state and SPEC.md/PLAN.md; confirm dependencies and acceptance criteria; prefer the smallest maintainable change; preserve teammate-owned or completed components. If a proposed implementation contradicts SPEC.md, STOP, describe the conflict, and request a reviewed decision instead of silently changing requirements. Do not add unrelated features or unnecessary dependencies.
After changes: add focused tests; run them and relevant regressions, edge cases, and a smoke test when applicable; report exact executed commands with pass/fail output and distinguish UNEXECUTED from PASSED. Do not claim any unrun test passed. Summarize files modified, assumptions, limitations, follow-up documentation, reproducibility evidence and hash/paths. Do not modify unrelated code, auto-commit, or start the next task.

11. REQUIRED COMPLETION REPORT AND STOP
Provide (a) task ID/status, (b) files changed, (c) exact test/smoke commands and their observed results, (d) independent scientific check and numerical evidence, (e) produced outputs and provenance/hashes, (f) assumptions, exceptions, unexecuted tests and blockers, (g) docs/AI-use log changes required, (h) next task ID as a recommendation only. Human checkpoint: G2; record PASS / BLOCKED / CONDITIONAL, reviewer and checked artifact hashes. CONDITIONAL never overrides a P0 blocker. STOP and wait for student approval; do not begin the next task.
```

### T07 — Construct canonical nonoverlapping 200-sample windows

```text
TASK T07 — Construct canonical nonoverlapping 200-sample windows
Authoritative references: SPEC.md (REQ-007.); PLAN.md §D T07 and §E; INTERVIEW_DECISIONS.md where relevant. Use the finalized 11-class contract, not the superseded proposal.

1. OBJECTIVE / SCIENTIFIC PURPOSE
Make all three model families consume the same traceable prediction units. The deliverable must be an independently verifiable contribution to the cross-subject comparison, not an overall project rewrite.

2. REQUIREMENT TRACEABILITY
REQ-007. Locate each cited requirement's acceptance statement in SPEC.md §7 and confirm the expected evidence before editing.

3. PRECONDITIONS / OWNERSHIP
T06. **Owner:** Member 1. Verify predecessor outputs and their student reviews; do not begin if an applicable hard gate is blocked. Inspect current files before changing the planned paths.

4. EXACT IMPLEMENTATION
For each eligible same-label run, emit windows at source offsets `0,200,400,…` only; count unfilled tails; derive stable `window_id` from source filename/original row span (and segment when needed). Save original/encoded label, subject, segment, source offsets and timestamps; raw selected values stay 200×18 before cleaning.

5. CODE CHANGES / SAVED OUTPUTS
window builder/dataclass, index schema, `tests/test_windows.py`. Use these PLAN.md paths if consistent with the inspected repository; otherwise identify existing equivalents and explain the minimal mapping. Preserve stable schemas, hashes and metadata as applicable.

6. AUTOMATED TESTS TO ADD AND RUN
199/200/399/400-row cases; no overlap, padding, boundary crossing or duplicate IDs. Same source always yields same ID independent of fold/model. Write or extend focused pytest checks with independent reference values; run the relevant regression tests. Include failure-path/edge-case fixtures and a smoke command when the task has an executable interface.

7. INDEPENDENT SCIENTIFIC / STATISTICAL CHECK
Prove each window is exactly 200 consecutive original observations from a single intact segment, has a reproducible source-row identity, and adds no synthetic padding. Analyze tail counts separately; overlapping windows must never be treated as extra independent subjects.

8. EXPLICIT ACCEPTANCE CRITERIA
Exact shape/provenance/stride invariants pass and discarded tails are countable. **Effort:** Small. **Risk:** Incorrect carry-over between activity runs; **G2**. Additionally: All IDs are stable, unique and derived independently of models/folds; all windows are 200×18. Never substitute a target predictive score or a synthetic result for these objective criteria.

9. CONSTRAINTS / OUT OF SCOPE
Do not interpolate, normalize, pad, filter or overlap windows in this task. Maintain the raw-data read-only rule, no participant/test leakage, no opportunistic extra model fits, and no unapproved change to frozen scientific constants. If implementation conflicts with SPEC.md, stop and present the precise contradiction.

10. REQUIRED WORKFLOW BEFORE AND AFTER CHANGES
Before changes: inspect relevant existing code, tests, git/worktree state and SPEC.md/PLAN.md; confirm dependencies and acceptance criteria; prefer the smallest maintainable change; preserve teammate-owned or completed components. If a proposed implementation contradicts SPEC.md, STOP, describe the conflict, and request a reviewed decision instead of silently changing requirements. Do not add unrelated features or unnecessary dependencies.
After changes: add focused tests; run them and relevant regressions, edge cases, and a smoke test when applicable; report exact executed commands with pass/fail output and distinguish UNEXECUTED from PASSED. Do not claim any unrun test passed. Summarize files modified, assumptions, limitations, follow-up documentation, reproducibility evidence and hash/paths. Do not modify unrelated code, auto-commit, or start the next task.

11. REQUIRED COMPLETION REPORT AND STOP
Provide (a) task ID/status, (b) files changed, (c) exact test/smoke commands and their observed results, (d) independent scientific check and numerical evidence, (e) produced outputs and provenance/hashes, (f) assumptions, exceptions, unexecuted tests and blockers, (g) docs/AI-use log changes required, (h) next task ID as a recommendation only. Human checkpoint: G2; record PASS / BLOCKED / CONDITIONAL, reviewer and checked artifact hashes. CONDITIONAL never overrides a P0 blocker. STOP and wait for student approval; do not begin the next task.
```

### T08 — Implement nonfinite/missingness eligibility and reason codes

```text
TASK T08 — Implement nonfinite/missingness eligibility and reason codes
Authoritative references: SPEC.md (REQ-008.); PLAN.md §D T08 and §E; INTERVIEW_DECISIONS.md where relevant. Use the finalized 11-class contract, not the superseded proposal.

1. OBJECTIVE / SCIENTIFIC PURPOSE
Reject irrecoverable sensor windows using only predeclared data-quality criteria. The deliverable must be an independently verifiable contribution to the cross-subject comparison, not an overall project rewrite.

2. REQUIREMENT TRACEABILITY
REQ-008. Locate each cited requirement's acceptance statement in SPEC.md §7 and confirm the expected evidence before editing.

3. PRECONDITIONS / OWNERSHIP
T07. **Owner:** Member 1. Verify predecessor outputs and their student reviews; do not begin if an applicable hard gate is blocked. Inspect current files before changing the planned paths.

4. EXACT IMPLEMENTATION
On raw selected `200×18` candidate, compute original NaN cells, max per-channel consecutive NaNs, endpoint NaNs, selected-channel Inf, all Boolean rejection flags, and mutually exclusive primary reason using `SPEC.md` §6.3 precedence. **Inclusive** accept limits are 5 contiguous internal NaNs and 36 total NaNs if other rules pass.

5. CODE CHANGES / SAVED OUTPUTS
screening function/reason schema, `tests/test_missingness.py`. Use these PLAN.md paths if consistent with the inspected repository; otherwise identify existing equivalents and explain the minimal mapping. Preserve stable schemas, hashes and metadata as applicable.

6. AUTOMATED TESTS TO ADD AND RUN
5 vs 6 consecutive missing, 36 vs 37 total, first/last missing, Inf, fully complete, overlapping reasons; ensure rejected windows never become model inputs. Write or extend focused pytest checks with independent reference values; run the relevant regression tests. Include failure-path/edge-case fixtures and a smoke command when the task has an executable interface.

7. INDEPENDENT SCIENTIFIC / STATISTICAL CHECK
Use independently constructed 200×18 arrays to prove exact 5/6-run and 36/37-cell boundaries, endpoint exclusions, and separate Inf semantics. Preserve both disjoint primary rejection accounting and Boolean secondary flags without double-counting.

8. EXPLICIT ACCEPTANCE CRITERIA
Explicit independent fixtures match every threshold and reason is stable. **Effort:** Small. **Risk:** Mixing NaN and Inf semantics; **G2**. Additionally: Inclusive limits/primary reason precedence pass independent unit tests; invalid windows cannot proceed. Never substitute a target predictive score or a synthetic result for these objective criteria.

9. CONSTRAINTS / OUT OF SCOPE
Do not fill missing values yet; reject and report according to approved thresholds only. Maintain the raw-data read-only rule, no participant/test leakage, no opportunistic extra model fits, and no unapproved change to frozen scientific constants. If implementation conflicts with SPEC.md, stop and present the precise contradiction.

10. REQUIRED WORKFLOW BEFORE AND AFTER CHANGES
Before changes: inspect relevant existing code, tests, git/worktree state and SPEC.md/PLAN.md; confirm dependencies and acceptance criteria; prefer the smallest maintainable change; preserve teammate-owned or completed components. If a proposed implementation contradicts SPEC.md, STOP, describe the conflict, and request a reviewed decision instead of silently changing requirements. Do not add unrelated features or unnecessary dependencies.
After changes: add focused tests; run them and relevant regressions, edge cases, and a smoke test when applicable; report exact executed commands with pass/fail output and distinguish UNEXECUTED from PASSED. Do not claim any unrun test passed. Summarize files modified, assumptions, limitations, follow-up documentation, reproducibility evidence and hash/paths. Do not modify unrelated code, auto-commit, or start the next task.

11. REQUIRED COMPLETION REPORT AND STOP
Provide (a) task ID/status, (b) files changed, (c) exact test/smoke commands and their observed results, (d) independent scientific check and numerical evidence, (e) produced outputs and provenance/hashes, (f) assumptions, exceptions, unexecuted tests and blockers, (g) docs/AI-use log changes required, (h) next task ID as a recommendation only. Human checkpoint: G2; record PASS / BLOCKED / CONDITIONAL, reviewer and checked artifact hashes. CONDITIONAL never overrides a P0 blocker. STOP and wait for student approval; do not begin the next task.
```

### T09 — Fill eligible internal gaps with timestamp-aware linear interpolation

```text
TASK T09 — Fill eligible internal gaps with timestamp-aware linear interpolation
Authoritative references: SPEC.md (REQ-009.); PLAN.md §D T09 and §E; INTERVIEW_DECISIONS.md where relevant. Use the finalized 11-class contract, not the superseded proposal.

1. OBJECTIVE / SCIENTIFIC PURPOSE
Produce finite cleaned sequences without borrowing across windows. The deliverable must be an independently verifiable contribution to the cross-subject comparison, not an overall project rewrite.

2. REQUIREMENT TRACEABILITY
REQ-009. Locate each cited requirement's acceptance statement in SPEC.md §7 and confirm the expected evidence before editing.

3. PRECONDITIONS / OWNERSHIP
T08. **Owner:** Member 1; Member 2 reviews sample waveforms. Verify predecessor outputs and their student reviews; do not begin if an applicable hard gate is blocked. Inspect current files before changing the planned paths.

4. EXACT IMPLEMENTATION
For eligible windows only, interpolate each missing channel run strictly between observed values against actual timestamps; do not extrapolate, smooth, resample, or borrow another window. Keep raw-vs-clean metadata; cast to `float32` and reject nonfinite cast/filled values.

5. CODE CHANGES / SAVED OUTPUTS
interpolation/cleaned-window function, `tests/test_interpolation.py`. Use these PLAN.md paths if consistent with the inspected repository; otherwise identify existing equivalents and explain the minimal mapping. Preserve stable schemas, hashes and metadata as applicable.

6. AUTOMATED TESTS TO ADD AND RUN
Independently calculate `t=[0,.01,.03],v=[2,NaN,8] → 4` in the middle; check finite endpoints unchanged to tolerance, no cross-window influence, no output NaN/Inf. Write or extend focused pytest checks with independent reference values; run the relevant regression tests. Include failure-path/edge-case fixtures and a smoke command when the task has an executable interface.

7. INDEPENDENT SCIENTIFIC / STATISTICAL CHECK
Hand-compute irregular-timestamp interpolation: t=(0,.01,.03), v=(2,NaN,8) yields 4 at t=.01; prove that external data changes do not affect the window. Compare raw vs cleaned waveform peaks and keep the potentially dampened motion pattern a study limitation.

8. EXPLICIT ACCEPTANCE CRITERIA
Valid bounded gaps are filled exactly and invalid windows remain excluded. **Effort:** Medium. **Risk:** Artificial smoothing in active movements; **G2 waveform review**. Additionally: Each eligible 200×18 output is finite float32, correct irregular-time interpolation, and source-local. Never substitute a target predictive score or a synthetic result for these objective criteria.

9. CONSTRAINTS / OUT OF SCOPE
Do not smooth, extrapolate, interpolate across boundaries, train a model, or loosen missingness limits. Maintain the raw-data read-only rule, no participant/test leakage, no opportunistic extra model fits, and no unapproved change to frozen scientific constants. If implementation conflicts with SPEC.md, stop and present the precise contradiction.

10. REQUIRED WORKFLOW BEFORE AND AFTER CHANGES
Before changes: inspect relevant existing code, tests, git/worktree state and SPEC.md/PLAN.md; confirm dependencies and acceptance criteria; prefer the smallest maintainable change; preserve teammate-owned or completed components. If a proposed implementation contradicts SPEC.md, STOP, describe the conflict, and request a reviewed decision instead of silently changing requirements. Do not add unrelated features or unnecessary dependencies.
After changes: add focused tests; run them and relevant regressions, edge cases, and a smoke test when applicable; report exact executed commands with pass/fail output and distinguish UNEXECUTED from PASSED. Do not claim any unrun test passed. Summarize files modified, assumptions, limitations, follow-up documentation, reproducibility evidence and hash/paths. Do not modify unrelated code, auto-commit, or start the next task.

11. REQUIRED COMPLETION REPORT AND STOP
Provide (a) task ID/status, (b) files changed, (c) exact test/smoke commands and their observed results, (d) independent scientific check and numerical evidence, (e) produced outputs and provenance/hashes, (f) assumptions, exceptions, unexecuted tests and blockers, (g) docs/AI-use log changes required, (h) next task ID as a recommendation only. Human checkpoint: G2; record PASS / BLOCKED / CONDITIONAL, reviewer and checked artifact hashes. CONDITIONAL never overrides a P0 blocker. STOP and wait for student approval; do not begin the next task.
```

### T10 — Reconcile the actual source-to-clean audit and save waveforms

```text
TASK T10 — Reconcile the actual source-to-clean audit and save waveforms
Authoritative references: SPEC.md (REQ-010.); PLAN.md §D T10 and §E; INTERVIEW_DECISIONS.md where relevant. Use the finalized 11-class contract, not the superseded proposal.

1. OBJECTIVE / SCIENTIFIC PURPOSE
Establish a defensible, measured dataset instead of relying on preliminary estimates. The deliverable must be an independently verifiable contribution to the cross-subject comparison, not an overall project rewrite.

2. REQUIREMENT TRACEABILITY
REQ-010. Locate each cited requirement's acceptance statement in SPEC.md §7 and confirm the expected evidence before editing.

3. PRECONDITIONS / OWNERSHIP
T04–T09. **Owner:** Member 1, joint scientific review. Verify predecessor outputs and their student reviews; do not begin if an applicable hard gate is blocked. Inspect current files before changing the planned paths.

4. EXACT IMPLEMENTATION
Aggregate raw rows, eligible/excluded segments, candidate windows, accepted/rejected windows, primary/secondary causes and discarded tails by source, subject and original class. Save actual class-support matrix, timestamp distributions, missingness tables, and representative before/after plots (especially active classes). Keep actual final numbers separate from the earlier exploratory **8,437 potentially recoverable** estimate.

5. CODE CHANGES / SAVED OUTPUTS
`results/data_audit/` tables/figures, `results/preprocessing/window_index.csv`, audit reconciliation tests. Use these PLAN.md paths if consistent with the inspected repository; otherwise identify existing equivalents and explain the minimal mapping. Preserve stable schemas, hashes and metadata as applicable.

6. AUTOMATED TESTS TO ADD AND RUN
Per-file and overall accepted+rejected=candidates; row/segment/tail accounting; no duplicate window IDs; plotted signal coordinates match saved values; raw hashes unchanged. Write or extend focused pytest checks with independent reference values; run the relevant regression tests. Include failure-path/edge-case fixtures and a smoke command when the task has an executable interface.

7. INDEPENDENT SCIENTIFIC / STATISTICAL CHECK
Reconcile real input rows, excluded runs, candidate windows, rejected candidates and short tails by subject/activity/recording; accepted+rejected must equal candidate windows. Do not call preliminary 8,437 potentially recoverable windows the measured post-interpolation total.

8. EXPLICIT ACCEPTANCE CRITERIA
Measured retained counts and all exclusions reconcile and both students have inspected representative signals. **Effort:** Medium. **Risk:** Excessive class loss or flawed interpolation; **G2**. Additionally: Actual measured counts reconcile, distributions and raw-versus-filled plots are available for review. Never substitute a target predictive score or a synthetic result for these objective criteria.

9. CONSTRAINTS / OUT OF SCOPE
Do not rewrite criteria to target an expected count; do not use model outcomes to decide retention. Maintain the raw-data read-only rule, no participant/test leakage, no opportunistic extra model fits, and no unapproved change to frozen scientific constants. If implementation conflicts with SPEC.md, stop and present the precise contradiction.

10. REQUIRED WORKFLOW BEFORE AND AFTER CHANGES
Before changes: inspect relevant existing code, tests, git/worktree state and SPEC.md/PLAN.md; confirm dependencies and acceptance criteria; prefer the smallest maintainable change; preserve teammate-owned or completed components. If a proposed implementation contradicts SPEC.md, STOP, describe the conflict, and request a reviewed decision instead of silently changing requirements. Do not add unrelated features or unnecessary dependencies.
After changes: add focused tests; run them and relevant regressions, edge cases, and a smoke test when applicable; report exact executed commands with pass/fail output and distinguish UNEXECUTED from PASSED. Do not claim any unrun test passed. Summarize files modified, assumptions, limitations, follow-up documentation, reproducibility evidence and hash/paths. Do not modify unrelated code, auto-commit, or start the next task.

11. REQUIRED COMPLETION REPORT AND STOP
Provide (a) task ID/status, (b) files changed, (c) exact test/smoke commands and their observed results, (d) independent scientific check and numerical evidence, (e) produced outputs and provenance/hashes, (f) assumptions, exceptions, unexecuted tests and blockers, (g) docs/AI-use log changes required, (h) next task ID as a recommendation only. Human checkpoint: G2; record PASS / BLOCKED / CONDITIONAL, reviewer and checked artifact hashes. CONDITIONAL never overrides a P0 blocker. STOP and wait for student approval; do not begin the next task.
```

### T11 — Resolve the fixed LOSO roster and D26 validation contingency

```text
TASK T11 — Resolve the fixed LOSO roster and D26 validation contingency
Authoritative references: SPEC.md (REQ-012, REQ-013.); PLAN.md §D T11 and §E; INTERVIEW_DECISIONS.md where relevant. Use the finalized 11-class contract, not the superseded proposal.

1. OBJECTIVE / SCIENTIFIC PURPOSE
Define the only permissible participant-level folds and verify coverage. The deliverable must be an independently verifiable contribution to the cross-subject comparison, not an overall project rewrite.

2. REQUIREMENT TRACEABILITY
REQ-012, REQ-013. Locate each cited requirement's acceptance statement in SPEC.md §7 and confirm the expected evidence before editing.

3. PRECONDITIONS / OWNERSHIP
T10. **Owner:** Member 2, Member 1 independently reviews. Verify predecessor outputs and their student reviews; do not begin if an applicable hard gate is blocked. Inspect current files before changing the planned paths.

4. EXACT IMPLEMENTATION
Encode exact test→initial validation mapping `101→105, 102→106, 103→108, 104→101, 105→108, 106→105, 107→101, 108→106`; other six train. Use measured eligible-window class counts; if scheduled validation lacks any class, search non-test alternatives with all 11 classes leaving all 11 in train, maximize candidate's minimum class count, tie smallest subject ID. Log replacements/coverage and freeze final roster.

5. CODE CHANGES / SAVED OUTPUTS
`wearsense/splits.py`, `configs/loso_folds.csv`, class-support and replacement audit, split tests. Use these PLAN.md paths if consistent with the inspected repository; otherwise identify existing equivalents and explain the minimal mapping. Preserve stable schemas, hashes and metadata as applicable.

6. AUTOMATED TESTS TO ADD AND RUN
Exactly eight unique test people, 6/1/1 disjointness, all train and validation labels present, ≥1 eligible test window, no subject/window overlap; test tie, invalid candidate and no-feasible-candidate cases. Write or extend focused pytest checks with independent reference values; run the relevant regression tests. Include failure-path/edge-case fixtures and a smoke command when the task has an executable interface.

7. INDEPENDENT SCIENTIFIC / STATISTICAL CHECK
Independently verify the exact initial validation mapping 101→105,102→106,103→108,104→101,105→108,106→105,107→101,108→106; verify 6/1/1 disjointness. D26 may change validation only for absent activity coverage, using maximum minimum per-class eligible count and lowest-ID tie-break. Missing classes in test subjects are permitted.

8. EXPLICIT ACCEPTANCE CRITERIA
Every fold satisfies coverage or **preflight stops** for human protocol revision. **Effort:** Medium. **Risk:** Missing class after real filtering; **G3**. Additionally: Final eight-fold roster either satisfies all invariants or blocks for human protocol revision. Never substitute a target predictive score or a synthetic result for these objective criteria.

9. CONSTRAINTS / OUT OF SCOPE
Do not drop subjects/classes or choose validation persons from model scores; if D26 fails, STOP. Maintain the raw-data read-only rule, no participant/test leakage, no opportunistic extra model fits, and no unapproved change to frozen scientific constants. If implementation conflicts with SPEC.md, stop and present the precise contradiction.

10. REQUIRED WORKFLOW BEFORE AND AFTER CHANGES
Before changes: inspect relevant existing code, tests, git/worktree state and SPEC.md/PLAN.md; confirm dependencies and acceptance criteria; prefer the smallest maintainable change; preserve teammate-owned or completed components. If a proposed implementation contradicts SPEC.md, STOP, describe the conflict, and request a reviewed decision instead of silently changing requirements. Do not add unrelated features or unnecessary dependencies.
After changes: add focused tests; run them and relevant regressions, edge cases, and a smoke test when applicable; report exact executed commands with pass/fail output and distinguish UNEXECUTED from PASSED. Do not claim any unrun test passed. Summarize files modified, assumptions, limitations, follow-up documentation, reproducibility evidence and hash/paths. Do not modify unrelated code, auto-commit, or start the next task.

11. REQUIRED COMPLETION REPORT AND STOP
Provide (a) task ID/status, (b) files changed, (c) exact test/smoke commands and their observed results, (d) independent scientific check and numerical evidence, (e) produced outputs and provenance/hashes, (f) assumptions, exceptions, unexecuted tests and blockers, (g) docs/AI-use log changes required, (h) next task ID as a recommendation only. Human checkpoint: G3; record PASS / BLOCKED / CONDITIONAL, reviewer and checked artifact hashes. CONDITIONAL never overrides a P0 blocker. STOP and wait for student approval; do not begin the next task.
```

### T12 — Complete actual-data preflight and independent data-quality gate

```text
TASK T12 — Complete actual-data preflight and independent data-quality gate
Authoritative references: SPEC.md (REQ-011, REQ-039 (also regression coverage REQ-001–013).); PLAN.md §D T12 and §E; INTERVIEW_DECISIONS.md where relevant. Use the finalized 11-class contract, not the superseded proposal.

1. OBJECTIVE / SCIENTIFIC PURPOSE
Make invalid preprocessing/splits a hard blocker, not a warning. The deliverable must be an independently verifiable contribution to the cross-subject comparison, not an overall project rewrite.

2. REQUIREMENT TRACEABILITY
REQ-011, REQ-039 (also regression coverage REQ-001–013). Locate each cited requirement's acceptance statement in SPEC.md §7 and confirm the expected evidence before editing.

3. PRECONDITIONS / OWNERSHIP
T02–T11. **Owner:** Member 1 implements, Member 2 approves. Verify predecessor outputs and their student reviews; do not begin if an applicable hard gate is blocked. Inspect current files before changing the planned paths.

4. EXACT IMPLEMENTATION
Wire `preflight` to raw inventory→parser→clean windows→audit→roster; run actual 101–108 preprocessing; output PASS/FAIL with config/raw/split hashes and failure diagnostics, without any model fit. Include synthetic fixture to prove valid case passes and injected violations block. Inspect **true** retained counts, timestamp fragmentation, and raw/clean signal plots; no automatic protocol changes.

5. CODE CHANGES / SAVED OUTPUTS
`results/manifest.json` preflight state, final audit, `tests/test_preflight.py` and synthetic leakage/coverage integration fixtures. Use these PLAN.md paths if consistent with the inspected repository; otherwise identify existing equivalents and explain the minimal mapping. Preserve stable schemas, hashes and metadata as applicable.

6. AUTOMATED TESTS TO ADD AND RUN
Invalid 54-field input, gap, NaN, empty test person, missing train/val class or overlap must fail nonzero; untouched valid fixture passes; no training-side imports/actions used by `preflight`. Write or extend focused pytest checks with independent reference values; run the relevant regression tests. Include failure-path/edge-case fixtures and a smoke command when the task has an executable interface.

7. INDEPENDENT SCIENTIFIC / STATISTICAL CHECK
Audit actual cleaned subject×class support and continuity before any primary model fit. Verify PASS corresponds to raw/config/split hashes and that zero-window test subjects, empty train/validation classes, nonfinite arrays and leakage force FAIL. Student acceptance G3 is separate from automatic checks.

8. EXPLICIT ACCEPTANCE CRITERIA
**G3 student-approved PASS** matches source/config/roster; a failed gate has an explicit resolution path before continuing to primary fit work. **Effort:** Medium. **Risk:** Real-data feasibility; no workaround without documented pre-training decision. Additionally: Real preflight PASS has verified matching hashes, or primary-run gate is blocked; student G3 review required. Never substitute a target predictive score or a synthetic result for these objective criteria.

9. CONSTRAINTS / OUT OF SCOPE
No primary training, synthetic evidence masquerading as real, or automatic protocol revisions. Maintain the raw-data read-only rule, no participant/test leakage, no opportunistic extra model fits, and no unapproved change to frozen scientific constants. If implementation conflicts with SPEC.md, stop and present the precise contradiction.

10. REQUIRED WORKFLOW BEFORE AND AFTER CHANGES
Before changes: inspect relevant existing code, tests, git/worktree state and SPEC.md/PLAN.md; confirm dependencies and acceptance criteria; prefer the smallest maintainable change; preserve teammate-owned or completed components. If a proposed implementation contradicts SPEC.md, STOP, describe the conflict, and request a reviewed decision instead of silently changing requirements. Do not add unrelated features or unnecessary dependencies.
After changes: add focused tests; run them and relevant regressions, edge cases, and a smoke test when applicable; report exact executed commands with pass/fail output and distinguish UNEXECUTED from PASSED. Do not claim any unrun test passed. Summarize files modified, assumptions, limitations, follow-up documentation, reproducibility evidence and hash/paths. Do not modify unrelated code, auto-commit, or start the next task.

11. REQUIRED COMPLETION REPORT AND STOP
Provide (a) task ID/status, (b) files changed, (c) exact test/smoke commands and their observed results, (d) independent scientific check and numerical evidence, (e) produced outputs and provenance/hashes, (f) assumptions, exceptions, unexecuted tests and blockers, (g) docs/AI-use log changes required, (h) next task ID as a recommendation only. Human checkpoint: G3; record PASS / BLOCKED / CONDITIONAL, reviewer and checked artifact hashes. CONDITIONAL never overrides a P0 blocker. STOP and wait for student approval; do not begin the next task.
```

### T13 — Implement one training-only fold normalizer

```text
TASK T13 — Implement one training-only fold normalizer
Authoritative references: SPEC.md (REQ-014.); PLAN.md §D T13 and §E; INTERVIEW_DECISIONS.md where relevant. Use the finalized 11-class contract, not the superseded proposal.

1. OBJECTIVE / SCIENTIFIC PURPOSE
Give all three models identical, leakage-free normalized evidence. The deliverable must be an independently verifiable contribution to the cross-subject comparison, not an overall project rewrite.

2. REQUIREMENT TRACEABILITY
REQ-014. Locate each cited requirement's acceptance statement in SPEC.md §7 and confirm the expected evidence before editing.

3. PRECONDITIONS / OWNERSHIP
T11–T12. **Owner:** Member 1; Member 2 checks fit scope. Verify predecessor outputs and their student reviews; do not begin if an applicable hard gate is blocked. Inspect current files before changing the planned paths.

4. EXACT IMPLEMENTATION
Implement fit across **all time steps of six train subjects only** using `float64` population statistics; save 18 means, original standard deviations, effective scales (1 when std <`1e-12`), flags, fitted subject IDs. Apply immutable stats to the train/validation/test `float32[N,200,18]` windows without mutating cleaned inputs.

5. CODE CHANGES / SAVED OUTPUTS
`wearsense/features.py`, `results/normalization/fold_<test_subject>.json`, `tests/test_normalization.py`. Use these PLAN.md paths if consistent with the inspected repository; otherwise identify existing equivalents and explain the minimal mapping. Preserve stable schemas, hashes and metadata as applicable.

6. AUTOMATED TESTS TO ADD AND RUN
Independent NumPy ddof=0 reference; add large offsets to val/test and confirm fitted stats/train outputs unaffected; constant channel stays finite; reject wrong fold stats or nonfinite cast. Write or extend focused pytest checks with independent reference values; run the relevant regression tests. Include failure-path/edge-case fixtures and a smoke command when the task has an executable interface.

7. INDEPENDENT SCIENTIFIC / STATISTICAL CHECK
Hand-compute population mean/std with ddof=0 across all 200 timesteps of training windows only; verify the 1e-12 scale fallback and finite output. Perturb all validation/test values and labels and show fit parameters are unchanged; never standardize separately by person/model.

8. EXPLICIT ACCEPTANCE CRITERIA
All eight fold scalers can be computed solely from roster-linked training windows, independently verified and saved. **Effort:** Medium. **Risk:** Inadvertent global/test scaling; **G4**. Additionally: All eight trained-fold scalers produce immutable, finite transforms with 18 training-only statistics. Never substitute a target predictive score or a synthetic result for these objective criteria.

9. CONSTRAINTS / OUT OF SCOPE
Do not fit on validation/test, use global or subject-specific statistics, or independently rescale RF features. Maintain the raw-data read-only rule, no participant/test leakage, no opportunistic extra model fits, and no unapproved change to frozen scientific constants. If implementation conflicts with SPEC.md, stop and present the precise contradiction.

10. REQUIRED WORKFLOW BEFORE AND AFTER CHANGES
Before changes: inspect relevant existing code, tests, git/worktree state and SPEC.md/PLAN.md; confirm dependencies and acceptance criteria; prefer the smallest maintainable change; preserve teammate-owned or completed components. If a proposed implementation contradicts SPEC.md, STOP, describe the conflict, and request a reviewed decision instead of silently changing requirements. Do not add unrelated features or unnecessary dependencies.
After changes: add focused tests; run them and relevant regressions, edge cases, and a smoke test when applicable; report exact executed commands with pass/fail output and distinguish UNEXECUTED from PASSED. Do not claim any unrun test passed. Summarize files modified, assumptions, limitations, follow-up documentation, reproducibility evidence and hash/paths. Do not modify unrelated code, auto-commit, or start the next task.

11. REQUIRED COMPLETION REPORT AND STOP
Provide (a) task ID/status, (b) files changed, (c) exact test/smoke commands and their observed results, (d) independent scientific check and numerical evidence, (e) produced outputs and provenance/hashes, (f) assumptions, exceptions, unexecuted tests and blockers, (g) docs/AI-use log changes required, (h) next task ID as a recommendation only. Human checkpoint: G4; record PASS / BLOCKED / CONDITIONAL, reviewer and checked artifact hashes. CONDITIONAL never overrides a P0 blocker. STOP and wait for student approval; do not begin the next task.
```

### T14 — Extract the exact ordered 72-feature RF representation

```text
TASK T14 — Extract the exact ordered 72-feature RF representation
Authoritative references: SPEC.md (REQ-015.); PLAN.md §D T14 and §E; INTERVIEW_DECISIONS.md where relevant. Use the finalized 11-class contract, not the superseded proposal.

1. OBJECTIVE / SCIENTIFIC PURPOSE
Supply the RF with predefined features from the very same normalized windows as CNN/LSTM. The deliverable must be an independently verifiable contribution to the cross-subject comparison, not an overall project rewrite.

2. REQUIREMENT TRACEABILITY
REQ-015. Locate each cited requirement's acceptance statement in SPEC.md §7 and confirm the expected evidence before editing.

3. PRECONDITIONS / OWNERSHIP
T13. **Owner:** Shared, Member 1 integration. Verify predecessor outputs and their student reviews; do not begin if an applicable hard gate is blocked. Inspect current files before changing the planned paths.

4. EXACT IMPLEMENTATION
For each of 18 ordered channels calculate **mean, std(ddof=0), min, max** over its 200 normalized samples, yielding finite `[N,72]` arrays. Name each statistic and store 18 channel→four contiguous feature-index groups. No frequency features, RMS, energy, or RF-only scaling.

5. CODE CHANGES / SAVED OUTPUTS
`wearsense/features.py`, feature/channel map CSV/JSON, `tests/test_features.py`. Use these PLAN.md paths if consistent with the inspected repository; otherwise identify existing equivalents and explain the minimal mapping. Preserve stable schemas, hashes and metadata as applicable.

6. AUTOMATED TESTS TO ADD AND RUN
Independent constant/ramp calculation; exact 18×4 ordering, 72 columns, location grouping and labels; reject nonfinite outputs; preserve source window ID order. Write or extend focused pytest checks with independent reference values; run the relevant regression tests. Include failure-path/edge-case fixtures and a smoke command when the task has an executable interface.

7. INDEPENDENT SCIENTIFIC / STATISTICAL CHECK
Calculate expected mean, population std, min and max from one constant and one ramp channel by hand; prove the 18 ordered contiguous groups of four RF features align to the documented channel map and normalized NN input. No extra features or RF-only preprocessing are allowed.

8. EXPLICIT ACCEPTANCE CRITERIA
Deterministic RF features match manually checked values on fixture windows. **Effort:** Small. **Risk:** Mismatched channels/feature order; **G4**. Additionally: Every window has exactly 72 finite ordered RF values with four-feature channel mapping. Never substitute a target predictive score or a synthetic result for these objective criteria.

9. CONSTRAINTS / OUT OF SCOPE
No extra features (RMS, energy, frequencies) and no additional RF scaling. Maintain the raw-data read-only rule, no participant/test leakage, no opportunistic extra model fits, and no unapproved change to frozen scientific constants. If implementation conflicts with SPEC.md, stop and present the precise contradiction.

10. REQUIRED WORKFLOW BEFORE AND AFTER CHANGES
Before changes: inspect relevant existing code, tests, git/worktree state and SPEC.md/PLAN.md; confirm dependencies and acceptance criteria; prefer the smallest maintainable change; preserve teammate-owned or completed components. If a proposed implementation contradicts SPEC.md, STOP, describe the conflict, and request a reviewed decision instead of silently changing requirements. Do not add unrelated features or unnecessary dependencies.
After changes: add focused tests; run them and relevant regressions, edge cases, and a smoke test when applicable; report exact executed commands with pass/fail output and distinguish UNEXECUTED from PASSED. Do not claim any unrun test passed. Summarize files modified, assumptions, limitations, follow-up documentation, reproducibility evidence and hash/paths. Do not modify unrelated code, auto-commit, or start the next task.

11. REQUIRED COMPLETION REPORT AND STOP
Provide (a) task ID/status, (b) files changed, (c) exact test/smoke commands and their observed results, (d) independent scientific check and numerical evidence, (e) produced outputs and provenance/hashes, (f) assumptions, exceptions, unexecuted tests and blockers, (g) docs/AI-use log changes required, (h) next task ID as a recommendation only. Human checkpoint: G4; record PASS / BLOCKED / CONDITIONAL, reviewer and checked artifact hashes. CONDITIONAL never overrides a P0 blocker. STOP and wait for student approval; do not begin the next task.
```

### T15 — Implement fixed-label scoring and supported-class scoring primitives

```text
TASK T15 — Implement fixed-label scoring and supported-class scoring primitives
Authoritative references: SPEC.md (REQ-026, REQ-027.); PLAN.md §D T15 and §E; INTERVIEW_DECISIONS.md where relevant. Use the finalized 11-class contract, not the superseded proposal.

1. OBJECTIVE / SCIENTIFIC PURPOSE
Make a trustworthy primary metric available before any model fitting. The deliverable must be an independently verifiable contribution to the cross-subject comparison, not an overall project rewrite.

2. REQUIREMENT TRACEABILITY
REQ-026, REQ-027. Locate each cited requirement's acceptance statement in SPEC.md §7 and confirm the expected evidence before editing.

3. PRECONDITIONS / OWNERSHIP
T02, T11. **Owner:** Member 2. Verify predecessor outputs and their student reviews; do not begin if an applicable hard gate is blocked. Inspect current files before changing the planned paths.

4. EXACT IMPLEMENTATION
Implement pooled 11-class macro-F1/accuracy on concatenated OOF labels; supported-class subject macro-F1 only over ground-truth-present classes; `zero_division=0`; per-class precision/recall/F1/support; preserve original-ID mapping. Do not implicitly infer the label set from predictions.

5. CODE CHANGES / SAVED OUTPUTS
`wearsense/evaluation.py`, metric fixtures, `tests/test_metrics.py`. Use these PLAN.md paths if consistent with the inspected repository; otherwise identify existing equivalents and explain the minimal mapping. Preserve stable schemas, hashes and metadata as applicable.

6. AUTOMATED TESTS TO ADD AND RUN
Hand-worked TP/FP/FN reference (2/1/1→2/3 F1); asymmetric class support fixture where pooled macro differs from mean subject F1; absent predicted-only class remains an error; missing all test windows rejected. Write or extend focused pytest checks with independent reference values; run the relevant regression tests. Include failure-path/edge-case fixtures and a smoke command when the task has an executable interface.

7. INDEPENDENT SCIENTIFIC / STATISTICAL CHECK
Use independent TP/FP/FN arithmetic (2,1,1 produces F1=2/3) for a class and fixed labels=0..10. Demonstrate pooled OOF macro-F1 differs from naive average per-subject F1 and per-subject denominator includes only ground-truth-present classes; predictions into absent classes remain errors.

8. EXPLICIT ACCEPTANCE CRITERIA
Independent arithmetic/scikit-learn references agree and no metric silently changes the 11-class denominator. **Effort:** Medium. **Risk:** Pseudoreplication or class-support errors; **G4**. Additionally: Both macro-F1 definitions are precisely specified and independently tested for absent classes. Never substitute a target predictive score or a synthetic result for these objective criteria.

9. CONSTRAINTS / OUT OF SCOPE
Do not implement full reporting or infer classes from observed y; keep independent metric routines. Maintain the raw-data read-only rule, no participant/test leakage, no opportunistic extra model fits, and no unapproved change to frozen scientific constants. If implementation conflicts with SPEC.md, stop and present the precise contradiction.

10. REQUIRED WORKFLOW BEFORE AND AFTER CHANGES
Before changes: inspect relevant existing code, tests, git/worktree state and SPEC.md/PLAN.md; confirm dependencies and acceptance criteria; prefer the smallest maintainable change; preserve teammate-owned or completed components. If a proposed implementation contradicts SPEC.md, STOP, describe the conflict, and request a reviewed decision instead of silently changing requirements. Do not add unrelated features or unnecessary dependencies.
After changes: add focused tests; run them and relevant regressions, edge cases, and a smoke test when applicable; report exact executed commands with pass/fail output and distinguish UNEXECUTED from PASSED. Do not claim any unrun test passed. Summarize files modified, assumptions, limitations, follow-up documentation, reproducibility evidence and hash/paths. Do not modify unrelated code, auto-commit, or start the next task.

11. REQUIRED COMPLETION REPORT AND STOP
Provide (a) task ID/status, (b) files changed, (c) exact test/smoke commands and their observed results, (d) independent scientific check and numerical evidence, (e) produced outputs and provenance/hashes, (f) assumptions, exceptions, unexecuted tests and blockers, (g) docs/AI-use log changes required, (h) next task ID as a recommendation only. Human checkpoint: G4; record PASS / BLOCKED / CONDITIONAL, reviewer and checked artifact hashes. CONDITIONAL never overrides a P0 blocker. STOP and wait for student approval; do not begin the next task.
```

### T16 — Implement RF candidate fitting and validation-only selection

```text
TASK T16 — Implement RF candidate fitting and validation-only selection
Authoritative references: SPEC.md (REQ-016, REQ-023, REQ-024.); PLAN.md §D T16 and §E; INTERVIEW_DECISIONS.md where relevant. Use the finalized 11-class contract, not the superseded proposal.

1. OBJECTIVE / SCIENTIFIC PURPOSE
Build the first genuinely trainable model on the shared interface. The deliverable must be an independently verifiable contribution to the cross-subject comparison, not an overall project rewrite.

2. REQUIREMENT TRACEABILITY
REQ-016, REQ-023, REQ-024. Locate each cited requirement's acceptance statement in SPEC.md §7 and confirm the expected evidence before editing.

3. PRECONDITIONS / OWNERSHIP
T14–T15. **Owner:** Shared; Member 2 reviews selection. Verify predecessor outputs and their student reviews; do not begin if an applicable hard gate is blocked. Inspect current files before changing the planned paths.

4. EXACT IMPLEMENTATION
Construct three RF variants differing *only* in `max_depth=10,20,None`; other settings `n_estimators=200`, `min_samples_leaf=2`, `max_features='sqrt'`, `bootstrap=True`, `class_weight='balanced'`, seed 42. Fit on six training subjects, score unweighted validation 11-class macro-F1, prefer depth 10→20→None on exact ties. Return already-fitted selected forest; no train+val retrain.

5. CODE CHANGES / SAVED OUTPUTS
`wearsense/models.py` RF factory, selection functions in `training.py`, RF unit tests. Use these PLAN.md paths if consistent with the inspected repository; otherwise identify existing equivalents and explain the minimal mapping. Preserve stable schemas, hashes and metadata as applicable.

6. AUTOMATED TESTS TO ADD AND RUN
Inspect scikit-learn fitted parameters/IDs; mocked validation ties; spy that fit sees no validation/test rows; exactly three candidate records on an approved fold. Write or extend focused pytest checks with independent reference values; run the relevant regression tests. Include failure-path/edge-case fixtures and a smoke command when the task has an executable interface.

7. INDEPENDENT SCIENTIFIC / STATISTICAL CHECK
Prove all three RF candidates use the identical training data, same class-weight convention and differ only in maximum depth. Validate ranking on validation macro-F1 alone; exact ties prefer 10, then 20, then None, and final use of the original six-subject trained forest.

8. EXPLICIT ACCEPTANCE CRITERIA
One RF fold produces three traceable candidate scores and one recorded winner with no test-dependent selection. **Effort:** Medium. **Risk:** Accidental tuning of unapproved RF settings; **G4**. Additionally: Exactly three RF validation records per fold and selected original fit are reproducible. Never substitute a target predictive score or a synthetic result for these objective criteria.

9. CONSTRAINTS / OUT OF SCOPE
Do not fit on validation/test, run primary RF LOSO, change fixed RF settings or increase the 3-config grid. Maintain the raw-data read-only rule, no participant/test leakage, no opportunistic extra model fits, and no unapproved change to frozen scientific constants. If implementation conflicts with SPEC.md, stop and present the precise contradiction.

10. REQUIRED WORKFLOW BEFORE AND AFTER CHANGES
Before changes: inspect relevant existing code, tests, git/worktree state and SPEC.md/PLAN.md; confirm dependencies and acceptance criteria; prefer the smallest maintainable change; preserve teammate-owned or completed components. If a proposed implementation contradicts SPEC.md, STOP, describe the conflict, and request a reviewed decision instead of silently changing requirements. Do not add unrelated features or unnecessary dependencies.
After changes: add focused tests; run them and relevant regressions, edge cases, and a smoke test when applicable; report exact executed commands with pass/fail output and distinguish UNEXECUTED from PASSED. Do not claim any unrun test passed. Summarize files modified, assumptions, limitations, follow-up documentation, reproducibility evidence and hash/paths. Do not modify unrelated code, auto-commit, or start the next task.

11. REQUIRED COMPLETION REPORT AND STOP
Provide (a) task ID/status, (b) files changed, (c) exact test/smoke commands and their observed results, (d) independent scientific check and numerical evidence, (e) produced outputs and provenance/hashes, (f) assumptions, exceptions, unexecuted tests and blockers, (g) docs/AI-use log changes required, (h) next task ID as a recommendation only. Human checkpoint: G4; record PASS / BLOCKED / CONDITIONAL, reviewer and checked artifact hashes. CONDITIONAL never overrides a P0 blocker. STOP and wait for student approval; do not begin the next task.
```

### T17 — Demonstrate the earliest synthetic RF end-to-end vertical slice

```text
TASK T17 — Demonstrate the earliest synthetic RF end-to-end vertical slice
Authoritative references: SPEC.md (REQ-011, REQ-016, REQ-025, REQ-026, REQ-038, REQ-039.); PLAN.md §D T17 and §E; INTERVIEW_DECISIONS.md where relevant. Use the finalized 11-class contract, not the superseded proposal.

1. OBJECTIVE / SCIENTIFIC PURPOSE
Prove data-to-prediction-to-metric integration *before* building neural trainers or running real test subjects. The deliverable must be an independently verifiable contribution to the cross-subject comparison, not an overall project rewrite.

2. REQUIREMENT TRACEABILITY
REQ-011, REQ-016, REQ-025, REQ-026, REQ-038, REQ-039. Locate each cited requirement's acceptance statement in SPEC.md §7 and confirm the expected evidence before editing.

3. PRECONDITIONS / OWNERSHIP
T03, T12–T16. **Owner:** Shared; Member 1 executes, Member 2 independently checks results. Verify predecessor outputs and their student reviews; do not begin if an applicable hard gate is blocked. Inspect current files before changing the planned paths.

4. EXACT IMPLEMENTATION
Generate a small **synthetic**, valid eight-person/11-class PAMAP2-shaped fixture and exercise one fold through source parsing, cleaning, preflight, assigned split, normalizer, RF features, RF fit, validation selection, held-out prediction, CSV save, and metric calculation. For smoke-only execution, abbreviated RF size is permitted **only in a separate synthetic test setting**. Nothing touches actual test labels or counts toward 72 fits.

5. CODE CHANGES / SAVED OUTPUTS
`tests/test_rf_smoke.py`, `results/smoke/rf/` artifacts with obvious `NON-SCIENTIFIC` marker. Use these PLAN.md paths if consistent with the inspected repository; otherwise identify existing equivalents and explain the minimal mapping. Preserve stable schemas, hashes and metadata as applicable.

6. AUTOMATED TESTS TO ADD AND RUN
Expected IDs/labels and score independently recomputed from saved synthetic predictions; failures fail closed; no `results/oof_predictions.csv` primary rows created. Write or extend focused pytest checks with independent reference values; run the relevant regression tests. Include failure-path/edge-case fixtures and a smoke command when the task has an executable interface.

7. INDEPENDENT SCIENTIFIC / STATISTICAL CHECK
Trace a synthetic window ID through 54-field parsing, bounded interpolation, subject split, normalizer, 72 RF statistics and final held-out OOF CSV; independently compute the metric from the saved predictions. Synthetic abbreviated fits are NON-SCIENTIFIC and may not count toward 72 real fits.

8. EXPLICIT ACCEPTANCE CRITERIA
A reviewer can follow one complete synthetic window into an auditable RF score. **Effort:** Medium. **Risk:** Synthetic results mistaken for empirical findings; **G4 first-pipeline gate**. Additionally: An entirely synthetic source→prediction→score trace passes, visibly labeled NON-SCIENTIFIC. Never substitute a target predictive score or a synthetic result for these objective criteria.

9. CONSTRAINTS / OUT OF SCOPE
Synthetic only; isolated results/smoke; no real-data test scores, no primary run claims. Maintain the raw-data read-only rule, no participant/test leakage, no opportunistic extra model fits, and no unapproved change to frozen scientific constants. If implementation conflicts with SPEC.md, stop and present the precise contradiction.

10. REQUIRED WORKFLOW BEFORE AND AFTER CHANGES
Before changes: inspect relevant existing code, tests, git/worktree state and SPEC.md/PLAN.md; confirm dependencies and acceptance criteria; prefer the smallest maintainable change; preserve teammate-owned or completed components. If a proposed implementation contradicts SPEC.md, STOP, describe the conflict, and request a reviewed decision instead of silently changing requirements. Do not add unrelated features or unnecessary dependencies.
After changes: add focused tests; run them and relevant regressions, edge cases, and a smoke test when applicable; report exact executed commands with pass/fail output and distinguish UNEXECUTED from PASSED. Do not claim any unrun test passed. Summarize files modified, assumptions, limitations, follow-up documentation, reproducibility evidence and hash/paths. Do not modify unrelated code, auto-commit, or start the next task.

11. REQUIRED COMPLETION REPORT AND STOP
Provide (a) task ID/status, (b) files changed, (c) exact test/smoke commands and their observed results, (d) independent scientific check and numerical evidence, (e) produced outputs and provenance/hashes, (f) assumptions, exceptions, unexecuted tests and blockers, (g) docs/AI-use log changes required, (h) next task ID as a recommendation only. Human checkpoint: G4; record PASS / BLOCKED / CONDITIONAL, reviewer and checked artifact hashes. CONDITIONAL never overrides a P0 blocker. STOP and wait for student approval; do not begin the next task.
```

### T18 — Implement and verify the three exact 1D CNN architectures

```text
TASK T18 — Implement and verify the three exact 1D CNN architectures
Authoritative references: SPEC.md (REQ-017.); PLAN.md §D T18 and §E; INTERVIEW_DECISIONS.md where relevant. Use the finalized 11-class contract, not the superseded proposal.

1. OBJECTIVE / SCIENTIFIC PURPOSE
Add the specified local-temporal-pattern model with no separate preprocessing path. The deliverable must be an independently verifiable contribution to the cross-subject comparison, not an overall project rewrite.

2. REQUIREMENT TRACEABILITY
REQ-017. Locate each cited requirement's acceptance statement in SPEC.md §7 and confirm the expected evidence before editing.

3. PRECONDITIONS / OWNERSHIP
T13, T17. **Owner:** **Member 1 / CNN lead**. Verify predecessor outputs and their student reviews; do not begin if an applicable hard gate is blocked. Inspect current files before changing the planned paths.

4. EXACT IMPLEMENTATION
Two convolution/BatchNorm/ReLU/max-pool blocks, `kernel=5,stride=1,padding=2`, widths `(32,64),(64,128),(128,256)`, adaptive average pool, dropout 0.3, final 11-logit linear head. `float32[B,18,200]`; no softmax in model and no added attention/extra blocks.

5. CODE CHANGES / SAVED OUTPUTS
CNN factory in `wearsense/models.py`, `tests/test_cnn.py`, model shape notes. Use these PLAN.md paths if consistent with the inspected repository; otherwise identify existing equivalents and explain the minimal mapping. Preserve stable schemas, hashes and metadata as applicable.

6. AUTOMATED TESTS TO ADD AND RUN
Each variant's first/second pooled shapes `[B,f1,100]`/`[B,f2,50]`, logits `[B,11]`, finite backward gradients; train/eval behaviors for BatchNorm/dropout. Write or extend focused pytest checks with independent reference values; run the relevant regression tests. Include failure-path/edge-case fixtures and a smoke command when the task has an executable interface.

7. INDEPENDENT SCIENTIFIC / STATISTICAL CHECK
Independently verify tensor transitions [B,18,200]→[B,f1,100]→[B,f2,50]→[B,11]; examine finite gradients, raw logits and BatchNorm running-state changes in train mode but not eval mode. A model accepting transposed [B,200,18] is a contract violation.

8. EXPLICIT ACCEPTANCE CRITERIA
All three configurations pass shape/gradient checks and consume the shared normalized input. **Effort:** Small. **Risk:** Channel/time transpose or train-mode bug; **G5**. Additionally: Each specified CNN shape and finite backward pass checks with no extra features. Never substitute a target predictive score or a synthetic result for these objective criteria.

9. CONSTRAINTS / OUT OF SCOPE
Do not write model-specific preprocessing/training loops, add other layers or tune against real test subjects. Maintain the raw-data read-only rule, no participant/test leakage, no opportunistic extra model fits, and no unapproved change to frozen scientific constants. If implementation conflicts with SPEC.md, stop and present the precise contradiction.

10. REQUIRED WORKFLOW BEFORE AND AFTER CHANGES
Before changes: inspect relevant existing code, tests, git/worktree state and SPEC.md/PLAN.md; confirm dependencies and acceptance criteria; prefer the smallest maintainable change; preserve teammate-owned or completed components. If a proposed implementation contradicts SPEC.md, STOP, describe the conflict, and request a reviewed decision instead of silently changing requirements. Do not add unrelated features or unnecessary dependencies.
After changes: add focused tests; run them and relevant regressions, edge cases, and a smoke test when applicable; report exact executed commands with pass/fail output and distinguish UNEXECUTED from PASSED. Do not claim any unrun test passed. Summarize files modified, assumptions, limitations, follow-up documentation, reproducibility evidence and hash/paths. Do not modify unrelated code, auto-commit, or start the next task.

11. REQUIRED COMPLETION REPORT AND STOP
Provide (a) task ID/status, (b) files changed, (c) exact test/smoke commands and their observed results, (d) independent scientific check and numerical evidence, (e) produced outputs and provenance/hashes, (f) assumptions, exceptions, unexecuted tests and blockers, (g) docs/AI-use log changes required, (h) next task ID as a recommendation only. Human checkpoint: G5; record PASS / BLOCKED / CONDITIONAL, reviewer and checked artifact hashes. CONDITIONAL never overrides a P0 blocker. STOP and wait for student approval; do not begin the next task.
```

### T19 — Implement and verify the three exact standalone LSTM architectures

```text
TASK T19 — Implement and verify the three exact standalone LSTM architectures
Authoritative references: SPEC.md (REQ-018.); PLAN.md §D T19 and §E; INTERVIEW_DECISIONS.md where relevant. Use the finalized 11-class contract, not the superseded proposal.

1. OBJECTIVE / SCIENTIFIC PURPOSE
Add the sequence-processing comparator without extra architecture complexity. The deliverable must be an independently verifiable contribution to the cross-subject comparison, not an overall project rewrite.

2. REQUIREMENT TRACEABILITY
REQ-018. Locate each cited requirement's acceptance statement in SPEC.md §7 and confirm the expected evidence before editing.

3. PRECONDITIONS / OWNERSHIP
T13, T17. **Owner:** **Member 2 / LSTM lead**; can proceed in parallel with T18. Verify predecessor outputs and their student reviews; do not begin if an applicable hard gate is blocked. Inspect current files before changing the planned paths.

4. EXACT IMPLEMENTATION
`nn.LSTM(input_size=18,hidden_size=32/64/128,num_layers=1,batch_first=True,bidirectional=False)`, use final hidden state per independent window, **explicit head** dropout 0.3, `Linear(h,11)`. Input `[B,200,18]`, never carry recurrent state between windows/subjects.

5. CODE CHANGES / SAVED OUTPUTS
LSTM factory in `wearsense/models.py`, `tests/test_lstm.py`, documented tensor contract. Use these PLAN.md paths if consistent with the inspected repository; otherwise identify existing equivalents and explain the minimal mapping. Preserve stable schemas, hashes and metadata as applicable.

6. AUTOMATED TESTS TO ADD AND RUN
Three variants output raw `[B,11]` logits with finite backward gradients; same sample in different batches does not inherit hidden state; actual head dropout verified; no unapproved bidirectionality/layers. Write or extend focused pytest checks with independent reference values; run the relevant regression tests. Include failure-path/edge-case fixtures and a smoke command when the task has an executable interface.

7. INDEPENDENT SCIENTIFIC / STATISTICAL CHECK
Verify [B,200,18] input and final hidden-state [B,h] produce [B,11] raw logits for h=32/64/128. Verify state resets for each independent window and dropout is external to the single-layer recurrent module, with no bidirectional or stacked path.

8. EXPLICIT ACCEPTANCE CRITERIA
Every LSTM configuration passes and shares the canonical window/label interface. **Effort:** Small. **Risk:** Misusing built-in one-layer LSTM dropout; **G5**. Additionally: Each specified LSTM shape/gradient/state isolation check with explicit dropout. Never substitute a target predictive score or a synthetic result for these objective criteria.

9. CONSTRAINTS / OUT OF SCOPE
No bidirectional/hybrid/stacked LSTMs, attention or state carried between independent windows. Maintain the raw-data read-only rule, no participant/test leakage, no opportunistic extra model fits, and no unapproved change to frozen scientific constants. If implementation conflicts with SPEC.md, stop and present the precise contradiction.

10. REQUIRED WORKFLOW BEFORE AND AFTER CHANGES
Before changes: inspect relevant existing code, tests, git/worktree state and SPEC.md/PLAN.md; confirm dependencies and acceptance criteria; prefer the smallest maintainable change; preserve teammate-owned or completed components. If a proposed implementation contradicts SPEC.md, STOP, describe the conflict, and request a reviewed decision instead of silently changing requirements. Do not add unrelated features or unnecessary dependencies.
After changes: add focused tests; run them and relevant regressions, edge cases, and a smoke test when applicable; report exact executed commands with pass/fail output and distinguish UNEXECUTED from PASSED. Do not claim any unrun test passed. Summarize files modified, assumptions, limitations, follow-up documentation, reproducibility evidence and hash/paths. Do not modify unrelated code, auto-commit, or start the next task.

11. REQUIRED COMPLETION REPORT AND STOP
Provide (a) task ID/status, (b) files changed, (c) exact test/smoke commands and their observed results, (d) independent scientific check and numerical evidence, (e) produced outputs and provenance/hashes, (f) assumptions, exceptions, unexecuted tests and blockers, (g) docs/AI-use log changes required, (h) next task ID as a recommendation only. Human checkpoint: G5; record PASS / BLOCKED / CONDITIONAL, reviewer and checked artifact hashes. CONDITIONAL never overrides a P0 blocker. STOP and wait for student approval; do not begin the next task.
```

### T20 — Implement training-only class weights and candidate seeding

```text
TASK T20 — Implement training-only class weights and candidate seeding
Authoritative references: SPEC.md (REQ-019, REQ-021.); PLAN.md §D T20 and §E; INTERVIEW_DECISIONS.md where relevant. Use the finalized 11-class contract, not the superseded proposal.

1. OBJECTIVE / SCIENTIFIC PURPOSE
Centralize two high-risk leakage and reproducibility contracts before writing a large training loop. The deliverable must be an independently verifiable contribution to the cross-subject comparison, not an overall project rewrite.

2. REQUIREMENT TRACEABILITY
REQ-019, REQ-021. Locate each cited requirement's acceptance statement in SPEC.md §7 and confirm the expected evidence before editing.

3. PRECONDITIONS / OWNERSHIP
T15, T18–T19. **Owner:** Shared; Member 2 checks statistics. Verify predecessor outputs and their student reviews; do not begin if an applicable hard gate is blocked. Inspect current files before changing the planned paths.

4. EXACT IMPLEMENTATION
Calculate positive 11-vector `w_c = N_train/(11*n_c)` using six training subjects only; attach to NN weighted cross-entropy (raw logits), leave validation scoring unweighted; use RF's fixed balanced setting. Reseed Python, NumPy, PyTorch, DataLoader shuffle generator for each fold/config at a documented point using protocol seed 42. Record hardware/determinism mode and backend exceptions. Initial DataLoader workers=0 as specified convention.

5. CODE CHANGES / SAVED OUTPUTS
`wearsense/training.py` utilities, seed/class-weight record fields, `tests/test_loss_seed.py`. Use these PLAN.md paths if consistent with the inspected repository; otherwise identify existing equivalents and explain the minimal mapping. Preserve stable schemas, hashes and metadata as applicable.

6. AUTOMATED TESTS TO ADD AND RUN
Independent class counts, missing-class failure, val/test label mutations cannot change training weights; same-environment repeated seeded CPU fixture matches initialization/mini-results. Write or extend focused pytest checks with independent reference values; run the relevant regression tests. Include failure-path/edge-case fixtures and a smoke command when the task has an executable interface.

7. INDEPENDENT SCIENTIFIC / STATISTICAL CHECK
Calculate weights N_train/(11*n_c) independently from one small six-subject label fixture. Confirm absent train class fails, validation/test labels cannot alter weights, the validation F1 remains unweighted, and reseeding gives order-independent seeded model initialization in identical CPU conditions.

8. EXPLICIT ACCEPTANCE CRITERIA
Both leads call a single audited weighting/seeding implementation. **Effort:** Medium. **Risk:** Seed leaking across candidate order; **G5**. Additionally: 11 weights and per-candidate seed records match independent calculations and reproducibility fixtures. Never substitute a target predictive score or a synthetic result for these objective criteria.

9. CONSTRAINTS / OUT OF SCOPE
Do not run full training, infer labels/weights from held-out data, or add multiple-seed search. Maintain the raw-data read-only rule, no participant/test leakage, no opportunistic extra model fits, and no unapproved change to frozen scientific constants. If implementation conflicts with SPEC.md, stop and present the precise contradiction.

10. REQUIRED WORKFLOW BEFORE AND AFTER CHANGES
Before changes: inspect relevant existing code, tests, git/worktree state and SPEC.md/PLAN.md; confirm dependencies and acceptance criteria; prefer the smallest maintainable change; preserve teammate-owned or completed components. If a proposed implementation contradicts SPEC.md, STOP, describe the conflict, and request a reviewed decision instead of silently changing requirements. Do not add unrelated features or unnecessary dependencies.
After changes: add focused tests; run them and relevant regressions, edge cases, and a smoke test when applicable; report exact executed commands with pass/fail output and distinguish UNEXECUTED from PASSED. Do not claim any unrun test passed. Summarize files modified, assumptions, limitations, follow-up documentation, reproducibility evidence and hash/paths. Do not modify unrelated code, auto-commit, or start the next task.

11. REQUIRED COMPLETION REPORT AND STOP
Provide (a) task ID/status, (b) files changed, (c) exact test/smoke commands and their observed results, (d) independent scientific check and numerical evidence, (e) produced outputs and provenance/hashes, (f) assumptions, exceptions, unexecuted tests and blockers, (g) docs/AI-use log changes required, (h) next task ID as a recommendation only. Human checkpoint: G5; record PASS / BLOCKED / CONDITIONAL, reviewer and checked artifact hashes. CONDITIONAL never overrides a P0 blocker. STOP and wait for student approval; do not begin the next task.
```

### T21 — Implement the shared NN train/evaluate epoch machinery

```text
TASK T21 — Implement the shared NN train/evaluate epoch machinery
Authoritative references: SPEC.md (REQ-020, REQ-029.); PLAN.md §D T21 and §E; INTERVIEW_DECISIONS.md where relevant. Use the finalized 11-class contract, not the superseded proposal.

1. OBJECTIVE / SCIENTIFIC PURPOSE
Ensure both architectures use the same, fully observable optimization rules. The deliverable must be an independently verifiable contribution to the cross-subject comparison, not an overall project rewrite.

2. REQUIREMENT TRACEABILITY
REQ-020, REQ-029. Locate each cited requirement's acceptance statement in SPEC.md §7 and confirm the expected evidence before editing.

3. PRECONDITIONS / OWNERSHIP
T18–T20. **Owner:** Member 1 builds, Member 2 cross-reviews on LSTM. Verify predecessor outputs and their student reviews; do not begin if an applicable hard gate is blocked. Inspect current files before changing the planned paths.

4. EXACT IMPLEMENTATION
One training loop using `Adam(lr=.001,weight_decay=.0001)` **not AdamW**, weighted CE, batch 64, train shuffle, global L2 clip=1.0 after backward and before step; no scheduler. Validate on all validation windows under `eval()`/`no_grad()` each epoch; record weighted training/validation CE (using a dataset-wide weighted numerator/denominator), unweighted validation 11-class macro-F1, finite gradients/logits/loss, duration, and epoch metadata. Cap 60 epochs; checkpoint selection added T22.

5. CODE CHANGES / SAVED OUTPUTS
NN epoch functions in `wearsense/training.py`, per-epoch CSV schema, `tests/test_training.py`. Use these PLAN.md paths if consistent with the inspected repository; otherwise identify existing equivalents and explain the minimal mapping. Preserve stable schemas, hashes and metadata as applicable.

6. AUTOMATED TESTS TO ADD AND RUN
Spy optimizer/gradient clip order, partial final batch, correct mode/dropout/BatchNorm, no test samples/gradient use, finite CE and recomputed weighted epoch mean. Write or extend focused pytest checks with independent reference values; run the relevant regression tests. Include failure-path/edge-case fixtures and a smoke command when the task has an executable interface.

7. INDEPENDENT SCIENTIFIC / STATISTICAL CHECK
Check order of backward → global gradient clip → Adam step; no test access, no validation gradients, and BatchNorm/dropout modes are correct. Recompute epoch-wide weighted CE from its weighted numerator/denominator, rather than averaging batch means incorrectly; ensure partial batch behavior.

8. EXPLICIT ACCEPTANCE CRITERIA
One synthetic epoch is correct for both models without divergent training code. **Effort:** Medium. **Risk:** Weighted loss averaging or mode error; **G5**. Additionally: Both networks complete one checked synthetic epoch with correct gradient/mode/loss behavior. Never substitute a target predictive score or a synthetic result for these objective criteria.

9. CONSTRAINTS / OUT OF SCOPE
Do not implement checkpoint selection yet, run 72 real fits or change optimization hyperparameters. Maintain the raw-data read-only rule, no participant/test leakage, no opportunistic extra model fits, and no unapproved change to frozen scientific constants. If implementation conflicts with SPEC.md, stop and present the precise contradiction.

10. REQUIRED WORKFLOW BEFORE AND AFTER CHANGES
Before changes: inspect relevant existing code, tests, git/worktree state and SPEC.md/PLAN.md; confirm dependencies and acceptance criteria; prefer the smallest maintainable change; preserve teammate-owned or completed components. If a proposed implementation contradicts SPEC.md, STOP, describe the conflict, and request a reviewed decision instead of silently changing requirements. Do not add unrelated features or unnecessary dependencies.
After changes: add focused tests; run them and relevant regressions, edge cases, and a smoke test when applicable; report exact executed commands with pass/fail output and distinguish UNEXECUTED from PASSED. Do not claim any unrun test passed. Summarize files modified, assumptions, limitations, follow-up documentation, reproducibility evidence and hash/paths. Do not modify unrelated code, auto-commit, or start the next task.

11. REQUIRED COMPLETION REPORT AND STOP
Provide (a) task ID/status, (b) files changed, (c) exact test/smoke commands and their observed results, (d) independent scientific check and numerical evidence, (e) produced outputs and provenance/hashes, (f) assumptions, exceptions, unexecuted tests and blockers, (g) docs/AI-use log changes required, (h) next task ID as a recommendation only. Human checkpoint: G5; record PASS / BLOCKED / CONDITIONAL, reviewer and checked artifact hashes. CONDITIONAL never overrides a P0 blocker. STOP and wait for student approval; do not begin the next task.
```

### T22 — Implement strict-best checkpointing, three-way selection, and fit logs

```text
TASK T22 — Implement strict-best checkpointing, three-way selection, and fit logs
Authoritative references: SPEC.md (REQ-022, REQ-023, REQ-024, REQ-030.); PLAN.md §D T22 and §E; INTERVIEW_DECISIONS.md where relevant. Use the finalized 11-class contract, not the superseded proposal.

1. OBJECTIVE / SCIENTIFIC PURPOSE
Make validation decisions deterministic, bounded and inspectable. The deliverable must be an independently verifiable contribution to the cross-subject comparison, not an overall project rewrite.

2. REQUIREMENT TRACEABILITY
REQ-022, REQ-023, REQ-024, REQ-030. Locate each cited requirement's acceptance statement in SPEC.md §7 and confirm the expected evidence before editing.

3. PRECONDITIONS / OWNERSHIP
T16, T20–T21. **Owner:** Member 2 (selection), Member 1 reviews. Verify predecessor outputs and their student reviews; do not begin if an applicable hard gate is blocked. Inspect current files before changing the planned paths.

4. EXACT IMPLEMENTATION
Save checkpoint only when validation F1 **strictly** improves; earliest tied epoch wins, patience counter increases on equality/worse; stop at 10 nonimprovements or epoch 60; restore best state. Compare each family's three candidates on best validation F1 and simpler-model exact tie ordering; RF uses single validation score/config. Store all winners/losers, reasons, epoch logs, statuses, train IDs and fit durations. No test input enters these functions; no postselection train+val refit.

5. CODE CHANGES / SAVED OUTPUTS
`training.py` selection/checkpoint helpers, `training_runs.csv`/`selection.csv` schemas, `tests/test_selection.py`. Use these PLAN.md paths if consistent with the inspected repository; otherwise identify existing equivalents and explain the minimal mapping. Preserve stable schemas, hashes and metadata as applicable.

6. AUTOMATED TESTS TO ADD AND RUN
Scripted score histories, epoch-one winner, exact ties/patience, missing checkpoint/nonfinite candidate failure, spy forbidding refit; assert 3 keys per family/fold. Write or extend focused pytest checks with independent reference values; run the relevant regression tests. Include failure-path/edge-case fixtures and a smoke command when the task has an executable interface.

7. INDEPENDENT SCIENTIFIC / STATISTICAL CHECK
Feed artificial validation-F1 histories to verify strict greater-than best, earliest tied epoch, patience=10, epoch cap=60 and best state restoration. Verify exact three-config ties select simpler models, test data never influences selection, and no refit after selection.

8. EXPLICIT ACCEPTANCE CRITERIA
Fake validation scores and real synthetic mini-fits produce the same predicted winners by approved rules. **Effort:** Medium. **Risk:** Last-epoch mistaken for best or silent failed-fit omission; **G5**. Additionally: Earliest-best and simpler-config selectors pass scripted tests and never expose test data. Never substitute a target predictive score or a synthetic result for these objective criteria.

9. CONSTRAINTS / OUT OF SCOPE
Do not use test outcomes, refit on train+validation, change selection metric or add primary fits. Maintain the raw-data read-only rule, no participant/test leakage, no opportunistic extra model fits, and no unapproved change to frozen scientific constants. If implementation conflicts with SPEC.md, stop and present the precise contradiction.

10. REQUIRED WORKFLOW BEFORE AND AFTER CHANGES
Before changes: inspect relevant existing code, tests, git/worktree state and SPEC.md/PLAN.md; confirm dependencies and acceptance criteria; prefer the smallest maintainable change; preserve teammate-owned or completed components. If a proposed implementation contradicts SPEC.md, STOP, describe the conflict, and request a reviewed decision instead of silently changing requirements. Do not add unrelated features or unnecessary dependencies.
After changes: add focused tests; run them and relevant regressions, edge cases, and a smoke test when applicable; report exact executed commands with pass/fail output and distinguish UNEXECUTED from PASSED. Do not claim any unrun test passed. Summarize files modified, assumptions, limitations, follow-up documentation, reproducibility evidence and hash/paths. Do not modify unrelated code, auto-commit, or start the next task.

11. REQUIRED COMPLETION REPORT AND STOP
Provide (a) task ID/status, (b) files changed, (c) exact test/smoke commands and their observed results, (d) independent scientific check and numerical evidence, (e) produced outputs and provenance/hashes, (f) assumptions, exceptions, unexecuted tests and blockers, (g) docs/AI-use log changes required, (h) next task ID as a recommendation only. Human checkpoint: G5; record PASS / BLOCKED / CONDITIONAL, reviewer and checked artifact hashes. CONDITIONAL never overrides a P0 blocker. STOP and wait for student approval; do not begin the next task.
```

### T23 — Run a CPU-only synthetic three-model end-to-end smoke

```text
TASK T23 — Run a CPU-only synthetic three-model end-to-end smoke
Authoritative references: SPEC.md (REQ-017–REQ-025, REQ-029, REQ-039.); PLAN.md §D T23 and §E; INTERVIEW_DECISIONS.md where relevant. Use the finalized 11-class contract, not the superseded proposal.

1. OBJECTIVE / SCIENTIFIC PURPOSE
Verify all architectures, features, labels, folds, checkpoint and CSV interfaces together before spending primary compute. The deliverable must be an independently verifiable contribution to the cross-subject comparison, not an overall project rewrite.

2. REQUIREMENT TRACEABILITY
REQ-017–REQ-025, REQ-029, REQ-039. Locate each cited requirement's acceptance statement in SPEC.md §7 and confirm the expected evidence before editing.

3. PRECONDITIONS / OWNERSHIP
T17–T22. **Owner:** Shared, both independently inspect. Verify predecessor outputs and their student reviews; do not begin if an applicable hard gate is blocked. Inspect current files before changing the planned paths.

4. EXACT IMPLEMENTATION
Using eight synthetic participants and all 11 classes, exercise **one** complete split: cleaning, scaling, RF/CNN/LSTM short test fits, validation selection, checkpoint reload, test predictions, metrics/figure inputs. Deliberately abbreviated epochs and tree count are allowed **only** in marked synthetic smoke config, never primary config. Also test one injected participant leak, invalid tensor shape, normalizer contamination and duplicate OOF ID.

5. CODE CHANGES / SAVED OUTPUTS
`tests/test_full_smoke.py`, `results/smoke/three_model/` and optional toy plots. Use these PLAN.md paths if consistent with the inspected repository; otherwise identify existing equivalents and explain the minimal mapping. Preserve stable schemas, hashes and metadata as applicable.

6. AUTOMATED TESTS TO ADD AND RUN
CPU-only success with finite logits/metrics, identical source window ID lists, independent metric recomputation and strict isolation from primary `results/`; negative fixtures fail. Write or extend focused pytest checks with independent reference values; run the relevant regression tests. Include failure-path/edge-case fixtures and a smoke command when the task has an executable interface.

7. INDEPENDENT SCIENTIFIC / STATISTICAL CHECK
Independently count shared synthetic test window IDs and one prediction per family/window; verify all three model input shapes, class logits/forest predictions, checkpoint restore and saved metric references. Inject participant leakage and duplicate OOF keys to show failure is detected, not hidden.

8. EXPLICIT ACCEPTANCE CRITERIA
One synthetic held-out subject has exactly one saved prediction per model/window and reviewer can trace each step. **Effort:** Medium. **Risk:** LSTM runtime or model-interface mismatch; **G5**. Additionally: One complete synthetic 3-family fold passes; all negative leakage/data-integrity tests reject bad fixtures. Never substitute a target predictive score or a synthetic result for these objective criteria.

9. CONSTRAINTS / OUT OF SCOPE
Synthetic shortened fits only, never pass demo artifacts to primary metrics or overwrite frozen evidence. Maintain the raw-data read-only rule, no participant/test leakage, no opportunistic extra model fits, and no unapproved change to frozen scientific constants. If implementation conflicts with SPEC.md, stop and present the precise contradiction.

10. REQUIRED WORKFLOW BEFORE AND AFTER CHANGES
Before changes: inspect relevant existing code, tests, git/worktree state and SPEC.md/PLAN.md; confirm dependencies and acceptance criteria; prefer the smallest maintainable change; preserve teammate-owned or completed components. If a proposed implementation contradicts SPEC.md, STOP, describe the conflict, and request a reviewed decision instead of silently changing requirements. Do not add unrelated features or unnecessary dependencies.
After changes: add focused tests; run them and relevant regressions, edge cases, and a smoke test when applicable; report exact executed commands with pass/fail output and distinguish UNEXECUTED from PASSED. Do not claim any unrun test passed. Summarize files modified, assumptions, limitations, follow-up documentation, reproducibility evidence and hash/paths. Do not modify unrelated code, auto-commit, or start the next task.

11. REQUIRED COMPLETION REPORT AND STOP
Provide (a) task ID/status, (b) files changed, (c) exact test/smoke commands and their observed results, (d) independent scientific check and numerical evidence, (e) produced outputs and provenance/hashes, (f) assumptions, exceptions, unexecuted tests and blockers, (g) docs/AI-use log changes required, (h) next task ID as a recommendation only. Human checkpoint: G5; record PASS / BLOCKED / CONDITIONAL, reviewer and checked artifact hashes. CONDITIONAL never overrides a P0 blocker. STOP and wait for student approval; do not begin the next task.
```

### T24 — Implement robust model serialization, manifests, freeze, and correction rules

```text
TASK T24 — Implement robust model serialization, manifests, freeze, and correction rules
Authoritative references: SPEC.md (REQ-035, REQ-036, REQ-037.); PLAN.md §D T24 and §E; INTERVIEW_DECISIONS.md where relevant. Use the finalized 11-class contract, not the superseded proposal.

1. OBJECTIVE / SCIENTIFIC PURPOSE
Make the next scientific execution immutable, recoverable and independently auditable. The deliverable must be an independently verifiable contribution to the cross-subject comparison, not an overall project rewrite.

2. REQUIREMENT TRACEABILITY
REQ-035, REQ-036, REQ-037. Locate each cited requirement's acceptance statement in SPEC.md §7 and confirm the expected evidence before editing.

3. PRECONDITIONS / OWNERSHIP
T03, T12, T22–T23. **Owner:** Member 1 implementation; Member 2 validates provenance. Verify predecessor outputs and their student reviews; do not begin if an applicable hard gate is blocked. Inspect current files before changing the planned paths.

4. EXACT IMPLEMENTATION
Save each selected CNN/LSTM `state_dict` with architecture/config/normalizer reference; RF via joblib; SHA-256, byte size, seed, fold/subject roster, epoch, versioned run identity; record raw/config/split/source/environment hashes and pre-test freeze. Use atomic writes; reject a mutated source/config/split or corrupted model; explicitly mark partial runs `INCOMPLETE`/`FAILED`, log confirmed bugs and the **entire affected** rerun scope without cherry-picking. Preserve previous version on correction.

5. CODE CHANGES / SAVED OUTPUTS
`wearsense/storage.py`, `results/manifest.json`, `results/experiment_log.md`, model metadata, `tests/test_storage.py`. Use these PLAN.md paths if consistent with the inspected repository; otherwise identify existing equivalents and explain the minimal mapping. Preserve stable schemas, hashes and metadata as applicable.

6. AUTOMATED TESTS TO ADD AND RUN
Reload on CPU and reproduce synthetic predictions; mutate raw hash/grid/roster; interrupt a write; verify nonzero refusal and no stale/new results mixing; test rerun provenance. Write or extend focused pytest checks with independent reference values; run the relevant regression tests. Include failure-path/edge-case fixtures and a smoke command when the task has an executable interface.

7. INDEPENDENT SCIENTIFIC / STATISTICAL CHECK
Check a selected synthetic artifact reloads on CPU and gives the same class predictions. Change source/config/split hash or corrupt a checkpoint and verify fail-closed behavior; a corrected experiment retains historical failures and reruns all affected fits without cherry-picking.

8. EXPLICIT ACCEPTANCE CRITERIA
Selected artifacts and frozen hashes can be verified mechanically. **Effort:** Medium. **Risk:** Corrupt checkpoints or resumed runs mixing versions; **G5**. Additionally: Tampered or incomplete artifacts fail closed and original version remains retrievable. Never substitute a target predictive score or a synthetic result for these objective criteria.

9. CONSTRAINTS / OUT OF SCOPE
Do not modify raw inputs, rewrite prior runs, silently overwrite a frozen config or fix bugs by choosing favorable folds. Maintain the raw-data read-only rule, no participant/test leakage, no opportunistic extra model fits, and no unapproved change to frozen scientific constants. If implementation conflicts with SPEC.md, stop and present the precise contradiction.

10. REQUIRED WORKFLOW BEFORE AND AFTER CHANGES
Before changes: inspect relevant existing code, tests, git/worktree state and SPEC.md/PLAN.md; confirm dependencies and acceptance criteria; prefer the smallest maintainable change; preserve teammate-owned or completed components. If a proposed implementation contradicts SPEC.md, STOP, describe the conflict, and request a reviewed decision instead of silently changing requirements. Do not add unrelated features or unnecessary dependencies.
After changes: add focused tests; run them and relevant regressions, edge cases, and a smoke test when applicable; report exact executed commands with pass/fail output and distinguish UNEXECUTED from PASSED. Do not claim any unrun test passed. Summarize files modified, assumptions, limitations, follow-up documentation, reproducibility evidence and hash/paths. Do not modify unrelated code, auto-commit, or start the next task.

11. REQUIRED COMPLETION REPORT AND STOP
Provide (a) task ID/status, (b) files changed, (c) exact test/smoke commands and their observed results, (d) independent scientific check and numerical evidence, (e) produced outputs and provenance/hashes, (f) assumptions, exceptions, unexecuted tests and blockers, (g) docs/AI-use log changes required, (h) next task ID as a recommendation only. Human checkpoint: G5; record PASS / BLOCKED / CONDITIONAL, reviewer and checked artifact hashes. CONDITIONAL never overrides a P0 blocker. STOP and wait for student approval; do not begin the next task.
```

### T25 — Wire the primary runner, final pre-test gate, and OOF writers

```text
TASK T25 — Wire the primary runner, final pre-test gate, and OOF writers
Authoritative references: SPEC.md (REQ-011, REQ-023–REQ-025, REQ-030, REQ-036–REQ-039.); PLAN.md §D T25 and §E; INTERVIEW_DECISIONS.md where relevant. Use the finalized 11-class contract, not the superseded proposal.

1. OBJECTIVE / SCIENTIFIC PURPOSE
Turn verified parts into one reproducible, bounded scientific execution procedure. The deliverable must be an independently verifiable contribution to the cross-subject comparison, not an overall project rewrite.

2. REQUIREMENT TRACEABILITY
REQ-011, REQ-023–REQ-025, REQ-030, REQ-036–REQ-039. Locate each cited requirement's acceptance statement in SPEC.md §7 and confirm the expected evidence before editing.

3. PRECONDITIONS / OWNERSHIP
T12–T24. **Owner:** Shared, both approve launch. Verify predecessor outputs and their student reviews; do not begin if an applicable hard gate is blocked. Inspect current files before changing the planned paths.

4. EXACT IMPLEMENTATION
`run` verifies matching passed real-data preflight, reviewed config/roster/source/code/env hashes and frozen snapshot; for each fold loads one clean window index and one fold scaler, trains the **three fixed candidates** for each family, selects by validation, stores selected model and one held-out prediction set, logging status per expected key. Never fit selected model on validation. `analyze` remains independent and nontraining. Design interruption handling to resume **only** verified missing work on the same frozen run, or to create a new version and consistently rerun all affected experiments after genuine bugs. No model-selection feedback from test score is exposed to control the run.

5. CODE CHANGES / SAVED OUTPUTS
complete `__main__.py` orchestration, `training_runs.csv`, `selection.csv`, `oof_predictions.csv` writers and manifest schema; CLI/integration tests. Use these PLAN.md paths if consistent with the inspected repository; otherwise identify existing equivalents and explain the minimal mapping. Preserve stable schemas, hashes and metadata as applicable.

6. AUTOMATED TESTS TO ADD AND RUN
Synthetic 8-fold roster and one-fold abbreviated full-run rehearsal; assert exactly 72 expected keys and 24 selected test model/fold sets in final accounting; test tamper/duplicate/missing records and CLI refusal before PASS. Keep synthetic results out of primary paths. Write or extend focused pytest checks with independent reference values; run the relevant regression tests. Include failure-path/edge-case fixtures and a smoke command when the task has an executable interface.

7. INDEPENDENT SCIENTIFIC / STATISTICAL CHECK
Use the frozen eight subject assignments, shared windows and per-fold training-only scalers. Validate there are 8×3×3=72 planned fit keys, 8×3=24 selected model/test-fold outputs, exactly one prediction per (family,window_id) and no test-derived configuration feedback.

8. EXPLICIT ACCEPTANCE CRITERIA
**G5**: both students approve real-data preflight, schemas, code review, frozen artifacts, compute estimate and permitted AI use; no primary fitting yet. **Effort:** Medium. **Risk:** Heavy full-run cost, data contamination, or insufficient compute; human approval required before next task. Additionally: The planned-run key schema is deterministic and G5 has a human release path with zero real fits launched in this task. Never substitute a target predictive score or a synthetic result for these objective criteria.

9. CONSTRAINTS / OUT OF SCOPE
Implement and test runner; DO NOT launch full real run until the human G5 release. Maintain the raw-data read-only rule, no participant/test leakage, no opportunistic extra model fits, and no unapproved change to frozen scientific constants. If implementation conflicts with SPEC.md, stop and present the precise contradiction.

10. REQUIRED WORKFLOW BEFORE AND AFTER CHANGES
Before changes: inspect relevant existing code, tests, git/worktree state and SPEC.md/PLAN.md; confirm dependencies and acceptance criteria; prefer the smallest maintainable change; preserve teammate-owned or completed components. If a proposed implementation contradicts SPEC.md, STOP, describe the conflict, and request a reviewed decision instead of silently changing requirements. Do not add unrelated features or unnecessary dependencies.
After changes: add focused tests; run them and relevant regressions, edge cases, and a smoke test when applicable; report exact executed commands with pass/fail output and distinguish UNEXECUTED from PASSED. Do not claim any unrun test passed. Summarize files modified, assumptions, limitations, follow-up documentation, reproducibility evidence and hash/paths. Do not modify unrelated code, auto-commit, or start the next task.

11. REQUIRED COMPLETION REPORT AND STOP
Provide (a) task ID/status, (b) files changed, (c) exact test/smoke commands and their observed results, (d) independent scientific check and numerical evidence, (e) produced outputs and provenance/hashes, (f) assumptions, exceptions, unexecuted tests and blockers, (g) docs/AI-use log changes required, (h) next task ID as a recommendation only. Human checkpoint: G5; record PASS / BLOCKED / CONDITIONAL, reviewer and checked artifact hashes. CONDITIONAL never overrides a P0 blocker. STOP and wait for student approval; do not begin the next task.
```

### T26 — Execute and verify all eight RF primary folds

```text
TASK T26 — Execute and verify all eight RF primary folds
Authoritative references: SPEC.md (REQ-016, REQ-023–REQ-025, REQ-030, REQ-034–REQ-036.); PLAN.md §D T26 and §E; INTERVIEW_DECISIONS.md where relevant. Use the finalized 11-class contract, not the superseded proposal.

1. OBJECTIVE / SCIENTIFIC PURPOSE
Complete the predefined forest baseline using the frozen study inputs. The deliverable must be an independently verifiable contribution to the cross-subject comparison, not an overall project rewrite.

2. REQUIREMENT TRACEABILITY
REQ-016, REQ-023–REQ-025, REQ-030, REQ-034–REQ-036. Locate each cited requirement's acceptance statement in SPEC.md §7 and confirm the expected evidence before editing.

3. PRECONDITIONS / OWNERSHIP
T25, **G5 approved**. **Owner:** Shared RF; Member 2 reviews selection ledger. Verify predecessor outputs and their student reviews; do not begin if an applicable hard gate is blocked. Inspect current files before changing the planned paths.

4. EXACT IMPLEMENTATION
Execute exactly eight RF folds × depths 10/20/None = **24 primary fits** through the frozen runner; fit six-subject data, select on one validation subject, save selected already-fitted forest and held-out predictions for each test subject. Record time and provenance. It is permissible to schedule computation in verified batches, but not to change the grid or use test metrics to decide which folds finish.

5. CODE CHANGES / SAVED OUTPUTS
24 RF fit/selection rows, 8 selected RF model artifacts, RF OOF rows, logged statuses. Use these PLAN.md paths if consistent with the inspected repository; otherwise identify existing equivalents and explain the minimal mapping. Preserve stable schemas, hashes and metadata as applicable.

6. AUTOMATED TESTS TO ADD AND RUN
24 unique planned RF keys; each model/fold has three finite validation scores, one selected config and only test-subject predictions; no duplicate/missing window IDs; reload/CPU prediction equality. Write or extend focused pytest checks with independent reference values; run the relevant regression tests. Include failure-path/edge-case fixtures and a smoke command when the task has an executable interface.

7. INDEPENDENT SCIENTIFIC / STATISTICAL CHECK
For eight RF folds, verify 24 distinct full-size 200-tree fits, eight validation-selected forests and each test subject held out once; validate exact test window IDs and saved CPU reload predictions. Training wall time and provenance must be actual, not estimates or synthetic results.

8. EXPLICIT ACCEPTANCE CRITERIA
All eight RF test people have full prediction coverage and no partial results are represented as complete. **Effort:** Large (mostly CPU computation). **Risk:** RF runtime/memory; **G6 fit audit**, no outcome-driven changes. Additionally: Eight RF test participants covered, 24 finished full-spec fits, eight reloaded selected models and complete RF OOF. Never substitute a target predictive score or a synthetic result for these objective criteria.

9. CONSTRAINTS / OUT OF SCOPE
No new RF hyperparameters, data/roster changes, selective partial success or extra unplanned fits. Maintain the raw-data read-only rule, no participant/test leakage, no opportunistic extra model fits, and no unapproved change to frozen scientific constants. If implementation conflicts with SPEC.md, stop and present the precise contradiction.

10. REQUIRED WORKFLOW BEFORE AND AFTER CHANGES
Before changes: inspect relevant existing code, tests, git/worktree state and SPEC.md/PLAN.md; confirm dependencies and acceptance criteria; prefer the smallest maintainable change; preserve teammate-owned or completed components. If a proposed implementation contradicts SPEC.md, STOP, describe the conflict, and request a reviewed decision instead of silently changing requirements. Do not add unrelated features or unnecessary dependencies.
After changes: add focused tests; run them and relevant regressions, edge cases, and a smoke test when applicable; report exact executed commands with pass/fail output and distinguish UNEXECUTED from PASSED. Do not claim any unrun test passed. Summarize files modified, assumptions, limitations, follow-up documentation, reproducibility evidence and hash/paths. Do not modify unrelated code, auto-commit, or start the next task.

11. REQUIRED COMPLETION REPORT AND STOP
Provide (a) task ID/status, (b) files changed, (c) exact test/smoke commands and their observed results, (d) independent scientific check and numerical evidence, (e) produced outputs and provenance/hashes, (f) assumptions, exceptions, unexecuted tests and blockers, (g) docs/AI-use log changes required, (h) next task ID as a recommendation only. Human checkpoint: G6; record PASS / BLOCKED / CONDITIONAL, reviewer and checked artifact hashes. CONDITIONAL never overrides a P0 blocker. STOP and wait for student approval; do not begin the next task.
```

### T27 — Execute and verify all eight CNN primary folds

```text
TASK T27 — Execute and verify all eight CNN primary folds
Authoritative references: SPEC.md (REQ-017, REQ-019–REQ-025, REQ-029–REQ-030, REQ-034–REQ-036.); PLAN.md §D T27 and §E; INTERVIEW_DECISIONS.md where relevant. Use the finalized 11-class contract, not the superseded proposal.

1. OBJECTIVE / SCIENTIFIC PURPOSE
Complete the specified convolutional comparison under identical folds and evidence. The deliverable must be an independently verifiable contribution to the cross-subject comparison, not an overall project rewrite.

2. REQUIREMENT TRACEABILITY
REQ-017, REQ-019–REQ-025, REQ-029–REQ-030, REQ-034–REQ-036. Locate each cited requirement's acceptance statement in SPEC.md §7 and confirm the expected evidence before editing.

3. PRECONDITIONS / OWNERSHIP
T25, **G5 approved**; logically independent of T26 computation after shared inputs freeze. **Owner:** Member 1 / CNN; Member 2 cross-reviews. Verify predecessor outputs and their student reviews; do not begin if an applicable hard gate is blocked. Inspect current files before changing the planned paths.

4. EXACT IMPLEMENTATION
Execute 8×3 = **24 CNN fits** with fixed 60-epoch cap, patience 10, train-only weights/stats and seed 42. Record full train/validation loss and F1 histories; test only each restored selected checkpoint, save all held-out predictions, timings, model/normalizer hashes.

5. CODE CHANGES / SAVED OUTPUTS
24 CNN fit histories/selection rows, 8 selected checkpoints, CNN OOF entries, measured wall times. Use these PLAN.md paths if consistent with the inspected repository; otherwise identify existing equivalents and explain the minimal mapping. Preserve stable schemas, hashes and metadata as applicable.

6. AUTOMATED TESTS TO ADD AND RUN
Each fold has three candidate logs, earliest-best checkpoint, finite losses, correct shapes, disjoint IDs and complete test windows; selected reload reproduces predictions. Write or extend focused pytest checks with independent reference values; run the relevant regression tests. Include failure-path/edge-case fixtures and a smoke command when the task has an executable interface.

7. INDEPENDENT SCIENTIFIC / STATISTICAL CHECK
Across eight CNN folds, check 24 candidate histories, eight earliest-best checkpoints, valid train-only class weights/scalers, finite losses and exact shared OOF keys. Confirm all 24 candidates used the fixed 60-epoch/patience-10 rule rather than changing budgets based on test outcomes.

8. EXPLICIT ACCEPTANCE CRITERIA
CNN has all eight held-out test sets and complete training histories. **Effort:** Large (compute). **Risk:** CUDA/CPU time, gradient instability; failure is logged, not disguised by grid change; **G6**. Additionally: Eight CNN test participants covered, 24 candidate histories, eight reloadable checkpoints and complete CNN OOF. Never substitute a target predictive score or a synthetic result for these objective criteria.

9. CONSTRAINTS / OUT OF SCOPE
No real test-driven tuning, unapproved optimizer change, extra architectures/seeds or skipping folds. Maintain the raw-data read-only rule, no participant/test leakage, no opportunistic extra model fits, and no unapproved change to frozen scientific constants. If implementation conflicts with SPEC.md, stop and present the precise contradiction.

10. REQUIRED WORKFLOW BEFORE AND AFTER CHANGES
Before changes: inspect relevant existing code, tests, git/worktree state and SPEC.md/PLAN.md; confirm dependencies and acceptance criteria; prefer the smallest maintainable change; preserve teammate-owned or completed components. If a proposed implementation contradicts SPEC.md, STOP, describe the conflict, and request a reviewed decision instead of silently changing requirements. Do not add unrelated features or unnecessary dependencies.
After changes: add focused tests; run them and relevant regressions, edge cases, and a smoke test when applicable; report exact executed commands with pass/fail output and distinguish UNEXECUTED from PASSED. Do not claim any unrun test passed. Summarize files modified, assumptions, limitations, follow-up documentation, reproducibility evidence and hash/paths. Do not modify unrelated code, auto-commit, or start the next task.

11. REQUIRED COMPLETION REPORT AND STOP
Provide (a) task ID/status, (b) files changed, (c) exact test/smoke commands and their observed results, (d) independent scientific check and numerical evidence, (e) produced outputs and provenance/hashes, (f) assumptions, exceptions, unexecuted tests and blockers, (g) docs/AI-use log changes required, (h) next task ID as a recommendation only. Human checkpoint: G6; record PASS / BLOCKED / CONDITIONAL, reviewer and checked artifact hashes. CONDITIONAL never overrides a P0 blocker. STOP and wait for student approval; do not begin the next task.
```

### T28 — Execute and verify all eight LSTM primary folds

```text
TASK T28 — Execute and verify all eight LSTM primary folds
Authoritative references: SPEC.md (REQ-018–REQ-025, REQ-029–REQ-030, REQ-034–REQ-036.); PLAN.md §D T28 and §E; INTERVIEW_DECISIONS.md where relevant. Use the finalized 11-class contract, not the superseded proposal.

1. OBJECTIVE / SCIENTIFIC PURPOSE
Complete the recurrent comparator without changing any frozen conditions. The deliverable must be an independently verifiable contribution to the cross-subject comparison, not an overall project rewrite.

2. REQUIREMENT TRACEABILITY
REQ-018–REQ-025, REQ-029–REQ-030, REQ-034–REQ-036. Locate each cited requirement's acceptance statement in SPEC.md §7 and confirm the expected evidence before editing.

3. PRECONDITIONS / OWNERSHIP
T25, **G5 approved**; can execute independently of T26–T27 subject to compute capacity. **Owner:** Member 2 / LSTM; Member 1 cross-reviews. Verify predecessor outputs and their student reviews; do not begin if an applicable hard gate is blocked. Inspect current files before changing the planned paths.

4. EXACT IMPLEMENTATION
Execute 8×3 = **24 single-layer LSTM fits** using same windows, scaler, seed, weighted loss, optimizer/early-stop settings and validation assignment as CNN; save full histories, selected already-fitted checkpoints, held-out predictions and timings.

5. CODE CHANGES / SAVED OUTPUTS
24 LSTM candidate records/histories, 8 selected checkpoints, LSTM OOF entries, runtime records. Use these PLAN.md paths if consistent with the inspected repository; otherwise identify existing equivalents and explain the minimal mapping. Preserve stable schemas, hashes and metadata as applicable.

6. AUTOMATED TESTS TO ADD AND RUN
Check no hidden state crossing windows, correct final-hidden representation and dropout; each fold logs three candidates, correct early stopping and exactly one test prediction per eligible window; checkpoint reload parity. Write or extend focused pytest checks with independent reference values; run the relevant regression tests. Include failure-path/edge-case fixtures and a smoke command when the task has an executable interface.

7. INDEPENDENT SCIENTIFIC / STATISTICAL CHECK
Across eight LSTM folds, independently inspect 24 candidate histories, state reset, final-hidden selection, dropout, clipping and checkpoint reload. Confirm same test people/window IDs/11-class definitions as RF/CNN, and do not omit a slow or low-performing participant.

8. EXPLICIT ACCEPTANCE CRITERIA
LSTM has all eight held-out test sets and complete histories. **Effort:** Large (compute, potential bottleneck). **Risk:** Recurrent training time; **G6**. Additionally: Eight LSTM test participants covered, 24 candidate histories, eight reloadable checkpoints and complete LSTM OOF. Never substitute a target predictive score or a synthetic result for these objective criteria.

9. CONSTRAINTS / OUT OF SCOPE
No widening grid to rescue performance, no alternate model or filtering of difficult participants. Maintain the raw-data read-only rule, no participant/test leakage, no opportunistic extra model fits, and no unapproved change to frozen scientific constants. If implementation conflicts with SPEC.md, stop and present the precise contradiction.

10. REQUIRED WORKFLOW BEFORE AND AFTER CHANGES
Before changes: inspect relevant existing code, tests, git/worktree state and SPEC.md/PLAN.md; confirm dependencies and acceptance criteria; prefer the smallest maintainable change; preserve teammate-owned or completed components. If a proposed implementation contradicts SPEC.md, STOP, describe the conflict, and request a reviewed decision instead of silently changing requirements. Do not add unrelated features or unnecessary dependencies.
After changes: add focused tests; run them and relevant regressions, edge cases, and a smoke test when applicable; report exact executed commands with pass/fail output and distinguish UNEXECUTED from PASSED. Do not claim any unrun test passed. Summarize files modified, assumptions, limitations, follow-up documentation, reproducibility evidence and hash/paths. Do not modify unrelated code, auto-commit, or start the next task.

11. REQUIRED COMPLETION REPORT AND STOP
Provide (a) task ID/status, (b) files changed, (c) exact test/smoke commands and their observed results, (d) independent scientific check and numerical evidence, (e) produced outputs and provenance/hashes, (f) assumptions, exceptions, unexecuted tests and blockers, (g) docs/AI-use log changes required, (h) next task ID as a recommendation only. Human checkpoint: G6; record PASS / BLOCKED / CONDITIONAL, reviewer and checked artifact hashes. CONDITIONAL never overrides a P0 blocker. STOP and wait for student approval; do not begin the next task.
```

### T29 — Audit 72 fits, OOF completeness, selected artifacts, and run status

```text
TASK T29 — Audit 72 fits, OOF completeness, selected artifacts, and run status
Authoritative references: SPEC.md (REQ-024–REQ-025, REQ-030, REQ-035–REQ-037, REQ-039.); PLAN.md §D T29 and §E; INTERVIEW_DECISIONS.md where relevant. Use the finalized 11-class contract, not the superseded proposal.

1. OBJECTIVE / SCIENTIFIC PURPOSE
Establish that every numerical conclusion will rest on a single complete scientific run. The deliverable must be an independently verifiable contribution to the cross-subject comparison, not an overall project rewrite.

2. REQUIREMENT TRACEABILITY
REQ-024–REQ-025, REQ-030, REQ-035–REQ-037, REQ-039. Locate each cited requirement's acceptance statement in SPEC.md §7 and confirm the expected evidence before editing.

3. PRECONDITIONS / OWNERSHIP
T26–T28. **Owner:** Member 2 leads evidence audit; Member 1 confirms artifacts. Verify predecessor outputs and their student reviews; do not begin if an applicable hard gate is blocked. Inspect current files before changing the planned paths.

4. EXACT IMPLEMENTATION
Reconcile 72 expected `(fold,family,configuration)` fit records, 24 chosen model/fold combinations, eight 18-parameter normalizers, 24 selected artifacts, and one `(model,window_id)` OOF prediction for every retained test window per family. Assert RF/CNN/LSTM share **exactly the same** eligible test window set and original labels. Mark any missing/inconsistent piece `INCOMPLETE` and correct genuine bugs with the recorded all-affected-rerun policy.

5. CODE CHANGES / SAVED OUTPUTS
complete `manifest.json`/audit report, OOF reconciliation CSV, artifact reload/hash check results. Use these PLAN.md paths if consistent with the inspected repository; otherwise identify existing equivalents and explain the minimal mapping. Preserve stable schemas, hashes and metadata as applicable.

6. AUTOMATED TESTS TO ADD AND RUN
Inject duplicated/missing predicted IDs, mismatched class, wrong fold normalizer and corrupted checkpoint; reject. Recompute total window and class support from frozen audit vs OOF. Write or extend focused pytest checks with independent reference values; run the relevant regression tests. Include failure-path/edge-case fixtures and a smoke command when the task has an executable interface.

7. INDEPENDENT SCIENTIFIC / STATISTICAL CHECK
Cross-match independent inventories: 72 fit keys, 48 NN histories, eight fold normalizers, 24 selected artifacts and three predictions per retained test window. Reconstruct expected window/class support from preflight rather than trusting OOF alone; any missing key forces INCOMPLETE.

8. EXPLICIT ACCEPTANCE CRITERIA
**G6**: every fit/fold/model/OOF/model artifact is complete and consistent or the study is explicitly reported as incomplete (no complete-study claim). **Effort:** Medium. **Risk:** Hidden partial outputs/failed fits; hard gate before final pooled results. Additionally: 72 complete fit keys, 48 NN histories, 24 selected models, OOF three-family equality and COMPLETE status only if verified. Never substitute a target predictive score or a synthetic result for these objective criteria.

9. CONSTRAINTS / OUT OF SCOPE
Do not discard hard folds, silently impute missing scores, or claim complete on a partial run. Maintain the raw-data read-only rule, no participant/test leakage, no opportunistic extra model fits, and no unapproved change to frozen scientific constants. If implementation conflicts with SPEC.md, stop and present the precise contradiction.

10. REQUIRED WORKFLOW BEFORE AND AFTER CHANGES
Before changes: inspect relevant existing code, tests, git/worktree state and SPEC.md/PLAN.md; confirm dependencies and acceptance criteria; prefer the smallest maintainable change; preserve teammate-owned or completed components. If a proposed implementation contradicts SPEC.md, STOP, describe the conflict, and request a reviewed decision instead of silently changing requirements. Do not add unrelated features or unnecessary dependencies.
After changes: add focused tests; run them and relevant regressions, edge cases, and a smoke test when applicable; report exact executed commands with pass/fail output and distinguish UNEXECUTED from PASSED. Do not claim any unrun test passed. Summarize files modified, assumptions, limitations, follow-up documentation, reproducibility evidence and hash/paths. Do not modify unrelated code, auto-commit, or start the next task.

11. REQUIRED COMPLETION REPORT AND STOP
Provide (a) task ID/status, (b) files changed, (c) exact test/smoke commands and their observed results, (d) independent scientific check and numerical evidence, (e) produced outputs and provenance/hashes, (f) assumptions, exceptions, unexecuted tests and blockers, (g) docs/AI-use log changes required, (h) next task ID as a recommendation only. Human checkpoint: G6; record PASS / BLOCKED / CONDITIONAL, reviewer and checked artifact hashes. CONDITIONAL never overrides a P0 blocker. STOP and wait for student approval; do not begin the next task.
```

### T30 — Recompute pooled, subject, class and confusion metrics from OOF

```text
TASK T30 — Recompute pooled, subject, class and confusion metrics from OOF
Authoritative references: SPEC.md (REQ-026, REQ-027, REQ-028.); PLAN.md §D T30 and §E; INTERVIEW_DECISIONS.md where relevant. Use the finalized 11-class contract, not the superseded proposal.

1. OBJECTIVE / SCIENTIFIC PURPOSE
Produce the official numerical evidence from frozen predictions rather than training state. The deliverable must be an independently verifiable contribution to the cross-subject comparison, not an overall project rewrite.

2. REQUIREMENT TRACEABILITY
REQ-026, REQ-027, REQ-028. Locate each cited requirement's acceptance statement in SPEC.md §7 and confirm the expected evidence before editing.

3. PRECONDITIONS / OWNERSHIP
T15, T29. **Owner:** Member 2, Member 1 independently checks primary metric. Verify predecessor outputs and their student reviews; do not begin if an applicable hard gate is blocked. Inspect current files before changing the planned paths.

4. EXACT IMPLEMENTATION
`analyze` reads saved OOF records (no refit, no raw-data dependency). For each model concatenate all eight held-out prediction sets, compute fixed-11 pooled macro-F1 and accuracy, participant **ground-truth-supported-class** macro-F1/accuracy and class presence, per-class P/R/F1/support, raw 11×11 and row-normalized matrices with zero-support rows flagged.

5. CODE CHANGES / SAVED OUTPUTS
`results/metrics/pooled.csv`, `by_subject.csv`, `by_class.csv`, confusion CSVs; metric tests and analysis CLI. Use these PLAN.md paths if consistent with the inspected repository; otherwise identify existing equivalents and explain the minimal mapping. Preserve stable schemas, hashes and metadata as applicable.

6. AUTOMATED TESTS TO ADD AND RUN
Recompute independent manual TP/FP/FN scores and scikit-learn metrics; each raw matrix sums to OOF count, nonempty normalized row sums 1, empty row all zero, no mean-subject-F1 substitution. Write or extend focused pytest checks with independent reference values; run the relevant regression tests. Include failure-path/edge-case fixtures and a smoke command when the task has an executable interface.

7. INDEPENDENT SCIENTIFIC / STATISTICAL CHECK
Recompute pooled macro-F1 from concatenated OOF for fixed 11 classes, zero_division=0, and hand-verify at least one class TP/FP/FN. Subject metrics use ground-truth-present classes only; zero-support rows remain flagged and 11×11 confusion sums equal all test windows.

8. EXPLICIT ACCEPTANCE CRITERIA
Every published score can be regenerated from saved OOF alone and reconciles to the 11-class mapping. **Effort:** Medium. **Risk:** Zero-support or pooled-vs-participant denominator mistake; **G7**. Additionally: Frozen predictions alone regenerate all pooled/per-subject/per-class/matrix outputs with correct denominators. Never substitute a target predictive score or a synthetic result for these objective criteria.

9. CONSTRAINTS / OUT OF SCOPE
Read-only frozen OOF; do not rerun models, adjust labels or apply favorable metric definitions. Maintain the raw-data read-only rule, no participant/test leakage, no opportunistic extra model fits, and no unapproved change to frozen scientific constants. If implementation conflicts with SPEC.md, stop and present the precise contradiction.

10. REQUIRED WORKFLOW BEFORE AND AFTER CHANGES
Before changes: inspect relevant existing code, tests, git/worktree state and SPEC.md/PLAN.md; confirm dependencies and acceptance criteria; prefer the smallest maintainable change; preserve teammate-owned or completed components. If a proposed implementation contradicts SPEC.md, STOP, describe the conflict, and request a reviewed decision instead of silently changing requirements. Do not add unrelated features or unnecessary dependencies.
After changes: add focused tests; run them and relevant regressions, edge cases, and a smoke test when applicable; report exact executed commands with pass/fail output and distinguish UNEXECUTED from PASSED. Do not claim any unrun test passed. Summarize files modified, assumptions, limitations, follow-up documentation, reproducibility evidence and hash/paths. Do not modify unrelated code, auto-commit, or start the next task.

11. REQUIRED COMPLETION REPORT AND STOP
Provide (a) task ID/status, (b) files changed, (c) exact test/smoke commands and their observed results, (d) independent scientific check and numerical evidence, (e) produced outputs and provenance/hashes, (f) assumptions, exceptions, unexecuted tests and blockers, (g) docs/AI-use log changes required, (h) next task ID as a recommendation only. Human checkpoint: G7; record PASS / BLOCKED / CONDITIONAL, reviewer and checked artifact hashes. CONDITIONAL never overrides a P0 blocker. STOP and wait for student approval; do not begin the next task.
```

### T31 — Derive paired participant comparisons and top activity-pair confusions

```text
TASK T31 — Derive paired participant comparisons and top activity-pair confusions
Authoritative references: SPEC.md (REQ-032, REQ-033.); PLAN.md §D T31 and §E; INTERVIEW_DECISIONS.md where relevant. Use the finalized 11-class contract, not the superseded proposal.

1. OBJECTIVE / SCIENTIFIC PURPOSE
Answer secondary scientific questions without unsupported inference. The deliverable must be an independently verifiable contribution to the cross-subject comparison, not an overall project rewrite.

2. REQUIREMENT TRACEABILITY
REQ-032, REQ-033. Locate each cited requirement's acceptance statement in SPEC.md §7 and confirm the expected evidence before editing.

3. PRECONDITIONS / OWNERSHIP
T30. **Owner:** Member 2, joint scientific interpretation. Verify predecessor outputs and their student reviews; do not begin if an applicable hard gate is blocked. Inspect current files before changing the planned paths.

4. EXACT IMPLEMENTATION
Rank models by **pooled** macro-F1; report absolute RF–CNN, RF–LSTM, CNN–LSTM differences and per-participant paired differences/wins/losses/ties on matched people. For each pooled matrix rank unordered off-diagonal pairs by `CM[a,b]+CM[b,a]`, tie by ascending *original* activity IDs; display top three with both directions and supports. Record possible movement explanations as **hypotheses**, not established causes. No ordinary window-level significance tests.

5. CODE CHANGES / SAVED OUTPUTS
paired comparison, ranking and confusion-pair CSVs, concise interpretation notes; `tests/test_comparisons.py`. Use these PLAN.md paths if consistent with the inspected repository; otherwise identify existing equivalents and explain the minimal mapping. Preserve stable schemas, hashes and metadata as applicable.

6. AUTOMATED TESTS TO ADD AND RUN
Hand-count tie/order fixture; diagonal excluded; correct fixed participant pairing and signs; verify claims match actual class support. Write or extend focused pytest checks with independent reference values; run the relevant regression tests. Include failure-path/edge-case fixtures and a smoke command when the task has an executable interface.

7. INDEPENDENT SCIENTIFIC / STATISTICAL CHECK
Check all paired differences compare the same eight participants and use consistent sign conventions. Top confusions are unordered off-diagonal pairs ranked by CM[a,b]+CM[b,a], ties by ascending original activity IDs; preserve both directions and class support, avoid window-level significance claims.

8. EXPLICIT ACCEPTANCE CRITERIA
All three pairs of models and each model's three largest error pairs are traceable and neutrally explained. **Effort:** Medium. **Risk:** Pseudoreplication, unsupported universal win claims; **G7**. Additionally: All three pairwise model comparisons and three largest directed-described unordered activity pairs/model are reported. Never substitute a target predictive score or a synthetic result for these objective criteria.

9. CONSTRAINTS / OUT OF SCOPE
No inferential tests treating correlated windows as independent or causal conclusions from confusions. Maintain the raw-data read-only rule, no participant/test leakage, no opportunistic extra model fits, and no unapproved change to frozen scientific constants. If implementation conflicts with SPEC.md, stop and present the precise contradiction.

10. REQUIRED WORKFLOW BEFORE AND AFTER CHANGES
Before changes: inspect relevant existing code, tests, git/worktree state and SPEC.md/PLAN.md; confirm dependencies and acceptance criteria; prefer the smallest maintainable change; preserve teammate-owned or completed components. If a proposed implementation contradicts SPEC.md, STOP, describe the conflict, and request a reviewed decision instead of silently changing requirements. Do not add unrelated features or unnecessary dependencies.
After changes: add focused tests; run them and relevant regressions, edge cases, and a smoke test when applicable; report exact executed commands with pass/fail output and distinguish UNEXECUTED from PASSED. Do not claim any unrun test passed. Summarize files modified, assumptions, limitations, follow-up documentation, reproducibility evidence and hash/paths. Do not modify unrelated code, auto-commit, or start the next task.

11. REQUIRED COMPLETION REPORT AND STOP
Provide (a) task ID/status, (b) files changed, (c) exact test/smoke commands and their observed results, (d) independent scientific check and numerical evidence, (e) produced outputs and provenance/hashes, (f) assumptions, exceptions, unexecuted tests and blockers, (g) docs/AI-use log changes required, (h) next task ID as a recommendation only. Human checkpoint: G7; record PASS / BLOCKED / CONDITIONAL, reviewer and checked artifact hashes. CONDITIONAL never overrides a P0 blocker. STOP and wait for student approval; do not begin the next task.
```

### T32 — Compute five-repeat grouped RF sensor-channel permutation importance

```text
TASK T32 — Compute five-repeat grouped RF sensor-channel permutation importance
Authoritative references: SPEC.md (REQ-031.); PLAN.md §D T32 and §E; INTERVIEW_DECISIONS.md where relevant. Use the finalized 11-class contract, not the superseded proposal.

1. OBJECTIVE / SCIENTIFIC PURPOSE
Fulfill the specified core interpretability analysis after model selection is already frozen. The deliverable must be an independently verifiable contribution to the cross-subject comparison, not an overall project rewrite.

2. REQUIREMENT TRACEABILITY
REQ-031. Locate each cited requirement's acceptance statement in SPEC.md §7 and confirm the expected evidence before editing.

3. PRECONDITIONS / OWNERSHIP
T14, T26, T29–T30. **Owner:** Member 2, Member 1 checks feature-index grouping. Verify predecessor outputs and their student reviews; do not begin if an applicable hard gate is blocked. Inspect current files before changing the planned paths.

4. EXACT IMPLEMENTATION
For each of **8 selected RF** fits and each of **18 channels**, take one common held-out row permutation of its **four** associated normalized RF features, leave the other 68 features unchanged, and record held-out subject **supported-class macro-F1** drop over **5 repeats**. Save **720** signed repeat deltas plus eight baseline scores, deterministic RNG derivation from seed 42, per-subject/channel mean/variation, equal-subject across-fold summary, and explicitly labeled mean-of-six-channels location summaries. Never retrain or use test-derived rankings to change input/model selection.

5. CODE CHANGES / SAVED OUTPUTS
`wearsense/interpretation.py`, `results/interpretability/` detailed and summary CSVs, `tests/test_permutation.py`. Use these PLAN.md paths if consistent with the inspected repository; otherwise identify existing equivalents and explain the minimal mapping. Preserve stable schemas, hashes and metadata as applicable.

6. AUTOMATED TESTS TO ADD AND RUN
Fixture proves same row permutation applied to four columns and none other; 8×18×5 unique records, baselines agree with RF participant OOF F1, negative deltas retained; reviewer checks noncausal wording. Write or extend focused pytest checks with independent reference values; run the relevant regression tests. Include failure-path/edge-case fixtures and a smoke command when the task has an executable interface.

7. INDEPENDENT SCIENTIFIC / STATISTICAL CHECK
For every selected RF/test subject, jointly permute exactly four feature columns/channel with one row permutation per repeat; all other 68 remain unchanged. Confirm 8×18×5=720 signed deltas and eight matching unpermuted subject baselines; location summaries are descriptive, not causal sensor ablations.

8. EXPLICIT ACCEPTANCE CRITERIA
Full measured importance table is reproducible and cannot feed back into primary training. **Effort:** Medium. **Risk:** Correlated features/identity permutations; **G7**. Additionally: Exactly 720 signed per-repeat rows, eight baselines and transparent across-subject summaries. Never substitute a target predictive score or a synthetic result for these objective criteria.

9. CONSTRAINTS / OUT OF SCOPE
Post-selection descriptive only; do not retrain, alter RF features or use test permutation findings for model choice. Maintain the raw-data read-only rule, no participant/test leakage, no opportunistic extra model fits, and no unapproved change to frozen scientific constants. If implementation conflicts with SPEC.md, stop and present the precise contradiction.

10. REQUIRED WORKFLOW BEFORE AND AFTER CHANGES
Before changes: inspect relevant existing code, tests, git/worktree state and SPEC.md/PLAN.md; confirm dependencies and acceptance criteria; prefer the smallest maintainable change; preserve teammate-owned or completed components. If a proposed implementation contradicts SPEC.md, STOP, describe the conflict, and request a reviewed decision instead of silently changing requirements. Do not add unrelated features or unnecessary dependencies.
After changes: add focused tests; run them and relevant regressions, edge cases, and a smoke test when applicable; report exact executed commands with pass/fail output and distinguish UNEXECUTED from PASSED. Do not claim any unrun test passed. Summarize files modified, assumptions, limitations, follow-up documentation, reproducibility evidence and hash/paths. Do not modify unrelated code, auto-commit, or start the next task.

11. REQUIRED COMPLETION REPORT AND STOP
Provide (a) task ID/status, (b) files changed, (c) exact test/smoke commands and their observed results, (d) independent scientific check and numerical evidence, (e) produced outputs and provenance/hashes, (f) assumptions, exceptions, unexecuted tests and blockers, (g) docs/AI-use log changes required, (h) next task ID as a recommendation only. Human checkpoint: G7; record PASS / BLOCKED / CONDITIONAL, reviewer and checked artifact hashes. CONDITIONAL never overrides a P0 blocker. STOP and wait for student approval; do not begin the next task.
```

### T33 — Record and summarize predefined training, inference and model-size costs

```text
TASK T33 — Record and summarize predefined training, inference and model-size costs
Authoritative references: SPEC.md (REQ-034.); PLAN.md §D T33 and §E; INTERVIEW_DECISIONS.md where relevant. Use the finalized 11-class contract, not the superseded proposal.

1. OBJECTIVE / SCIENTIFIC PURPOSE
Support the agreed practicality comparison with measured, contextualized quantities. The deliverable must be an independently verifiable contribution to the cross-subject comparison, not an overall project rewrite.

2. REQUIREMENT TRACEABILITY
REQ-034. Locate each cited requirement's acceptance statement in SPEC.md §7 and confirm the expected evidence before editing.

3. PRECONDITIONS / OWNERSHIP
T26–T29; T14 for RF inference. **Owner:** Member 1, Member 2 reviews timing denominators. Verify predecessor outputs and their student reviews; do not begin if an applicable hard gate is blocked. Inspect current files before changing the planned paths.

4. EXACT IMPLEMENTATION
Reconcile all **72 fit wall times** (including NN validation/checkpointing), sum three-config cost by fold/family; for each selected model/test subject move/load on **CPU**, warm up once, run **five full passes** with batches ≤64 and compute median milliseconds/window. RF timing includes **72-feature extraction every timed pass**; common raw ingestion, cleaning and already-applied normalization excluded. Include NN tensor layout work/argmax, `eval()`/no-grad; save model serialized **decimal MB**, NN parameter counts, RF trees/node counts and software/hardware/thread context.

5. CODE CHANGES / SAVED OUTPUTS
`wearsense/efficiency.py`, `results/efficiency/` timing/complexity CSVs, `tests/test_efficiency.py`. Use these PLAN.md paths if consistent with the inspected repository; otherwise identify existing equivalents and explain the minimal mapping. Preserve stable schemas, hashes and metadata as applicable.

6. AUTOMATED TESTS TO ADD AND RUN
Fake clock/spy confirms one warm-up + five timed passes, correct window denominators and RF feature extraction boundary; 72 nonnegative fit durations and all selected artifact sizes present. Write or extend focused pytest checks with independent reference values; run the relevant regression tests. Include failure-path/edge-case fixtures and a smoke command when the task has an executable interface.

7. INDEPENDENT SCIENTIFIC / STATISTICAL CHECK
Verify fit times include NN validation/checkpointing; selected-model CPU inference has one warm-up then five complete passes with batches ≤64. Include RF feature extraction inside timed passes; exclude raw cleaning/scaling; express median ms/window, decimal MB and trainable NN parameter/RF tree-node counts with hardware context.

8. EXPLICIT ACCEPTANCE CRITERIA
Every cost comparison states units, timing boundary and device; no device-agnostic or wearable-deployment claims. **Effort:** Medium. **Risk:** Mixed CPU/GPU or noisy small-batch timing; **G7**. Additionally: Every selected model/fold has defensible latency and size measurements plus 72 fit times. Never substitute a target predictive score or a synthetic result for these objective criteria.

9. CONSTRAINTS / OUT OF SCOPE
No mixed GPU/CPU inference comparison, claimed real-time deployment, or changes to models. Maintain the raw-data read-only rule, no participant/test leakage, no opportunistic extra model fits, and no unapproved change to frozen scientific constants. If implementation conflicts with SPEC.md, stop and present the precise contradiction.

10. REQUIRED WORKFLOW BEFORE AND AFTER CHANGES
Before changes: inspect relevant existing code, tests, git/worktree state and SPEC.md/PLAN.md; confirm dependencies and acceptance criteria; prefer the smallest maintainable change; preserve teammate-owned or completed components. If a proposed implementation contradicts SPEC.md, STOP, describe the conflict, and request a reviewed decision instead of silently changing requirements. Do not add unrelated features or unnecessary dependencies.
After changes: add focused tests; run them and relevant regressions, edge cases, and a smoke test when applicable; report exact executed commands with pass/fail output and distinguish UNEXECUTED from PASSED. Do not claim any unrun test passed. Summarize files modified, assumptions, limitations, follow-up documentation, reproducibility evidence and hash/paths. Do not modify unrelated code, auto-commit, or start the next task.

11. REQUIRED COMPLETION REPORT AND STOP
Provide (a) task ID/status, (b) files changed, (c) exact test/smoke commands and their observed results, (d) independent scientific check and numerical evidence, (e) produced outputs and provenance/hashes, (f) assumptions, exceptions, unexecuted tests and blockers, (g) docs/AI-use log changes required, (h) next task ID as a recommendation only. Human checkpoint: G7; record PASS / BLOCKED / CONDITIONAL, reviewer and checked artifact hashes. CONDITIONAL never overrides a P0 blocker. STOP and wait for student approval; do not begin the next task.
```

### T34 — Render only traceable report-ready plots and tables

```text
TASK T34 — Render only traceable report-ready plots and tables
Authoritative references: SPEC.md (REQ-028, REQ-029, REQ-040.); PLAN.md §D T34 and §E; INTERVIEW_DECISIONS.md where relevant. Use the finalized 11-class contract, not the superseded proposal.

1. OBJECTIVE / SCIENTIFIC PURPOSE
Make scientific outputs understandable without creating decorative or unsupported figures. The deliverable must be an independently verifiable contribution to the cross-subject comparison, not an overall project rewrite.

2. REQUIREMENT TRACEABILITY
REQ-028, REQ-029, REQ-040. Locate each cited requirement's acceptance statement in SPEC.md §7 and confirm the expected evidence before editing.

3. PRECONDITIONS / OWNERSHIP
T30–T33; actual NN histories from T27–T28. **Owner:** Shared, Member 1 figure generation, Member 2 numeric check. Verify predecessor outputs and their student reviews; do not begin if an applicable hard gate is blocked. Inspect current files before changing the planned paths.

4. EXACT IMPLEMENTATION
Render from saved CSVs: model pooled comparison, paired per-subject scores, class/support results, three raw and row-normalized 11×11 confusion matrices, NN training/validation loss and validation-F1 curves **with model/fold/config labels**, top RF channel/location importance with meaningful signed axes. Use readable units, legend, support and uncertainty/caveats. Template figures may be developed earlier but final figures may only use real completed run data.

5. CODE CHANGES / SAVED OUTPUTS
`wearsense/reporting.py`, `results/plots/`, underlying figure source tables; plotting tests. Use these PLAN.md paths if consistent with the inspected repository; otherwise identify existing equivalents and explain the minimal mapping. Preserve stable schemas, hashes and metadata as applicable.

6. AUTOMATED TESTS TO ADD AND RUN
Reconstruct several plotted cell/bar coordinates from source CSV; selected curves correspond to correct 48 candidate histories (not test scores mislabeled validation); inspect visual legibility at report/slides size. Write or extend focused pytest checks with independent reference values; run the relevant regression tests. Include failure-path/edge-case fixtures and a smoke command when the task has an executable interface.

7. INDEPENDENT SCIENTIFIC / STATISTICAL CHECK
Trace every reported bar/matrix entry to saved metric/importance CSV, training/validation curve to the correct one of 48 NN histories, and each confusion plot to an 11×11 table. Use actual class supports, correctly labeled units and no fake illustrations or imputed missing scientific outcomes.

8. EXPLICIT ACCEPTANCE CRITERIA
Both teammates verify every intended report figure's values, axis labels, supports and provenance. **Effort:** Medium. **Risk:** Misleading axes, missing supports or mock results in report; **G7**. Additionally: Every scientific plot has a human-readable label, source table, numeric parity and no synthetic outcome. Never substitute a target predictive score or a synthetic result for these objective criteria.

9. CONSTRAINTS / OUT OF SCOPE
No invented values, decorative figures that imply outcomes or report narrative written by agent. Maintain the raw-data read-only rule, no participant/test leakage, no opportunistic extra model fits, and no unapproved change to frozen scientific constants. If implementation conflicts with SPEC.md, stop and present the precise contradiction.

10. REQUIRED WORKFLOW BEFORE AND AFTER CHANGES
Before changes: inspect relevant existing code, tests, git/worktree state and SPEC.md/PLAN.md; confirm dependencies and acceptance criteria; prefer the smallest maintainable change; preserve teammate-owned or completed components. If a proposed implementation contradicts SPEC.md, STOP, describe the conflict, and request a reviewed decision instead of silently changing requirements. Do not add unrelated features or unnecessary dependencies.
After changes: add focused tests; run them and relevant regressions, edge cases, and a smoke test when applicable; report exact executed commands with pass/fail output and distinguish UNEXECUTED from PASSED. Do not claim any unrun test passed. Summarize files modified, assumptions, limitations, follow-up documentation, reproducibility evidence and hash/paths. Do not modify unrelated code, auto-commit, or start the next task.

11. REQUIRED COMPLETION REPORT AND STOP
Provide (a) task ID/status, (b) files changed, (c) exact test/smoke commands and their observed results, (d) independent scientific check and numerical evidence, (e) produced outputs and provenance/hashes, (f) assumptions, exceptions, unexecuted tests and blockers, (g) docs/AI-use log changes required, (h) next task ID as a recommendation only. Human checkpoint: G7; record PASS / BLOCKED / CONDITIONAL, reviewer and checked artifact hashes. CONDITIONAL never overrides a P0 blocker. STOP and wait for student approval; do not begin the next task.
```

### T35 — Reproduce, regression-test and document the complete workflow in a clean environment

```text
TASK T35 — Reproduce, regression-test and document the complete workflow in a clean environment
Authoritative references: SPEC.md (REQ-035–REQ-039.); PLAN.md §D T35 and §E; INTERVIEW_DECISIONS.md where relevant. Use the finalized 11-class contract, not the superseded proposal.

1. OBJECTIVE / SCIENTIFIC PURPOSE
Confirm that the deliverable is reproducible without the original developer's interactive state. The deliverable must be an independently verifiable contribution to the cross-subject comparison, not an overall project rewrite.

2. REQUIREMENT TRACEABILITY
REQ-035–REQ-039. Locate each cited requirement's acceptance statement in SPEC.md §7 and confirm the expected evidence before editing.

3. PRECONDITIONS / OWNERSHIP
T29–T34; can draft README commands earlier. **Owner:** Member 1 drives, Member 2 follows independently. Verify predecessor outputs and their student reviews; do not begin if an applicable hard gate is blocked. Inspect current files before changing the planned paths.

4. EXACT IMPLEMENTATION
Start in a **new tested virtualenv**, install pinned packages, restore or obtain PAMAP2 with verified source hashes, run `pytest`, actual `preflight`, confirm matching config/roster, exercise artifact reload, then `analyze` using frozen OOF/training/importance logs to reconstruct final scores and plots **without refitting**. The *primary full 72-fit pipeline must itself have been executed using a documented clean, pinned environment* at T26–T28; independently verify its `run` path and recorded command sequence. If resources allow an additional clean full 72-fit rerun, compare output tolerances and keep it distinctly versioned; otherwise document why the recorded primary clean-environment run is the full end-to-end execution, not a bitwise cross-hardware guarantee. Validate `run` refusal on changed source/config hashes and safe interrupted-run behavior.

5. CODE CHANGES / SAVED OUTPUTS
finalized reproducibility `README.md`, `pip freeze`/hardware record, clean-run checklist/test logs, full artifact inventory, versioned manifest. Use these PLAN.md paths if consistent with the inspected repository; otherwise identify existing equivalents and explain the minimal mapping. Preserve stable schemas, hashes and metadata as applicable.

6. AUTOMATED TESTS TO ADD AND RUN
`python -m pytest -q` including `SPEC.md` §10 deterministic tests (`T-DATA`, `T-SPLIT`, `T-NORM`, `T-FEAT`, `T-MODEL`, `T-LOSS`, `T-SELECT`, `T-METRIC`, `T-IMP`, `T-COST`, `T-ART`) and integration tests **T-INT-01–07**; independent score checks; clean `preflight/analyze`, model reload and tamper failure. Write or extend focused pytest checks with independent reference values; run the relevant regression tests. Include failure-path/edge-case fixtures and a smoke command when the task has an executable interface.

7. INDEPENDENT SCIENTIFIC / STATISTICAL CHECK
Use an independent fresh interpreter to rerun unit/leakage/math/integration tests, raw preflight, CPU model reload and OOF-only analyze. Document the original real 72-fit execution environment and exact provenance; an optional full rerun must be separately versioned and not cherry-pick a better observed score.

8. EXPLICIT ACCEPTANCE CRITERIA
Another team member reproduces final analysis from documented steps, can execute the full pipeline from the pinned environment, and verifies actual completed-run provenance. **Effort:** Medium (large only if a second full primary fit is attempted). **Risk:** Version/hardware nondeterminism, extra compute; **G8**. Additionally: Independent clean-environment checks and full-run provenance plus reproduce-from-OOF directions are documented. Never substitute a target predictive score or a synthetic result for these objective criteria.

9. CONSTRAINTS / OUT OF SCOPE
Do not relabel a synthetic smoke as full reproduction or overwrite the original primary run with an optional rerun. Maintain the raw-data read-only rule, no participant/test leakage, no opportunistic extra model fits, and no unapproved change to frozen scientific constants. If implementation conflicts with SPEC.md, stop and present the precise contradiction.

10. REQUIRED WORKFLOW BEFORE AND AFTER CHANGES
Before changes: inspect relevant existing code, tests, git/worktree state and SPEC.md/PLAN.md; confirm dependencies and acceptance criteria; prefer the smallest maintainable change; preserve teammate-owned or completed components. If a proposed implementation contradicts SPEC.md, STOP, describe the conflict, and request a reviewed decision instead of silently changing requirements. Do not add unrelated features or unnecessary dependencies.
After changes: add focused tests; run them and relevant regressions, edge cases, and a smoke test when applicable; report exact executed commands with pass/fail output and distinguish UNEXECUTED from PASSED. Do not claim any unrun test passed. Summarize files modified, assumptions, limitations, follow-up documentation, reproducibility evidence and hash/paths. Do not modify unrelated code, auto-commit, or start the next task.

11. REQUIRED COMPLETION REPORT AND STOP
Provide (a) task ID/status, (b) files changed, (c) exact test/smoke commands and their observed results, (d) independent scientific check and numerical evidence, (e) produced outputs and provenance/hashes, (f) assumptions, exceptions, unexecuted tests and blockers, (g) docs/AI-use log changes required, (h) next task ID as a recommendation only. Human checkpoint: G8; record PASS / BLOCKED / CONDITIONAL, reviewer and checked artifact hashes. CONDITIONAL never overrides a P0 blocker. STOP and wait for student approval; do not begin the next task.
```

### T36 — Prepare and scientifically review the four-section PDF report

```text
TASK T36 — Prepare and scientifically review the four-section PDF report
Authoritative references: SPEC.md (REQ-041, REQ-045.); PLAN.md §D T36 and §E; INTERVIEW_DECISIONS.md where relevant. Use the finalized 11-class contract, not the superseded proposal.

1. OBJECTIVE / SCIENTIFIC PURPOSE
Convert verified results into an independently defensible scientific account. The deliverable must be an independently verifiable contribution to the cross-subject comparison, not an overall project rewrite.

2. REQUIREMENT TRACEABILITY
REQ-041, REQ-045. Locate each cited requirement's acceptance statement in SPEC.md §7 and confirm the expected evidence before editing.

3. PRECONDITIONS / OWNERSHIP
T10–T12, T30–T35; Introduction/Methods may be drafted from frozen protocol earlier. **Owner:** Both students author and interpret; agent support only as permitted. Verify predecessor outputs and their student reviews; do not begin if an applicable hard gate is blocked. Inspect current files before changing the planned paths.

4. EXACT IMPLEMENTATION
Audit and support the students’ authoring of the four-section report; do not draft its submitted prose. Create **Introduction; Methods; Results; Conclusion and Summary** in that order, for a general scientific audience. Explain question, PAMAP2 source/units, 11-vs-12-class change and subject 109 exclusion, actual missingness/window audit, 8-fold 6/1/1 split, leakage controls, normalization, RF/CNN/LSTM grids, seed/tuning/stopping, full macro-F1/participant/class comparisons, confusions, loss curves, permutation importance and computational costs. Conclude with benchmark-specific findings, limitations and potential (not demonstrated) health relevance; cite data/scientific sources. No raw epoch logs or unformatted data dumps. Build a claim-to-evidence checklist and inspect student-provided PDF/source if present. If no report exists, identify missing evidence and student actions; do not declare the PDF delivered.

5. CODE CHANGES / SAVED OUTPUTS
student-controlled report source and `WearSense_Report.pdf`, reference list, narrative-to-CSV evidence checklist. Use these PLAN.md paths if consistent with the inspected repository; otherwise identify existing equivalents and explain the minimal mapping. Preserve stable schemas, hashes and metadata as applicable.

6. AUTOMATED TESTS TO ADD AND RUN
Both students independently recompute quoted headline metrics, inspect figures, check four headings, references, units, exclusions, ambiguity caveats and alignment to spec; ensure no fabricated outcomes or unsupported significance/clinical claims. Write or extend focused pytest checks with independent reference values; run the relevant regression tests. Include failure-path/edge-case fixtures and a smoke command when the task has an executable interface.

7. INDEPENDENT SCIENTIFIC / STATISTICAL CHECK
Students independently verify that every quantitative claim can be recomputed from frozen CSVs; include the 11-class protocol revision, eight participants, missing classes/selection bias, leakage safeguards, RF-vs-NN representation differences, RF importance limitations and no claim of clinical deployment. Course requires loss curves and interpretability.

8. EXPLICIT ACCEPTANCE CRITERIA
Publication-ready PDF is reviewed by both students, complies with the handout and is supported sentence-by-sentence by evidence where empirical. **Effort:** Medium. **Risk:** Report text generated without permitted AI use or scientific understanding; **G9**. Additionally: Student-authored PDF is independently reviewed against the four report sections and required science; if absent, provide a gap checklist rather than invented completion. Never substitute a target predictive score or a synthetic result for these objective criteria.

9. CONSTRAINTS / OUT OF SCOPE
Academic-integrity limitation: default to auditing/checklists/source tracing for student-authored text. Do not ghostwrite the graded final report or fabricate PDF completion. Any agent writing beyond allowed review requires explicit instructor clearance. Maintain the raw-data read-only rule, no participant/test leakage, no opportunistic extra model fits, and no unapproved change to frozen scientific constants. If implementation conflicts with SPEC.md, stop and present the precise contradiction.

10. REQUIRED WORKFLOW BEFORE AND AFTER CHANGES
Before changes: inspect relevant existing code, tests, git/worktree state and SPEC.md/PLAN.md; confirm dependencies and acceptance criteria; prefer the smallest maintainable change; preserve teammate-owned or completed components. If a proposed implementation contradicts SPEC.md, STOP, describe the conflict, and request a reviewed decision instead of silently changing requirements. Do not add unrelated features or unnecessary dependencies.
After changes: add focused tests; run them and relevant regressions, edge cases, and a smoke test when applicable; report exact executed commands with pass/fail output and distinguish UNEXECUTED from PASSED. Do not claim any unrun test passed. Summarize files modified, assumptions, limitations, follow-up documentation, reproducibility evidence and hash/paths. Do not modify unrelated code, auto-commit, or start the next task.

11. REQUIRED COMPLETION REPORT AND STOP
Provide (a) task ID/status, (b) files changed, (c) exact test/smoke commands and their observed results, (d) independent scientific check and numerical evidence, (e) produced outputs and provenance/hashes, (f) assumptions, exceptions, unexecuted tests and blockers, (g) docs/AI-use log changes required, (h) next task ID as a recommendation only. Human checkpoint: G9; record PASS / BLOCKED / CONDITIONAL, reviewer and checked artifact hashes. CONDITIONAL never overrides a P0 blocker. STOP and wait for student approval; do not begin the next task.

Important course-policy boundary: do not independently create the final graded scientific narrative, interpretation, or slides unless the students confirm instructor permission. If student-authored artifact is not available, produce a review checklist/evidence gap rather than a fabricated finished deliverable.
```

### T37 — Prepare, rehearse, and cross-review the 10-minute group presentation

```text
TASK T37 — Prepare, rehearse, and cross-review the 10-minute group presentation
Authoritative references: SPEC.md (REQ-042.); PLAN.md §D T37 and §E; INTERVIEW_DECISIONS.md where relevant. Use the finalized 11-class contract, not the superseded proposal.

1. OBJECTIVE / SCIENTIFIC PURPOSE
Make both presenters able to explain and defend the actual analysis. The deliverable must be an independently verifiable contribution to the cross-subject comparison, not an overall project rewrite.

2. REQUIREMENT TRACEABILITY
REQ-042. Locate each cited requirement's acceptance statement in SPEC.md §7 and confirm the expected evidence before editing.

3. PRECONDITIONS / OWNERSHIP
T34, T36 (draft can begin with reviewed results). **Owner:** Both students, roughly equal speaking time. Verify predecessor outputs and their student reviews; do not begin if an applicable hard gate is blocked. Inspect current files before changing the planned paths.

4. EXACT IMPLEMENTATION
Inspect student-created slide sources and give a targeted evidence/timing/Q&A checklist, not a ghostwritten slide deck. Slides follow four report sections; clearly show research question, common participant split, 1D CNN/LSTM/RF model designs, evaluation curves/performance comparisons, representative error patterns and RF importance, cautious takeaways, and supporting sources. Suggested 8–10 slides is **not an instructor requirement**. Rehearse at 10 minutes and prepare to answer questions about leakage, models, missing activities, and clinical relevance. A human must perform and record rehearsal; if unavailable, mark it pending.

5. CODE CHANGES / SAVED OUTPUTS
`WearSense_Presentation.pptx` (or instructor-accepted slides format), speaking plan, timing/QA notes. Use these PLAN.md paths if consistent with the inspected repository; otherwise identify existing equivalents and explain the minimal mapping. Preserve stable schemas, hashes and metadata as applicable.

6. AUTOMATED TESTS TO ADD AND RUN
Timed rehearsal; verify every displayed number/figure against PDF and frozen outputs; each member explains the other model, split rules and significance caveats. Write or extend focused pytest checks with independent reference values; run the relevant regression tests. Include failure-path/edge-case fixtures and a smoke command when the task has an executable interface.

7. INDEPENDENT SCIENTIFIC / STATISTICAL CHECK
Cross-check displayed metrics, supports, classifier designs and figure provenance against final report and OOF. Both students must be able to explain subject-disjointness, metric denominator, observed participant variability and limited clinical generalization; require actual timed human rehearsal rather than invented timing.

8. EXPLICIT ACCEPTANCE CRITERIA
A 10-minute, balanced and scientifically consistent presentation is ready for December 11. **Effort:** Medium. **Risk:** Speaking-time imbalance or misleading plot; **G9**. Additionally: Student-created slide deck is independently checked, with an actual timed ~10-minute and balanced human rehearsal; if absent, return a checklist. Never substitute a target predictive score or a synthetic result for these objective criteria.

9. CONSTRAINTS / OUT OF SCOPE
Do not ghostwrite slides, fabricate human rehearsal/speaking-time measurements, or alter science; presentation composition belongs to students unless expressly allowed. Maintain the raw-data read-only rule, no participant/test leakage, no opportunistic extra model fits, and no unapproved change to frozen scientific constants. If implementation conflicts with SPEC.md, stop and present the precise contradiction.

10. REQUIRED WORKFLOW BEFORE AND AFTER CHANGES
Before changes: inspect relevant existing code, tests, git/worktree state and SPEC.md/PLAN.md; confirm dependencies and acceptance criteria; prefer the smallest maintainable change; preserve teammate-owned or completed components. If a proposed implementation contradicts SPEC.md, STOP, describe the conflict, and request a reviewed decision instead of silently changing requirements. Do not add unrelated features or unnecessary dependencies.
After changes: add focused tests; run them and relevant regressions, edge cases, and a smoke test when applicable; report exact executed commands with pass/fail output and distinguish UNEXECUTED from PASSED. Do not claim any unrun test passed. Summarize files modified, assumptions, limitations, follow-up documentation, reproducibility evidence and hash/paths. Do not modify unrelated code, auto-commit, or start the next task.

11. REQUIRED COMPLETION REPORT AND STOP
Provide (a) task ID/status, (b) files changed, (c) exact test/smoke commands and their observed results, (d) independent scientific check and numerical evidence, (e) produced outputs and provenance/hashes, (f) assumptions, exceptions, unexecuted tests and blockers, (g) docs/AI-use log changes required, (h) next task ID as a recommendation only. Human checkpoint: G9; record PASS / BLOCKED / CONDITIONAL, reviewer and checked artifact hashes. CONDITIONAL never overrides a P0 blocker. STOP and wait for student approval; do not begin the next task.

Important course-policy boundary: do not independently create the final graded scientific narrative, interpretation, or slides unless the students confirm instructor permission. If student-authored artifact is not available, produce a review checklist/evidence gap rather than a fabricated finished deliverable.
```

### T38 — Final package, AI-use compliance and submission-readiness audit

```text
TASK T38 — Final package, AI-use compliance and submission-readiness audit
Authoritative references: SPEC.md (REQ-043, REQ-044, REQ-045.); PLAN.md §D T38 and §E; INTERVIEW_DECISIONS.md where relevant. Use the finalized 11-class contract, not the superseded proposal.

1. OBJECTIVE / SCIENTIFIC PURPOSE
Deliver the entire required course package with no hidden missing dependency. The deliverable must be an independently verifiable contribution to the cross-subject comparison, not an overall project rewrite.

2. REQUIREMENT TRACEABILITY
REQ-043, REQ-044, REQ-045. Locate each cited requirement's acceptance statement in SPEC.md §7 and confirm the expected evidence before editing.

3. PRECONDITIONS / OWNERSHIP
T35–T37, instructor policy confirmation from T01. **Owner:** Both students; one builds ZIP, the other audits it. Verify predecessor outputs and their student reviews; do not begin if an applicable hard gate is blocked. Inspect current files before changing the planned paths.

4. EXACT IMPLEMENTATION
Audit and, where permitted, assemble the mechanical archive from student-reviewed artifacts only. Package PDF, slides and compressed code/data ZIP with source, tests, pinned requirements, config/roster, provenance, README, audits, output schemas, and permitted data. Exclude **each individual file >1 GB** from ZIP; include a **verified access link in the report** for any such excluded required data. No invented URL, private file or nonpermitted AI artifact. Complete `AI_USE_LOG.md` and the instructor-appropriate annotation/citation in actual submitted materials. Compare all empirical results across CSV, plots, report, and slides; confirm newer Canvas directions and final deadline. Never create or upload fictitious course deliverables or fabricate a Canvas receipt.

5. CODE CHANGES / SAVED OUTPUTS
`WearSense_Code_and_Data.zip`, final PDF/slides, verified artifact manifest, AI-use disclosure, Canvas upload checklist. Use these PLAN.md paths if consistent with the inspected repository; otherwise identify existing equivalents and explain the minimal mapping. Preserve stable schemas, hashes and metadata as applicable.

6. AUTOMATED TESTS TO ADD AND RUN
Open/unzip in a clean location, inspect included file sizes and absence of >1 GB individual data files, validate paths/README and dataset access links, review 45-REQ matrix, check slide/report values and required sections, and compare with any newer *actually supplied* scoring rubric (do not invent rubric points); retain Canvas receipt after students submit. Write or extend focused pytest checks with independent reference values; run the relevant regression tests. Include failure-path/edge-case fixtures and a smoke command when the task has an executable interface.

7. INDEPENDENT SCIENTIFIC / STATISTICAL CHECK
Compare the ZIP/figures/report/slides against all 45 requirements and final artifact hashes; verify no included individual data file exceeds 1 GB and any excluded required file has a real verified report link. Human permission and disclosure review is mandatory; a Canvas receipt cannot be claimed before the students submit.

8. EXPLICIT ACCEPTANCE CRITERIA
**G9**: both students sign off the full package before **Dec 11, 3:30 p.m. ET**, with no unresolved requirement silently marked complete. **Effort:** Medium. **Risk:** Submission-format or academic-integrity changes; instructor directions govern. Additionally: Unzipped package and all 45 requirements are inspected; only student-confirmed submission yields receipt. Never substitute a target predictive score or a synthetic result for these objective criteria.

9. CONSTRAINTS / OUT OF SCOPE
Do not submit to Canvas, invent links or policy permission, silently mark missing course requirements complete, or conceal AI assistance. Maintain the raw-data read-only rule, no participant/test leakage, no opportunistic extra model fits, and no unapproved change to frozen scientific constants. If implementation conflicts with SPEC.md, stop and present the precise contradiction.

10. REQUIRED WORKFLOW BEFORE AND AFTER CHANGES
Before changes: inspect relevant existing code, tests, git/worktree state and SPEC.md/PLAN.md; confirm dependencies and acceptance criteria; prefer the smallest maintainable change; preserve teammate-owned or completed components. If a proposed implementation contradicts SPEC.md, STOP, describe the conflict, and request a reviewed decision instead of silently changing requirements. Do not add unrelated features or unnecessary dependencies.
After changes: add focused tests; run them and relevant regressions, edge cases, and a smoke test when applicable; report exact executed commands with pass/fail output and distinguish UNEXECUTED from PASSED. Do not claim any unrun test passed. Summarize files modified, assumptions, limitations, follow-up documentation, reproducibility evidence and hash/paths. Do not modify unrelated code, auto-commit, or start the next task.

11. REQUIRED COMPLETION REPORT AND STOP
Provide (a) task ID/status, (b) files changed, (c) exact test/smoke commands and their observed results, (d) independent scientific check and numerical evidence, (e) produced outputs and provenance/hashes, (f) assumptions, exceptions, unexecuted tests and blockers, (g) docs/AI-use log changes required, (h) next task ID as a recommendation only. Human checkpoint: G9; record PASS / BLOCKED / CONDITIONAL, reviewer and checked artifact hashes. CONDITIONAL never overrides a P0 blocker. STOP and wait for student approval; do not begin the next task.

Important course-policy boundary: do not independently create the final graded scientific narrative, interpretation, or slides unless the students confirm instructor permission. If student-authored artifact is not available, produce a review checklist/evidence gap rather than a fabricated finished deliverable.
```

## Section 3 — Manual review checkpoints (student approval required)

**How to release a gate:** The student reviewer inspects the actual artifacts/commands, records reviewer, timestamp, exact paths/hashes, evidence, and `PASS`, `BLOCKED`, or `CONDITIONAL` in `results/experiment_log.md`. Approve the *task* after its tests/review; approve the named gate only when all constituent tasks are satisfactory. `CONDITIONAL` does not waive a P0 gate. G0/AI-use policy remains relevant before T25 and T38.

| Gate | After task(s) | Human checklist — do not delegate final approval to Claude Code |
|---|---|---|
| **G0** | T01; revisit before T25/T38 | [ ] Confirm instructor's permissions for AI-assisted submitted code/report/slides and required annotation (**TO CONFIRM WITH INSTRUCTOR** until resolved). [ ] Check clean Python/PyTorch imports/backward and pins. [ ] Confirm project ownership and safe `.gitignore`; no raw files changed. |
| **G1** | T02–T05 | [ ] Read `protocol.json`: 11 classes, 18 channels, 200/200 windows, seed 42. [ ] Check exactly eight Protocol source files (101–108), source hashes, 54-column real-row parsing and 18 sensor positions/units against PAMAP2 readme. [ ] Confirm `0`/`24` excluded as hard boundaries. |
| **G2** | T06–T10 | [ ] Inspect actual timestamp histogram for gaps `>0.02+1e-6 s` and fragmentation. [ ] Check 199/200/400 cases, 5/6-consecutive NaNs, 36/37 NaN cells, endpoints and Inf. [ ] Hand-check unequal-time interpolation and signal plots for walking/running/Nordic walking. [ ] Reconcile candidates = accepted + rejected; discarded tails separate. [ ] Do not equate prior 8,437 estimate with final retained count. |
| **G3 — hard stop** | T11–T12 | [ ] Inspect actual eligible subject×class table. [ ] Confirm each 101–108 subject is tested once, all 8 folds are 6 train / 1 val / 1 test and disjoint. [ ] Verify all 11 train/validation classes present; test subjects may lack classes. [ ] Review D26 replacement evidence or STOP. [ ] Review hashed real preflight PASS and negative leakage tests **before fitting**. |
| **G4** | T13–T17 | [ ] Independently calculate one 18-channel train-only population mean/std; mutate val/test to test no leakage. [ ] Verify 72 feature names/order and manual macro-F1. [ ] Trace synthetic one-fold RF inputs→validation winner→OOF CSV→F1. [ ] Confirm every synthetic artifact says NON-SCIENTIFIC. |
| **G5 — explicit release to primary run** | T18–T25 | [ ] Inspect CNN `[B,18,200]→[B,11]` and LSTM `[B,200,18]→[B,11]` tests/gradients. [ ] Review train-only weights, Adam (not AdamW), clip 1.0, patience 10, ≤60 epochs, exact ties and checkpoint restore. [ ] Confirm synthetic three-family smoke plus tamper tests. [ ] Sign frozen raw/config/roster/code hashes, 72 planned fits and compute plan. [ ] Reconfirm G0 AI permissions; **both students authorize primary fitting before T26**. |
| **G6 — completeness gate** | T26–T29 | [ ] Count **72** distinct fits (24 RF, 24 CNN, 24 LSTM), **48** NN histories and **24** selected model/fold artifacts. [ ] Confirm **8** fold scalers, all eight test people per model and exactly three OOF records per retained window (one/model), with no missing/duplicate keys. [ ] CPU-reload selected models and compare predictions. [ ] Any missing piece means `INCOMPLETE`, not a complete 8-fold claim. |
| **G7** | T30–T34 | [ ] Recompute pooled fixed-11 macro-F1 from concatenated OOF, not averaged subject F1. [ ] Check subject-supported F1 denominators, three 11×11 raw/normalized matrices, all class supports and eight-person paired differences. [ ] Verify top 3 off-diagonal unordered confusion pairs/model and directions. [ ] Count **720** signed RF importance repeats and eight baselines. [ ] Check five-pass warmed CPU latency boundaries and source-to-figure numeric parity; no causal/clinical overclaims. |
| **G8** | T35 | [ ] Inspect independent fresh-venv pytest/preflight/analyze logs, pinned dependency freeze, original full-run provenance and CPU model reload. [ ] Tampered config/raw/roster refusal and interrupted-run recovery are tested. [ ] Analysis reproduces saved result tables/plots without retraining. [ ] Distinguish backend nondeterminism from a falsified bitwise reproduction claim. |
| **G9 — submission readiness** | T36–T38 | [ ] Both students review *student-authored* four-section PDF, required loss curves and interpretability, evidence-based limitations, references and AI-use annotation. [ ] Human rehearsal confirms 10-minute talk with roughly equal speaking. [ ] ZIP opens and includes code/config/tests/provenance, contains no individual data file >1 GB, and report links to excluded required data are checked. [ ] Reconcile all REQ-001–REQ-045 and verify deadline/Canvas directions; only students can confirm final receipt. |

**Do not release G3 or G5 based on synthetic outcomes.** After G5, use held-out predictions solely for frozen-protocol evaluation and postselection descriptive analysis; never alter a model, cohort, feature set, split, window or missingness criterion in response to test performance.

## Section 4 — Integration, reproducibility, and final validation prompts

These **verification-only** prompts map onto completed `PLAN.md` tasks; they do not authorize extra model families, tuning fits, scientific revisions or report ghostwriting. Run them after the mapped task outputs exist and their hard gates pass. Each is independently copyable. If underlying artifacts are absent, return **BLOCKED / NOT RUN** instead of fabricating a verification result. **V06 is the final project verification prompt**.

### V01 — Full-pipeline integration review

```text
VERIFICATION V01 — Full-pipeline integration review
Corresponding PLAN.md work: T17, T23, T25, T29 / G5–G6. Authority: SPEC.md, PLAN.md §E–I, current inspected repository. This is a separate audit, NOT a new modeling task.

Before work, inspect repository state, prior approvals, frozen config/roster, saved test/output artifacts and relevant SPEC requirement IDs. Confirm all prerequisites actually exist; if not, report BLOCKED. Do not modify scientific constants or alter completed/teammate-owned work.

Verification action: Inspect source, tests and saved manifests for the real end-to-end path: original Protocol reader → segment/window/interpolate → audited eight 6/1/1 folds → per-fold six-subject scaler → normalized CNN/LSTM and 72-feature RF → 3 configurations/family → validation-only selection → chosen model and frozen OOF. Verify CLI `preflight`, `run`, `analyze` share exactly one config and are not notebook-state dependent. Do not trigger primary fitting. On synthetic fixtures, trace at least one window_id through every stage and test mismatched hashes, wrong shape, duplicate OOF, and extra subject. Independently count 72 planned fit keys/24 selected sets; if completed real run exists count matching artifact/OOF keys. Return a component-by-component PASS/FAIL evidence matrix and stop for human review.

Automated checks: run only the relevant existing pytest, CLI, negative-path and fixture commands; add a narrowly targeted regression test only with explicit approval if the audit exposes a gap. Independent scientific check: use direct calculations/hand-created fixture or separately implemented reference, not a tautological call to production code. Smoke testing: use clearly marked synthetic inputs unless a permitted preflight/analyze action is explicitly specified; do not run new primary fits.

Acceptance: provide a traceable checked-vs-missing matrix, actual executed commands/results, source data counts and hashes when relevant, scientific calculations, changed files (ideally none), documentation discrepancies, unexecuted checks and clear PASS/FAIL/BLOCKED status. Do not claim any unexecuted test passed. If an inconsistency violates SPEC.md, stop and describe it before changes. No unrelated features, no automatic next prompt, and no claim of student approval. Request human review at the mapped gate.
```

### V02 — End-to-end and negative-path verification

```text
VERIFICATION V02 — End-to-end and negative-path verification
Corresponding PLAN.md work: T12, T23–T25, T35 / G8. Authority: SPEC.md, PLAN.md §E–I, current inspected repository. This is a separate audit, NOT a new modeling task.

Before work, inspect repository state, prior approvals, frozen config/roster, saved test/output artifacts and relevant SPEC requirement IDs. Confirm all prerequisites actually exist; if not, report BLOCKED. Do not modify scientific constants or alter completed/teammate-owned work.

Verification action: Run the appropriate complete automated suite from SPEC.md §10: T-DATA-01–05, T-SPLIT-01–02, T-NORM-01–02, T-FEAT-01, T-MODEL-01–02, T-LOSS-01, T-SELECT-01, T-METRIC-01–03, T-IMP-01, T-COST-01, T-ART-01 and T-INT-01–07, plus repository regressions. In synthetic-only isolated paths perform an end-to-end CPU smoke and negative cases: invalid 54 fields, 0.020002-second gap, NaN/Inf violations, missing class, subject overlap, changed source/config/roster hashes, wrong tensor axes, duplicate/missing OOF IDs, incomplete checkpoint, and `run` before PASS. Report the executed commands, measured statuses and unresolved tests; never state an unrun suite passed or start primary training.

Automated checks: run only the relevant existing pytest, CLI, negative-path and fixture commands; add a narrowly targeted regression test only with explicit approval if the audit exposes a gap. Independent scientific check: use direct calculations/hand-created fixture or separately implemented reference, not a tautological call to production code. Smoke testing: use clearly marked synthetic inputs unless a permitted preflight/analyze action is explicitly specified; do not run new primary fits.

Acceptance: provide a traceable checked-vs-missing matrix, actual executed commands/results, source data counts and hashes when relevant, scientific calculations, changed files (ideally none), documentation discrepancies, unexecuted checks and clear PASS/FAIL/BLOCKED status. Do not claim any unexecuted test passed. If an inconsistency violates SPEC.md, stop and describe it before changes. No unrelated features, no automatic next prompt, and no claim of student approval. Request human review at the mapped gate.
```

### V03 — Independent scientific and statistical audit

```text
VERIFICATION V03 — Independent scientific and statistical audit
Corresponding PLAN.md work: T10–T15, T29–T33 / G7–G8. Authority: SPEC.md, PLAN.md §E–I, current inspected repository. This is a separate audit, NOT a new modeling task.

Before work, inspect repository state, prior approvals, frozen config/roster, saved test/output artifacts and relevant SPEC requirement IDs. Confirm all prerequisites actually exist; if not, report BLOCKED. Do not modify scientific constants or alter completed/teammate-owned work.

Verification action: Without invoking the production scoring helper as its own oracle, independently compute a subset of OOF confusion counts and class TP/FP/FN→F1, then pooled mean across fixed 11 labels (zero_division=0). Show why it differs from the eight subject-supported F1 average. Inspect all eight subject/support tables, matched paired differences and top off-diagonal confusions. Verify retained-window arithmetic against raw/preflight audit; confirm 18 train-only channel statistics, 72-feature grouping and non-leakage. Count 720 RF grouped-permutation repeats and check signed deltas/baselines; audit actual time/size units. Label all inference descriptive for eight correlated-participant clusters. List every discrepancy without modifying frozen outputs or reselecting models.

Automated checks: run only the relevant existing pytest, CLI, negative-path and fixture commands; add a narrowly targeted regression test only with explicit approval if the audit exposes a gap. Independent scientific check: use direct calculations/hand-created fixture or separately implemented reference, not a tautological call to production code. Smoke testing: use clearly marked synthetic inputs unless a permitted preflight/analyze action is explicitly specified; do not run new primary fits.

Acceptance: provide a traceable checked-vs-missing matrix, actual executed commands/results, source data counts and hashes when relevant, scientific calculations, changed files (ideally none), documentation discrepancies, unexecuted checks and clear PASS/FAIL/BLOCKED status. Do not claim any unexecuted test passed. If an inconsistency violates SPEC.md, stop and describe it before changes. No unrelated features, no automatic next prompt, and no claim of student approval. Request human review at the mapped gate.
```

### V04 — Clean reproduction and documentation inspection

```text
VERIFICATION V04 — Clean reproduction and documentation inspection
Corresponding PLAN.md work: T01–T03, T24–T25, T35 / G8. Authority: SPEC.md, PLAN.md §E–I, current inspected repository. This is a separate audit, NOT a new modeling task.

Before work, inspect repository state, prior approvals, frozen config/roster, saved test/output artifacts and relevant SPEC requirement IDs. Confirm all prerequisites actually exist; if not, report BLOCKED. Do not modify scientific constants or alter completed/teammate-owned work.

Verification action: Read README, environment record, manifest, code/data hashes and source inventory. From a new tested Python virtualenv, if permitted and resources available, install pinned versions and run pytest, actual-data preflight, selected model CPU reload, and OOF-only `analyze` (never fit). Verify the already-completed primary run was launched from the documented clean environment and that `run` can be reproduced using its published command, with matching source/config/roster but without automatically repeating 72 fits. Verify CLI --help, negative hash/tamper cases, safe interrupted-run status and code source hashes. Amend only reproducibility/documentation defects within the approved work scope; if changing a frozen scientific protocol is necessary, block for review. Output a clean-environment reproduction transcript, exclusions and nondeterminism caveats.

Automated checks: run only the relevant existing pytest, CLI, negative-path and fixture commands; add a narrowly targeted regression test only with explicit approval if the audit exposes a gap. Independent scientific check: use direct calculations/hand-created fixture or separately implemented reference, not a tautological call to production code. Smoke testing: use clearly marked synthetic inputs unless a permitted preflight/analyze action is explicitly specified; do not run new primary fits.

Acceptance: provide a traceable checked-vs-missing matrix, actual executed commands/results, source data counts and hashes when relevant, scientific calculations, changed files (ideally none), documentation discrepancies, unexecuted checks and clear PASS/FAIL/BLOCKED status. Do not claim any unexecuted test passed. If an inconsistency violates SPEC.md, stop and describe it before changes. No unrelated features, no automatic next prompt, and no claim of student approval. Request human review at the mapped gate.
```

### V05 — Demonstration-output and submission-artifact inspection

```text
VERIFICATION V05 — Demonstration-output and submission-artifact inspection
Corresponding PLAN.md work: T30–T38 / G9. Authority: SPEC.md, PLAN.md §E–I, current inspected repository. This is a separate audit, NOT a new modeling task.

Before work, inspect repository state, prior approvals, frozen config/roster, saved test/output artifacts and relevant SPEC requirement IDs. Confirm all prerequisites actually exist; if not, report BLOCKED. Do not modify scientific constants or alter completed/teammate-owned work.

Verification action: Produce a read-only demonstration inventory sourced from actual saved files: 3-family pooled score comparison, eight-subject paired table, class/support table, three 11×11 matrices, NN train/validation loss+validation-F1 plots, top 3 confusion pairs/model, 18-channel/three-location RF importance, 72-fit costs and CPU latency/size table. For each figure, identify the CSV, model, fold and exact units; verify no smoke/placeholder values. Inspect *student-authored* report PDF and slides for four-section structure, required scientific explanations and a timed human rehearsal record; never draft their submitted narrative or fabricate rehearsal. Open the ZIP, check file-size/link/reproduction instructions and AI annotation permission. Report missing demonstration/Canvas artifacts as gaps, not successes.

Automated checks: run only the relevant existing pytest, CLI, negative-path and fixture commands; add a narrowly targeted regression test only with explicit approval if the audit exposes a gap. Independent scientific check: use direct calculations/hand-created fixture or separately implemented reference, not a tautological call to production code. Smoke testing: use clearly marked synthetic inputs unless a permitted preflight/analyze action is explicitly specified; do not run new primary fits.

Acceptance: provide a traceable checked-vs-missing matrix, actual executed commands/results, source data counts and hashes when relevant, scientific calculations, changed files (ideally none), documentation discrepancies, unexecuted checks and clear PASS/FAIL/BLOCKED status. Do not claim any unexecuted test passed. If an inconsistency violates SPEC.md, stop and describe it before changes. No unrelated features, no automatic next prompt, and no claim of student approval. Request human review at the mapped gate.
```

### V06 — Final project verification and requirement-coverage verdict

```text
VERIFICATION V06 — Final project verification and requirement-coverage verdict
Corresponding PLAN.md work: T01–T38 / REQ-001–REQ-045 / G9. Authority: SPEC.md, PLAN.md §E–I, current inspected repository. This is a separate audit, NOT a new modeling task.

Before work, inspect repository state, prior approvals, frozen config/roster, saved test/output artifacts and relevant SPEC requirement IDs. Confirm all prerequisites actually exist; if not, report BLOCKED. Do not modify scientific constants or alter completed/teammate-owned work.

Verification action: Perform the FINAL read-only acceptance audit before student submission. Build a 45-row matrix, one row for every SPEC.md REQ-001..REQ-045, with implementing task ID(s), gate, inspected concrete artifact/test path, actual observed PASS/FAIL/NOT RUN and reviewer. Confirm D01–D29 and core numbers: 11 activity IDs, 18 signals, 200/200 windows, bounded timestamp/local interpolation, eight subject-disjoint 6/1/1 folds, training-only normalizers/class weights, three fixed RF/CNN/LSTM candidates, 72 fits, 48 NN histories, 24 selected artifacts, common OOF window IDs, pooled fixed-11 macro-F1, participant-supported metrics, 720 signed RF importance repeats, five warmed CPU passes and traceable plots. Independently check at least one numerical result from raw OOF and compare every headline claim across OOF→tables→figures→PDF→slides. Inspect full clean-run provenance, DOI/source/links, ZIP file-size rule, student-owned scientific interpretation, AI log/permission/annotation, December 11 2026 3:30pm ET submission requirement and 10-minute balanced presentation. Check against the real `project.pdf` assignment handout and any newer instructor-supplied scoring rubric; no point-by-point rubric was supplied in the reviewed sources, so report any rubric-specific gap as TO CONFIRM WITH INSTRUCTOR rather than making up scores. Report EXACTLY: VERIFIED, BLOCKED, or INCOMPLETE, with failed IDs and corrective owner. Do not self-approve G9, change test-selected choices, invent instructor permission, upload to Canvas or claim a receipt. Stop for both students' signoff.

Automated checks: run only the relevant existing pytest, CLI, negative-path and fixture commands; add a narrowly targeted regression test only with explicit approval if the audit exposes a gap. Independent scientific check: use direct calculations/hand-created fixture or separately implemented reference, not a tautological call to production code. Smoke testing: use clearly marked synthetic inputs unless a permitted preflight/analyze action is explicitly specified; do not run new primary fits.

Acceptance: provide a traceable checked-vs-missing matrix, actual executed commands/results, source data counts and hashes when relevant, scientific calculations, changed files (ideally none), documentation discrepancies, unexecuted checks and clear PASS/FAIL/BLOCKED status. Do not claim any unexecuted test passed. If an inconsistency violates SPEC.md, stop and describe it before changes. No unrelated features, no automatic next prompt, and no claim of student approval. Request human review at the mapped gate.
```

## Section 5 — Recovery and revision

Use **R01 only when a task is blocked, a test fails, a statistical calculation disagrees with an independent reference, a regression appears, or sources conflict**. Resume the *same task* after an approved correction; never jump to the next task or replace only unfavorable held-out outcomes.

### R01 — Recovery and revision

```text
RECOVERY R01 — Diagnose and repair the current WearSense task only.

Current task ID: [insert T## / V##]. Observed error, failure or conflicting requirement: [paste exact output and commands]. Current frozen run/config IDs and human-gate status: [insert only known facts]. Do not proceed to any later task.

1. Inspect SPEC.md's cited REQ IDs, PLAN.md task and dependencies, CLAUDE.md if present, repository diff, versioned manifests, actual failures and prior passing tests. Preserve evidence and reproduce the reported problem on the smallest real or synthetic fixture that exposes it. Separate: code defect, bad test expectation, data infeasibility, environment/setup issue, statistical-method error, interrupted execution, and conflicting/ambiguous specification.
2. Identify the root cause, affected files/tests and scientific impact. For statistics, calculate a tiny independent reference by hand or separate method; inspect classes/support, dataset split, tensor shapes, ddof, normalization fit scope, weighted loss denominators, checkpoint selection, and OOF key alignment. Compare against SPEC.md, not desired performance.
3. If a repair is fully consistent with frozen SPEC.md, propose the minimal patch with new regression test and precise expected invariant. Do not relax thresholds, drop classes/test people/folds, substitute metrics, change seed/grid, or add fits in response to held-out performance. Apply the minimal patch only if permitted by current task ownership/freeze rules; otherwise stop and request human approval.
4. If it is a genuine post-freeze bug, log original symptom, code/source/config hashes, affected experiments and proposed rerun scope. Preserve the old run/version; require **all affected folds/configurations and derived outputs** to be recomputed consistently in a separately tracked version. Never cherry-pick successful seeds or low-error folds. If any scientific rule is genuinely infeasible or conflicts with SPEC.md, STOP without changing it; present a written protocol conflict for human/instructor decision, re-freeze and new preflight if authorized.
5. Re-run the minimal reproducer, focused tests and relevant regressions; run the task-level smoke/integration test if applicable. For any science-facing outputs, independently recompute the corrected numerical oracle and reconcile saved artifacts. Report exact commands, PASS/FAIL/NOT RUN outcomes, before/after artifact hashes, changed files, root cause, unresolved limitations and required documentation/AI log changes. Explicitly state whether the original primary evidence is still valid, invalid, or pending an all-affected rerun.
6. End with a proposed review-gate disposition (PASS / BLOCKED / CONDITIONAL) and REQUEST FOR HUMAN APPROVAL. Do not start the next task or claim review/instructor approval.
```

## Final coverage audit — prompts versus approved plan

- [x] `T01` — Establish compatible environment, repository hygiene, and AI-use record → one separate copyable implementation prompt; human gate G0.
- [x] `T02` — Encode and validate the single immutable protocol configuration → one separate copyable implementation prompt; human gate G1.
- [x] `T03` — Build thin CLI, status and synthetic-fixture scaffolding → one separate copyable implementation prompt; human gate G1.
- [x] `T04` — Inventory and hash the immutable original Protocol files → one separate copyable implementation prompt; human gate G1.
- [x] `T05` — Parse schema, 18 channels, and 11-class labels → one separate copyable implementation prompt; human gate G1.
- [x] `T06` — Detect timestamp, label, and recording segmentation boundaries → one separate copyable implementation prompt; human gate G2.
- [x] `T07` — Construct canonical nonoverlapping 200-sample windows → one separate copyable implementation prompt; human gate G2.
- [x] `T08` — Implement nonfinite/missingness eligibility and reason codes → one separate copyable implementation prompt; human gate G2.
- [x] `T09` — Fill eligible internal gaps with timestamp-aware linear interpolation → one separate copyable implementation prompt; human gate G2.
- [x] `T10` — Reconcile the actual source-to-clean audit and save waveforms → one separate copyable implementation prompt; human gate G2.
- [x] `T11` — Resolve the fixed LOSO roster and D26 validation contingency → one separate copyable implementation prompt; human gate G3.
- [x] `T12` — Complete actual-data preflight and independent data-quality gate → one separate copyable implementation prompt; human gate G3.
- [x] `T13` — Implement one training-only fold normalizer → one separate copyable implementation prompt; human gate G4.
- [x] `T14` — Extract the exact ordered 72-feature RF representation → one separate copyable implementation prompt; human gate G4.
- [x] `T15` — Implement fixed-label scoring and supported-class scoring primitives → one separate copyable implementation prompt; human gate G4.
- [x] `T16` — Implement RF candidate fitting and validation-only selection → one separate copyable implementation prompt; human gate G4.
- [x] `T17` — Demonstrate the earliest synthetic RF end-to-end vertical slice → one separate copyable implementation prompt; human gate G4.
- [x] `T18` — Implement and verify the three exact 1D CNN architectures → one separate copyable implementation prompt; human gate G5.
- [x] `T19` — Implement and verify the three exact standalone LSTM architectures → one separate copyable implementation prompt; human gate G5.
- [x] `T20` — Implement training-only class weights and candidate seeding → one separate copyable implementation prompt; human gate G5.
- [x] `T21` — Implement the shared NN train/evaluate epoch machinery → one separate copyable implementation prompt; human gate G5.
- [x] `T22` — Implement strict-best checkpointing, three-way selection, and fit logs → one separate copyable implementation prompt; human gate G5.
- [x] `T23` — Run a CPU-only synthetic three-model end-to-end smoke → one separate copyable implementation prompt; human gate G5.
- [x] `T24` — Implement robust model serialization, manifests, freeze, and correction rules → one separate copyable implementation prompt; human gate G5.
- [x] `T25` — Wire the primary runner, final pre-test gate, and OOF writers → one separate copyable implementation prompt; human gate G5.
- [x] `T26` — Execute and verify all eight RF primary folds → one separate copyable implementation prompt; human gate G6.
- [x] `T27` — Execute and verify all eight CNN primary folds → one separate copyable implementation prompt; human gate G6.
- [x] `T28` — Execute and verify all eight LSTM primary folds → one separate copyable implementation prompt; human gate G6.
- [x] `T29` — Audit 72 fits, OOF completeness, selected artifacts, and run status → one separate copyable implementation prompt; human gate G6.
- [x] `T30` — Recompute pooled, subject, class and confusion metrics from OOF → one separate copyable implementation prompt; human gate G7.
- [x] `T31` — Derive paired participant comparisons and top activity-pair confusions → one separate copyable implementation prompt; human gate G7.
- [x] `T32` — Compute five-repeat grouped RF sensor-channel permutation importance → one separate copyable implementation prompt; human gate G7.
- [x] `T33` — Record and summarize predefined training, inference and model-size costs → one separate copyable implementation prompt; human gate G7.
- [x] `T34` — Render only traceable report-ready plots and tables → one separate copyable implementation prompt; human gate G7.
- [x] `T35` — Reproduce, regression-test and document the complete workflow in a clean environment → one separate copyable implementation prompt; human gate G8.
- [x] `T36` — Prepare and scientifically review the four-section PDF report → one separate copyable implementation prompt; human gate G9.
- [x] `T37` — Prepare, rehearse, and cross-review the 10-minute group presentation → one separate copyable implementation prompt; human gate G9.
- [x] `T38` — Final package, AI-use compliance and submission-readiness audit → one separate copyable implementation prompt; human gate G9.

**Mechanical result:** `PLAN.md` contains T01–T38 (38 tasks). This document contains exactly one numbered implementation prompt for **each T01–T38** in the same sequence, plus S00 setup, V01–V06 standalone mapped audits (V06 final verification), and R01 recovery. All ten PLAN.md human gates G0–G9 are represented. The plan's SPEC traceability covers REQ-001–REQ-045 and V06 demands actual evidence for each; **a complete prompt inventory is not evidence that implementation/testing has passed**. Before marking a real study COMPLETE, students must personally verify every gate and requirement with measured data and executed commands.
