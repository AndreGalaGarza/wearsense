# WearSense — Dependency-Aware Software Implementation Plan

**Project:** BIOSTAT 664 — Artificial Intelligence in the Health Sciences (Fall 2026)  
**Status:** Execution plan, **not** evidence of implemented code, a passed data gate, fitted models, or results  
**Plan baseline:** November 20, 2026  
**Governing files:** `SPEC.md` (authoritative technical contract), `INTERVIEW_DECISIONS.md` (D01–D29), `PROJECT_DESCRIPTION.md` (rationale, handoffs, constraints); course obligations from `project.pdf` as incorporated in `SPEC.md`  
**Submission:** **Friday, December 11, 2026, 3:30 p.m. Eastern Time via Canvas**; 10-minute in-class presentation December 11  
**Work mode:** One independently reviewable task at a time, with the student approving checkpoints and preserving an AI-use log. **No Claude Code prompts are included in this plan.**

> **Authority and change control.** In conflicts, follow newer direct instructor instructions, then the course handout for course obligations, then `SPEC.md` and the confirmed interview for experimental choices. In particular, the original proposal's 12 classes were superseded by the confirmed **11-class** experiment. Items requiring instructor approval or unresolved data feasibility are **not presumed settled**. This plan sequences existing commitments; it does not authorize protocol changes.

## A. Implementation strategy

### A1. Shortest defensible path to a working MVP

1. **Make the scientific contracts executable before modeling.** Establish the tested Python environment, single config, 54-column schema/18-channel mapping, 11-class encoding, deterministic 200-sample nonoverlapping windows, bounded timestamp-aware interpolation, and exact subject-level fold roster. Tests should challenge each invariant at the time it is added.
2. **Build a thin vertical slice quickly, but only on synthetic data.** Exercise `preflight → fold-local scaling → 72-feature RF → validation choice → held-out prediction → saved pooled-score calculation` for a synthetic one-fold example. This demonstrates real interfaces without counting as a primary scientific result or using real test outcomes. Store it only under `results/smoke/` with a **NON-SCIENTIFIC** label.
3. **Complete and inspect real-data preflight before any primary fit.** Use actual PAMAP2 Protocol files 101–108, audit the **0.02 s + 1e-6 tolerance** rule, perform actual interpolation, reconcile retained/rejected windows, inspect waveforms, verify every test subject has windows and each training/validation split has all 11 classes. Apply only the approved D26 validation-subject contingency. Student review and an immutable protocol/hash freeze are mandatory.
4. **Add CNN and LSTM to the *same* data interface.** Implement specified three CNN widths, three LSTM hidden sizes, weighted loss, Adam training, early stopping, and the shared 11-class metric. Test a complete, CPU-only synthetic fold of all three pipelines before a primary run.
5. **Execute the predefined experiment, not an exploratory search.** Eight outer LOSO folds × three candidates × three families = **72 primary fits** (24 RF, 24 CNN, 24 LSTM), seed 42. Each fold has six training people, one validation person, one test person. Select via validation macro-F1; never refit on validation and never adapt based on test results. Emit selected-model predictions and retained artifacts.
6. **Analyze frozen evidence and package the course work.** Compute pooled OOF **11-class** macro-F1 (primary), pooled accuracy, participant-supported-class metrics, class results, matrices, loss/F1 curves, paired comparisons, top confusions, **720 grouped RF permutation repeats**, and required timing/size measurements. Render figures from saved evidence; students write/verify scientific conclusions and prepare the PDF, presentation, reproducibility ZIP, and AI-use annotation.

**MVP completion is methodological, not predictive:** no particular macro-F1, model ranking, or statistically significant effect is required. A correct study where the RF wins is a valid result. A high score obtained with subject leakage or test-guided selection is not.

### A2. Approved fixed scientific contract (do not re-decide during implementation)

| Dimension | Binding choice |
|---|---|
| Participants | Protocol **101–108**; each used for test exactly once; 109 excluded |
| Original activity IDs | `[1,2,3,4,5,6,7,12,13,16,17]`; contiguous encoded IDs `0..10`; exclude `0`, `24`, optional IDs |
| Signals | **18**: ±16g acceleration x/y/z and gyroscope x/y/z at hand, chest, ankle, in `SPEC.md` §6.1 order |
| Segmentation | Exactly **200 original samples**, stride **200**, no overlap/padding; no file, person, label, excluded-row, or unacceptable timestamp crossing |
| Continuity/missingness | Timestamp increments positive and ≤`0.02 s` plus `1e-6` comparison tolerance; reject NaN endpoints, >5 consecutive NaNs/channel, >36 NaNs/window, selected-channel Inf; interpolate only bounded interior gaps linearly **against actual timestamps** |
| Data partition | Exact eight-fold initial roster in `SPEC.md` §6.5; D26 deterministic validation replacement only on verified class-coverage failure; training/validation each have all 11 classes |
| Standardization | For each fold, training subjects only; 18 per-channel means and population stds (`ddof=0`), `float64` accumulation, effective scale `1` if std <`1e-12`; same scaler for all models |
| RF | **72** normalized-window features = mean, population std, min, max × 18 channels; 200 trees, leaf=2, sqrt features, bootstrap, balanced weights, seed=42; depth grid 10/20/None |
| CNN | Two `Conv1d(k=5,s=1,p=2)→BatchNorm→ReLU→MaxPool(2)` blocks; widths 32/64, 64/128, 128/256; adaptive avg pool, dropout 0.3, 11 logits |
| LSTM | One unidirectional `batch_first=True` layer; hidden sizes 32/64/128; last hidden state, *separate* dropout 0.3, 11 logits |
| NN fitting | Adam, `lr=0.001`, `weight_decay=0.0001`, batch 64, weighted cross entropy using `N_train/(11 n_c)`, global gradient clipping 1.0, ≤60 epochs, patience 10, no LR scheduler |
| Selection | Highest **unweighted validation 11-class macro-F1**, earliest best NN epoch; exact candidate ties prefer simpler configuration; selected six-subject fit/checkpoint goes directly to test, no retraining |
| Primary metric | Concatenate each model's eight test-fold predictions; macro-F1 over fixed 11 labels, `zero_division=0` (not mean subject F1); per-subject F1 uses only *ground-truth-present* classes |
| Interpretation/cost | RF four-feature **joint** channel permutation, 18 channels × 5 repeats × 8 folds; signed scores and equal-subject summaries; time 72 fits, five warmed CPU inference passes, MB and complexity |

### A3. Execution rules for supervised AI-agent work

For **each task**: implement only its listed scope; run the task's focused tests plus relevant regression tests; show changed files, commands, objective outputs, and unresolved issues; obtain student review before committing or starting a dependent task. Prefer a small coherent change to opportunistic refactors. Never allow an agent to silently modify `SPEC.md`, scientific constants, original raw files, or already-frozen results. All failure handling is fail-closed with explicit logs; no hidden skipping of difficult subjects, classes, fits, or models.

**Academic-integrity hold:** The course policy summarized in the provided sources does **not** grant blanket permission for Claude Code to author submitted code/report text. Before adopting AI-generated graded material, verify allowable assistance, attribution, and disclosure with the instructor (**TO CONFIRM WITH INSTRUCTOR**). Maintain `AI_USE_LOG.md` from the start. This check can proceed in parallel with environment setup but is a human approval gate before adopting agent-authored graded work.

## B. Repository architecture

Use the minimal file/module boundaries from `SPEC.md` §5. Start with only the files needed by the current task; a module can initially hold related small functions. Core execution must never depend on a notebook's interactive state.

```text
WearSense/
├── SPEC.md
├── PROJECT_DESCRIPTION.md
├── INTERVIEW_DECISIONS.md
├── PLAN.md
├── README.md
├── AI_USE_LOG.md
├── requirements.txt                    # one installed/tested pinned set
├── configs/
│   ├── protocol.json                   # complete frozen scientific protocol
│   └── loso_folds.csv                  # audited final participant roster
├── wearsense/
│   ├── __init__.py
│   ├── __main__.py                      # preflight / run / analyze
│   ├── config.py                       # immutable constants, validation, hash
│   ├── data.py                         # inventory, 54-field parsing, 18-channel map
│   ├── preprocessing.py                # segments, windows, interpolation, audit
│   ├── splits.py                       # exact roster, D26 coverage fallback
│   ├── features.py                     # train-only standardizer, RF 72 stats
│   ├── models.py                       # RF/CNN/LSTM factories
│   ├── training.py                     # fit, early stop, validation selection
│   ├── evaluation.py                   # OOF, scores, confusion, comparisons
│   ├── interpretation.py               # grouped RF permutation analysis
│   ├── efficiency.py                   # fits, CPU inference, size
│   ├── reporting.py                    # CSV-backed figures
│   └── storage.py                      # artifacts, hashes, atomic writes, status
├── tests/                               # fixtures, unit, leakage, integration
├── data/PAMAP2_Dataset/Protocol/        # immutable input, not necessarily in Git
├── results/
│   ├── smoke/                          # NON-SCIENTIFIC; never mixed with primary
│   ├── data_audit/
│   ├── preprocessing/
│   ├── normalization/
│   ├── metrics/
│   ├── plots/
│   ├── interpretability/
│   ├── efficiency/
│   ├── training_runs.csv
│   ├── selection.csv
│   ├── oof_predictions.csv
│   ├── manifest.json
│   └── experiment_log.md
├── models/                              # selected per-fold fits and metadata
└── report/                              # team-authored report / slide sources
```

**Interfaces:** Canonical window `{window_id, subject_id, source_file, segment_id, start_row, stop_row, timestamps, original_activity_id, encoded_class_id, float32[200,18], missingness_metadata}`. The same window IDs, labels, eligibility policy, and subject splits flow to all models. CNN accepts `[B,18,200]`, LSTM `[B,200,18]`, RF `[B,72]`; NNs output **raw** `[B,11]` logits. A single shared fold normalizer serves both NNs *and* RF feature extraction. Neither participant ID, timestamp, original label, nor fold identity is a predictor.

**Public commands** (exact behavior as in `SPEC.md` §4.2):

```bash
python -m wearsense preflight --data-root data/PAMAP2_Dataset --out results
python -m wearsense run       --data-root data/PAMAP2_Dataset --out results
python -m wearsense analyze   --out results
python -m pytest -q
```

`preflight` never trains; `run` requires a matching PASS manifest and frozen config; `analyze` uses saved predictions/logs, not training or raw data. `--help` explains paths and outputs. Keep machine-specific paths out of code; use atomic writes and clear `FAILED`/`INCOMPLETE`/`COMPLETE` states, preserving original failures/corrections.

## C. Milestones and checkpoints

Dates below are **recommended internal targets**, **not** instructor deadlines. Protect the final days for other examinations/projects, review and submission; if actual compute is slow, move the primary run earlier rather than spending time on optional features.

