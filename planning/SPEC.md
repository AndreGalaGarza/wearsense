# WearSense — Authoritative Technical Specification

**Project:** WearSense: Cross-Subject Human Activity Recognition Using Deep Learning  
**Course:** BIOSTAT 664 — Artificial Intelligence in the Health Sciences, Fall 2026  
**Document:** `SPEC.md`  
**Status:** Implementation contract and **pre-experiment** specification; not a record of completed training or empirical results  
**Specification date:** November 20, 2026  
**Course submission deadline:** **Friday, December 11, 2026, 3:30 p.m. Eastern Time**, via Canvas  
**Intended implementers:** Two student researchers and a coding assistant operating under student review and applicable instructor permission

> **Implementation rule:** Implement the **confirmed primary protocol** exactly. Do not optimize against held-out test results. A failed data-quality gate is a reason to stop and document a protocol issue, **not** permission to silently adjust a threshold, exclude a difficult subject, or omit a fold.

## Authority, scope, and notation

This specification integrates the actual two-page `project.pdf` instructor handout, `PROJECT_DESCRIPTION.md`, the November 10, 2026 `BIOSTAT 664 WearSense Final Project Proposal.md`, `INTERVIEW_DECISIONS.md` (29 explicitly confirmed decisions), the uploaded course-success guide, and PAMAP2 dataset documentation. The detailed decision register is the source of truth for *team methodological choices*; the handout controls *course obligations*. Any newer direct instructor instruction takes precedence over both. The original proposal's 12-activity task was **superseded by the confirmed 11-activity task**, excluding rope jumping on preliminary data-coverage grounds. No written instructor approval of that scope change is contained in the inspected files.

Terms used below:

- **[COURSE]**: expressly stated by `project.pdf` or identified as a summarized course policy in the uploaded success guide; the latter is **not** an independently verified original syllabus.
- **[DECIDED D##]**: approved by the project owner in the 29-question interview; see `INTERVIEW_DECISIONS.md`.
- **[ENGINEERING CONVENTION]**: minimal deterministic detail selected here to make implementation/test execution unambiguous; **not** a new instructor mandate or a changed experimental hypothesis. Such choices must be logged in the frozen configuration and verified before training.
- **[VERIFY BEFORE TRAINING]**: factual or data-feasibility gate that cannot be declared passed from preliminary audits.
- **[TO CONFIRM WITH INSTRUCTOR]**: unresolved course-policy or proposal-approval question; do not infer an answer.

**P0 / blocking** means failure makes scientific evaluation invalid or prevents the MVP. **P1 / required** means needed for a complete report, reproducible study, or submission, though it does not justify bypassing a P0 gate. **P2** features are excluded from the primary implementation unless explicitly authorized and scheduled as separate work.

---

# 1. Project overview

## 1.1 Purpose and research question

Build a locally runnable, offline, reproducible research pipeline comparing three human activity recognition (HAR) approaches on **previously unseen participants** from the **PAMAP2 Physical Activity Monitoring** dataset:

1. A temporal **1D convolutional neural network (CNN)** operating on normalized sensor sequences.
2. A single-layer **long short-term memory network (LSTM)** operating on the same normalized sequences.
3. A **random forest (RF)** baseline operating on 72 statistics extracted from those same normalized windows.

**Primary question:** How do the CNN and LSTM compare in classifying physical activities for previously unseen PAMAP2 participants, and does either outperform the random forest baseline?

**Secondary questions:** How do errors vary by activity and held-out participant? Which sensor channels does the selected random forest rely on under perturbation? What are the observed training, inference, and artifact-size costs?

The statistical endpoint is **pooled out-of-fold 11-class macro-F1** from eight leave-one-subject-out (LOSO) test folds. The inference target is the observed cross-subject performance **of these three specified pipelines on the included PAMAP2 cohort**. The work is a controlled **offline method comparison**, not a clinical application, deployed wearable service, causal sensor study, or claim about unseen populations in general.

## 1.2 Fixed primary scope

- **Subjects:** original PAMAP2 Protocol recordings for participants **101–108**, once each as the held-out test participant; **109 excluded**.
- **Classes:** original activity IDs **`[1,2,3,4,5,6,7,12,13,16,17]`**; rope jumping `24`, transition/other `0`, and all optional activities excluded.
- **Signals:** **18** channels: ±16g accelerometer x/y/z and gyroscope x/y/z from hand/wrist, chest, and ankle IMUs.
- **Windows:** **200 consecutive raw samples**, **nonoverlapping**, one unambiguous activity label, bounded window-local interpolation, no time/label/recording boundary crossing.
- **Experimental design:** eight predetermined LOSO test folds; each has six train subjects, one separate validation subject, one test subject. All models use the same eligible window IDs and subject assignments.
- **Search budget:** three configurations per model per fold, **72 planned fits** total (24 per model), **seed 42**, no post-selection retraining.
- **Outputs:** auditable data processing, selected models, predictions, validation logs, all required metrics/figures, interpretability and efficiency reports, PDF report, 10-minute slides, code/data ZIP, and AI-use documentation as permitted by the course.

## 1.3 Completion principle

Success means **correct implementation, valid subject-independent evaluation, traceable results, and defensible interpretation**—not a particular macro-F1 threshold or a predetermined winning model. All numerical results and final retained-window counts must be computed from real executions; **no benchmark results are specified or implied here**.

---

# 2. Authoritative requirements

## 2.1 Course obligations [COURSE — `project.pdf`, pp. 1–2]

The project must apply deep-learning methods to a real-world health/biology dataset under a **clear overarching research question**, with thoughtful validation and interpretation. Submission is via **Canvas by December 11, 2026, at 3:30 p.m. ET**. The **proposal** was due **November 10, 2026, at 3:30 p.m. ET**, by email; its submission or approval status is not established by the accessible proposal text.

The course requires:

- A **publication-ready PDF report** for a general scientific audience, with these four main sections in this order: **Introduction; Methods; Results; Conclusion and Summary**. Its Methods describe acquisition/cleaning, train/test separation, model architectures and baselines, hyperparameters, and training. Results must contain **performance comparisons, training/validation loss curves, and model interpretability analysis**, with properly explained publication-ready tables/figures. The conclusion addresses findings, limitations, and clinical/biological relevance. No pasted raw logs or partially formatted dataset displays.
- A **10-minute presentation** in class on **December 11**, organized around the report's sections, explaining model choices, architectures, results, performance curves, and interpretability figures. The two group members speak for approximately equal time and can answer audience questions.
- **Presentation slides**, an **optional supplementary PDF**, and a **compressed ZIP with code and data used**, in addition to the final PDF report. **Exclude individual data files larger than 1 GB** from the ZIP and place an access link for such excluded files in the report. Verify the link if needed; do not invent one.

No instructor-imposed minimum macro-F1, slide count, mandatory hardware, specific Python version, or required file-naming convention appears in the handout. The suggested 8–10-slide presentation and artifact names below are team choices, **not** course rules.

## 2.2 Retained and revised proposal commitments

**Retained:** public PAMAP2 dataset; all three IMU placements; 18 motion channels; subject-independent CNN/LSTM vs RF comparison; LOSO testing and separate subject validation; class-level and subject-level analysis; training diagnostics; scientific/health motivation; RF interpretability; manageable architectures; reproducible code; two-person team participation.

**Deliberately revised by the later interview:** target **11 rather than 12** activities (exclude rope jumping); fixed 200-sample/zero-overlap windows; precise missing-data rule; exact split roster; 72-feature RF; fixed three-config grids, optimizer, selection, scaling, seed, and artifacts. These revisions are **pre-modeling decisions** and must be described in the report. The earlier proposal's full-sensor versus wrist-only ablation is **not part of the MVP**; Integrated Gradients remains conditional/optional.

## 2.3 Non-negotiable scientific constraints

1. **No participant leakage:** no same participant in two splits within a fold; no train/validation/test mixing in model fitting, scaling, class weights, or selection.
2. **No temporal leakage:** windows must not cross files, people, activity runs, excluded rows, or unacceptable timestamp gaps; interpolation never leaves a window.
3. **No test-guided development:** no test score influences preprocessing, features, model configuration, epoch, split assignment, or class exclusions. Test-set permutation importance is descriptive and occurs **after** prediction/model selection; it cannot feed back into choices.
4. **Comparable input evidence:** all three models predict exactly the same included test windows and encoded classes; RF has an explicitly different *representation* from neural networks.
5. **Preflight-before-training:** actual retained data, window validity, class coverage, split validity, and normalizer interfaces must pass the quality gate before the 72-fit primary run.
6. **Failures cannot be hidden:** incomplete folds, unavailable classes, reruns, data-quality deviations, and hardware-dependent reproducibility limits must be logged and disclosed.
7. **Academic integrity:** submitted conclusions and writing remain the students' independently checked work. AI assistance must comply with instructor direction and be annotated/referenced as required; uncertain uses are **TO CONFIRM WITH INSTRUCTOR**.

---

# 3. Goals and non-goals

| Required MVP goals | Explicit non-goals / optional after core completion |
|---|---|
| Validated raw-data ingest and traceable 200×18 windows | Web/dashboard, service, mobile app, database, streaming or real-time device deployment |
| Eight fixed subject-independent outer tests and coverage-aware validation | Random window-level split, extra datasets, population-wide/clinical claims |
| Full 11-class RF/CNN/LSTM comparison using frozen choices | Transformer, hybrid CNN–LSTM, attention, bidirectional/stacked LSTM, extensive tuning |
| Full validation-only search with 72 planned fits | Multiple random seeds, nested inner CV, new window-size/overlap sweeps |
| Pooled macro-F1, participant/class analysis, errors, diagnostic curves | A minimum F1 target or inferential claims from window-level p-values |
| Five-repeat RF channel permutation importance | Wrist-only ablation; Integrated Gradients unless instructor requires it |
| Reproducible scripts, saved artifacts, report, slides, ZIP | Cloud orchestration, experiment DB, model serving, automated clinical decisions |

The primary comparison is of **modeling pipelines**, not a controlled isolation of architecture effects: RF receives engineered summaries; CNN/LSTM learn from 200-step sequences. Label this limitation consistently.

---

# 4. Technical environment

## 4.1 Supported baseline

- **Python:** **3.10.x** is the documented working WSL/venv target from the team's preliminary audit setup **[ENGINEERING CONVENTION]**. Run in a local Python virtual environment on Linux/WSL; a compatible alternative may be used only with the environment and deviations logged.
  - **Logged deviation (T01, November 24, 2026; approved by Member 1, pending Member 2 review):** The tested project environment uses **CPython 3.11.18** (existing `.venv`, Ubuntu 24.04 on WSL2), not 3.10.x. Rationale: the team's existing audit environment and `requirements.txt` already targeted 3.11; every pinned package in `requirements.txt` (including `numpy==2.2.6`, `torch==2.15.0+cpu`, `scikit-learn==1.9.1`) installed and passed the T01 environment tests on 3.11.18, including a from-scratch reinstall into a clean virtual environment; rebuilding on 3.10 offered no scientific benefit. **Python 3.10 compatibility has not been verified.** No scientific constant, threshold, or method changes as a result. Details: `docs/ENVIRONMENT.md`; log entry: `results/experiment_log.md`.
- **Neural training/inference:** **PyTorch**, `torch.nn`, `torch.optim`, `torch.utils.data`.
- **Baseline/metrics:** **scikit-learn** (`RandomForestClassifier`, classification metrics); **joblib** for RF serialization.
- **Data/arrays:** **NumPy**, **pandas**; no external interpolation library required.
- **Plots:** **Matplotlib**; Jupyter is for exploratory work, not the sole executable primary pipeline.
- **Tests:** **pytest**; Python standard-library `argparse`, `csv`, `json`, `hashlib`, `time`, `random`, `pathlib`, `logging` and related utilities.
- **Version control:** Git; record a repository commit hash, or exact source hashes if no commit exists.
- **Execution hardware:** CPU required, CUDA GPU optional for neural training; CPU used for all selected-model inference timing. Record actual CPU, GPU, framework versions, and device settings.

**Dependency compatibility issue:** The currently uploaded audit-only `requirements.txt` pins `numpy==2.3.5`, which is **not compatible with the Python 3.10 target**. An uploaded Python-3.10 audit variant pins `numpy==2.2.6`, `pandas==2.2.3`, and `matplotlib==3.10.8`; it **does not yet contain training dependencies**. Before implementation acceptance, replace/consolidate the primary dependency file into **one tested, fully pinned environment** including compatible `torch`, `scikit-learn`, `joblib`, and `pytest`; capture `pip freeze`. Do **not** assume or invent exact working versions for untested packages. Install the appropriate PyTorch CPU/CUDA build through documented instructions.

## 4.2 Package/execution conventions

Use `python -m venv .venv`, `pip`, and an in-repository pinned `requirements.txt` after compatibility checks. No Poetry/Conda/Docker requirement. Inputs are local files; no runtime access to external APIs is needed. The raw PAMAP2 tree is **read-only**. Work from the repository root with explicit paths, not hardcoded Windows/WSL machine directories.

Define a thin command interface using the Python standard library (example names are binding public command contracts, not a requirement for a large CLI framework):

```bash
python -m wearsense preflight --data-root data/PAMAP2_Dataset --out results
python -m wearsense run       --data-root data/PAMAP2_Dataset --out results
python -m wearsense analyze   --out results
python -m pytest -q
```

`preflight` **must not train models**; `run` must refuse to start unless a passed, matching preflight manifest and frozen configuration exist; `analyze` must compute results from saved predictions/logs without retraining or altering configurations. Exit nonzero with an actionable message on an unmet precondition. `--help` must display inputs, defaults, outputs, and usage. An equivalent module layout is acceptable if these commands behave identically and are documented.

---

# 5. System architecture

## 5.1 Minimal project layout

```text
SPEC.md                         # This implementation contract
INTERVIEW_DECISIONS.md          # Confirmed research decisions
PROJECT_DESCRIPTION.md          # Earlier project scope and rationale
README.md                       # Setup, data acquisition, commands, artifact map
requirements.txt                # Tested/pinned Python dependencies
AI_USE_LOG.md                   # Internal AI assistance verification/disclosure log
configs/
  protocol.json                 # Frozen constants, grids, selections, seed, thresholds
  loso_folds.csv                # Final, audited participant roster
wearsense/
  __init__.py
  __main__.py                   # preflight / run / analyze CLI
  data.py                       # Raw parsing, schema, channel names, provenance
  preprocessing.py              # Segment/window/interpolate, audit, quality gate
  splits.py                     # LOSO roster and contingency resolution
  features.py                   # Fold normalizer and 72 RF statistics
  models.py                     # CNN, LSTM, RF factories
  training.py                   # Weighted NN loop, checkpoints, selection, RF fit
  evaluation.py                 # OOF scoring, class/participant metrics, confusion
  interpretation.py             # RF grouped-channel permutation importance
  efficiency.py                 # Fit/latency/model-size measurements
  reporting.py                  # Tables and Matplotlib figures
  storage.py                    # File schemas, manifests, hashes, atomic writes
  config.py                     # Frozen config load/validation
  ...                           # Extra tiny modules only when justified
tests/                           # Unit, contract, synthetic-data integration tests
data/PAMAP2_Dataset/Protocol/     # Raw subject101.dat ... subject109.dat; unchanged
results/
  data_audit/                    # Counts, rejection reasons, timestamps, before/after plots
  preprocessing/                # Eligible window index/metadata, channel map
  normalization/                # 18 means and effective scales per fold
  training_runs.csv             # Exactly 72 planned fit records (or explicit failures)
  selection.csv                 # Validation results and final config/epoch per model/fold
  oof_predictions.csv           # Exactly one held-out prediction per model/window
  metrics/                      # Pooled, subject, class tables and matrix CSVs
  plots/                        # Report-ready curves, comparisons, confusions
  interpretability/             # RF channel repeats and summarized results
  efficiency/                   # Timings, sizes, device metadata
  manifest.json                 # Data/code/config hashes, execution status
  experiment_log.md             # Freezing, corrections, exceptions, reruns
models/                          # Selected 8×3 model artifacts (if completed)
```

All directory names are relative to repository root. Avoid committing or distributing unnecessarily large raw/generated arrays; preserve their exact provenance and reconstruction commands. The repository may contain exploratory notebooks, but **core evaluation may not depend on manually executing notebook cells in a particular order**.

## 5.2 Component boundaries and APIs

These are behavioral contracts; implementation may use simple functions/dataclasses rather than a heavyweight object system.

| Component | Minimum callable contract | Input → output | Dependency / invariant |
|---|---|---|---|
| Config | `load_protocol(path)` | JSON file → validated immutable config | Reject unknown/invalid class or shape constants; hash frozen file |
| Reader | `load_protocol_recording(path, subject_id)` | `.dat` → ordered raw rows + file metadata | Exactly 54 columns; preserve source row positions; no raw mutation |
| Windowing | `build_windows(recording, config)` | Raw rows → eligible `Window` records + per-candidate audit | No split information needed; no cross-boundary window |
| Coverage/splits | `resolve_folds(window_index, config)` | Per-subject/class counts → eight `FoldSpec` records | No model results considered; deterministic D26 rule |
| Scaling | `fit_normalizer(train_windows)`; `apply_normalizer(windows, stats)` | Training sequences → 18 means/scales; sequences → normalized sequences | Fit uses training subjects only; immutable stats reused for val/test |
| RF features | `extract_rf_features(normalized_windows)` | `float32[N,200,18]` → finite `float32[N,72]` + feature map | Fixed channel/statistic order |
| Models | `make_rf(config)`; `make_cnn(config)`; `make_lstm(config)` | Config → freshly initialized model | Exact architectures/grids; `11` class outputs |
| Fit/select | `fit_candidate(...)`; `select_candidate(validation_records)` | Train/validation data → fitted candidate, scores, checkpoints → winner | One seed convention; no test access |
| Test prediction | `predict_selected(...)` | Chosen fitted model + held-out windows → IDs/labels/predictions | No gradients; test inference only after config selection |
| Scoring | `score_oof(predictions, label_map)` | Frozen predictions → metrics, matrices, paired scores | Recompute independently from CSV; never change predictions |
| Interpret | `rf_channel_permutation(...)` | Selected RF, held-out feature matrix, labels → 18×5 importance scores | Runs after prediction/selection; no feedback to training |
| Efficiency | `measure_inference(...)` | Selected model, held-out windows → warm-up + five CPU timings | RF includes feature extraction, shared preprocessing excluded |
| Reporting | `render_reports(results)` | Saved metrics/logs → figures/tables | No model fitting, tuning, or scored-outcome modification |

**Canonical `Window` record** (a small dataclass or equivalent):

```text
window_id: str                   # Stable, unique, reproducible across models
subject_id: int                  # 101..108
source_file: str                 # Relative Protocol path
segment_id: str                  # Stable contiguous-activity/time-run identifier
start_row: int                   # 0-based original source index, inclusive
stop_row: int                    # 0-based original source index, exclusive
start_time_s: float
end_time_s: float
activity_id: int                 # Original PAMAP2 class ID
class_id: int                    # Contiguous 0..10 encoding
signal: float32[200,18]         # Clean/interpolated, before fold normalization
missing_count_before: int       # 0..36 for retained windows
max_missing_run_before: int     # 0..5 for retained windows
```

Audit rejected candidate windows **separately** so rejection reasons and source offsets remain inspectable. `window_id` must uniquely derive from source filename + original row start/stop (and, if necessary, segment), independent of fold, model, and normalization. Preserve original activity IDs in artifacts for scientific interpretation. Timestamps and subject IDs are **metadata only**, never model predictors.

## 5.3 End-to-end workflow and dependency gates

```text
PAMAP2 Protocol .dat + readme
  → validate 54-column schema / select 18 motion channels and 11 labels
  → partition by subject, recording, label, timestamp continuity
  → 200-sample nonoverlapping windows; reject/linearly interpolate bounded gaps
  → actual retention audit and eight-fold coverage check
  → deterministic validation replacement if necessary
  → PASS QUALITY GATE; save data/config/split hashes; FREEZE PROTOCOL
  → per fold: fit normalizer on six training participants only
  → transform train/validation/test with same 18 parameters
  → RF 72 features; CNN [N,18,200]; LSTM [N,200,18]
  → fit 3 predefined configurations per model, select by validation macro-F1
  → load selected already-fitted model/checkpoint, predict test subject once
  → save eight folds of OOF predictions for all three models
  → compute metrics, confusions, learning curves, RF importance, cost summaries
  → report/slides/reproducibility ZIP and AI-use disclosure review
```

No preprocessing logic is to be independently duplicated in the three model pipelines. The **same window inventory**, activity encoding, and final fold assignment must be shared, with fold-specific normalization applied through one shared implementation.

---

# 6. Data specifications

## 6.1 Raw source and column contract

**Source:** UCI PAMAP2 Physical Activity Monitoring Dataset; dataset DOI given in proposal: <https://doi.org/10.24432/C5NW2H>. Read original **Protocol** files `subject101.dat` through `subject108.dat`, ordered by numeric subject ID. `subject109.dat` and all **Optional** session files are outside primary data; do not accidentally concatenate them. Save source URL, acquisition date (when known), documentation version, source file sizes and SHA-256 hashes. Raw data are read-only.

PAMAP2 `readme.pdf` specifies **54 whitespace-separated columns per row**, no required header: 1-based columns **1 timestamp** (seconds), **2 activity ID**, **3 heart rate**, **4–20 hand IMU**, **21–37 chest IMU**, **38–54 ankle IMU**. Sensor layout per IMU: temperature; 3-axis ±16g acceleration; 3-axis ±6g acceleration; 3-axis gyroscope; 3-axis magnetometer; 4 orientation values (invalid in the supplied collection). Only ±16g acceleration (`m/s²`) and gyroscope (`rad/s`) are used.

**Binding channel order**, including index convention, is:

| Channel IDs in processed array | Location | Modality and axes | Original 1-based columns | Python 0-based columns |
|---|---|---|---|---|
| 0–2 | hand | `acc_x, acc_y, acc_z` | 5–7 | 4,5,6 |
| 3–5 | hand | `gyro_x, gyro_y, gyro_z` | 11–13 | 10,11,12 |
| 6–8 | chest | `acc_x, acc_y, acc_z` | 22–24 | 21,22,23 |
| 9–11 | chest | `gyro_x, gyro_y, gyro_z` | 28–30 | 27,28,29 |
| 12–14 | ankle | `acc_x, acc_y, acc_z` | 39–41 | 38,39,40 |
| 15–17 | ankle | `gyro_x, gyro_y, gyro_z` | 45–47 | 44,45,46 |

Do not use heart rate, ±6g acceleration, magnetometer, temperature, orientation, labels, timestamps, or subject IDs as prediction features. Cross-check the selected 0-based positions against the raw readme and a parsed row in the preflight test; fail on a schema inconsistency instead of guessing a corrected mapping.

**Raw parsing:** read each row as 54 tokens, parse timestamp and sensors as numeric; require finite timestamps and integral activity IDs (including excluded-but-valid PAMAP2 IDs; excluded rows remain segmentation boundaries). PAMAP2 uses literal `NaN` for absent sensor measurements. Preserve their location for the missingness audit. A malformed field, nonintegral class ID, infinite timestamp, wrong column count, absent file, or unexpected encoding must be logged with filename/line and handled as a **preflight failure** until explained. `Inf` in a selected sensor channel is an invalid reading, not an interpolatable NaN; reject the affected candidate window and audit the cause **[ENGINEERING CONVENTION]**.

## 6.2 Activity definition and encoding

| Class ID `0..10` | Original PAMAP2 activity ID | Activity |
|---:|---:|---|
| 0 | 1 | Lying |
| 1 | 2 | Sitting |
| 2 | 3 | Standing |
| 3 | 4 | Walking |
| 4 | 5 | Running |
| 5 | 6 | Cycling |
| 6 | 7 | Nordic walking |
| 7 | 12 | Ascending stairs |
| 8 | 13 | Descending stairs |
| 9 | 16 | Vacuum cleaning |
| 10 | 17 | Ironing |

Rows with activity ID `0`, `24`, or any other disallowed class are **excluded and are hard segment boundaries**. Original IDs remain visible in evaluation artifacts. The selected encoding is deterministic and versioned. All supervised targets are integer class IDs `0..10`; all NN outputs have 11 logits.

## 6.3 Windowing and timestamp continuity [DECIDED D20, D25]

1. Process one source recording at a time in original row order. Break a segment at any subject/file boundary, activity label change (including excluded labels), nonfinite or nonincreasing timestamp, or adjacent timestamp step exceeding **`0.02` seconds**. A small tolerance of **`1e-6` seconds** solely for floating-point threshold comparison is the default **[ENGINEERING CONVENTION]**; actual data feasibility must be verified. Document the observed timestamp histogram and every discontinuity type. The 0.02-s threshold is **conditional on empirical verification**; changes require a pre-training protocol revision, never silent auto-correction.
2. For each contiguous eligible same-label segment, take blocks of `200` **consecutive original rows** starting at that segment's first row, with **stride `200`** (0% overlap). Do not pad, resample, synthesize missing rows, merge partial tails, or bridge gaps. Discard segment tails shorter than 200 rows; record their count. Because 200 samples at approximately 100 Hz span about 1.99 seconds between the first and last timestamps, refer to them as **nominal two-second windows**, not guaranteed exact 2.00-s observed duration.
3. On each candidate `200×18` block, count **NaN** selected-sensor cells before filling: permitted maximum `36/3600` (1% inclusive), maximum consecutive NaN run per channel `5` inclusive. **Any NaN at the first or last time step of any channel** disqualifies the window; no endpoint extrapolation. A selected-channel `Inf` disqualifies the window separately. Rejection reasons must be retained.
4. For an otherwise eligible block, interpolate each **internal** NaN run independently **within that same channel and block**, linearly against its own **actual timestamps**; no interpolation between blocks, activities, recordings, or subjects. Use the two finite bracketing measurements of that channel. After interpolation require all `3600` entries finite and shape exactly `(200,18)`; cast the cleaned sequence to `float32` and verify cast did not introduce nonfinite values.
5. Rejection/audit **primary reason precedence** for mutually exclusive counts is: invalid timestamp/label/schema → boundary or too-short segment → nonfinite/Inf → missing endpoint → missing-run limit → total missingness limit → failed interpolation/nonfinite output **[ENGINEERING CONVENTION]**. Also store separate Boolean reason flags where applicable, so aggregated cause counts remain transparent. Counts of rejected windows by *primary* reason must reconcile exactly to the number of candidate windows. Distinguish discarded rows/tails from candidate-window rejection.

**No mandatory signal smoothing, filtering, up/downsampling, per-person centering, or synthetic data augmentation.** The bounded interpolation is a fixed record-local operation and must not use any learned statistics or target information beyond the pre-existing activity boundary used to define eligible windows.

## 6.4 Preliminary evidence is not final processed data

Previous exploratory audits, **before actual interpolation and the now-fixed timestamp checks**, estimated for subjects 101–108: **9,627 candidate 12-class windows**, **5,796 strictly complete**, and **8,506 potentially recoverable** under a trial missingness criterion. Removing 213 rope-jumping candidates gave approximately **9,414 candidate 11-class windows** and **8,437 potentially recoverable**. These are diagnostic **estimates only**, not final eligible counts, model inputs, or results. They **must not** populate final result tables. The implementation must generate its own actual retained/rejected counts after all final rules; account for timestamps, class exclusion, and completed interpolation. Some subjects truly lack certain activities, which is permitted for **test** participants but not the designated training and validation groups.

## 6.5 Exact fold roster and split contingency [DECIDED D04–D06, D26]

| Fold | Test subject | Initially assigned validation | Six initially assigned training subjects |
|---:|---:|---:|---|
| 1 | 101 | 105 | 102,103,104,106,107,108 |
| 2 | 102 | 106 | 101,103,104,105,107,108 |
| 3 | 103 | 108 | 101,102,104,105,106,107 |
| 4 | 104 | 101 | 102,103,105,106,107,108 |
| 5 | 105 | 108 | 101,102,103,104,106,107 |
| 6 | 106 | 105 | 101,102,103,104,107,108 |
| 7 | 107 | 101 | 102,103,104,105,106,108 |
| 8 | 108 | 106 | 101,102,103,104,105,107 |

**Preflight invariant:** exactly eight tests, with each 101–108 test subject used **once**; each fold has six mutually distinct train, one distinct validation, and one distinct test; each included test person has **at least one** eligible window; train and validation each have **all 11 classes with positive support**. There is **no requirement** that an individual test person perform all 11 activities.

If and **only if** the originally scheduled validation subject has zero eligible windows for one or more of the 11 classes after actual preprocessing, evaluate the seven non-test subjects in ascending numeric ID. Candidate validation subjects must each have all 11 classes and leave all 11 represented among the **remaining six** training subjects. Select the candidate maximizing its **minimum per-class eligible-window count**; tie-break by smallest subject ID. Save old/new assignment, eligible support counts, and reason. If no candidate is feasible, **stop and request a documented protocol revision before fitting models**. A missing training class or zero-window test participant also blocks training; it is not permission to drop a fold.

## 6.6 Fold-only normalization and model inputs [DECIDED D13, D18]

After final windows and folds are fixed, calculate exactly **18** means and standard deviations from **all 200 time steps of all training windows** in the six training participants, and from no other data. Use the **population standard deviation (`ddof=0`)**, accumulating statistics in `float64`, as a deterministic **[ENGINEERING CONVENTION]**. For channel `c`:

\[
\mu_c = \frac{1}{N_{\mathrm{train}}\,200}\sum_{i,t}x_{i,t,c}, \qquad
\sigma_c = \sqrt{\frac{1}{N_{\mathrm{train}}\,200}\sum_{i,t}(x_{i,t,c}-\mu_c)^2}, \qquad
z_{i,t,c} = \frac{x_{i,t,c}-\mu_c}{s_c}.
\]

Set effective scale `s_c = 1.0` when `sigma_c < 1e-12`, otherwise `s_c = sigma_c` **[ENGINEERING CONVENTION]**; save the original standard deviation, effective scale, zero-variance flag, and fitted participant list. Apply the **same fold's** `mu_c`/`s_c` to its training, validation, and test windows. Do **not** fit a global cross-fold scaler, use participant-specific scaling, or refit for RF. Validate finite `float32` outputs. No extra RF-specific feature scaling is performed.

| Consumer | Per-example input | Batch tensor/array | Labels/predictions |
|---|---|---|---|
| CNN | Normalized 200-step 18-channel signal | PyTorch `float32[B,18,200]` | `int64[B]` targets; raw `float32[B,11]` logits |
| LSTM | Same normalized signal | PyTorch `float32[B,200,18]` | `int64[B]` targets; raw `float32[B,11]` logits |
| RF | Four stats/channel from same normalized signal | NumPy `float32[B,72]` | integer `0..10` predictions |

Feature-order contract: for each channel in the table above, calculate **`mean, std, min, max`**, in exactly that order, from its 200 **normalized** values; `std` uses `ddof=0`. The resulting sequence is 18 consecutive four-feature groups. Preserve exact feature names and a mapping of each channel to its four feature indices for grouped permutation importance.

---
# 7. Functional requirements

**Requirement notation:** Each requirement has a stable ID, priority, purpose, expected behavior, concrete I/O, and observable acceptance criterion. `PASS` means an automated test or inspectable artifact satisfies the stated criterion; it does **not** mean any model met a particular predictive-performance threshold. Source anchors refer to `INTERVIEW_DECISIONS.md` decision IDs or the course handout. The final checklist in §15 uses these IDs verbatim.

## 7.1 Data and protocol quality gate

### REQ-001 — Validate the single protocol configuration [P0; D01–D29]
- **Purpose / behavior:** Eliminate hidden experimental defaults; load one versioned, schema-checked configuration defining cohort, labels, channels, thresholds, fold roster, model grids, selection/metrics, seed, and paths.
- **Inputs → outputs:** `configs/protocol.json` → validated config and SHA-256 identifier.
- **Acceptance:** Invalid/missing configuration keys or incompatible lengths/classes cause a nonzero error; output manifest contains the exact config hash and values, including 11 classes, 18 channels, 200 samples, and seed 42.

### REQ-002 — Inventory immutable PAMAP2 sources [P0; D01–D03]
- **Purpose / behavior:** Establish reproducible dataset provenance and prevent accidental inclusion of Optional recordings or participant 109.
- **Inputs → outputs:** `data/PAMAP2_Dataset/Protocol/subject101.dat` … `subject108.dat` and source documentation → inventory CSV/JSON with relative path, size, SHA-256, source description.
- **Acceptance:** Exactly the eight expected primary files are selected; any missing/empty/unreadable file blocks preflight; raw-file hashes remain unchanged before/after execution; Optional files/109 are absent from selected inputs.

### REQ-003 — Validate raw row schema [P0]
- **Purpose / behavior:** Detect wrong columns, malformed numeric fields, corrupt timestamps, invalid activity labels, and unparseable files before scientific use.
- **Inputs → outputs:** Whitespace-delimited `.dat` files → typed raw-recording views and row-level validation issues.
- **Acceptance:** Every accepted raw row has 54 fields, a finite numeric timestamp, and an integral activity ID; malformed records produce filename/row diagnostics and fail preflight rather than silently changing data alignment.

### REQ-004 — Select exactly the approved 18 sensors [P0; D03]
- **Purpose / behavior:** Keep all models on the same physical accelerometer/gyroscope measurements and exclude target or identity metadata.
- **Inputs → outputs:** Validated 54-field raw row → 18 values in the fixed channel order of §6.1 and a feature/channel dictionary.
- **Acceptance:** Tests verify exact zero-based source indices `[4,5,6,10,11,12,21,22,23,27,28,29,38,39,40,44,45,46]`; result has 18 columns and contains no heart-rate, ±6g, label, timestamp, or participant feature.

### REQ-005 — Apply fixed activity/subject restrictions [P0; D01–D02]
- **Purpose / behavior:** Implement the approved 11-class task instead of the proposal's superseded 12-class task.
- **Inputs → outputs:** Subject identifiers/activity labels → eligible row masks and class IDs `0..10` with inverse names/original IDs.
- **Acceptance:** 101–108 alone are eligible; class mapping equals §6.2, with original IDs preserved; `0`, `24`, and every other activity are excluded and cannot be bridged in windowing.

### REQ-006 — Respect temporal/recording boundaries [P0; D25]
- **Purpose / behavior:** Prevent artificial windows that jump across recording, label, or time discontinuities.
- **Inputs → outputs:** Validated row sequence → contiguous same-activity run metadata and timestamp-gap audit.
- **Acceptance:** No retained run contains a nonpositive or greater-than-`0.02+1e-6`-second adjacent step; sample order is preserved; synthetic gap/label/file-boundary fixtures never create a crossing window. Any observed threshold infeasibility blocks the protocol gate.

### REQ-007 — Build deterministic nonoverlapping windows [P0; D25]
- **Purpose / behavior:** Give the three models identical, uncontaminated units of analysis.
- **Inputs → outputs:** Eligible contiguous runs → chronologically ordered 200×18 candidate windows and discarded-tail counts.
- **Acceptance:** Window starts follow offsets `0,200,400,…` within each run; each has 200 real consecutive source rows and one original activity ID; no overlaps, padding, interpolation between windows, or cross-boundary joins; `window_id`s are stable/unique.

### REQ-008 — Enforce missingness/invalid-value limits [P0; D20, D25]
- **Purpose / behavior:** Exclude windows whose missing-sensor burden exceeds the agreed recoverability assumptions.
- **Inputs → outputs:** Candidate 200×18 raw selected-channel window → eligibility Boolean, original NaN count, run lengths, invalid-value/endpoints flags, reason codes.
- **Acceptance:** Reject any NaN endpoint, >5 contiguous NaNs in a channel, >36 total NaNs, or selected-channel `Inf`; accept exactly 5 consecutive internal NaNs/36 total only if every other rule passes. Tests exercise each inclusive boundary.

### REQ-009 — Interpolate only bounded internal gaps [P0; D25]
- **Purpose / behavior:** Recover short dropout gaps without synthesizing cross-activity or cross-recording motion.
- **Inputs → outputs:** Otherwise eligible candidate + actual timestamps → cleaned `float32[200,18]` signal.
- **Acceptance:** Linear interpolation matches independent timestamp-weighted hand calculations on a toy signal; observed original finite endpoints are unchanged within floating-point tolerance; no NaN/Inf remains; outside-window data never affect interpolated values.

### REQ-010 — Save a reconciled preprocessing audit [P0; D20]
- **Purpose / behavior:** Make participant/class exclusions and imputation effects transparent.
- **Inputs → outputs:** All source rows, segments, candidates, eligibility decisions → subject×activity coverage, per-file counts, missingness statistics, primary/secondary rejection causes, timestamp diagnostics, representative raw/clean plots.
- **Acceptance:** Input-row, eligible-run, complete-window, rejected-window, and discarded-tail totals reconcile; accepted+rejected candidate counts match per source; output reports distinguish *final actual retention* from earlier audit estimates; report includes 11-class coverage and representative before/after signals.

### REQ-011 — Block training until every data gate passes [P0; D20]
- **Purpose / behavior:** Prevent invalid samples/splits from reaching any model.
- **Inputs → outputs:** Window inventory, coverage and protocol config → `preflight` PASS/FAIL manifest with diagnostics.
- **Acceptance:** Fails on nonfinite/invalid-shape data, boundary violations, zero eligible test subject, missing train/validation class, or split overlap; `run` refuses to launch without a matching passed manifest. A valid synthetic fixture passes.

### REQ-012 — Enforce the specified eight LOSO test splits [P0; D04–D06]
- **Purpose / behavior:** Evaluate generalization to unseen people and hold the comparison dataset fixed.
- **Inputs → outputs:** Eligible window metadata and §6.5 roster → final `configs/loso_folds.csv` with window-to-fold mapping.
- **Acceptance:** Each subject 101–108 is test exactly once; six/train one/validation one/test are mutually disjoint for all folds; three models obtain identical split window IDs; no window-level random split is available in the primary path.

### REQ-013 — Resolve failed validation coverage deterministically [P0; D26]
- **Purpose / behavior:** Maintain all 11 validation classes without inspecting model performance.
- **Inputs → outputs:** Final per-subject class counts and planned roster → unchanged assignment or documented eligible replacement.
- **Acceptance:** Replacement occurs only when scheduled validation lacks a class; candidates must cover 11 classes and preserve training coverage; maximum minimum class count wins, then lowest subject ID. If none qualifies, preflight fails; tests cover both ties and infeasibility.

### REQ-014 — Fit fold-local channel normalization [P0; D18]
- **Purpose / behavior:** Equalize feature scales without leaking statistics across participants.
- **Inputs → outputs:** Six training subjects' cleaned windows → exactly 18 `mu`, `sigma`, effective scale, fallback flags per fold; transformed train/val/test sequences.
- **Acceptance:** Independent training-only reference means/stds match saved stats (population `ddof=0`); changing validation/test values cannot change fitted stats; zero-variance fallback remains finite; applying a fold's scaler does not mutate the stored raw-clean windows.

### REQ-015 — Extract the 72 named RF statistics [P0; D13]
- **Purpose / behavior:** Supply the predefined engineered baseline without a separate information source.
- **Inputs → outputs:** Fold-normalized `N×200×18` windows → `N×72` feature matrix and ordered feature/channel map.
- **Acceptance:** Four stats per channel (mean, std, min, max), `ddof=0`, in the §6.6 order; independent NumPy calculation agrees on a fixture; outputs finite; feature groups map to the correct six channels per IMU.

## 7.2 Models, learning, selection, and held-out prediction

### REQ-016 — Fit the three exact RF candidates [P0; D09, D14]
- **Purpose / behavior:** Provide the approved traditional ML baseline under a bounded depth search.
- **Inputs → outputs:** `X_train[*,72]`, `y_train`, `X_val`, `y_val`, seed → three fitted RF candidates and validation metrics.
- **Acceptance:** `max_depth` is exactly 10/20/`None`, with `n_estimators=200`, `min_samples_leaf=2`, `max_features='sqrt'`, `bootstrap=True`, `class_weight='balanced'`, `random_state=42`; all trained only on the six train subjects; three fit records per fold.

### REQ-017 — Implement the three exact CNN variants [P0; D15]
- **Purpose / behavior:** Learn local time patterns at three predefined widths.
- **Inputs → outputs:** `float32[B,18,200]` → raw logits `[B,11]` for widths `(32,64)`, `(64,128)`, `(128,256)`.
- **Acceptance:** Two `Conv1d(k=5,p=2,s=1) → BatchNorm1d → ReLU → MaxPool1d(2)` blocks, adaptive average pool to length one, dropout 0.3, final linear classifier; expected pooled shapes `[B,f1,100]` and `[B,f2,50]`; backward gradient test passes.

### REQ-018 — Implement the three exact LSTM variants [P0; D16]
- **Purpose / behavior:** Learn sequential representations at three predefined hidden sizes.
- **Inputs → outputs:** `float32[B,200,18]` → raw logits `[B,11]` for hidden sizes 32, 64, 128.
- **Acceptance:** `nn.LSTM(input_size=18, num_layers=1, batch_first=True, bidirectional=False)`; use per-window **final hidden state**, separate `nn.Dropout(0.3)`, and `Linear(hidden_size,11)`; hidden state resets between independent windows/batches; backward test passes.

### REQ-019 — Compute fold-specific class-weighted learning loss [P0; D09]
- **Purpose / behavior:** Address class imbalance without using held-out class counts.
- **Inputs → outputs:** Six-subject training labels → 11 positive weights `N_train/(11*n_c)` and NN `CrossEntropyLoss(weight=...)`; RF's balanced weights remain configured.
- **Acceptance:** Missing train class aborts; weights match an independent frequency calculation; modifying validation/test labels leaves weights unchanged; logits (not softmax probabilities) feed cross-entropy; evaluation macro-F1 remains unweighted.

### REQ-020 — Train NN candidates with the agreed optimizer [P0; D11, D17]
- **Purpose / behavior:** Give CNN and LSTM the same bounded optimization protocol.
- **Inputs → outputs:** Training/validation loaders, one fresh model, class weights → model state, epoch log, fit duration.
- **Acceptance:** `torch.optim.Adam(lr=0.001,weight_decay=0.0001)` (not AdamW); batch size 64 except final partial batch; clip global gradient L2 norm at 1.0 after backward and before step; max 60 epochs, no learning-rate scheduler; `train()` and `eval()+no_grad()` used appropriately.

### REQ-021 — Set and record the fixed seed [P0; D19]
- **Purpose / behavior:** Avoid accidental dependence on run order and undocumented pseudorandom state.
- **Inputs → outputs:** Protocol seed 42 and fold/config ID → seeded Python, NumPy, PyTorch, RF, DataLoader generators, determinism metadata.
- **Acceptance:** Repeated seeded CPU fixture gives matching model initialization, RF predictions, and mini-run outputs under identical environment; seed/determinism settings recorded per fit; nondeterministic backend exception is explicit, never silently ignored.

### REQ-022 — Select/restore the best NN epoch [P0; D10–D11]
- **Purpose / behavior:** Prevent overfitting and make checkpoint choice deterministic.
- **Inputs → outputs:** Validation macro-F1 after each epoch → saved best checkpoint, best epoch, early-stop reason.
- **Acceptance:** Strict `>` improvement resets patience; equality does **not** replace the earliest best epoch and increments no-improvement counter; stop after 10 non-improving epochs or at 60; final test uses restored best state, not final epoch's state by default. Toy score sequences test the policy.

### REQ-023 — Select configurations using validation only [P0; D10, D12, D29]
- **Purpose / behavior:** Compare the three candidates per family with a consistent predeclared criterion.
- **Inputs → outputs:** Three candidate validation macro-F1 values per model/fold → chosen candidate and tie reason.
- **Acceptance:** Highest score wins; exact score ties choose RF depth 10→20→unlimited, CNN width 32/64→64/128→128/256, LSTM hidden 32→64→128; zero test access during selection; selected config and all losing scores saved.

### REQ-024 — Do not retrain after selection [P0; D27]
- **Purpose / behavior:** Preserve the agreed six-subject fit and avoid unapproved epoch-selection decisions.
- **Inputs → outputs:** Selected fitted RF or restored NN checkpoint → final model to evaluate.
- **Acceptance:** No fit/optimizer step or training on validation windows occurs after selection; model provenance names exactly six training subjects; planned **72 fits** remain the primary budget (24 RF, 24 CNN, 24 LSTM).

### REQ-025 — Produce complete, traceable OOF predictions [P0; D04, D21]
- **Purpose / behavior:** Generate a common evidence base for unbiased cross-subject comparison.
- **Inputs → outputs:** One selected model per family/fold and its held-out windows → `results/oof_predictions.csv`.
- **Acceptance:** For every eligible window of 101–108, there is **exactly one** held-out prediction for each model, with model, fold, subject, window ID, true/predicted original and encoded activity, selected config; no extra/missing/duplicated `(model,window_id)` keys; no test prediction guides fitting/selection.

### REQ-026 — Compute the fixed-label primary pooled macro-F1 [P0; D07]
- **Purpose / behavior:** Evaluate the actual prespecified primary endpoint, not a more favorable substitute.
- **Inputs → outputs:** All eight OOF sets per model → one pooled 11-class macro-F1 and pooled accuracy per model.
- **Acceptance:** Concatenate OOF windows first; score `labels=0..10`, `average='macro'`, `zero_division=0`; test against independent confusion-count formulas; do **not** replace pooled score with mean of eight subject scores.

### REQ-027 — Compute correctly supported participant/class metrics [P0; D08]
- **Purpose / behavior:** Reveal coverage effects and participant heterogeneity.
- **Inputs → outputs:** OOF predictions per subject/model and pooled class → accuracy, macro-F1 over subject's **ground-truth-present** classes, per-class precision/recall/F1/support, 11-class presence flags.
- **Acceptance:** Absent true classes excluded only from that subject's macro average; wrong predictions to an absent class remain errors for the actual class. Output lists present class IDs/counts; zero denominators use policy of §8; recomputation agrees with independent fixtures.

### REQ-028 — Produce raw and normalized confusion matrices [P1; D21]
- **Purpose / behavior:** Identify directional activity errors.
- **Inputs → outputs:** Pooled OOF predictions → three 11×11 raw matrices and row-normalized versions, CSV and labeled plots.
- **Acceptance:** Each raw matrix sums to that model's eligible OOF count; each nonempty normalized row sums to one within tolerance; empty rows are reported as all-zero and flagged, never NaN; labels follow original activity order.

### REQ-029 — Save complete neural training diagnostics [P1; D21; COURSE]
- **Purpose / behavior:** Make optimization and overfitting behavior examinable.
- **Inputs → outputs:** Each NN fit epoch → train weighted CE, validation weighted CE, validation macro-F1, epoch, checkpoint flag, stop reason → CSV and report-ready learning plots.
- **Acceptance:** Logs cover **all 48 planned neural fits** or record failures; each selected fold/model has correctly labeled training/validation loss and validation-F1 curves; no curve displays test metrics as validation metrics.

### REQ-030 — Preserve all validation-selection and fit records [P0; D12, D21]
- **Purpose / behavior:** Audit the entire bounded search and its computational costs.
- **Inputs → outputs:** Every attempted fit, model/config/fold → `training_runs.csv`, `selection.csv`, run status, scores, duration, selected epoch and reason.
- **Acceptance:** 72 distinct expected `(fold,model,config)` keys; all completed fits have finite validation metric and nonnegative runtime; failures are explicitly represented, not silently omitted; each completed model/fold selects one recorded candidate.

## 7.3 Interpretation, efficiency, reporting, and operational safeguards

### REQ-031 — Compute grouped RF channel permutation importance [P1; D23; COURSE]
- **Purpose / behavior:** Quantify selected forest's performance reliance on each of 18 sensor channels.
- **Inputs → outputs:** Selected RF, its held-out 72-feature matrix, test labels → original participant macro-F1, five scores and score decreases for each channel, per-fold/channel summaries.
- **Acceptance:** For each of **eight selected RFs**, each of **18 channels**, each of **five repeats**, permute that channel's **four feature columns together using the same row permutation**; do not retrain or permute other channels; measure drop in held-out participant **supported-class** macro-F1. Expected complete run: **8×18×5=720** recorded repeats plus baselines; deterministic permutation RNG and grouping; report location aggregates and correlation caveats.

### REQ-032 — Analyze the three largest activity-pair confusions [P1; D21]
- **Purpose / behavior:** Move beyond scalar scores toward explainable error patterns.
- **Inputs → outputs:** Three pooled raw confusion matrices and support → top three off-diagonal activity pairs per model with counts, directions, context, qualitative hypotheses.
- **Acceptance:** Ranking rule (sum `CM[a,b]+CM[b,a]` for unordered `a<b`, with ascending original-ID tie-break) is stored **[ENGINEERING CONVENTION]**; output states both directional counts, combined count, class support and uncertainty of explanations; no diagonal correct prediction counted as confusion.

### REQ-033 — Produce participant-aware descriptive comparisons [P1; D22]
- **Purpose / behavior:** Interpret observed model differences without pseudoreplication or unsupported universal claims.
- **Inputs → outputs:** Primary scores and paired eight-person score table → sorted model rankings, absolute macro-F1 differences, participant wins/losses/ties and comparison plot/table.
- **Acceptance:** Rank is based **only** on pooled macro-F1; paired results use the same held-out people; no unplanned window-level significance tests or claims of statistical superiority; report identifies top model as *best observed under this protocol*.

### REQ-034 — Measure training, tuning, inference, and size costs [P1; D24, D28]
- **Purpose / behavior:** Compare practical workflow costs with transparent hardware effects.
- **Inputs → outputs:** All fits and selected models/test windows → per-fit wall time, per-fold three-config search cost, five-repeat CPU inference timings (median ms/window), serialized MB, model complexity and device/software metadata.
- **Acceptance:** All 72 fit durations logged; selected-model CPU inference after warm-up timed over all its held-out windows in batches of up to 64 for **five repetitions**, with RF 72-feature extraction inside each timed pass; shared interpolation/windowing/scaling excluded; CNN/LSTM `eval()`/`no_grad()`; record NN trainable parameters and RF tree/node counts.

### REQ-035 — Save selected models and complete provenance [P1; D19, D27]
- **Purpose / behavior:** Allow verification without silently refitting on a different subject set.
- **Inputs → outputs:** Eight selected models per family, fold stats, mapping, config → `models/` artifacts and manifest entries.
- **Acceptance:** Each selected artifact reloads on CPU and reproduces saved held-out class predictions within deterministic numeric tolerance; manifest has SHA-256, fold, train/validation/test IDs, configuration, epoch if NN, seed, and serialized byte size. Neural architecture/config accompanies `state_dict`; RF uses joblib or an equivalently documented format.

### REQ-036 — Freeze config and prevent test-driven changes [P0; D29]
- **Purpose / behavior:** Protect evaluation validity through a recorded protocol lock.
- **Inputs → outputs:** Passed preflight, finalized roster, code/data hashes → immutable frozen config snapshot and execution manifest.
- **Acceptance:** Primary `run` records/hashes a pre-test frozen configuration and refuses mismatched preflight/config/source files; changing thresholds, classes, splits, or grids after freeze triggers explicit reapproval/re-preflight and cannot silently overwrite original results.

### REQ-037 — Handle genuine errors and reruns consistently [P0; D29]
- **Purpose / behavior:** Recover from bugs or interrupted fits without cherry-picking results.
- **Inputs → outputs:** Exceptions/correction records → status manifest, date-stamped error/deviation entry, fresh affected artifacts and hashes.
- **Acceptance:** Failure leaves nonzero status and partial outputs clearly marked unusable; a confirmed bug has a documented correction and **every affected fold/config rerun consistently**; neither only bad-scoring folds nor selectively favorable retries can replace the primary run.

### REQ-038 — Expose a minimal reproducible command workflow [P1]
- **Purpose / behavior:** Make the study runnable without manual notebook execution or undocumented path edits.
- **Inputs → outputs:** `preflight`, `run`, `analyze` CLI actions, data/output paths → validated manifests, trained-model artifacts, or analysis results.
- **Acceptance:** Commands and `--help` work in a clean tested environment; a failed gate makes `run` exit nonzero; rerunning `analyze` from saved OOF files reproduces the same metrics without reading training data or training models.

### REQ-039 — Provide automated correctness tests [P0]
- **Purpose / behavior:** Verify source parsing, mathematical details, and scientific invariants independently of achieved F1.
- **Inputs → outputs:** Small hand-constructed and synthetic fixtures → pytest pass/fail diagnostics.
- **Acceptance:** §10 unit, split/leakage, metric, checkpoint, permutation, serialization and integration checks are implemented and pass; at minimum, an injected cross-subject leak, threshold violation, or wrong tensor shape is rejected.

### REQ-040 — Render traceable publication-ready scientific figures [P1; COURSE, D21]
- **Purpose / behavior:** Create clean visual evidence suitable for report and slides.
- **Inputs → outputs:** Saved metrics, training/selection logs, RF importance → comparison, subject score, per-class/confusion, loss/F1, and sensor-importance figures plus underlying tabular data.
- **Acceptance:** Axes/units/fold/model labels and supports are readable; figure values recompute from saved CSV; no invented test numbers or mislabeled illustrative graphics; images are directly usable in the Results section.

### REQ-041 — Supply the required four-section report [P1; COURSE, D24]
- **Purpose / behavior:** Communicate the actual experiment and its limitations for a general scientific audience.
- **Inputs → outputs:** Methods, frozen protocol, completed results, figures, interpretation → publication-ready PDF report.
- **Acceptance:** Contains **Introduction**, **Methods**, **Results**, **Conclusion and Summary**; research question, provenance, 11-class change, splits/leakage controls, three models, tuning, test metrics, **train/validation loss curves**, **interpretability**, error and cost analyses, health relevance and limitations; no raw logs pasted as Results.

### REQ-042 — Supply a defensible 10-minute presentation [P1; COURSE, D24]
- **Purpose / behavior:** Enable both students to explain methodological choices and evidence.
- **Inputs → outputs:** Verified report figures and narrative → slides and speaking plan.
- **Acceptance:** Presentation follows report's four broad sections, fits **10 minutes** on rehearsal, includes model architecture, performance curves/comparisons, interpretability visuals, and approximately equal speaking time; every displayed performance value matches the final report/OOF evidence.

### REQ-043 — Package code, data, and reproduction instructions [P1; COURSE, D24]
- **Purpose / behavior:** Meet Canvas hand-in and allow another researcher to rerun the analysis.
- **Inputs → outputs:** Code, pinned dependencies, README, authorized data, frozen configs, result metadata → PDF/slides/ZIP (+ optional supplementary PDF).
- **Acceptance:** ZIP contains necessary source, data or explicit access instructions, requirements, commands, tests, config, audits, and output schemas; no included **individual data file >1 GB**; any excluded large file has a **verified access link in report**; archive opens and file inventory reconciles with README.

### REQ-044 — Record and review generative-AI assistance [P1; course-success-guide policy]
- **Purpose / behavior:** Meet academic-integrity expectations without treating AI output as verified student work.
- **Inputs → outputs:** Assistance episodes, human verification notes and instructor guidance → internal `AI_USE_LOG.md` and correctly placed submission annotation/reference.
- **Acceptance:** AI use in planning/specification, coding, debugging, figures, writing, and report preparation is recorded when used; students verify conclusions and source citations; ambiguous use is marked **TO CONFIRM WITH INSTRUCTOR** and resolved before any prohibited form enters a graded submission.

### REQ-045 — Report limitations, provenance, and noncausal interpretation [P1; COURSE, D22–D23]
- **Purpose / behavior:** Prevent a method comparison from being portrayed as clinical validation or proof of universal model superiority.
- **Inputs → outputs:** Dataset/model/protocol evidence, references, support counts → report limitations and scientific discussion.
- **Acceptance:** Explicitly address eight test people, class/subject missingness and exclusions, possible interpolation distortion, single seed, single validation subject, limited search, representation mismatch between RF and NN, correlated IMUs/windows, possible model-selection uncertainty, hardware-dependent timing, noncausal importance, and controlled-benchmark/nonclinical scope; dataset and scientific sources are referenced.

---
# 8. Statistical and scientific methodology

## 8.1 Unit of analysis, target estimand, and assumptions

**Observational unit for prediction:** one accepted nominal two-second 200×18 window, with an original PAMAP2 activity label. **Independent evaluation unit:** a participant (eight held-out people), not a window. Windows from a participant share biology, wear conditions, and recording context; their counts must not be interpreted as independent participant replicates.

The target descriptive estimand is **pooled-window, out-of-fold macro-F1** over the fixed 11 activities among the accepted Protocol windows of subjects 101–108. This is an assessment of **specified pipelines on this benchmark/cohort** under the frozen preprocessing rules, not an estimate of sensitivity/specificity in clinical use or free-living activity tracking. Pooling windows emphasizes participants/classes that contribute more accepted windows. Subject-level metrics are therefore required complementary summaries, not substitutes.

**Critical assumptions to discuss:** the labeled activities adequately represent the protocol; sensor timestamps/order are trustworthy after quality checks; short local interpolation is not prohibitively distorting; the included participants reflect a narrow controlled cohort; split coverage supports the chosen validation criterion; and RF versus neural pipeline differences cannot be assigned solely to architecture.

## 8.2 Split and preprocessing order

Preprocessing window eligibility is **fixed and deterministic** using predefined source attributes and raw signals; no statistic is fitted across subjects to determine eligibility. After the preflight audit, freeze the final subject roster. For fold `f`, fit all learned quantities using only the six training subjects:

- 18 means/scales for z-score normalization;
- NN class weights and RF balanced class weights;
- model parameters, including CNN batch-normalization running statistics;
- hyperparameter candidate fitting.

Use only the separate validation subject for scoring candidates, NN checkpoint selection, and stopping. The held-out test subject supplies predictions and *postselection* descriptive interpretation only. No test data inform training, validation assignment, input normalization, or threshold tuning. All models see the same accepted window inventory; neither CNN nor LSTM may construct a different sample set to improve its measured performance.

## 8.3 Fixed model/feature definitions

### Random forest [D13–D14]

For every standardized channel `c`, compute:

\[
\mathrm{mean}_c=\frac1{200}\sum_{t=1}^{200}z_{t,c},\quad
\mathrm{std}_c=\sqrt{\frac1{200}\sum_{t=1}^{200}(z_{t,c}-\mathrm{mean}_c)^2},
\]

\[
\mathrm{min}_c=\min_t z_{t,c},\qquad
\mathrm{max}_c=\max_t z_{t,c}.
\]

The RF vector has `18×4=72` components, with names and channel blocks fixed in §6.6. Use scikit-learn `RandomForestClassifier` with:

| Candidate | `max_depth` | Other fixed parameters |
|---|---|---|
| RF-1 | `10` | `n_estimators=200`, `min_samples_leaf=2`, `max_features='sqrt'`, `class_weight='balanced'`, `bootstrap=True`, `random_state=42` |
| RF-2 | `20` | Same |
| RF-3 | `None` | Same |

There is no independent RF tuning of tree count, leaf size, or additional features. RF is trained on only six training participants. No external calibration or feature-selection algorithm is required.

### 1D CNN [D15]

`[B,18,200] → Conv1d(18,f1,kernel=5,stride=1,padding=2) → BatchNorm1d(f1) → ReLU → MaxPool1d(2) → Conv1d(f1,f2,kernel=5,stride=1,padding=2) → BatchNorm1d(f2) → ReLU → MaxPool1d(2) → AdaptiveAvgPool1d(1) → Flatten → Dropout(0.3) → Linear(f2,11)`.

| Candidate | `f1` | `f2` | Shape after two max pools |
|---|---:|---:|---|
| CNN-1 | 32 | 64 | `[B,64,50]` |
| CNN-2 | 64 | 128 | `[B,128,50]` |
| CNN-3 | 128 | 256 | `[B,256,50]` |

Outputs are **raw** logits; do not call softmax before PyTorch's cross-entropy loss. Batch normalization is trained only during training and uses learned running statistics during validation/test.

### LSTM [D16]

`[B,200,18] → nn.LSTM(input_size=18,hidden_size=h,num_layers=1,batch_first=True,bidirectional=False) → final hidden state [B,h] → Dropout(0.3) → Linear(h,11)`.

| Candidate | `hidden_size` | Layers | Direction |
|---|---:|---:|---|
| LSTM-1 | 32 | 1 | Forward only |
| LSTM-2 | 64 | 1 | Forward only |
| LSTM-3 | 128 | 1 | Forward only |

The final hidden state refers to the last time step of each **independent 200-sample window**, not a state carried across different windows or minibatches. Explicit head dropout is essential: PyTorch `nn.LSTM(dropout=...)` does not apply interlayer dropout with a single recurrent layer.

## 8.4 Class weighting, optimization, early stopping, selection

For each fold, count training-window class frequencies `n_c>0`, `c=0,…,10`, with `N_train=∑ n_c` and set neural cross-entropy weights:

\[
w_c=\frac{N_{\mathrm{train}}}{11n_c}.
\]

PyTorch weighted cross-entropy is the optimization loss. To make epoch logs independent of minibatch sizes, the **reported weighted epoch mean** should use the sum of `w_{y_i} · CE_i` divided by the sum of `w_{y_i}` over *all* examples in that epoch, not the unweighted mean of per-batch mean losses **[ENGINEERING CONVENTION]**. Use the fixed **training-derived** weights for reported validation CE too, and always compute validation macro-F1 **without class weights**. Training/validation loss scales are comparable within a fold/candidate, but not necessarily directly across folds with different weights.

For CNN/LSTM, optimizer is **Adam** with learning rate `0.001`, weight decay `0.0001`; minibatches of 64, one pass per epoch, shuffled training batches, no LR scheduler; backpropagate weighted CE; clip the **global** parameter-gradient L2 norm to `1.0` before optimizer step. Each candidate can train **at most 60 epochs**. At each completed epoch, calculate validation macro-F1 using the fixed 11-class label set and no class weighting. Save the best checkpoint only on a **strict** improvement; 10 successive epochs without improvement stop that candidate early. Earliest epoch wins tied best scores. Report per-epoch train CE, validation CE, validation macro-F1.

At the end of each fold/model's three candidate runs, select the candidate with the highest **best-epoch validation macro-F1** (RF uses its single fitted validation result). On **exact** ties, prefer lower complexity in this order: RF 10/20/unlimited depth; CNN 32/64,64/128,128/256; LSTM 32,64,128 hidden units. Evaluate **the same already fitted** candidate/checkpoint on the test subject; **no retraining on train+validation**. One fixed seed `42` is used across primary experiments; no multi-seed variance estimate is implied.

**Fit accounting:** eight folds × (3 RF + 3 CNN + 3 LSTM) = **72 model fits** (24 RF, 48 neural), with **48 possible maximum-60-epoch neural candidate histories**. Primary test inference occurs once for each selected model/fold; timing repetitions and RF postselection permutations are **not new fits**.

## 8.5 Evaluation equations and explicit undefined-metric policy

For each class `c`, calculate the confusion counts from OOF predictions:

\[
P_c=\frac{TP_c}{TP_c+FP_c},\qquad R_c=\frac{TP_c}{TP_c+FN_c},
\]

\[
F1_c=\frac{2TP_c}{2TP_c+FP_c+FN_c},\qquad
\mathrm{MacroF1}_{\mathrm{pooled}}=\frac1{11}\sum_{c=0}^{10}F1_c.
\]

Define any zero denominator as **0**, matching `sklearn.metrics` with `zero_division=0` and explicit `labels=list(range(11))`. Always display the class's number of true windows (`support_c`). Pooled accuracy is the fraction of all pooled test windows with `y_pred==y_true`. Count windows only once per held-out participant and only after configuration selection.

For an individual subject `s`, let `C_s={c: count(y_true_s==c)>0}`. Its secondary supported-class macro-F1 is:

\[
\mathrm{MacroF1}_s=\frac1{|C_s|}\sum_{c\in C_s}F1_{s,c}.
\]

A predicted class absent from the truth still makes its originally true class a false negative; do not delete such errors or silently change predictions. Record which classes and how many are in `C_s`. No eligible test windows (`|C_s|=0`) is a **preflight failure**, not an undefined score to silently report as zero. Classes absent from a particular test subject are **not** a reason to drop that test subject. For row-normalized confusion matrices, divide each row by its true-class support; represent a zero-support row with zeros plus an explicit support=0 flag, not NaN.

**Primary ranking:** descending pooled macro-F1 across models. Also provide absolute RF–CNN, RF–LSTM, and CNN–LSTM differences; per-subject supported macro-F1 and accuracy; paired subject wins/losses/ties; per-class P/R/F1/support; raw/normalized matrices. Explain unequal activity support and how pooled and participant-level conclusions may differ. Do not use ordinary window-level p-values or describe a small difference as statistically significant without a separately justified participant-aware inference plan (none is required in the MVP).

## 8.6 Confusions and interpretability

**Activity confusions:** For each model's pooled 11×11 matrix `CM`, among `a<b` rank unordered activity pairs by `CM[a,b]+CM[b,a]`, descending; break score ties by ascending original activity-ID pair **[ENGINEERING CONVENTION]**. Report the **top three**, both directional counts, underlying class support, and any tentative biomechanical interpretation explicitly as a hypothesis. This avoids calling a correctly classified diagonal cell a confusion or losing directional asymmetry.

**RF sensor-channel permutation importance [D23]:** For each selected RF in fold `f`, compute baseline held-out **supported-class** macro-F1 `M_f`. For channel `c=0..17` and repeat `r=1..5`, draw one row permutation `π` of the held-out feature rows and replace **all four** of channel `c`'s feature columns with the corresponding rows under the **same** `π`. Leave the other 68 features untouched. Without refitting, compute new score `M_{f,c,r}^{perm}` and importance:

\[
\Delta_{f,c,r}=M_f-M_{f,c,r}^{\mathrm{perm}}.
\]

Save all **720** repeat scores and deltas (8×18×5), plus the eight baselines. Use a fixed documented RNG stream derived from seed 42; deterministic repeat order and stored IDs are sufficient, or save permutations directly for auditability. Negative deltas are valid and must **not** be forced to zero. Report within-person five-repeat mean/variation per channel, then cross-person mean/dispersion over eight held-out subjects with each subject weighted **equally**. As an explicitly labeled *summary of channel scores*, a location-level descriptive aggregate may average its six channel importance values within each subject and then across subjects; **do not mislabel this as whole-location ablation or simultaneous six-channel permutation**.

Sensor correlations, differing activity support, and out-of-distribution feature combinations can alter permutation results; `Δ` measures the selected forest's reliance under perturbation, **not a causal contribution of a sensor**. Never use these **test-derived** scores to tune feature choices or training. NN-specific Integrated Gradients and a full-sensor/wrist-only retraining experiment are outside the frozen primary design unless instructor guidance elevates neural interpretability to a compliance requirement.

## 8.7 Computational estimands and timing boundary

- **Training wall time:** for each of the 72 candidate fits, elapsed time spanning model fitting, validation passes, and NN checkpoint writes (exclude the shared raw-data preflight and report rendering). Log start/end, duration, device, core library versions.
- **Search cost:** sum the three candidate fit wall times for each family/fold; report aggregates with units and device context.
- **CPU inference latency:** on each selected model and its own held-out windows, load/move the model to CPU **before** timing; warm up once; execute **five** full timed passes, each with batches of up to 64. Include for RF `extract_rf_features` on already-normalized test sequences during each timed pass and forest prediction. For neural models include tensor layout conversion if performed during prediction, CPU forward computation and class argmax; `eval()` plus no gradient. Exclude shared source ingestion, windowing, interpolation, and previously fitted normalization. Divide each full-pass elapsed **milliseconds** by number of predicted windows; report the **median of the five per-window timings**, number of windows, batch size, and CPU/thread/device information. A single-window test subject is still timed, but small-sample timing uncertainty must be acknowledged.
- **Serialized size:** size of the selected model file in bytes and **decimal MB** (`bytes/1_000_000`) **[ENGINEERING CONVENTION]**, with format stated; fold normalizers and config stored separately. Report NN **trainable** parameter count; RF 200 trees and actual total node count (and per-tree summary if useful).

Training times from CPU versus GPU runs are **not an architecture-only fairness comparison**. Offline batched CPU timing does **not** establish real-time viability on a wearable device.

---

# 9. Edge cases and failure behavior

All errors must have a machine-readable status and a human-readable explanation; no broad `except` that quietly skips subjects or folds. The primary runner returns nonzero for a P0 failure. Persist partial artifacts under an explicit `FAILED` or `INCOMPLETE` run status and do not include them in the final complete-study metrics.

| Case / hazard | Required behavior | Test or audit evidence |
|---|---|---|
| Missing Protocol file, wrong encoding, 53/55 fields, nonnumeric timestamp/label | Stop preflight; report file and source row; do not guess a column offset | Parsing/negative fixtures |
| Subject 109/Optional sessions present in data tree | Ignore for primary analysis, record only as excluded/inventory context | Selected-file manifest contains exactly 101–108 |
| Activity `0`, `24`, or optional activity within a recording | Exclude row and **break** eligible contiguous runs; never connect windows across excluded rows | Transition fixture creates no crossing window |
| Timestamp duplicate, reversal, NaN, or gap `>0.02s` | End run or report a malformed timestamp; never form a window crossing it; log all discontinuities; threshold infeasibility halts preflight | Synthetic gaps and observed timestamp audit |
| Segment of 1–199 rows or tail <200 | Reject tail without padding/borrowing; audit discarded rows | Boundary fixture for 199, 200, 399, 400 samples |
| NaN at any channel's first/last sample | Reject affected candidate, even if only one cell missing | Endpoint fixture |
| Missing run of length 5 versus 6 | Accept length 5 if all other criteria pass; reject length 6 | Inclusive threshold fixtures |
| Missing count 36 versus 37 | Accept 36 if otherwise eligible; reject 37 | Inclusive threshold fixtures |
| `Inf`, invalid float conversion, interpolation leaving NaN | Reject candidate or fail schema as appropriate; never pass nonfinite model tensors | Nonfinite fixtures and post-clean invariant |
| Timestamps slightly nonuniform within allowed span | Interpolate using observed timestamp values, not assumed uniform index | Irregular-timestamp reference calculation |
| No valid windows for a class in a train/validation split | Apply **D26** only when scheduled validation lacks coverage; otherwise **stop** and revise protocol before modeling | Synthetic coverage and contingency tie tests |
| Test participant lacks one or several of 11 classes | Keep test fold if it has eligible windows; compute supported-class secondary F1 and fixed-11 pooled F1 | Absent-class test |
| Test participant has zero eligible windows | Fail quality gate; do not silently remove/replace test person | Empty-test fixture |
| Train channel has zero or nearly zero variance | Effective divisor `1.0`, record flag; no NaN/Inf | Constant-channel fixture |
| Floating-point z-scores overflow on cast to `float32` | Fail data-quality gate and diagnose; do not silently clip signals | Extreme-number fixture |
| Any train class count `n_c=0` | Fail before weight division/training | Missing-class fixture |
| Predicted class has zero precision denominator or class absent from truth | Metric uses `zero_division=0`; support shown; no NaN/Inf | Manual confusion-matrix fixture |
| NN's first epoch gives best validation score | Save epoch 1; eventually stop at patience or 60; restore epoch-1 state | Synthetic epoch-score sequence |
| Repeated exactly equal epoch/config F1 | Earliest epoch and simpler config win, respectively; no random tie-break or test consultation | Selection tie fixture |
| NaN/Inf loss, nonfinite gradient, invalid logits, CUDA error | Mark candidate failed, preserve diagnostics; do not fabricate score or auto-select a new grid | Injected nonfinite/exception fixture |
| All configurations fail or selected checkpoint absent | Mark fold/model incomplete; do not calculate/report a full-model pooled score | Run manifest integrity test |
| One held-out window during permutation | Row shuffle may be identity and deltas zero; record without implying a feature is unimportant in general | Single-row permutation test and limitation note |
| Correlated channels cause zero/negative permutation importance | Retain signed result and interpret cautiously, not as causal evidence | Importance summarization test |
| CPU/GPU deterministic algorithm unavailable | Explicitly log exception/backend and reproducibility limitation; do not assert bitwise cross-hardware reproducibility | Device-mode manifest check |
| Interrupted execution or config/source hash changed | Fail safely; prevent merging stale/new scores, log correction/restart and rerun all impacted experiments | Manifest mismatch/recovery test |
| Model artifact corrupted or wrong fold scaler used | Reject reload or prediction equality check; never substitute another fold's artifact | Artifact hash and provenance test |
| Required output lacks a figure, report section, or AI approval | Not submission-ready; report as an open compliance item | Package/acceptance audit |

---

# 10. Testing and validation

Tests must distinguish (a) **implementation correctness**, (b) **experimental-design correctness**, (c) **repeatable execution**, and (d) **scientific interpretation**. Passing PyTorch forward propagation by itself verifies only a narrow portion of (a).

## 10.1 Unit tests — deterministic oracles

| Test ID | Contract and affected requirements | Independent expectation |
|---|---|---|
| **T-DATA-01** | Raw schema, IDs, 18-channel mapping (**REQ-002–005**) | Hand-constructed 54-token rows with distinct sentinels recover exact 18 designated columns; bad rows error |
| **T-DATA-02** | Labels and runs (**REQ-005–007**) | `0`/`24`/other label and time gap split runs; 199→0 windows, 200→1, 399→1, 400→2 per run |
| **T-DATA-03** | Missingness thresholds (**REQ-008**) | Internal runs of 5 accepted vs 6 rejected; 36 missing accepted vs 37 rejected; one NaN endpoint rejected |
| **T-DATA-04** | Interpolation (**REQ-009**) | For times `0.00,0.01,0.03` with values `2,NaN,8`, filled middle is `4` by linear *timestamp-weighted* interpolation; unaffected finite values invariant |
| **T-DATA-05** | Audit arithmetic (**REQ-010–011**) | Candidate retention+rejection sums reconcile; rejected reasons and tails are not double-counted |
| **T-SPLIT-01** | Eightfold roster (**REQ-012**) | Exactly once-held-out 101–108, 6/1/1 per fold, disjoint subjects and same window IDs across models |
| **T-SPLIT-02** | Coverage-aware fallback (**REQ-013**) | Candidate maximizes minimum class count; tie lowest subject ID; invalid candidate leaving train without a class excluded; impossible coverage blocks |
| **T-NORM-01** | Training-only stats (**REQ-014**) | Independently calculate population mean/std from a small array; change validation/test distributions and show fitted train stats unchanged |
| **T-NORM-02** | Near-constant and finite scaling (**REQ-014**) | Constant channel gets scale 1, zero-variance flag, no nonfinite output; fold scalers differ when train data differ |
| **T-FEAT-01** | RF features (**REQ-015**) | For a small constant/ramp input, hand-calculate mean, population std, min, max per channel and assert exact order/72 length |
| **T-MODEL-01** | CNN shapes/gradients (**REQ-017**) | Each width returns `[B,11]`; pool shapes match §8; weighted backward produces finite gradients |
| **T-MODEL-02** | LSTM shapes/gradients/state (**REQ-018**) | Each hidden size returns `[B,11]`; separate dropout exists; separate independent batches do not share hidden state |
| **T-LOSS-01** | Class-weight calculation (**REQ-019–020**) | Hand-count frequencies yield expected `N/(11*n_c)`; missing class aborts; chosen optimizer is Adam; gradient clip invoked before step |
| **T-SELECT-01** | Patience/epoch/config ties (**REQ-022–024**) | Scripted F1 sequence chooses first maximum, stops at 10 non-improvements; exact config tie chooses simpler; no retrain call follows |
| **T-METRIC-01** | Fixed pooled F1 (**REQ-026**) | Independent TP/FP/FN arithmetic: `TP=2, FP=1, FN=1 ⇒ F1=2/3` for a class; 11-class macro averages all fixed labels, zero denominators = 0 |
| **T-METRIC-02** | Subject supported macro vs pooled (**REQ-026–027**) | Synthetic subject missing a class excludes it from subject macro only; false predictions to it still count against true classes; pooled score ≠ naive mean of subject scores when supports differ |
| **T-METRIC-03** | Confusion matrices and top pairs (**REQ-028, REQ-032**) | Matrix sums equal predictions; normalized nonempty row sums one; top off-diagonal pair ranking/tie convention matches hand counts |
| **T-IMP-01** | Grouped permutation (**REQ-031**) | Same index permutation applied to exactly four selected feature columns; other 68 untouched; saved repeat count and delta calculation correct |
| **T-COST-01** | Timing boundaries (**REQ-034**) | Stub predictor counts five timed passes after one warm-up; RF feature extractor called within each timed pass; time divided by true window count |
| **T-ART-01** | Serialization and provenance (**REQ-035–037**) | Reloaded CPU model reproduces fixture predictions; mismatched hash/subject-fold mapping refuses primary execution |

Tests should use **their own reference math**, not simply invoke the same helper function twice. For metric and feature calculations, hand-computed/independent NumPy or scikit-learn reference results serve as oracles; confirm agreement to appropriate numeric tolerances and verify known zero-denominator cases explicitly.

## 10.2 Integration and methodological-invariant tests

**T-INT-01: Synthetic raw-to-clean pipeline.** Generate tiny 54-column PAMAP2-shaped recordings with known subjects, labels, sensor values, NaN locations, transitions, and timestamp gaps. Confirm window inventory, stable IDs, exact provenance, audits, and no crossing segments. Include one valid internal interpolation and one rejected edge gap.

**T-INT-02: Eight-subject fake cohort.** Create a small synthetic 101–108 cohort containing all 11 classes for valid train/validation coverage. Resolve all eight folds. Inject a deliberately identical `window_id` into different subjects or a subject assigned to both train/test; assert a **failure**, not a warning.

**T-INT-03: Learned-preprocessing leakage sentinel.** Keep training signals fixed and add a very large offset to validation/test signals. Assert the training-fitted `mu`/`sigma` and training RF features remain unchanged; only transformed held-out signals change. Similarly altering held-out class frequencies must not affect training class weights.

**T-INT-04: Model interface cross-check.** Feed the *same* synthetic normalized sequences into CNN, LSTM, and RF feature extraction; confirm aligned `window_id` and labels. Run a finite forward/backward step for each neural model and fit a small RF. Ensure no test sample is passed to any fit/optimizer call.

**T-INT-05: OOF reconciliation.** Given synthetic saved fold predictions, assert each model has exactly the same OOF window-ID set and exactly one prediction per eligible test window; raw confusion sums and pooled class supports match the OOF table. Reject duplicate or missing OOF keys.

**T-INT-06: Reporting independence.** Reconstruct pooled/participant/class metrics and figures from `oof_predictions.csv` and logs **without loading raw PAMAP2 files or refitting**. Reported numerical table cells must agree with the reference calculations within rounding tolerance.

**T-INT-07: Protocol tamper detection.** After a passed preflight, modify source file contents, the class set, a timestamp threshold, a fold assignment, or a model grid. Primary execution must detect the mismatch and stop rather than combine incompatible run artifacts.

## 10.3 End-to-end smoke test and actual-data preflight

**Synthetic smoke (not part of the 72 fits):** One fold with eight synthetic participants and 11 synthetic classes; use deliberately abbreviated **smoke-only** epochs/forest size to exercise `preflight → scaling → one RF/CNN/LSTM fit → validation selection interface → held-out prediction → metric/plot generation → artifact reload`. Save results under a separate `smoke/` path, clearly marked **NON-SCIENTIFIC / NOT PRIMARY**, never mixed into final `training_runs.csv` or OOF results. Confirm CPU-only operation.

**Actual data preflight (mandatory):** On the real eight Protocol files:

1. Verify dataset file inventory, 54-column schema, activity maps, 18-column source indices, source hashes, and timestamp distributions.
2. Build **actual** windows and perform bounded interpolation, with accepted/rejected counts, source provenance, and representative waveform comparisons. Count class support by subject *after all final rules*. Earlier 8,437 recoverable-window estimate is **not** a pass criterion.
3. Confirm each test subject has eligible windows, and train/validation cover all 11 classes after any D26 deterministic contingency. Save the final participant roster.
4. Run all finite/shape/label/normalization/model-batch tests; verify valid loss and gradient values on a smoke minibatch.
5. Freeze the config, relevant hashes, and environment **before running or inspecting final test predictions**. If timestamp tolerance is infeasible, stop, document a revised pre-modeling rule, rerun the audit and gate, and save the approved revision as a distinct protocol version.

**Primary run validation:** After the frozen run, verify exactly the expected 72 fit keys, winner/epoch metadata, eight model/fold test prediction sets per model family, all three models' identical eligible OOF window ID sets, and complete analysis artifacts. Incomplete fits or folds fail the **complete-study acceptance** gate even when partial results can still be discussed transparently.

## 10.4 Numerical, statistical, and interpretation checks

- Verify training/validation CE is finite and consistently computed across epochs using training weights. NN parameter gradients and predictions must be finite; no silent loss NaN recovery.
- Verify model training uses labels `int64` for PyTorch, logits shape `[B,11]`, correct device placement, and appropriate `train()`/`eval()`/`no_grad()` modes. Ensure batch-norm running statistics and dropout do not update during validation/test.
- Independently recompute primary pooled macro-F1 from stored confusion counts and using scikit-learn with fixed labels. Confirm participant supported-class metrics, zero-support behavior, and nonaveraging of participant scores for the primary endpoint.
- Check whether the empirical 0.02-s timestamp rule causes unintended segment fragmentation or class-specific exclusions. Report the effect; do not loosen it in response to unfavorable test metrics.
- Use representative before/after interpolation plots to identify visible smoothing or anomalies. This is **qualitative signal review**, not proof that imputation preserves all physiological features.
- Preserve signed permutation deltas; compare their computed baselines with participant RF OOF macro-F1; no held-out sensor ranking may alter trained models or feature inputs.
- Trace every report figure and numerical claim to source CSV/config/model metadata; label any teaching/mock figure as illustrative and **exclude it from final empirical Results**.

---

# 11. Evaluation and success criteria

## 11.1 Four distinct types of success

| Dimension | What must be demonstrated | Required evidence | What does *not* qualify |
|---|---|---|---|
| **Algorithmic implementation** | All three architectures/feature definitions, weight formulas, optimizer and selection rules execute as specified | Unit tests, tensor traces, model configs, checkpoint/feature checks | A plausible F1 number from untested or different code |
| **Experimental design** | Same eligible windows, strict subject-level split, training-only learned preprocessing, validation-only selection, complete LOSO OOF predictions | Saved final roster, leakage/coverage assertions, normalization fit subject IDs, complete OOF table | Random window train/test split or any test-guided redesign |
| **Reproducible execution** | Another environment with the documented data and code can reconstruct primary results and plot inputs | Pinned/tested environment, raw/config/commit hashes, seed, fit/selection logs, saved models/predictions and reproduction commands | A notebook that works only with hidden interactive state |
| **Valid scientific interpretation** | Model comparison with support-aware metrics, activity/subject errors, interpretability/efficiency caveats and biological context | Pooled and paired tables, confusion matrices, loss curves, RF importance, limitations and report narrative | Claiming neural models are always better, statistical significance from correlated windows, or clinical efficacy |

## 11.2 Primary empirical outputs and decision logic

**Predeclare the ranking**: compare the three models' **pooled 11-class OOF macro-F1** and name the highest scorer the **best observed performer in this fixed experiment**. Include absolute score differences, held-out participant supported-class macro-F1 and accuracy for each model, paired subject wins/losses/ties, per-class metrics/support, confusion patterns, and resources. If models tie or RF leads, that is a legitimate research outcome. **Do not set an accuracy/F1 passing threshold.** The coursework tests scientific method and interpretation, not mandatory superiority of deep learning.

Interpretation needs to acknowledge that model/participant comparisons are **descriptive** across eight held-out people with overlapping training cohorts and one fixed seed. Neither a large number of windows nor five timing repetitions yields a large independent participant sample. Do not present permutation importance as causal sensor contribution or training runtime as hardware-neutral architecture performance.

## 11.3 Completion states

- **Complete scientific MVP:** Data gate passed; frozen protocol; 72 planned fits completed and traceable; all 24 selected model/fold evaluations (8 folds × 3 families) cover all eligible OOF test windows; metrics/plots/interpretation/efficiency analyses reconcile; results are qualified and submitted with course deliverables.
- **Reproducible but incomplete study:** Some fits/folds are missing, results are flagged as partial, and no complete eight-subject comparative conclusion is claimed. This is a transparent failure to finish the intended MVP, **not** a reason to silently remove subjects.
- **Methodologically invalid:** Leakage, post-test model adaptation, wrong class mapping, untraceable outcomes, or silent data exclusions invalidate the corresponding evaluation even if accuracy is high.
- **No established outcome:** A code build, synthetic smoke, or earlier missingness audit alone does not constitute an empirical comparison.

---

# 12. Reproducibility

## 12.1 Determinism and seed protocol [D19]

Set and record **seed 42** for Python `random`, NumPy, PyTorch CPU/CUDA where applicable, RF `random_state`, and the training DataLoader generator. Initialize/reseed each candidate at a documented, deterministic point so fit order does not inadvertently change outcomes. Use `num_workers=0` for the initial training DataLoader **[ENGINEERING CONVENTION]** to avoid worker-order complexities; if modified, configure worker seeds and save the change before execution. Training data shuffle is seeded; validation/test order is stable and unshuffled. Store subject/window ordering explicitly. Enable deterministic PyTorch kernels where supported; record relevant CUDA/cuDNN/CUBLAS settings, actual device/backend behavior, and exceptions. **Exact bitwise results across different OS, CPU, GPU, or package versions are not guaranteed.**

## 12.2 Frozen configuration and immutable inputs

Capture before the primary run:

- `configs/protocol.json`: include all constants from this document, data schema/index map, threshold/tolerance, fixed activity mapping, three model grids, feature/statistics convention, seed, loss/optimizer, patience, scoring rules, timing and permutation settings.
- `configs/loso_folds.csv`: initial and final training/validation/test participant assignments, reasons and counts for D26 substitutions.
- `results/data_audit/`: schema timestamp checks, final retained/rejected window counts, per-reason/subject/activity tables, waveform comparisons and data coverage matrix.
- `results/manifest.json`: raw file SHA-256, protocol SHA-256, split-file SHA-256, source-code commit/hash, data acquisition metadata, Python version, pinned dependency versions, hardware, timestamp of freeze, and `PASS/FAIL` gate state.

Implement atomically written finalized files where practical (write temporary then rename). Do not overwrite a previous frozen run's artifacts in place after a correction; use a new run ID/directory or explicit versioned manifest. Log the original and corrected outputs and which fits needed rerunning.

## 12.3 Required execution artifacts

| Artifact | Minimum contents / key invariants |
|---|---|
| `results/preprocessing/window_index.csv` | Unique window ID, subject/source/segment, raw row ranges, timestamps, original/encoded class, missingness and eligibility metadata |
| `results/normalization/fold_<test_subject>.json` | 18 means, raw stds, effective scales, flags, train subject IDs and source hashes |
| `results/training_runs.csv` | 72 model/fold/config keys, seed/device, train/val IDs, status, epoch count, validation metrics, runtime, config hash |
| `results/selection.csv` | Three config scores and one winner per family/fold; exact tie reason; NN best checkpoint epoch |
| `results/oof_predictions.csv` | `model,fold,test_subject,window_id,true_class,pred_class,original_true_id,original_pred_id,selected_config` plus optional class scores; same complete window ID set for each model |
| `results/metrics/` | Pooled, per-subject, per-class metrics and supports; raw and normalized confusion CSVs; paired model differences; error-pair ranking |
| `results/plots/` | Publication-ready comparisons, participant and class results, learning curves and confusion/importance figures |
| `results/interpretability/` | Eight RF baselines and 720 channel-repeat permutation scores/drops; per-channel/location summaries |
| `results/efficiency/` | Fit runtimes, three-config tuning sums, warm-up/five CPU timing passes, medians, window counts, serialized MB, complexity, hardware |
| `models/` | Selected per-family/fold RF and NN models, plus architectures/normalizers and all artifact hashes |
| `results/experiment_log.md` | Executed protocol version, failures, deviations, suspected bugs, corrections, affected reruns, human reviews |
| `AI_USE_LOG.md` | AI tools, purposes, generated/revised content, independent verification, and disclosure status |

Only saved OOF predictions, not data reloaded and reselected in an analysis notebook, are authoritative inputs for final pooled metrics. A copy of all machine-readable primary artifacts or deterministic regeneration instructions must be available to the team.

## 12.4 Reproduction procedure and provenance

The root `README.md` must document: dataset citation/DOI, download URL, expected `Protocol` layout, file checksum procedure, Python/OS/GPU assumptions, virtualenv/dependency commands, `preflight → run → analyze` commands, expected runtimes as observations only (if measured), artifact paths/field descriptions, limitations, and a command to execute tests. Data source copyrights/terms must be checked; PAMAP2's supplied readme describes academic use without constraints, but do not invent external hosting links. Data files exceeding the course ZIP file-size rule require a verified link in the report.

For a clean reproduction: obtain exact source files, compare hashes, install pinned/tested versions, execute tests, execute preflight and inspect audit/coverage, verify frozen splits, run the primary 72 fits, regenerate OOF metrics/figures, and compare to saved metrics within documented floating-point tolerances. Model prediction equality may be exact on a fixed CPU/version, but overall cross-hardware/BLAS determinism is not guaranteed. Disclose any empirical differences.

## 12.5 Academic-integrity boundary

The provided course-success guide states that generative AI can be used only subject to instructor direction; written conclusions and critical thinking must be the students' own, assistance must be appropriately referenced and annotated, and ambiguous uses should be cleared with the instructor. This specification **does not grant permission** for a coding assistant to generate submitted code or report text where instructor policy restricts it. **TO CONFIRM WITH INSTRUCTOR:** exact allowed roles for Claude Code or other coding assistants, appropriate source-code/report attribution, and required AI annotation location/detail. Human researchers must understand and verify algorithms, figures, numerical results, claims, and references before submission.

---

# 13. Deliverables

## 13.1 Internal engineering deliverables (required for the study)

1. **Working source code:** the minimal `wearsense/` package/entry point, model definitions, preprocessing, split logic, metrics, interpretation, timing, reporting, and tests; no hidden notebook-only steps.
2. **Dataset documentation:** PAMAP2 acquisition instructions, readme/schema mapping, immutable raw-file inventory, final class and participant coverage, missingness audit, window index and before/after interpolation checks.
3. **Frozen experimental configuration:** exact class/channel/split/threshold/grids/seed/metric/selection JSON/CSV, code/environment hashes, run log.
4. **Primary artifacts:** 72 fit records; all completed selected model checkpoints/forests; 24 held-out test prediction sets assembled into one OOF table; eight normalizers; metrics tables and all required plots; grouped RF importance records and efficiency summary.
5. **Reproducibility and quality evidence:** runnable README, pinned `requirements.txt`, automated tests, synthetic smoke results kept outside primary results, and AI-use log/verification notes.

## 13.2 Course-facing submission [COURSE]

- **`WearSense_Report.pdf` (suggested name):** a coherent, publication-ready scientific report, with the four **mandatory** sections and interpretability/learning curves. The research team authors, checks, and owns its final reasoning and prose.
- **`WearSense_Presentation.pptx` (suggested format/name):** a clear 10-minute slide deck mirroring the report sections and supporting approximately equal speaking times. Final format must be accepted by Canvas/instructor; **TO CONFIRM WITH INSTRUCTOR** if submission format is restricted.
- **`WearSense_Code_and_Data.zip` (suggested name):** source, test/config/environment files, permitted data, or verifiable external links for excluded files, plus README and machine-readable provenance; no included single data file larger than **1 GB**.
- **Optional supplementary PDF:** only if it adds material that cannot fit cleanly in the main Results, e.g. detailed class-level tables or extended diagnostics.
- **AI-use annotation/reference:** included in whichever submitted location/instruction the instructor actually requires; no unsupported claims that a separate log alone satisfies the policy.

**Due:** **December 11, 2026 by 3:30 p.m. Eastern Time on Canvas**; presentation takes place in class **December 11**. Test a 10-minute rehearsal and submission package validity ahead of the deadline. Do not invent an earlier instructor grading deadline.

## 13.3 Minimum reporting content checklist

- **Introduction:** PAMAP2 background, primary question, why novel-participant generalization matters for applied health/biology, exact 11-class change from proposal.
- **Methods:** source/version, eight included participants and excluded subject, 18 signals/units, timestamp/window/missing-data policy and retention, subject split roster, fold normalization/class weighting, three precise model pipelines, validation and early stopping, fixed seed, performance metrics and interpretation/timing definitions.
- **Results:** actual (not estimated) sample coverage; pooled/participant/class performance; 11×11 confusion matrices and three confusion pairs/model; training and validation loss curves; configuration-selection evidence; RF channel importance; model size and training/inference time with hardware context.
- **Conclusion and Summary:** model ranking qualified as observed; key class/participant behaviors, limitations and potential future biological/public-health relevance; no unsupported clinical or universal-performance claim.
- **Slides:** same storyline, architecture shapes/diagrams, interpretable axes, loss and performance comparisons, importance plot, approximately equal presenter speaking.

---

# 14. Remaining limitations and risks

## 14.1 Open instructor/policy items — explicit blockers to certain claims or submission choices

| Open item | Current evidence and unresolved issue | Mandatory next action / status |
|---|---|---|
| **Neural-model interpretability requirement** | The final-project handout requires **model interpretability analysis** but does not explicitly state that a deep-learning model itself must receive attribution. Confirmed MVP includes RF permutation importance plus neural error analysis. | **TO CONFIRM WITH INSTRUCTOR.** If neural-specific interpretation is required, make a controlled, documented course-compliance addition (e.g., focused Integrated Gradients) without selecting features/models using held-out explanations. The RF core can be implemented now; full report compliance is not established until clarified. |
| **11 rather than 12 classes / removal of optional ablation** | Original November 10 proposal listed rope jumping and discussed wrist-only ablation. The later interview excludes rope jumping because coverage was poor and makes ablation optional. The inspected materials do not include signed proposal approval conditions. | **TO CONFIRM WITH INSTRUCTOR** whether notification/approval is required for the scope revision and whether the sensor-ablation component was mandatory under proposal approval. Preserve the decision provenance. |
| **Generative AI for graded code and writing** | Course-success guide summarizes restrictions and disclosure, but does not establish blanket permission for Claude Code to author submitted source/report text. | **TO CONFIRM WITH INSTRUCTOR** permitted uses, citations, annotation, and student-verification requirements **before adopting AI-generated submission material**. Maintain AI-use log now. |
| **Newer Canvas/rubric directions** | Only the supplied `project.pdf` handout and course-success guide were directly inspectable; later guidance is not verified. | **TO CONFIRM WITH INSTRUCTOR / CHECK CANVAS.** If newer direct instructions conflict with this specification, record and implement them as a dated override. |
| **Proposal submission/approval evidence** | Proposal file is dated November 10 but does not itself prove on-time email submission or instructor approval. | **TO CONFIRM WITH INSTRUCTOR** if approval or any conditions materially affect scope or grading; do not manufacture approval status. |

## 14.2 Data/engineering feasibility gates — must be verified before primary fitting

- **Timestamp tolerance:** confirm that adjacent increments no larger than `0.02s` with a small numeric epsilon produce sensible contiguous data; inspect actual distributions and fragmentation. This is **not yet validated**.
- **True post-interpolation counts:** earlier candidate/recoverability estimates are not real cleaned counts. Run the final data-quality pipeline and report actual retained/rejected counts, including uneven loss across walking, running, Nordic walking, and other classes.
- **All-fold class support:** train and validation must each support 11 classes; invoke D26 only as specified. An empty eligible test participant or impossible replacement is a **blocking protocol feasibility issue**.
- **Column mapping and valid tensors:** verify 54-field schema and 18 raw positions with real samples; no NaN/Inf after interpolation, casting, scaling, and RF features.
- **Python/PyTorch dependency compatibility:** Python 3.10 and the provided audit-only packages are not yet a verified complete training environment. Pin/test a working coherent set of versions, device drivers, and joblib/pytest dependencies.
- **Compute/storage capacity:** perform an off-budget smoke fit and realistic resource check. If 72 fits are infeasible, discuss a **pre-test documented change** rather than inventing completed results or running an opportunistic subset.

## 14.3 Known scientific limitations that remain even when software passes all tests

1. **Only eight test people**; OOF windows are clustered within people; outer training cohorts overlap. Results support a benchmark-specific comparison, not robust population-level inference.
2. **Controlled laboratory recordings** with incomplete/unequal activity coverage; not free-living, clinical, or wearable hardware deployment evidence.
3. **Exclusions and imputation:** subject 109 and rope jumping are excluded; missingness may correlate with activity, participant, or sensor location. Linear interpolation may smooth activity cues.
4. **Single validation subject/fold and seed 42:** selection may be unstable, and there is no seed-variability estimate or broad hyperparameter search.
5. **Different feature representations:** RF engineered statistics versus neural raw sequences, so performance differences cannot cleanly isolate architecture effects.
6. **Macro-F1 interpretation:** pooled score depends on which participants/classes contribute windows; subject supported-class scores average different class subsets. Show class supports and avoid pretending the two summaries estimate the same quantity.
7. **Interpretability limitations:** correlated motion channels may mask importance; test permutation scores are post-hoc descriptive, not causal, and may perturb features off the observed joint distribution.
8. **Efficiency limitations:** GPU/CPU training and thread configuration affect runtime; CPU batch inference timing does not demonstrate embedded/real-time readiness.
9. **Academic-integrity uncertainty:** a technically complete AI-assisted workflow is not automatically an approved academic submission; instructor clearance and student ownership remain necessary.

**No silent answers:** If any course/policy item changes obligations, or a data gate makes the agreed study impossible, record the blocker, requested decision, dated resolution, revised config, and resulting impact. Do not let a coding agent autonomously invent a new scientific protocol.

---

# 15. Final acceptance checklist

Use this as the project closeout gate. Each item names one or more stable requirements from §7. A checkmark requires the specified artifact/test evidence, not a verbal assertion. **P0 items must be satisfied before claiming a valid primary experiment.** P1 items are necessary for a complete course-facing MVP.

## 15.1 Source, windows, and preflight (P0)

- [ ] **REQ-001:** Frozen `protocol.json` validates and has a recorded hash matching the run.
- [ ] **REQ-002:** Exactly eight primary Protocol files, subjects 101–108, inventoried/hashed without source modification.
- [ ] **REQ-003:** Real raw-file 54-column schema passes; malformed records would fail with source context.
- [ ] **REQ-004:** Fixed 18-channel source indices/names verified; no identity/target/unapproved sensor enters features.
- [ ] **REQ-005:** Exactly 11 approved labels, original-to-encoded mapping and exclusions audited.
- [ ] **REQ-006:** Timestamp, recording, subject, activity, and exclusion boundaries enforced with verified 0.02-s feasibility.
- [ ] **REQ-007:** Nonoverlapping 200×18 windows, stable unique IDs, no padding or crossing, tail counts reconciled.
- [ ] **REQ-008:** Missingness thresholds, edge rejection, Inf handling, and exact boundary cases tested.
- [ ] **REQ-009:** Only internal timestamp-aware linear interpolation used; all output signals finite and traced.
- [ ] **REQ-010:** Actual participant/class/source retention and rejection report reconciles; representative before/after plots saved.
- [ ] **REQ-011:** Preflight gate passes and blocks primary execution on any injected invalidity.
- [ ] **REQ-012:** All eight LOSO test subjects appear once; strict six/one/one disjointness and shared window IDs checked.
- [ ] **REQ-013:** Every train/validation split retains 11 classes; any validation replacement followed deterministic D26 rule or run stopped.
- [ ] **REQ-014:** Eighteen training-only means/scales saved per fold; zero-variance fallback and leakage tests pass.
- [ ] **REQ-015:** RF feature matrix contains exact 72 named ordered statistics from normalized windows.

## 15.2 Fitting, selection, and held-out scoring (P0)

- [ ] **REQ-016:** RF fixed settings and three depth configurations verified for each fold.
- [ ] **REQ-017:** All three CNN widths, two-block architecture, tensor shapes, and backward tests pass.
- [ ] **REQ-018:** All three unidirectional LSTM hidden sizes, final-hidden-state head, dropout, and backward tests pass.
- [ ] **REQ-019:** Weighted CE/RF balanced weights come from training labels only; missing class blocks fitting.
- [ ] **REQ-020:** Adam, batch 64, max 60 epochs, gradient clip 1.0, no scheduler, proper train/eval modes verified.
- [ ] **REQ-021:** Seed 42 and per-fit deterministic settings/hardware recorded; repeated fixture behavior checked.
- [ ] **REQ-022:** Early stopping, earliest-best checkpoint, patience 10, and best-state restore tested.
- [ ] **REQ-023:** Three candidate scores per model/fold, validation-only winner, and exact simpler-model tie policy recorded.
- [ ] **REQ-024:** No train+validation retraining; primary planned fit count remains 72.
- [ ] **REQ-025:** Full held-out OOF table has one prediction per eligible test window per family, with no duplicate/missing keys.
- [ ] **REQ-026:** Primary **pooled** fixed-11 macro-F1 recomputes independently, with explicit zero-division policy.
- [ ] **REQ-027:** Subject supported-class macro-F1, accuracy, per-class metrics/support, and absent-class tests pass.
- [ ] **REQ-030:** Full fit/selection logs cover 72 planned keys and accurately expose any failure; chosen configs trace to validation only.
- [ ] **REQ-036:** Pre-test protocol freeze exists with source/split/config hashes and tamper prevention.
- [ ] **REQ-037:** Interrupted/bugged experiment handling and all-affected-rerun policy are documented and tested.
- [ ] **REQ-039:** Unit, leakage, numerical, integration, smoke, and independent reference tests pass.

## 15.3 Interpretation, efficiency, and reproducible results (P1)

- [ ] **REQ-028:** Three 11×11 raw/row-normalized confusion matrices reconcile to saved OOF counts.
- [ ] **REQ-029:** Train/validation loss and validation-F1 histories exist for all 48 NN fits, and report curves are traceable.
- [ ] **REQ-031:** 720 RF grouped-channel permutation repeats and eight baselines saved with signed effects and caveats.
- [ ] **REQ-032:** Top three off-diagonal activity pairs per model with directional counts/support analyzed as hypotheses.
- [ ] **REQ-033:** Models ranked by pooled macro-F1; absolute/paired differences and descriptive claims only.
- [ ] **REQ-034:** All training/tuning times, five-repeat warmed CPU inference timings, serialized MB, complexity and hardware logged.
- [ ] **REQ-035:** Selected models reload on CPU, reproduce saved predictions, and have fold-specific provenance/hashes.
- [ ] **REQ-038:** `preflight`, `run`, `analyze`, and pytest commands reproducibly execute and are documented.
- [ ] **REQ-040:** Publication-ready figures/tables have correct classes/units/support and match source metrics.

## 15.4 Course and scientific communication (P1)

- [ ] **REQ-041:** Publication-ready PDF includes all four required report sections, loss curves, comparisons, interpretability, limitations, and health relevance.
- [ ] **REQ-042:** Slides support the rehearsed 10-minute presentation and approximately equal team speaking time; figures agree with report.
- [ ] **REQ-043:** Canvas ZIP is complete/opens, data-file >1 GB rule respected, excluded large-file links verified, reproduction instructions included.
- [ ] **REQ-044:** AI-use log and appropriate annotation/reference are prepared; any prohibited/unclear AI-assisted submission use resolved with instructor.
- [ ] **REQ-045:** Interpretation explicitly states eight-subject, protocol/exclusion, model-representation, inference, permutation, and deployment limits; claims are supported.

## 15.5 Mandatory final consistency review

- [ ] **Interview consistency:** No code/config contradicts D01–D29. All intentional departures from the November 10 12-class proposal are visible and justified.
- [ ] **MVP coverage:** All three pipeline families, eight test folds, core interpretability, required losses/metrics, participant analysis, efficiency, report/slides/ZIP are present; no unnecessary dashboard/ablation/new model family has displaced them.
- [ ] **Observability:** Every REQ-001 through REQ-045 has supporting test output, log row, saved artifact, or reviewed course deliverable; no unmeasurable “model works well” criterion was substituted.
- [ ] **Integrity:** No invented numerical results; actual retained-window counts and performance metrics are sourced from completed runs; saved OOF computations reconcile independently.
- [ ] **Protocol freeze and corrections:** All primary tests are from the frozen version; genuine bugs, affected reruns and method deviations are disclosed.
- [ ] **Instructor blockers:** Neural-specific interpretability, 11-class proposal revision, AI coding/writing policy, and any newer Canvas instructions have been explicitly checked or are visibly listed as **TO CONFIRM WITH INSTRUCTOR**—never silently assumed resolved.
- [ ] **Course readiness:** Source, report, slides, and ZIP meet the actual instructor handout and are ready for Canvas submission by **December 11, 2026, 3:30 p.m. ET**.

---

## Reference documents and evidence boundaries

- `project.pdf`, **Final Project**, pp. 1–2 — direct course requirements, deadline, PDF/report contents, slides/presentation, ZIP/data-size rule.
- `INTERVIEW_DECISIONS.md`, **WearSense — Interview Decisions and Implementation Contract**, November 20, 2026 — all **29 confirmed** methodological decisions, exact roster, data audit caveats, model settings, and unresolved instructor issues.
- `PROJECT_DESCRIPTION.md`, November 19, 2026 — original project framing, scope, team handoff, risks, and source precedence; superseded where later decisions specify details.
- `BIOSTAT 664 WearSense Final Project Proposal.md`, November 10, 2026 — intended dataset, research objectives, models, original 12-class scope, public-health motivation, and team commitments; not proof of official acceptance.
- `Syllabus - BIOSTAT 664 (Artificial Intelligence in the Health Sciences).md` — uploaded **Course Success Guide** summarizing academic-integrity policy; not a stand-alone verified official syllabus.
- PAMAP2 dataset `readme.pdf` and related source documentation — 54-column format, 100-Hz nominal IMUs, column mapping, activity IDs, original NaN convention.
- Earlier exploratory audit CSV/scripts — **diagnostic estimates**, not final preprocessing output, model fits, measured F1, or measured computational cost.

**Status at specification creation:** All 29 team decisions are specified; empirical preflight feasibility, working training dependencies, completed models, final results, instructor interpretability approval, and AI-use clearance have **not** been asserted. This file is the authoritative implementation reference **subject to documented instructor overrides and pre-training feasibility gates**. Do not create a separate plan or change the experimental protocol without documenting the decision.