| Milestone | Target | Necessary tasks | Observable checkpoint / human release gate |
|---|---|---|---|
| **M0 — Environment and governance established** | Nov 20–22 | T01–T03 | Working pinned Python/PyTorch/scikit-learn/pytest environment; CLI skeleton; instructor/AI-use issues logged (**G0**) |
| **M1 — Data pipeline and preflight established** | Nov 22–25 | T04–T12 | Real dataset/schema/signal audit; final window counts, successful interpolation, class coverage, deterministic folds; **passed preflight**, student sign-off (**G1–G3**) |
| **M2 — First working end-to-end vertical slice** | Nov 25–26 | T13–T17 | Synthetic RF fold goes source→window→scale→features→fit→validate→predict→saved metric; visibly NON-SCIENTIFIC (**G4**) |
| **M3 — Core three-model machinery complete** | Nov 26–29 | T18–T25 | CNN/LSTM interfaces, selection/seed rules, synthetic three-model test, frozen hashes and runnable primary orchestrator (**G5**) |
| **M4 — All primary experiments completed** | Aim Nov 29–Dec 3 | T26–T29 | 72 completed fits, 24 chosen model/fold evaluations and matching complete OOF windows, selected artifacts reload (**G6**) |
| **M5 — Scientific evaluation complete** | Aim Dec 4–7 | T30–T34 | Independent metric audit, RF interpretation, cost summaries, labeled publication-ready plots (**G7**) |
| **M6 — Reproducibility and testing complete** | Aim Dec 7–9 | T35 | Clean-environment test/preflight/analyze, documented full-run reproduction procedure, all acceptance tests and provenance checked (**G8**) |
| **M7 — Submission-ready artifacts complete** | **No later than Dec 10 internally** | T36–T38 | Student-reviewed PDF, 10-minute slides, ZIP, AI disclosures and final consistency audit (**G9**) |
| **Course hand-in/presentation** | **Dec 11, by 3:30 p.m. ET** | Submission by students | Canvas receipt checked; both students prepared for in-class presentation |

**Critical path:** `T01→T02→T04→T05→T06→T07→T08→T09→T10→T11→T12→T13→T14→T15→T16→T17→T18–T25→T26–T29→T30–T34→T35–T38`. Some development can occur in parallel after common contracts stabilize (CNN vs LSTM; report Introduction/Methods drafting vs primary training), but no primary run may bypass **G3/G5**. After T12, Student/Member 1 owns data/CNN integration, Member 2 owns LSTM/evaluation, and both jointly validate RF, scientific decisions, figures, and final materials. No model lead may invent independent preprocessing or fold assignments.

## D. Ordered implementation tasks

**Sizing:** *Small* = narrow component/test, usually one review; *Medium* = one connected interface or group of related checks; *Large* = mostly compute/review over multiple folds, **not** permission for a broad code rewrite. All tasks begin **Not started**; dependencies refer to task IDs below. Review gates `G0–G9` are defined in section E.

### Foundation and data contracts

#### T01 — Establish compatible environment, repository hygiene, and AI-use record
- **Objective:** Make local Python/WSL execution and source governance dependable before editing analysis code.
- **SPEC requirements:** REQ-038, REQ-039, REQ-044.
- **Depends on:** None. **Owner:** Member 1, reviewed by Member 2.
- **Scope:** Confirm actual Python 3.10 compatibility; replace any incompatible audit-only pins with **one tested, fully pinned** `requirements.txt` containing PyTorch, NumPy, pandas, scikit-learn, joblib, Matplotlib, pytest; document CPU/CUDA install variant, `pip freeze`, `.gitignore` for raw/generated data, and initialize `AI_USE_LOG.md`/experiment decision log. Resolve AI-assistance permission with instructor before using agent-authored material in grading.
- **Files/outputs:** `requirements.txt`, `.gitignore`, initial `README.md`, `AI_USE_LOG.md`, environment record.
- **Tests/validation:** Clean virtualenv package imports; `python -m pytest --version`; `torch` forward/backward scalar test; verify actual pinned versions, not guessed ones.
- **Done when:** A second team member can recreate the environment from documented commands; open policy questions have owners/status. **Effort:** Medium. **Risk:** PyTorch build/version mismatch; **gate G0**.

#### T02 — Encode and validate the single immutable protocol configuration
- **Objective:** Make all approved methodological constants explicit and schema-checked.
- **SPEC requirements:** REQ-001, REQ-036.
- **Depends on:** T01. **Owner:** Member 1; joint sign-off.
- **Scope:** Populate `configs/protocol.json` with exact cohort/classes/sensors/indices, timestamp and missingness rules, 200/200 windowing, initial roster, 72-fit grids, loss/optimizer/early-stop/tie rules, seed, scoring/importance/timing conventions. Implement `load_protocol` with strict required-key/type/range and cross-field validation and SHA-256 hash. Record engineering conventions separately from instructor mandates.
- **Files/outputs:** `configs/protocol.json`, `wearsense/config.py`, `tests/test_config.py`.
- **Tests/validation:** Reject missing, changed, unexpected, incompatible fields; assert `K=11,C=18,T=200,seed=42`, exact original ID and config grids; stable canonical hash.
- **Done when:** Every primary scientific constant is retrievable from one validated config and invalid configurations fail nonzero. **Effort:** Medium. **Risk:** Silent defaults or 12-class legacy settings; **G1**.

#### T03 — Build thin CLI, status and synthetic-fixture scaffolding
- **Objective:** Establish observable command contracts without implementing models prematurely.
- **SPEC requirements:** REQ-011, REQ-038, REQ-039.
- **Depends on:** T01–T02. **Owner:** Member 1.
- **Scope:** Create `wearsense/__main__.py` for `preflight`, `run`, `analyze`, with `argparse` and `--help`, explicit failure for unimplemented/unmet actions, no notebook dependency; add test utility to generate 54-column synthetic rows/recordings, with synthetic-output isolation. Start status/manifest writing in `storage.py` (full freeze added T24).
- **Files/outputs:** package entry point, CLI tests, `tests/fixtures/` or fixture builders, `results/smoke/` convention.
- **Tests/validation:** Help/argument behavior; errors return nonzero with actionable messages; `run` refuses absent PASS preflight; no model fitting in `preflight`.
- **Done when:** Public command paths exist and cannot falsely claim a completed run. **Effort:** Small. **Risk:** Overbuilt CLI; keep standard-library only; **G1**.

#### T04 — Inventory and hash the immutable original Protocol files
- **Objective:** Verify the actual data source before reading predictive columns.
- **SPEC requirements:** REQ-002.
- **Depends on:** T02–T03. **Owner:** Member 1.
- **Scope:** Enumerate *only* `subject101.dat`…`subject108.dat` under `Protocol/`; validate existence, readability and nonzero size; collect relative filenames, sizes, SHA-256, UCI source/DOI and known acquisition information. Do not modify raw files, import Optional sessions, or include 109 as primary input.
- **Files/outputs:** `wearsense/data.py` inventory, `results/data_audit/source_manifest.csv` or JSON, `tests/test_inventory.py`.
- **Tests/validation:** Inject missing/empty/unreadable source and extra 109/Optional trees; selected inventory must remain exactly eight; compare hashes before and after later preflight.
- **Done when:** Eight authentic selected input files and origin are auditable, or preflight blocks explicitly. **Effort:** Small. **Risk:** Missing local data or documentation; **G1**.

#### T05 — Parse schema, 18 channels, and 11-class labels
- **Objective:** Create a single trustworthy row-level input contract for every downstream consumer.
- **SPEC requirements:** REQ-003, REQ-004, REQ-005.
- **Depends on:** T04. **Owner:** Member 1; Member 2 cross-checks mapping against PAMAP2 readme.
- **Scope:** Parse whitespace-delimited 54 fields and preserve row indices, timestamp, original activity and selected 18 channels. Map original IDs `[1,2,3,4,5,6,7,12,13,16,17]` to `0..10`; excluded rows remain *boundaries*. Fixed 0-based sensor indices: `[4,5,6,10,11,12,21,22,23,27,28,29,38,39,40,44,45,46]`. Reject malformed schema/timestamp/nonintegral IDs; keep allowed sensor NaNs for later screening; log invalid selected-channel Inf.
- **Files/outputs:** typed row/record structures, channel/label mapping, parsing tests.
- **Tests/validation:** Sentinel 54-field row proves exact order and no HR/label/ID/timestamp features; invalid 53/55 fields, malformed floats or labels fail with file/row; 0, 24, other IDs excluded without erasing boundary positions.
- **Done when:** Independent raw-row mapping checks and inverse 11-class labels pass. **Effort:** Medium. **Risk:** Positional misalignment; **G1**.

#### T06 — Detect timestamp, label, and recording segmentation boundaries
- **Objective:** Prevent discontinuous or mixed-activity signals entering windows.
- **SPEC requirements:** REQ-006.
- **Depends on:** T05. **Owner:** Member 1.
- **Scope:** Partition original-row sequences into contiguous allowed-label runs at any file/subject/activity/excluded-row boundary or nonpositive / `>0.02+1e-6 s` adjacent gap. Track timestamp histogram and discontinuities per recording; do not bridge deleted rows or repair timestamps.
- **Files/outputs:** segmentation function, per-file segment and gap audit, `tests/test_segments.py`.
- **Tests/validation:** Synthetic label 0/24 transitions, duplicate/reversed timestamps, 0.0200005/0.020002 s gaps, file boundaries; no run crosses an invalid step. Inspect real-data gap distributions before treating threshold as feasible.
- **Done when:** Segments preserve source row order and every potential discontinuity is accounted for. **Effort:** Medium. **Risk:** The 0.02-s rule may fragment actual data; **G2 hard stop**, no automated threshold relaxation.

#### T07 — Construct canonical nonoverlapping 200-sample windows
- **Objective:** Make all three model families consume the same traceable prediction units.
- **SPEC requirements:** REQ-007.
- **Depends on:** T06. **Owner:** Member 1.
- **Scope:** For each eligible same-label run, emit windows at source offsets `0,200,400,…` only; count unfilled tails; derive stable `window_id` from source filename/original row span (and segment when needed). Save original/encoded label, subject, segment, source offsets and timestamps; raw selected values stay 200×18 before cleaning.
- **Files/outputs:** window builder/dataclass, index schema, `tests/test_windows.py`.
- **Tests/validation:** 199/200/399/400-row cases; no overlap, padding, boundary crossing or duplicate IDs. Same source always yields same ID independent of fold/model.
- **Done when:** Exact shape/provenance/stride invariants pass and discarded tails are countable. **Effort:** Small. **Risk:** Incorrect carry-over between activity runs; **G2**.

#### T08 — Implement nonfinite/missingness eligibility and reason codes
- **Objective:** Reject irrecoverable sensor windows using only predeclared data-quality criteria.
- **SPEC requirements:** REQ-008.
- **Depends on:** T07. **Owner:** Member 1.
- **Scope:** On raw selected `200×18` candidate, compute original NaN cells, max per-channel consecutive NaNs, endpoint NaNs, selected-channel Inf, all Boolean rejection flags, and mutually exclusive primary reason using `SPEC.md` §6.3 precedence. **Inclusive** accept limits are 5 contiguous internal NaNs and 36 total NaNs if other rules pass.
- **Files/outputs:** screening function/reason schema, `tests/test_missingness.py`.
- **Tests/validation:** 5 vs 6 consecutive missing, 36 vs 37 total, first/last missing, Inf, fully complete, overlapping reasons; ensure rejected windows never become model inputs.
- **Done when:** Explicit independent fixtures match every threshold and reason is stable. **Effort:** Small. **Risk:** Mixing NaN and Inf semantics; **G2**.

#### T09 — Fill eligible internal gaps with timestamp-aware linear interpolation
- **Objective:** Produce finite cleaned sequences without borrowing across windows.
- **SPEC requirements:** REQ-009.
- **Depends on:** T08. **Owner:** Member 1; Member 2 reviews sample waveforms.
- **Scope:** For eligible windows only, interpolate each missing channel run strictly between observed values against actual timestamps; do not extrapolate, smooth, resample, or borrow another window. Keep raw-vs-clean metadata; cast to `float32` and reject nonfinite cast/filled values.
- **Files/outputs:** interpolation/cleaned-window function, `tests/test_interpolation.py`.
- **Tests/validation:** Independently calculate `t=[0,.01,.03],v=[2,NaN,8] → 4` in the middle; check finite endpoints unchanged to tolerance, no cross-window influence, no output NaN/Inf.
- **Done when:** Valid bounded gaps are filled exactly and invalid windows remain excluded. **Effort:** Medium. **Risk:** Artificial smoothing in active movements; **G2 waveform review**.

#### T10 — Reconcile the actual source-to-clean audit and save waveforms
- **Objective:** Establish a defensible, measured dataset instead of relying on preliminary estimates.
- **SPEC requirements:** REQ-010.
- **Depends on:** T04–T09. **Owner:** Member 1, joint scientific review.
- **Scope:** Aggregate raw rows, eligible/excluded segments, candidate windows, accepted/rejected windows, primary/secondary causes and discarded tails by source, subject and original class. Save actual class-support matrix, timestamp distributions, missingness tables, and representative before/after plots (especially active classes). Keep actual final numbers separate from the earlier exploratory **8,437 potentially recoverable** estimate.
- **Files/outputs:** `results/data_audit/` tables/figures, `results/preprocessing/window_index.csv`, audit reconciliation tests.
- **Tests/validation:** Per-file and overall accepted+rejected=candidates; row/segment/tail accounting; no duplicate window IDs; plotted signal coordinates match saved values; raw hashes unchanged.
- **Done when:** Measured retained counts and all exclusions reconcile and both students have inspected representative signals. **Effort:** Medium. **Risk:** Excessive class loss or flawed interpolation; **G2**.

#### T11 — Resolve the fixed LOSO roster and D26 validation contingency
- **Objective:** Define the only permissible participant-level folds and verify coverage.
- **SPEC requirements:** REQ-012, REQ-013.
- **Depends on:** T10. **Owner:** Member 2, Member 1 independently reviews.
- **Scope:** Encode exact test→initial validation mapping `101→105, 102→106, 103→108, 104→101, 105→108, 106→105, 107→101, 108→106`; other six train. Use measured eligible-window class counts; if scheduled validation lacks any class, search non-test alternatives with all 11 classes leaving all 11 in train, maximize candidate's minimum class count, tie smallest subject ID. Log replacements/coverage and freeze final roster.
- **Files/outputs:** `wearsense/splits.py`, `configs/loso_folds.csv`, class-support and replacement audit, split tests.
- **Tests/validation:** Exactly eight unique test people, 6/1/1 disjointness, all train and validation labels present, ≥1 eligible test window, no subject/window overlap; test tie, invalid candidate and no-feasible-candidate cases.
- **Done when:** Every fold satisfies coverage or **preflight stops** for human protocol revision. **Effort:** Medium. **Risk:** Missing class after real filtering; **G3**.

#### T12 — Complete actual-data preflight and independent data-quality gate
- **Objective:** Make invalid preprocessing/splits a hard blocker, not a warning.
- **SPEC requirements:** REQ-011, REQ-039 (also regression coverage REQ-001–013).
- **Depends on:** T02–T11. **Owner:** Member 1 implements, Member 2 approves.
- **Scope:** Wire `preflight` to raw inventory→parser→clean windows→audit→roster; run actual 101–108 preprocessing; output PASS/FAIL with config/raw/split hashes and failure diagnostics, without any model fit. Include synthetic fixture to prove valid case passes and injected violations block. Inspect **true** retained counts, timestamp fragmentation, and raw/clean signal plots; no automatic protocol changes.
- **Files/outputs:** `results/manifest.json` preflight state, final audit, `tests/test_preflight.py` and synthetic leakage/coverage integration fixtures.
- **Tests/validation:** Invalid 54-field input, gap, NaN, empty test person, missing train/val class or overlap must fail nonzero; untouched valid fixture passes; no training-side imports/actions used by `preflight`.
- **Done when:** **G3 student-approved PASS** matches source/config/roster; a failed gate has an explicit resolution path before continuing to primary fit work. **Effort:** Medium. **Risk:** Real-data feasibility; no workaround without documented pre-training decision.

### Shared representations and first vertical slice

#### T13 — Implement one training-only fold normalizer
- **Objective:** Give all three models identical, leakage-free normalized evidence.
- **SPEC requirements:** REQ-014.
- **Depends on:** T11–T12. **Owner:** Member 1; Member 2 checks fit scope.
- **Scope:** Implement fit across **all time steps of six train subjects only** using `float64` population statistics; save 18 means, original standard deviations, effective scales (1 when std <`1e-12`), flags, fitted subject IDs. Apply immutable stats to the train/validation/test `float32[N,200,18]` windows without mutating cleaned inputs.
- **Files/outputs:** `wearsense/features.py`, `results/normalization/fold_<test_subject>.json`, `tests/test_normalization.py`.
- **Tests/validation:** Independent NumPy ddof=0 reference; add large offsets to val/test and confirm fitted stats/train outputs unaffected; constant channel stays finite; reject wrong fold stats or nonfinite cast.
- **Done when:** All eight fold scalers can be computed solely from roster-linked training windows, independently verified and saved. **Effort:** Medium. **Risk:** Inadvertent global/test scaling; **G4**.

#### T14 — Extract the exact ordered 72-feature RF representation
- **Objective:** Supply the RF with predefined features from the very same normalized windows as CNN/LSTM.
- **SPEC requirements:** REQ-015.
- **Depends on:** T13. **Owner:** Shared, Member 1 integration.
- **Scope:** For each of 18 ordered channels calculate **mean, std(ddof=0), min, max** over its 200 normalized samples, yielding finite `[N,72]` arrays. Name each statistic and store 18 channel→four contiguous feature-index groups. No frequency features, RMS, energy, or RF-only scaling.
- **Files/outputs:** `wearsense/features.py`, feature/channel map CSV/JSON, `tests/test_features.py`.
- **Tests/validation:** Independent constant/ramp calculation; exact 18×4 ordering, 72 columns, location grouping and labels; reject nonfinite outputs; preserve source window ID order.
- **Done when:** Deterministic RF features match manually checked values on fixture windows. **Effort:** Small. **Risk:** Mismatched channels/feature order; **G4**.

#### T15 — Implement fixed-label scoring and supported-class scoring primitives
- **Objective:** Make a trustworthy primary metric available before any model fitting.
- **SPEC requirements:** REQ-026, REQ-027.
- **Depends on:** T02, T11. **Owner:** Member 2.
- **Scope:** Implement pooled 11-class macro-F1/accuracy on concatenated OOF labels; supported-class subject macro-F1 only over ground-truth-present classes; `zero_division=0`; per-class precision/recall/F1/support; preserve original-ID mapping. Do not implicitly infer the label set from predictions.
- **Files/outputs:** `wearsense/evaluation.py`, metric fixtures, `tests/test_metrics.py`.
- **Tests/validation:** Hand-worked TP/FP/FN reference (2/1/1→2/3 F1); asymmetric class support fixture where pooled macro differs from mean subject F1; absent predicted-only class remains an error; missing all test windows rejected.
- **Done when:** Independent arithmetic/scikit-learn references agree and no metric silently changes the 11-class denominator. **Effort:** Medium. **Risk:** Pseudoreplication or class-support errors; **G4**.

#### T16 — Implement RF candidate fitting and validation-only selection
- **Objective:** Build the first genuinely trainable model on the shared interface.
- **SPEC requirements:** REQ-016, REQ-023, REQ-024.
- **Depends on:** T14–T15. **Owner:** Shared; Member 2 reviews selection.
- **Scope:** Construct three RF variants differing *only* in `max_depth=10,20,None`; other settings `n_estimators=200`, `min_samples_leaf=2`, `max_features='sqrt'`, `bootstrap=True`, `class_weight='balanced'`, seed 42. Fit on six training subjects, score unweighted validation 11-class macro-F1, prefer depth 10→20→None on exact ties. Return already-fitted selected forest; no train+val retrain.
- **Files/outputs:** `wearsense/models.py` RF factory, selection functions in `training.py`, RF unit tests.
- **Tests/validation:** Inspect scikit-learn fitted parameters/IDs; mocked validation ties; spy that fit sees no validation/test rows; exactly three candidate records on an approved fold.
- **Done when:** One RF fold produces three traceable candidate scores and one recorded winner with no test-dependent selection. **Effort:** Medium. **Risk:** Accidental tuning of unapproved RF settings; **G4**.

#### T17 — Demonstrate the earliest synthetic RF end-to-end vertical slice
- **Objective:** Prove data-to-prediction-to-metric integration *before* building neural trainers or running real test subjects.
- **SPEC requirements:** REQ-011, REQ-016, REQ-025, REQ-026, REQ-038, REQ-039.
- **Depends on:** T03, T12–T16. **Owner:** Shared; Member 1 executes, Member 2 independently checks results.
- **Scope:** Generate a small **synthetic**, valid eight-person/11-class PAMAP2-shaped fixture and exercise one fold through source parsing, cleaning, preflight, assigned split, normalizer, RF features, RF fit, validation selection, held-out prediction, CSV save, and metric calculation. For smoke-only execution, abbreviated RF size is permitted **only in a separate synthetic test setting**. Nothing touches actual test labels or counts toward 72 fits.
- **Files/outputs:** `tests/test_rf_smoke.py`, `results/smoke/rf/` artifacts with obvious `NON-SCIENTIFIC` marker.
- **Tests/validation:** Expected IDs/labels and score independently recomputed from saved synthetic predictions; failures fail closed; no `results/oof_predictions.csv` primary rows created.
- **Done when:** A reviewer can follow one complete synthetic window into an auditable RF score. **Effort:** Medium. **Risk:** Synthetic results mistaken for empirical findings; **G4 first-pipeline gate**.

### Neural models, selection logic, and experiment runner

#### T18 — Implement and verify the three exact 1D CNN architectures
- **Objective:** Add the specified local-temporal-pattern model with no separate preprocessing path.
- **SPEC requirements:** REQ-017.
- **Depends on:** T13, T17. **Owner:** **Member 1 / CNN lead**.
- **Scope:** Two convolution/BatchNorm/ReLU/max-pool blocks, `kernel=5,stride=1,padding=2`, widths `(32,64),(64,128),(128,256)`, adaptive average pool, dropout 0.3, final 11-logit linear head. `float32[B,18,200]`; no softmax in model and no added attention/extra blocks.
- **Files/outputs:** CNN factory in `wearsense/models.py`, `tests/test_cnn.py`, model shape notes.
- **Tests/validation:** Each variant's first/second pooled shapes `[B,f1,100]`/`[B,f2,50]`, logits `[B,11]`, finite backward gradients; train/eval behaviors for BatchNorm/dropout.
- **Done when:** All three configurations pass shape/gradient checks and consume the shared normalized input. **Effort:** Small. **Risk:** Channel/time transpose or train-mode bug; **G5**.

#### T19 — Implement and verify the three exact standalone LSTM architectures
- **Objective:** Add the sequence-processing comparator without extra architecture complexity.
- **SPEC requirements:** REQ-018.
- **Depends on:** T13, T17. **Owner:** **Member 2 / LSTM lead**; can proceed in parallel with T18.
- **Scope:** `nn.LSTM(input_size=18,hidden_size=32/64/128,num_layers=1,batch_first=True,bidirectional=False)`, use final hidden state per independent window, **explicit head** dropout 0.3, `Linear(h,11)`. Input `[B,200,18]`, never carry recurrent state between windows/subjects.
- **Files/outputs:** LSTM factory in `wearsense/models.py`, `tests/test_lstm.py`, documented tensor contract.
- **Tests/validation:** Three variants output raw `[B,11]` logits with finite backward gradients; same sample in different batches does not inherit hidden state; actual head dropout verified; no unapproved bidirectionality/layers.
- **Done when:** Every LSTM configuration passes and shares the canonical window/label interface. **Effort:** Small. **Risk:** Misusing built-in one-layer LSTM dropout; **G5**.

#### T20 — Implement training-only class weights and candidate seeding
- **Objective:** Centralize two high-risk leakage and reproducibility contracts before writing a large training loop.
- **SPEC requirements:** REQ-019, REQ-021.
- **Depends on:** T15, T18–T19. **Owner:** Shared; Member 2 checks statistics.
- **Scope:** Calculate positive 11-vector `w_c = N_train/(11*n_c)` using six training subjects only; attach to NN weighted cross-entropy (raw logits), leave validation scoring unweighted; use RF's fixed balanced setting. Reseed Python, NumPy, PyTorch, DataLoader shuffle generator for each fold/config at a documented point using protocol seed 42. Record hardware/determinism mode and backend exceptions. Initial DataLoader workers=0 as specified convention.
- **Files/outputs:** `wearsense/training.py` utilities, seed/class-weight record fields, `tests/test_loss_seed.py`.
- **Tests/validation:** Independent class counts, missing-class failure, val/test label mutations cannot change training weights; same-environment repeated seeded CPU fixture matches initialization/mini-results.
- **Done when:** Both leads call a single audited weighting/seeding implementation. **Effort:** Medium. **Risk:** Seed leaking across candidate order; **G5**.

#### T21 — Implement the shared NN train/evaluate epoch machinery
- **Objective:** Ensure both architectures use the same, fully observable optimization rules.
- **SPEC requirements:** REQ-020, REQ-029.
- **Depends on:** T18–T20. **Owner:** Member 1 builds, Member 2 cross-reviews on LSTM.
- **Scope:** One training loop using `Adam(lr=.001,weight_decay=.0001)` **not AdamW**, weighted CE, batch 64, train shuffle, global L2 clip=1.0 after backward and before step; no scheduler. Validate on all validation windows under `eval()`/`no_grad()` each epoch; record weighted training/validation CE (using a dataset-wide weighted numerator/denominator), unweighted validation 11-class macro-F1, finite gradients/logits/loss, duration, and epoch metadata. Cap 60 epochs; checkpoint selection added T22.
- **Files/outputs:** NN epoch functions in `wearsense/training.py`, per-epoch CSV schema, `tests/test_training.py`.
- **Tests/validation:** Spy optimizer/gradient clip order, partial final batch, correct mode/dropout/BatchNorm, no test samples/gradient use, finite CE and recomputed weighted epoch mean.
- **Done when:** One synthetic epoch is correct for both models without divergent training code. **Effort:** Medium. **Risk:** Weighted loss averaging or mode error; **G5**.

#### T22 — Implement strict-best checkpointing, three-way selection, and fit logs
- **Objective:** Make validation decisions deterministic, bounded and inspectable.
- **SPEC requirements:** REQ-022, REQ-023, REQ-024, REQ-030.
- **Depends on:** T16, T20–T21. **Owner:** Member 2 (selection), Member 1 reviews.
- **Scope:** Save checkpoint only when validation F1 **strictly** improves; earliest tied epoch wins, patience counter increases on equality/worse; stop at 10 nonimprovements or epoch 60; restore best state. Compare each family's three candidates on best validation F1 and simpler-model exact tie ordering; RF uses single validation score/config. Store all winners/losers, reasons, epoch logs, statuses, train IDs and fit durations. No test input enters these functions; no postselection train+val refit.
- **Files/outputs:** `training.py` selection/checkpoint helpers, `training_runs.csv`/`selection.csv` schemas, `tests/test_selection.py`.
- **Tests/validation:** Scripted score histories, epoch-one winner, exact ties/patience, missing checkpoint/nonfinite candidate failure, spy forbidding refit; assert 3 keys per family/fold.
- **Done when:** Fake validation scores and real synthetic mini-fits produce the same predicted winners by approved rules. **Effort:** Medium. **Risk:** Last-epoch mistaken for best or silent failed-fit omission; **G5**.

#### T23 — Run a CPU-only synthetic three-model end-to-end smoke
- **Objective:** Verify all architectures, features, labels, folds, checkpoint and CSV interfaces together before spending primary compute.
- **SPEC requirements:** REQ-017–REQ-025, REQ-029, REQ-039.
- **Depends on:** T17–T22. **Owner:** Shared, both independently inspect.
- **Scope:** Using eight synthetic participants and all 11 classes, exercise **one** complete split: cleaning, scaling, RF/CNN/LSTM short test fits, validation selection, checkpoint reload, test predictions, metrics/figure inputs. Deliberately abbreviated epochs and tree count are allowed **only** in marked synthetic smoke config, never primary config. Also test one injected participant leak, invalid tensor shape, normalizer contamination and duplicate OOF ID.
- **Files/outputs:** `tests/test_full_smoke.py`, `results/smoke/three_model/` and optional toy plots.
- **Tests/validation:** CPU-only success with finite logits/metrics, identical source window ID lists, independent metric recomputation and strict isolation from primary `results/`; negative fixtures fail.
- **Done when:** One synthetic held-out subject has exactly one saved prediction per model/window and reviewer can trace each step. **Effort:** Medium. **Risk:** LSTM runtime or model-interface mismatch; **G5**.

#### T24 — Implement robust model serialization, manifests, freeze, and correction rules
- **Objective:** Make the next scientific execution immutable, recoverable and independently auditable.
- **SPEC requirements:** REQ-035, REQ-036, REQ-037.
- **Depends on:** T03, T12, T22–T23. **Owner:** Member 1 implementation; Member 2 validates provenance.
- **Scope:** Save each selected CNN/LSTM `state_dict` with architecture/config/normalizer reference; RF via joblib; SHA-256, byte size, seed, fold/subject roster, epoch, versioned run identity; record raw/config/split/source/environment hashes and pre-test freeze. Use atomic writes; reject a mutated source/config/split or corrupted model; explicitly mark partial runs `INCOMPLETE`/`FAILED`, log confirmed bugs and the **entire affected** rerun scope without cherry-picking. Preserve previous version on correction.
- **Files/outputs:** `wearsense/storage.py`, `results/manifest.json`, `results/experiment_log.md`, model metadata, `tests/test_storage.py`.
- **Tests/validation:** Reload on CPU and reproduce synthetic predictions; mutate raw hash/grid/roster; interrupt a write; verify nonzero refusal and no stale/new results mixing; test rerun provenance.
- **Done when:** Selected artifacts and frozen hashes can be verified mechanically. **Effort:** Medium. **Risk:** Corrupt checkpoints or resumed runs mixing versions; **G5**.

#### T25 — Wire the primary runner, final pre-test gate, and OOF writers
- **Objective:** Turn verified parts into one reproducible, bounded scientific execution procedure.
- **SPEC requirements:** REQ-011, REQ-023–REQ-025, REQ-030, REQ-036–REQ-039.
- **Depends on:** T12–T24. **Owner:** Shared, both approve launch.
- **Scope:** `run` verifies matching passed real-data preflight, reviewed config/roster/source/code/env hashes and frozen snapshot; for each fold loads one clean window index and one fold scaler, trains the **three fixed candidates** for each family, selects by validation, stores selected model and one held-out prediction set, logging status per expected key. Never fit selected model on validation. `analyze` remains independent and nontraining. Design interruption handling to resume **only** verified missing work on the same frozen run, or to create a new version and consistently rerun all affected experiments after genuine bugs. No model-selection feedback from test score is exposed to control the run.
- **Files/outputs:** complete `__main__.py` orchestration, `training_runs.csv`, `selection.csv`, `oof_predictions.csv` writers and manifest schema; CLI/integration tests.
- **Tests/validation:** Synthetic 8-fold roster and one-fold abbreviated full-run rehearsal; assert exactly 72 expected keys and 24 selected test model/fold sets in final accounting; test tamper/duplicate/missing records and CLI refusal before PASS. Keep synthetic results out of primary paths.
- **Done when:** **G5**: both students approve real-data preflight, schemas, code review, frozen artifacts, compute estimate and permitted AI use; no primary fitting yet. **Effort:** Medium. **Risk:** Heavy full-run cost, data contamination, or insufficient compute; human approval required before next task.

### Primary study execution and result integrity

#### T26 — Execute and verify all eight RF primary folds
- **Objective:** Complete the predefined forest baseline using the frozen study inputs.
- **SPEC requirements:** REQ-016, REQ-023–REQ-025, REQ-030, REQ-034–REQ-036.
- **Depends on:** T25, **G5 approved**. **Owner:** Shared RF; Member 2 reviews selection ledger.
- **Scope:** Execute exactly eight RF folds × depths 10/20/None = **24 primary fits** through the frozen runner; fit six-subject data, select on one validation subject, save selected already-fitted forest and held-out predictions for each test subject. Record time and provenance. It is permissible to schedule computation in verified batches, but not to change the grid or use test metrics to decide which folds finish.
- **Files/outputs:** 24 RF fit/selection rows, 8 selected RF model artifacts, RF OOF rows, logged statuses.
- **Tests/validation:** 24 unique planned RF keys; each model/fold has three finite validation scores, one selected config and only test-subject predictions; no duplicate/missing window IDs; reload/CPU prediction equality.
- **Done when:** All eight RF test people have full prediction coverage and no partial results are represented as complete. **Effort:** Large (mostly CPU computation). **Risk:** RF runtime/memory; **G6 fit audit**, no outcome-driven changes.

#### T27 — Execute and verify all eight CNN primary folds
- **Objective:** Complete the specified convolutional comparison under identical folds and evidence.
- **SPEC requirements:** REQ-017, REQ-019–REQ-025, REQ-029–REQ-030, REQ-034–REQ-036.
- **Depends on:** T25, **G5 approved**; logically independent of T26 computation after shared inputs freeze. **Owner:** Member 1 / CNN; Member 2 cross-reviews.
- **Scope:** Execute 8×3 = **24 CNN fits** with fixed 60-epoch cap, patience 10, train-only weights/stats and seed 42. Record full train/validation loss and F1 histories; test only each restored selected checkpoint, save all held-out predictions, timings, model/normalizer hashes.
- **Files/outputs:** 24 CNN fit histories/selection rows, 8 selected checkpoints, CNN OOF entries, measured wall times.
- **Tests/validation:** Each fold has three candidate logs, earliest-best checkpoint, finite losses, correct shapes, disjoint IDs and complete test windows; selected reload reproduces predictions.
- **Done when:** CNN has all eight held-out test sets and complete training histories. **Effort:** Large (compute). **Risk:** CUDA/CPU time, gradient instability; failure is logged, not disguised by grid change; **G6**.

#### T28 — Execute and verify all eight LSTM primary folds
- **Objective:** Complete the recurrent comparator without changing any frozen conditions.
- **SPEC requirements:** REQ-018–REQ-025, REQ-029–REQ-030, REQ-034–REQ-036.
- **Depends on:** T25, **G5 approved**; can execute independently of T26–T27 subject to compute capacity. **Owner:** Member 2 / LSTM; Member 1 cross-reviews.
- **Scope:** Execute 8×3 = **24 single-layer LSTM fits** using same windows, scaler, seed, weighted loss, optimizer/early-stop settings and validation assignment as CNN; save full histories, selected already-fitted checkpoints, held-out predictions and timings.
- **Files/outputs:** 24 LSTM candidate records/histories, 8 selected checkpoints, LSTM OOF entries, runtime records.
- **Tests/validation:** Check no hidden state crossing windows, correct final-hidden representation and dropout; each fold logs three candidates, correct early stopping and exactly one test prediction per eligible window; checkpoint reload parity.
- **Done when:** LSTM has all eight held-out test sets and complete histories. **Effort:** Large (compute, potential bottleneck). **Risk:** Recurrent training time; **G6**.

#### T29 — Audit 72 fits, OOF completeness, selected artifacts, and run status
- **Objective:** Establish that every numerical conclusion will rest on a single complete scientific run.
- **SPEC requirements:** REQ-024–REQ-025, REQ-030, REQ-035–REQ-037, REQ-039.
- **Depends on:** T26–T28. **Owner:** Member 2 leads evidence audit; Member 1 confirms artifacts.
- **Scope:** Reconcile 72 expected `(fold,family,configuration)` fit records, 24 chosen model/fold combinations, eight 18-parameter normalizers, 24 selected artifacts, and one `(model,window_id)` OOF prediction for every retained test window per family. Assert RF/CNN/LSTM share **exactly the same** eligible test window set and original labels. Mark any missing/inconsistent piece `INCOMPLETE` and correct genuine bugs with the recorded all-affected-rerun policy.
- **Files/outputs:** complete `manifest.json`/audit report, OOF reconciliation CSV, artifact reload/hash check results.
- **Tests/validation:** Inject duplicated/missing predicted IDs, mismatched class, wrong fold normalizer and corrupted checkpoint; reject. Recompute total window and class support from frozen audit vs OOF.
- **Done when:** **G6**: every fit/fold/model/OOF/model artifact is complete and consistent or the study is explicitly reported as incomplete (no complete-study claim). **Effort:** Medium. **Risk:** Hidden partial outputs/failed fits; hard gate before final pooled results.

### Scientific evaluation and communications

#### T30 — Recompute pooled, subject, class and confusion metrics from OOF
- **Objective:** Produce the official numerical evidence from frozen predictions rather than training state.
- **SPEC requirements:** REQ-026, REQ-027, REQ-028.
- **Depends on:** T15, T29. **Owner:** Member 2, Member 1 independently checks primary metric.
- **Scope:** `analyze` reads saved OOF records (no refit, no raw-data dependency). For each model concatenate all eight held-out prediction sets, compute fixed-11 pooled macro-F1 and accuracy, participant **ground-truth-supported-class** macro-F1/accuracy and class presence, per-class P/R/F1/support, raw 11×11 and row-normalized matrices with zero-support rows flagged.
- **Files/outputs:** `results/metrics/pooled.csv`, `by_subject.csv`, `by_class.csv`, confusion CSVs; metric tests and analysis CLI.
- **Tests/validation:** Recompute independent manual TP/FP/FN scores and scikit-learn metrics; each raw matrix sums to OOF count, nonempty normalized row sums 1, empty row all zero, no mean-subject-F1 substitution.
- **Done when:** Every published score can be regenerated from saved OOF alone and reconciles to the 11-class mapping. **Effort:** Medium. **Risk:** Zero-support or pooled-vs-participant denominator mistake; **G7**.

#### T31 — Derive paired participant comparisons and top activity-pair confusions
- **Objective:** Answer secondary scientific questions without unsupported inference.
- **SPEC requirements:** REQ-032, REQ-033.
- **Depends on:** T30. **Owner:** Member 2, joint scientific interpretation.
- **Scope:** Rank models by **pooled** macro-F1; report absolute RF–CNN, RF–LSTM, CNN–LSTM differences and per-participant paired differences/wins/losses/ties on matched people. For each pooled matrix rank unordered off-diagonal pairs by `CM[a,b]+CM[b,a]`, tie by ascending *original* activity IDs; display top three with both directions and supports. Record possible movement explanations as **hypotheses**, not established causes. No ordinary window-level significance tests.
- **Files/outputs:** paired comparison, ranking and confusion-pair CSVs, concise interpretation notes; `tests/test_comparisons.py`.
- **Tests/validation:** Hand-count tie/order fixture; diagonal excluded; correct fixed participant pairing and signs; verify claims match actual class support.
- **Done when:** All three pairs of models and each model's three largest error pairs are traceable and neutrally explained. **Effort:** Medium. **Risk:** Pseudoreplication, unsupported universal win claims; **G7**.

#### T32 — Compute five-repeat grouped RF sensor-channel permutation importance
- **Objective:** Fulfill the specified core interpretability analysis after model selection is already frozen.
- **SPEC requirements:** REQ-031.
- **Depends on:** T14, T26, T29–T30. **Owner:** Member 2, Member 1 checks feature-index grouping.
- **Scope:** For each of **8 selected RF** fits and each of **18 channels**, take one common held-out row permutation of its **four** associated normalized RF features, leave the other 68 features unchanged, and record held-out subject **supported-class macro-F1** drop over **5 repeats**. Save **720** signed repeat deltas plus eight baseline scores, deterministic RNG derivation from seed 42, per-subject/channel mean/variation, equal-subject across-fold summary, and explicitly labeled mean-of-six-channels location summaries. Never retrain or use test-derived rankings to change input/model selection.
- **Files/outputs:** `wearsense/interpretation.py`, `results/interpretability/` detailed and summary CSVs, `tests/test_permutation.py`.
- **Tests/validation:** Fixture proves same row permutation applied to four columns and none other; 8×18×5 unique records, baselines agree with RF participant OOF F1, negative deltas retained; reviewer checks noncausal wording.
- **Done when:** Full measured importance table is reproducible and cannot feed back into primary training. **Effort:** Medium. **Risk:** Correlated features/identity permutations; **G7**.

#### T33 — Record and summarize predefined training, inference and model-size costs
- **Objective:** Support the agreed practicality comparison with measured, contextualized quantities.
- **SPEC requirements:** REQ-034.
- **Depends on:** T26–T29; T14 for RF inference. **Owner:** Member 1, Member 2 reviews timing denominators.
- **Scope:** Reconcile all **72 fit wall times** (including NN validation/checkpointing), sum three-config cost by fold/family; for each selected model/test subject move/load on **CPU**, warm up once, run **five full passes** with batches ≤64 and compute median milliseconds/window. RF timing includes **72-feature extraction every timed pass**; common raw ingestion, cleaning and already-applied normalization excluded. Include NN tensor layout work/argmax, `eval()`/no-grad; save model serialized **decimal MB**, NN parameter counts, RF trees/node counts and software/hardware/thread context.
- **Files/outputs:** `wearsense/efficiency.py`, `results/efficiency/` timing/complexity CSVs, `tests/test_efficiency.py`.
- **Tests/validation:** Fake clock/spy confirms one warm-up + five timed passes, correct window denominators and RF feature extraction boundary; 72 nonnegative fit durations and all selected artifact sizes present.
- **Done when:** Every cost comparison states units, timing boundary and device; no device-agnostic or wearable-deployment claims. **Effort:** Medium. **Risk:** Mixed CPU/GPU or noisy small-batch timing; **G7**.

#### T34 — Render only traceable report-ready plots and tables
- **Objective:** Make scientific outputs understandable without creating decorative or unsupported figures.
- **SPEC requirements:** REQ-028, REQ-029, REQ-040.
- **Depends on:** T30–T33; actual NN histories from T27–T28. **Owner:** Shared, Member 1 figure generation, Member 2 numeric check.
- **Scope:** Render from saved CSVs: model pooled comparison, paired per-subject scores, class/support results, three raw and row-normalized 11×11 confusion matrices, NN training/validation loss and validation-F1 curves **with model/fold/config labels**, top RF channel/location importance with meaningful signed axes. Use readable units, legend, support and uncertainty/caveats. Template figures may be developed earlier but final figures may only use real completed run data.
- **Files/outputs:** `wearsense/reporting.py`, `results/plots/`, underlying figure source tables; plotting tests.
- **Tests/validation:** Reconstruct several plotted cell/bar coordinates from source CSV; selected curves correspond to correct 48 candidate histories (not test scores mislabeled validation); inspect visual legibility at report/slides size.
- **Done when:** Both teammates verify every intended report figure's values, axis labels, supports and provenance. **Effort:** Medium. **Risk:** Misleading axes, missing supports or mock results in report; **G7**.

#### T35 — Reproduce, regression-test and document the complete workflow in a clean environment
- **Objective:** Confirm that the deliverable is reproducible without the original developer's interactive state.
- **SPEC requirements:** REQ-035–REQ-039.
- **Depends on:** T29–T34; can draft README commands earlier. **Owner:** Member 1 drives, Member 2 follows independently.
- **Scope:** Start in a **new tested virtualenv**, install pinned packages, restore or obtain PAMAP2 with verified source hashes, run `pytest`, actual `preflight`, confirm matching config/roster, exercise artifact reload, then `analyze` using frozen OOF/training/importance logs to reconstruct final scores and plots **without refitting**. The *primary full 72-fit pipeline must itself have been executed using a documented clean, pinned environment* at T26–T28; independently verify its `run` path and recorded command sequence. If resources allow an additional clean full 72-fit rerun, compare output tolerances and keep it distinctly versioned; otherwise document why the recorded primary clean-environment run is the full end-to-end execution, not a bitwise cross-hardware guarantee. Validate `run` refusal on changed source/config hashes and safe interrupted-run behavior.
- **Files/outputs:** finalized reproducibility `README.md`, `pip freeze`/hardware record, clean-run checklist/test logs, full artifact inventory, versioned manifest.
- **Tests/validation:** `python -m pytest -q` including `SPEC.md` §10 deterministic tests (`T-DATA`, `T-SPLIT`, `T-NORM`, `T-FEAT`, `T-MODEL`, `T-LOSS`, `T-SELECT`, `T-METRIC`, `T-IMP`, `T-COST`, `T-ART`) and integration tests **T-INT-01–07**; independent score checks; clean `preflight/analyze`, model reload and tamper failure.
- **Done when:** Another team member reproduces final analysis from documented steps, can execute the full pipeline from the pinned environment, and verifies actual completed-run provenance. **Effort:** Medium (large only if a second full primary fit is attempted). **Risk:** Version/hardware nondeterminism, extra compute; **G8**.

#### T36 — Prepare and scientifically review the four-section PDF report
- **Objective:** Convert verified results into an independently defensible scientific account.
- **SPEC requirements:** REQ-041, REQ-045.
- **Depends on:** T10–T12, T30–T35; Introduction/Methods may be drafted from frozen protocol earlier. **Owner:** Both students author and interpret; agent support only as permitted.
- **Scope:** Create **Introduction; Methods; Results; Conclusion and Summary** in that order, for a general scientific audience. Explain question, PAMAP2 source/units, 11-vs-12-class change and subject 109 exclusion, actual missingness/window audit, 8-fold 6/1/1 split, leakage controls, normalization, RF/CNN/LSTM grids, seed/tuning/stopping, full macro-F1/participant/class comparisons, confusions, loss curves, permutation importance and computational costs. Conclude with benchmark-specific findings, limitations and potential (not demonstrated) health relevance; cite data/scientific sources. No raw epoch logs or unformatted data dumps.
- **Files/outputs:** student-controlled report source and `WearSense_Report.pdf`, reference list, narrative-to-CSV evidence checklist.
- **Tests/validation:** Both students independently recompute quoted headline metrics, inspect figures, check four headings, references, units, exclusions, ambiguity caveats and alignment to spec; ensure no fabricated outcomes or unsupported significance/clinical claims.
- **Done when:** Publication-ready PDF is reviewed by both students, complies with the handout and is supported sentence-by-sentence by evidence where empirical. **Effort:** Medium. **Risk:** Report text generated without permitted AI use or scientific understanding; **G9**.

#### T37 — Prepare, rehearse, and cross-review the 10-minute group presentation
- **Objective:** Make both presenters able to explain and defend the actual analysis.
- **SPEC requirements:** REQ-042.
- **Depends on:** T34, T36 (draft can begin with reviewed results). **Owner:** Both students, roughly equal speaking time.
- **Scope:** Slides follow four report sections; clearly show research question, common participant split, 1D CNN/LSTM/RF model designs, evaluation curves/performance comparisons, representative error patterns and RF importance, cautious takeaways, and supporting sources. Suggested 8–10 slides is **not an instructor requirement**. Rehearse at 10 minutes and prepare to answer questions about leakage, models, missing activities, and clinical relevance.
- **Files/outputs:** `WearSense_Presentation.pptx` (or instructor-accepted slides format), speaking plan, timing/QA notes.
- **Tests/validation:** Timed rehearsal; verify every displayed number/figure against PDF and frozen outputs; each member explains the other model, split rules and significance caveats.
- **Done when:** A 10-minute, balanced and scientifically consistent presentation is ready for December 11. **Effort:** Medium. **Risk:** Speaking-time imbalance or misleading plot; **G9**.

#### T38 — Final package, AI-use compliance and submission-readiness audit
- **Objective:** Deliver the entire required course package with no hidden missing dependency.
- **SPEC requirements:** REQ-043, REQ-044, REQ-045.
- **Depends on:** T35–T37, instructor policy confirmation from T01. **Owner:** Both students; one builds ZIP, the other audits it.
- **Scope:** Package PDF, slides and compressed code/data ZIP with source, tests, pinned requirements, config/roster, provenance, README, audits, output schemas, and permitted data. Exclude **each individual file >1 GB** from ZIP; include a **verified access link in the report** for any such excluded required data. No invented URL, private file or nonpermitted AI artifact. Complete `AI_USE_LOG.md` and the instructor-appropriate annotation/citation in actual submitted materials. Compare all empirical results across CSV, plots, report, and slides; confirm newer Canvas directions and final deadline.
- **Files/outputs:** `WearSense_Code_and_Data.zip`, final PDF/slides, verified artifact manifest, AI-use disclosure, Canvas upload checklist.
- **Tests/validation:** Open/unzip in a clean location, inspect included file sizes and absence of >1 GB individual data files, validate paths/README and dataset access links, review 45-REQ matrix, check slide/report values and required sections; retain Canvas receipt after students submit.
- **Done when:** **G9**: both students sign off the full package before **Dec 11, 3:30 p.m. ET**, with no unresolved requirement silently marked complete. **Effort:** Medium. **Risk:** Submission-format or academic-integrity changes; instructor directions govern.

## E. Verification gates and required manual examinations

**A gate is a student decision, not an automatic test assertion.** For each gate, record reviewer, timestamp, exact files/hashes checked, evidence and **PASS / BLOCKED / CONDITIONAL** status in `results/experiment_log.md`. `CONDITIONAL` never overrides a mandatory P0 blocker. A model appearing to work is not evidence of correct statistical design.

| Gate | Earliest point | What the student must personally examine | Release condition / action on failure |
|---|---|---|---|
| **G0 — Permission and capacity** | T01, revisit before T25 and T38 | Instructor/course guidance on Claude Code and AI attribution, new Canvas directions, permitted code/writing use; environment/hardware and competing final-project workload | Record permission/constraints and owner of open questions. Do not adopt uncertain AI-authored submitted work without clearance. |
| **G1 — Source/config correctness** | T02–T05 | `protocol.json`, exact original class IDs, 18 channel columns and sensor units against source readme, one real row and 54-field fixture, raw inventory and hashes | 11 classes, 18 motion signals, only 101–108 Protocol inputs; unresolved mapping/schema blocks T06 onward. |
| **G2 — Window/interpolation fidelity** | T06–T10 | Real timestamp histogram and `0.02 s` fragmentation, raw vs interpolated examples (especially walking/running/Nordic walking), boundary tests, accepted/rejected and discarded-tail arithmetic | Signed-off actual extraction, no silent threshold change; distorted/unfeasible data requires a documented **pre-training** protocol decision and re-audit. |
| **G3 — Real preflight and split validity** | T11–T12 | Subject×class final *eligible* counts, eight rows of 6/1/1 roster, D26 replacement evidence, candidate/test coverage, PASS manifest, failing-leakage fixtures | Every test subject nonempty, 11 training and validation classes, no person leakage; all P0 data assertions pass **before any primary fit**. |
| **G4 — Shared baseline and metrics** | T13–T17 | Independent train-only mean/std arithmetic and perturbation test, 72 features/order, hand-scored macro-F1, **synthetic** RF source-to-score walkthrough | No inferred normalizer parameters from val/test; RF, NN source windows and metric contracts are consistent. Synthetic score is clearly non-scientific. |
| **G5 — Approval to launch frozen primary experiment** | T18–T25 | CNN/LSTM tensors/gradients, weighted CE, Adam/clipping, earliest-best checkpoint/ties, synthetic three-model OOF, seed, source/roster/config/code hashes, CPU/GPU capacity and estimate; instructor AI-use disposition | Both students sign freeze; `run` matches passed actual preflight and the exact 72-fit plan. Failed gate means **no** primary fit. |
| **G6 — Completed scientific evidence** | T26–T29 | 72 fit ledger entries, 48 NN histories, 24 selected model/fold results, actual complete OOF cross-model ID equality, candidate scores, checkpoint restores/hashes and failure log | Full primary study only if all required sets exist and match. Missing fits/folds → status `INCOMPLETE`; no eight-person primary comparison claim. |
| **G7 — Statistical/figure verification** | T30–T34 | Hand-derived confusion/F1 checks; fixed-11 vs subject-supported denominators; paired eight-person results; top confusions; RF 720 repeat records, noncausal caveats; all timing boundaries; readable plots | Figures/results are rebuilt from saved evidence; any mismatch or test-derived tuning blocks publication until corrected under run-revision policy. |
| **G8 — Reproducibility** | T35 | New-venv setup and full documented `run` history, clean `preflight`/`analyze`, tests and data hashes, model CPU reload, source-to-figure provenance, failure/tamper tests | Another member can reproduce analysis and run instructions from clean setup; nondeterministic backend limitations documented. |
| **G9 — Submission readiness** | T36–T38 | Complete PDF with required four sections, 10-minute equal-time slide rehearsal, ZIP contents/size/link, AI annotation/reference, model/figure claims and instructor updates | Both students approve deliverables and submit on Canvas before official deadline; record receipt. |

**Important separation:** G2/G3 inspections use raw data quality and label coverage **before** model outcomes. G5 must be signed **before test predictions**. G7 may inspect test outcomes to *describe* performance and importance, but not to choose models, change sensors, reassign people, alter thresholds, or discard poor-performing folds.

## F. Scientific validation plan (beyond passing software unit tests)

1. **Raw signal reality check:** Independently confirm the 54-field schema/units and exact sensor indices against PAMAP2 documentation and sample source rows; inspect true timestamp distributions and whether the fixed `0.02 s` gap rule destroys biologically meaningful segments. Quantify discontinuities and the class-specific number/duration of resulting usable windows. Pre-modeling revisions, if essential, require documented human decision and a new protocol version.
2. **Missingness, interpolation and selection bias:** Compare measured eligible/rejected windows by person/activity/channel and the discarded-tail count. Review before/after waveforms of internally filled sequences and note possible dampening of short peaks or motion cues. The old exploratory **8,437** number is an estimate, **not** a target or observed result. Missingness may correlate with activity; report this limitation.
3. **Independent participant validation:** Use exact eight held-out people once, six people for fitting and one *different* person for validation. Ensure all 11 training/validation classes have support; test classes may be absent. Independently inspect D26 substitutions and their coverage evidence. A window is **not** an independent person. Forbid participant metadata as predictors, and confirm shared test IDs across RF/CNN/LSTM.
4. **Fit-only parameter checks:** Perturb held-out signals and labels on synthetic data: the six-subject normalizer, training RF features, weighted loss and seed-based candidate initialization must not change. Check channel means and population stds numerically. BatchNorm statistics must not update in validation/test mode.
5. **Learning behavior:** Verify CNN/LSTM logits, label dtypes, finite weights/gradients/loss, weighted training and validation CE logging, validation macro-F1 histories, strict improvement, 10-epoch patience and epoch ≤60. Inspect selected vs last-epoch checkpoint differences for a synthetic known best-early case. The same NN optimization protocol applies to both families; differences in architectures/features remain disclosed.
6. **Metric mathematics and missing classes:** Recompute one or more final confusion matrices and F1 values from raw OOF counts independently of production `evaluation.py`; cross-check scikit-learn with `labels=0..10` and `zero_division=0`. Confirm **pooled** macro-F1 is not the average of eight subject F1 values. For a subject lacking running, for example, remove that class only from that subject's macro denominator, but retain errors into it. Report support and relative class representation.
7. **Paired participant and activity error checks:** Evaluate same eight people per family, display absolute differences, wins/losses/ties and support, and review whether headline pooled ranking agrees with participant patterns. Validate off-diagonal top-three unordered confusion pairs with both directions; propose tentative motion explanations without treating them as causal findings. No unplanned window-level p-values or unsupported significance claims.
8. **Permutation interpretation validity:** After selection, verify RF channel permutations move exactly **four columns in unison**, never permute the other 68, and compute per-fold **supported-class** score change from the unperturbed baseline. Retain **signed** outcomes including zero/negative values, five repeats, and equal-subject summaries. Correlated channels and unnatural perturbed combinations limit causal interpretation; mean channel importance at a location is **not** full-location ablation.
9. **Runtime validity:** Check whether fit times include validation/checkpointing, whether RF CPU prediction time includes 72-feature extraction and excludes earlier cleaning/scaling, whether repeated timings are medians of five full passes after warm-up, and whether `ms/window`, decimal MB, model node/parameter counts, CPU/GPU and library context are correctly stated. Do not imply hardware-neutral algorithm cost or real-time wearable viability.
10. **Scientific conclusions and limitations:** The question is comparative generalization on **eight PAMAP2 participants** under a controlled benchmark. Discuss unequal activity coverage, participant clustering, imputation distortion, 11-class revision, single validation person and seed, narrow tuning grids, RF-vs-NN feature representation mismatch, permutation correlations, no clinical/free-living deployment evidence, and descriptive rather than broad population inference. A null/negative deep-learning result remains meaningful.

**Independent reference test set:** Implement `SPEC.md` §10 fixtures `T-DATA-01–05`, `T-SPLIT-01–02`, `T-NORM-01–02`, `T-FEAT-01`, `T-MODEL-01–02`, `T-LOSS-01`, `T-SELECT-01`, `T-METRIC-01–03`, `T-IMP-01`, `T-COST-01`, `T-ART-01`; integration `T-INT-01–07`. Add negative fixtures for subject overlap, changed source/config hash, nonfinite tensors, zero class support, duplicate OOF keys and wrong model input shape. Mathematical oracles should use hand calculations or independent code, not only the same library function called twice.

## G. Reproducibility and final deliverables

### Frozen study and saved evidence

Before primary fitting, preserve reviewed `configs/protocol.json`, final `configs/loso_folds.csv`, source-file SHA-256s, config/split/code hashes, actual audit and window index, data acquisition/version, environment versions, hardware, timestamp of freeze and seed. Keep immutable raw files and `models/` selected checkpoints with architecture/normalizer IDs. Store **one row per fit** in the 72-key ledger, **one row per model/test window** in OOF, all selection/epoch logs and the failures/deviations log. Use distinct directories or run identifiers after genuine bug corrections; rerun **all affected** fits and analyses consistently, not only poorly scoring folds.

### Reproduction commands and clean-environment acceptance

README must document the real UCI PAMAP2 acquisition source/DOI, data placement under `data/PAMAP2_Dataset/Protocol/`, checked source hashes and academic-use terms where applicable, pinned Python/PyTorch/scikit-learn dependencies, CPU/CUDA choices, complete commands, expected output directory/file schemas, and known nondeterminism. The **full primary run** must be executed from a freshly documented compatible environment rather than relying on unrecorded notebook state. Verify on another fresh venv that tests, raw-data preflight, selected model reload, and prediction-based `analyze` work; an additional full 72-fit reproduction can be performed if compute permits, with its run ID distinct. Document any non-bitwise device differences without substituting a new favorite result.

### Deliverable inventory and student ownership

| Artifact | Required contents / owner | Acceptance |
|---|---|---|
| Scientific PDF (`WearSense_Report.pdf`, suggested name) | Both students: four required sections, comparison tables and 11-class supports, actual diagnostic curves, interpretability, cost and limitations | Publication-ready; every empirical number backed by CSV and no clinical overclaim |
| Slides (`WearSense_Presentation.pptx`, suggested) | Both students: same four-section story, architecture visuals, curves, results, interpretation | **10 minutes**, approximately equal speaking time, figures equal report |
| Compressed source/data ZIP (`WearSense_Code_and_Data.zip`, suggested) | Both: minimal code, tests, frozen config, README, provenance, permitted data and outputs | Opens cleanly; **no single included data file >1 GB**; verified report link for any excluded large required file |
| Optional supplementary PDF | Only if needed; no additional scientific obligation | Does not delay required files |
| AI-use annotation and references | Both; instructor-prescribed placement, supported by internal log | User independently verifies work; **TO CONFIRM WITH INSTRUCTOR** allowed Claude Code roles and annotation requirements |
| Canvas submission | Students | All required files uploaded before **Dec 11, 2026, 3:30 p.m. ET**; confirmation/receipt retained |

**Parallel communication work permitted:** Once G3/G5 freeze is complete, write and peer-review the report's Introduction/Methods and outline slides while primary fits run. Do **not** prewrite empirical Results with guessed metrics or fabricate figures. The final scientific narrative is authored/owned by the students under applicable AI rules.

## H. Contingency and scope reduction

**Order of protection:** (1) subject-disjointness and data validity; (2) all 11 predeclared classes/8 test people and three model families; (3) validation-only selection/72 fit ledger; (4) full OOF metrics and RF interpretability; (5) required loss curves, comparisons, runtime/size, documentation/report/slides/ZIP; **never add** P2 items at the expense of these. The primary protocol remains binding unless an explicit, pre-test human decision/revision is recorded.

| Trigger | Immediate action | Permitted fallback and prohibited shortcut |
|---|---|---|
| Raw files unreadable, columns ambiguous, source hashes mismatch | Stop T04/T05/T12 and identify correct original UCI source/data version | Fix acquisition/schema with documented provenance, rerun preflight. **Do not** guess indices or mix Optional/109. |
| Actual `0.02 s` timestamp rule yields severe fragmentation | Show timestamp histogram, split/retention audit and class supports at G2 | Seek documented **pre-training** protocol decision, version change and full re-audit; never auto-relax threshold from poor test performance. |
| Some validation group loses a class | Execute exact D26 candidate rule, save rationale | If no valid replacement preserves 11-class train/validation coverage, **stop and explicitly revise protocol before fitting**; do not silently drop subjects/classes. |
| Local interpolation leaves nonfinite data, or active-class signal quality is questionable | Fix demonstrable implementation bug and rerun all preprocessing checks | If scientific rule itself is infeasible, document and obtain pre-training revision; do not add unapproved smoothing, padding, or resampling. |
| GPU unavailable, LSTM too slow or storage low | Run CPU synthetic smoke and measure realistic resource needs **before** primary launch | Use existing approved compact architectures and bounded grid; schedule/serialize fits and avoid duplicate reruns. Change hardware with logging, not model criteria. If 72 cannot finish, mark study **incomplete** or seek explicit pre-test protocol revision; **never** cherry-pick folds/configs. |
| Primary fit fails, nonfinite gradient, interrupted session | Log candidate `FAILED`, retain evidence; diagnose code/environment and affected scope | Correct genuine bugs, create versioned artifacts and **rerun every affected** fold/config consistently. Do not secretly choose the best of multiple seeds/retries. |
| Not enough time for optional analysis | No optional experiments are on the current critical path | Continue RF importance, errors, training curves, efficiency and deliverables; **do not implement** wrist-only ablation, Integrated Gradients, nested CV, new seed sweep or extra models as normal work. |
| Instructor requires neural-specific attribution or confirms an approved ablation requirement | Record direct updated instructor instruction and prioritize compliance | Add a separately approved **minimal** requirement-specific work item only after assessing impact, without using held-out explanations to optimize models. This is a governed scope change, **not** assumed primary scope. |
| Report/slides late while training continues | Draft Methods/Introduction, captions and source notes from frozen protocol; prepare presentation skeleton | Use verified saved figures as they complete. No invented metrics or scientific claims. If mandatory results are incomplete, disclose explicitly rather than pretending eight-fold completion. |
| Schedule slips toward December 11 | Halt nonessential refactoring, polish and optional exploration; protect packaging/rehearsal time | Preserve all P0 and course P1 requirements, perform minimal readable visualization, seek instructor guidance on genuinely impossible compliance; document partial status truthfully. |
| AI/Canvas policy unclear | Student checks latest instructor/Canvas directions now | Avoid unauthorized agent-authored material and record disclosure decisions; log **TO CONFIRM WITH INSTRUCTOR** until resolved. |

**Time-boxing rule:** Prefer narrow tests and a working synthetic vertical slice over “perfect architecture” work. A failed P0 gate is not a request to broaden the project; it is a stop-and-review moment. No deployment, dashboard, alternate sensor set, more models, extensive tuning, significant window-length sweeps, new datasets, extra seeds, or supplementary PDF are scheduled as implementation tasks.

## I. Master task checklist and requirement-coverage audit

**Status legend:** `Not started` → `In progress` → `Blocked` / `Ready for review` → `Done`. Do not mark **Done** merely because Claude Code reports a successful command: attach test command/output, changed-file list, artifact path/hash, human reviewer and applicable gate sign-off. `Blocked` items retain an owner and a recorded recovery decision. Dependencies below refer to **prerequisite completion or an approved earlier gate**, not simply to an available source file.

### I1. Ordered implementation checklist

| Task | Work item | Must finish first | Owner | Status | Verification / evidence to attach |
|---|---|---|---|---|---|
| [ ] **T01** | Pinned environment and AI governance | — | Member 1 + both for policy | Not started | Fresh installs, imports, disclosure issue log; G0 |
| [ ] **T02** | Single validated protocol | T01 | Member 1 + both | Not started | Invalid config tests, frozen constants/hash; G1 |
| [ ] **T03** | CLI/status/synthetic scaffolding | T01–T02 | Member 1 | Not started | CLI help/refusal and fixture tests; G1 |
| [ ] **T04** | Source inventory | T02–T03 | Member 1 | Not started | Exactly eight source hashes/paths; G1 |
| [ ] **T05** | Raw parser and class/channel mapping | T04 | Member 1, Member 2 reviews | Not started | 54-field sentinel/invalid-input tests; G1 |
| [ ] **T06** | Timestamp/activity segmentation | T05 | Member 1 | Not started | Boundary fixtures and real gap audit; G2 |
| [ ] **T07** | Canonical 200×18 windows | T06 | Member 1 | Not started | Stable IDs, no-crossing and 199/200 tests; G2 |
| [ ] **T08** | Eligibility thresholds/reasons | T07 | Member 1 | Not started | NaN/Inf/5-vs-6/36-vs-37 tests; G2 |
| [ ] **T09** | Timestamp-aware interpolation | T08 | Member 1 + Member 2 | Not started | Hand interpolation and finite waveform check; G2 |
| [ ] **T10** | Final preprocessing audit | T04–T09 | Both | Not started | Reconciled counts and waveform inspection; G2 |
| [ ] **T11** | LOSO roster and D26 fallback | T10 | Member 2 + Member 1 | Not started | Eight 6/1/1 disjoint class-covered folds; G3 |
| [ ] **T12** | Real preflight gate | T02–T11 | Both | Not started | PASS manifest or explicit STOP; G3 |
| [ ] **T13** | Train-only normalization | T11–T12 | Member 1, Member 2 reviews | Not started | Independent train-only stats/leakage test; G4 |
| [ ] **T14** | RF 72 features | T13 | Shared | Not started | Independent 72-feature arithmetic and order; G4 |
| [ ] **T15** | Core scoring primitives | T02, T11 | Member 2 | Not started | Hand-derived macro/subject support tests; G4 |
| [ ] **T16** | Three RF candidates and selection | T14–T15 | Shared | Not started | Parameters and validation-only tie test; G4 |
| [ ] **T17** | **First synthetic RF vertical slice** | T03, T12–T16 | Both | Not started | NON-SCIENTIFIC source→OOF→F1 demonstration; G4 |
| [ ] **T18** | Three CNN variants | T13, T17 | Member 1 | Not started | All output/gradient/shape tests; G5 |
| [ ] **T19** | Three LSTM variants | T13, T17 | Member 2 | Not started | Hidden-state/reset/dropout/shape tests; G5 |
| [ ] **T20** | Training class weights and seed | T15, T18–T19 | Shared | Not started | Train-label-only and repeatability tests; G5 |
| [ ] **T21** | Shared NN optimization loop | T18–T20 | Member 1 + Member 2 | Not started | Adam/clipping/CE/mode/epoch tests; G5 |
| [ ] **T22** | Epoch selection/checkpoints/fit logs | T16, T20–T21 | Member 2 + Member 1 | Not started | Strict-best/patience/tie/no-refit tests; G5 |
| [ ] **T23** | Full synthetic 3-model fold | T17–T22 | Both | Not started | NON-SCIENTIFIC CPU OOF/negative tests; G5 |
| [ ] **T24** | Storage/freeze/error recovery | T03, T12, T22–T23 | Member 1 + Member 2 | Not started | Hash/reload/tamper/rerun tests; G5 |
| [ ] **T25** | Primary runner and final freeze gate | T12–T24 | Both | Not started | Signed pre-run roster/config/72-key rehearsal; G5 |
| [ ] **T26** | **24 primary RF fits across 8 folds** | T25, G5 | Shared | Not started | 8 selected forests, full RF OOF, 24 logs; G6 |
| [ ] **T27** | **24 primary CNN fits across 8 folds** | T25, G5 | Member 1 | Not started | 8 CNN models/OOF, 24 full histories; G6 |
| [ ] **T28** | **24 primary LSTM fits across 8 folds** | T25, G5 | Member 2 | Not started | 8 LSTM models/OOF, 24 histories; G6 |
| [ ] **T29** | Full 72-fit/OOF/artifact audit | T26–T28 | Both | Not started | 72 keys, 24 selected sets, all OOF ID sets equal; G6 |
| [ ] **T30** | Pooled/subject/class/confusion results | T15, T29 | Member 2 + Member 1 | Not started | Saved-OOF independent scoring; G7 |
| [ ] **T31** | Participant pairs and top confusions | T30 | Member 2 + both | Not started | Eight-person paired table, top-3-pair oracles; G7 |
| [ ] **T32** | RF grouped permutation | T14, T26, T29–T30 | Member 2 + Member 1 | Not started | 720 signed repeats, eight baselines; G7 |
| [ ] **T33** | Efficiency measurement | T14, T26–T29 | Member 1 + Member 2 | Not started | 72 fit costs, five CPU passes and size fields; G7 |
| [ ] **T34** | Figures/tables | T27–T28, T30–T33 | Both | Not started | Labels/units/support and numeric CSV reconciliation; G7 |
| [ ] **T35** | Clean-environment reproducibility | T29–T34 | Both | Not started | Full recorded run, clean pytest/preflight/analyze and reload; G8 |
| [ ] **T36** | Four-section PDF report | T10–T12, T30–T35 | Both | Not started | PDF content, figure/number and citation review; G9 |
| [ ] **T37** | Ten-minute slides and rehearsal | T34, T36 | Both | Not started | Equal-time presentation, slide/report match; G9 |
| [ ] **T38** | ZIP/disclosure/final package | T01, T35–T37 | Both | Not started | Open ZIP, file-size/link/AI/Canvas audit; G9 |

**Execution tracking:** For any task, record `start`, `finish`, `branch/commit`, `changed files`, `command/test results`, `artifact paths/hashes`, `reviewer`, `gate`, and `status` in the project log or task tracker. Keep **one active coding task per agent**; parallel teammate work may occur only across nonconflicting files behind shared data contracts. An independent reviewer—not the implementing agent alone—accepts each gate.

### I2. Mandatory SPEC.md traceability: implementation **and verification**

The following is a **coverage assignment**, not a claim that any requirement currently passes. Every mandatory `REQ-001`–`REQ-045` from `SPEC.md` §7 appears **once** below, with at least one implementation task and a specific manual verification gate. Tests and artifacts in the task descriptions/section E supply the objective acceptance evidence. P0 cannot be waived as a scheduling convenience; P1 is required for the complete course-facing project.

| SPEC requirement | Implementation task(s) | Verification step/gate | Expected objective evidence |
|---|---|---|---|
| **REQ-001** | T02, T25 | G1, G5 | Validated exact protocol JSON and matching hash; invalid keys fail |
| **REQ-002** | T04, T12 | G1, G2 | Eight selected read-only Protocol files and SHA-256 inventory |
| **REQ-003** | T05, T12 | G1 | Valid 54-field parser and file/row-specific failure tests |
| **REQ-004** | T05 | G1 | Exact 18 raw indices, names, units; sentinel no-leak feature check |
| **REQ-005** | T05, T10 | G1, G2 | 11 fixed labels, original ID inverse map, exclusion boundaries |
| **REQ-006** | T06 | G2 | Timestamp/label/file gap fixtures plus real fragmentation audit |
| **REQ-007** | T07 | G2 | Stable ID, 200/200 source rows, purity and tail accounting |
| **REQ-008** | T08 | G2 | Inclusive missingness and endpoint/Inf rejection tests |
| **REQ-009** | T09 | G2 | Timestamp-weighted oracle, finite filled 200×18 arrays and plots |
| **REQ-010** | T10 | G2 | Reconciled participant×class/source/reason audit and waveforms |
| **REQ-011** | T03, T12, T25 | G3, G5 | Matching PASS preflight required; injected failures block run |
| **REQ-012** | T11 | G3 | Eight once-held-out subject rosters; six/one/one and shared windows |
| **REQ-013** | T11 | G3 | D26 maximal-min-support/tie tests, recorded replacement or STOP |
| **REQ-014** | T13 | G4 | Training-only 18 means/std/flags per fold; perturbation test |
| **REQ-015** | T14 | G4 | Exact 72 mean/std/min/max features and channel grouping |
| **REQ-016** | T16, T26 | G4, G6 | Approved RF parameters, three validation candidates/fold, 24 fits |
| **REQ-017** | T18, T27 | G5, G6 | CNN block/width/tensor and gradient tests plus 24 fits |
| **REQ-018** | T19, T28 | G5, G6 | LSTM layers/hidden/head/state tests plus 24 fits |
| **REQ-019** | T20, T27–T28 | G5, G6 | `N/(11*n_c)` train-only weights; RF balanced, missing-class fail |
| **REQ-020** | T21, T27–T28 | G5, G6 | Adam settings, batch/clip/modes, cap and finite CE histories |
| **REQ-021** | T20 | G5 | Per-candidate seed-42/determinism metadata and repeatable fixture |
| **REQ-022** | T22 | G5 | Earliest-strict-best checkpoint/patience/cap/restore sequence tests |
| **REQ-023** | T16, T22, T25 | G5, G6 | Exact 3 candidate scores, validation-only selection and tie rule |
| **REQ-024** | T16, T22, T26–T29 | G5, G6 | Six-subject selected fits, zero train+val refits, 72-fit budget |
| **REQ-025** | T17, T23, T25–T29 | G6 | One traceable OOF result per window/family and identical IDs |
| **REQ-026** | T15, T30 | G4, G7 | Pooled fixed-11 macro-F1 from concatenated OOF, manual math |
| **REQ-027** | T15, T30 | G4, G7 | Supported-class subject F1, accuracy, class P/R/F1/support |
| **REQ-028** | T30, T34 | G7 | Three raw/row-normalized 11×11 matrix CSVs and zero-row test |
| **REQ-029** | T21, T27–T28, T34 | G5, G7 | 48 NN histories; correctly labeled train/val loss and val F1 curves |
| **REQ-030** | T22, T25–T29 | G6 | 72 planned `(fold,model,config)` rows, choices and failure statuses |
| **REQ-031** | T32 | G7 | 8 RF baselines and 720 signed four-feature joint permutation repeats |
| **REQ-032** | T31 | G7 | Three off-diagonal activity pairs/model, both directions/support |
| **REQ-033** | T31 | G7 | Pooled ranking, absolute deltas and matched eight-person comparisons |
| **REQ-034** | T26–T28, T33 | G7 | 72 fit wall times; 5-pass warmed CPU latency; MB/complexity/context |
| **REQ-035** | T24, T29, T35 | G6, G8 | 24 selected artifact CPU reloads, prediction parity, hashes/IDs |
| **REQ-036** | T02, T24–T25 | G5, G8 | Frozen before test; tampered source/config/roster blocks execution |
| **REQ-037** | T24, T29, T35 | G6, G8 | Explicit failures, versioned correction and all-affected-rerun test |
| **REQ-038** | T01, T03, T17, T25, T35 | G8 | Clean `preflight`, `run`, `analyze`, help and pytest instructions |
| **REQ-039** | T03, T12, T17, T23, T25, T29, T35 | G3, G5, G8 | All required unit/integration/leakage/smoke and tamper tests pass |
| **REQ-040** | T34 | G7, G9 | Verified axes/support, plot-to-table numerical agreement |
| **REQ-041** | T36 | G9 | Four-section PDF, model metrics/losses/importance/limitations |
| **REQ-042** | T37 | G9 | Rehearsed 10-minute slides, approximately equal speaking and Q&A |
| **REQ-043** | T38 | G9 | ZIP opens, required material, >1 GB rule, verified required links |
| **REQ-044** | T01, T38 | G0, G9 | AI log, permissible use reviewed, submission annotation/reference |
| **REQ-045** | T36, T38 | G9 | Source, eight-person, representation, noncausal and clinical caveats |

### I3. Final audit protocol

Before marking M7 complete, the supervising students must independently answer **yes** to every question below; otherwise name the unmet `REQ`, keep M7 **Blocked**, and record corrective action.

- [ ] **Coverage:** Is there direct test, log, artifact, figure, or human-reviewed PDF/slide evidence for **every REQ-001 through REQ-045**? Do requirement IDs, implementation task IDs and verification gates in the table correspond to actual evidence, not merely a checked box?
- [ ] **Protocol:** Are `D01–D29` honored, including **11** activities, **18** channels, **200** samples/stride **200**, 0.02-s rule, bounded local interpolation, eight 6/1/1 LOSO folds, exact grids, class weights, `Adam`, seed 42 and no refit?
- [ ] **Real data:** Are all sample counts **actually measured under the final rules**, not copied from exploratory EDA? Are all exclusions/rejection causes, class support and train/test boundaries independently checked?
- [ ] **Complete experiments:** Do 72 fit rows (24 RF + 24 CNN + 24 LSTM), 48 neural candidate histories, 24 chosen models, 24 selected-model/test-subject prediction sets and complete common OOF keys exist, with recoverable models and correct provenance?
- [ ] **Science:** Is the primary score **pooled fixed-11** macro-F1, secondary per-subject score ground-truth-support-aware, RF permutation count **720**, and all comparisons descriptive/qualified rather than causal or falsely statistically significant?
- [ ] **Reproducibility:** Was the full pipeline run in a documented clean environment, with source/config/roster hashes and tested commands? Can an independent clean environment rerun preflight/tests and reconstruct metrics/plots from saved OOF without fitting?
- [ ] **Submission:** Does the PDF contain Introduction/Methods/Results/Conclusion and Summary, including NN loss curves and interpretability? Are slides rehearsed at 10 minutes with near-equal speaking time? Is ZIP complete and size-compliant, any excluded-data link verified, and AI use properly disclosed under instructor direction?
- [ ] **No scope creep:** Have the team avoided unapproved wrist-only ablation, Integrated Gradients, new model families, nested CV, multiple seeds, deployment and cosmetic work until mandatory obligations are satisfied? If instructor direction elevated an optional item, is the change dated and explicitly approved?
- [ ] **Integrity of conclusions:** Are result values consistently traced from final OOF/logs → CSV tables → figures → report → presentation, with no synthesized outcomes, silent cherry-picking or partial-run claims of completeness?

**Final status rule:** A successful synthetic demo is a *working interface*, not an empirical result. A failed P0 gate is *blocked scientific work*, not a low-scoring model. A fully executed but imperfect-performing comparison is a *valid study* if methodologically sound, scientifically qualified, reproducible, and documented. Submission readiness also requires the separate P1 course obligations and applicable academic-integrity approval.
