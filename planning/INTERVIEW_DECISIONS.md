# WearSense — Interview Decisions and Implementation Contract

**Course:** BIOSTAT 664: Artificial Intelligence in the Health Sciences (Fall 2026)  
**Project:** WearSense: Cross-Subject Human Activity Recognition Using Deep Learning  
**Document:** `INTERVIEW_DECISIONS.md`  
**Consolidated:** November 20, 2026  
**Decision state:** 29 interview decisions confirmed by the project owner; preprocessing feasibility and instructor-facing questions remain open.  
**Purpose:** A testable, versionable **pre-experiment protocol** for a two-person comparison of a random forest (RF), one-dimensional convolutional neural network (1D CNN), and long short-term memory network (LSTM) on PAMAP2. **This is not an execution report: no completed training, final preprocessed window counts, or predictive results are asserted.**

> **Research question.** How do a compact 1D CNN and LSTM compare for classifying physical activities in **previously unseen PAMAP2 participants**, and does either outperform a random forest baseline? Secondary questions concern variation across participants and activities, error patterns, interpretability, and computational cost. This is an **offline methodological study**, not a clinical or real-time wearable system.

## 0. Status, authority, and interpretation

- **[CONFIRMED]** means the project owner explicitly agreed to the methodological choice during the WearSense grilling interview. Decisions govern the team's primary experiment, subject to the specified quality gates and any newer instructor directions.
- **[COURSE]** means a requirement explicitly documented in `project.pdf`, the two-page BIOSTAT 664 final-project handout.
- **[PROPOSAL]** means a commitment described in `BIOSTAT 664 WearSense Final Project Proposal.md` (dated November 10, 2026). That proposal initially described **12** protocol activities; the later **11-class** interview decision supersedes that planned scope for this experiment. The change should be explained in the report.
- **[IMPLEMENTATION CONVENTION / VERIFY]** identifies a necessary coding detail that is either not separately approved or requires checking against the raw recordings; do not quietly present it as an instructor requirement.
- **[OPEN / TO CONFIRM WITH INSTRUCTOR]** means a policy or requirement cannot be established from the inspected materials.

**Authority order:** newer direct instructor instructions > `project.pdf` for course requirements > the team's agreed, documented experimental protocol for methodological decisions > earlier proposal/planning document. The uploaded course success guide summarizes syllabus/AI rules but is not itself an independently verified copy of the original syllabus. No later instructor email, Canvas announcement, scoring rubric, or proposal-approval correspondence has been verified.

**Course deadline [COURSE]:** Friday, **December 11, 2026, at 3:30 p.m. Eastern Time**, submitted via Canvas; in-class presentations occur December 11.

## 1. The 29-decision register

Each numbered decision is a **confirmed design choice**, not evidence of execution. For D01–D12, related early interview commitments have been organized into individually traceable implementation decisions; D13–D29 retain the later interview's explicit decision numbering.

| ID | Confirmed decision | Binding implementation consequence |
|---|---|---|
| **D01** | **Eleven target activities.** Exclude rope jumping (`24`), transition/other (`0`), and optional activities from the primary analysis. | Fixed original activity IDs: `1, 2, 3, 4, 5, 6, 7, 12, 13, 16, 17`; model outputs `K=11` logits. |
| **D02** | **Primary participant cohort: 101–108.** Exclude 109 because its protocol coverage is insufficient for the selected activities. | Eight distinct held-out test participants; confirm per-class usable-window counts after actual preprocessing. Do not silently alter the cohort. |
| **D03** | **Eighteen sensor channels**, six from each hand/wrist, chest, and ankle IMU. | Three ±16g accelerometer axes and three gyroscope axes per body location; exclude heart rate, second accelerometer, magnetometer, temperature, and orientation. |
| **D04** | **Eight outer leave-one-subject-out (LOSO) folds.** | Every included subject is held out for testing exactly once. No random window-level split. |
| **D05** | **Within each fold: six training subjects, one validation subject, one test subject.** | Validation is subject-independent and used for selection only; training, validation, and test sets are disjoint by participant. |
| **D06** | **Fixed, coverage-aware validation assignments.** | Use the eight-fold roster in §3, with deterministic reassignment only under D26. |
| **D07** | **Primary endpoint: pooled out-of-fold macro-F1**, over all 11 classes. | Concatenate the eight held-out participants' predictions **within each model**, compute class F1, then average across the fixed 11-class set. |
| **D08** | **Secondary participant-aware and activity-aware reporting.** | Compute held-out-subject macro-F1 over classes present in that participant's ground truth, plus accuracy, per-class precision/recall/F1/support, and confusion matrices. Report class support. |
| **D09** | **Class-weighted learning for all three models**, weights based only on six training participants per fold. | CNN/LSTM: weighted cross-entropy using `w_c = N_train/(11*n_c)`; RF: `class_weight='balanced'`. All 11 training classes must exist. |
| **D10** | **Validation macro-F1 determines configurations and NN checkpoints.** | Select models using validation data only. For tied best NN epochs, keep the **earliest** epoch. No test-derived selection. |
| **D11** | **NN training cap of 60 epochs and early-stopping patience 10.** | Stop after 10 successive epochs without validation macro-F1 improvement, or at 60; restore best checkpoint. |
| **D12** | **Three predefined configurations per model, using the same folds and data.** | Planned fit budget: `8 folds × 3 models × 3 configs = 72 fits` (24 RF, 24 CNN, 24 LSTM). One random seed; no additional exploratory fits in the *primary* comparison. |
| **D13** | **RF receives 72 engineered features; CNN/LSTM receive sequences.** | For each of 18 channels calculate mean, standard deviation, minimum, maximum (`18 × 4 = 72`); NN receives the original cleaned, normalized `200 × 18` sequence. |
| **D14** | **RF configurations vary only `max_depth`: 10, 20, or `None`.** | Fix `n_estimators=200`, `min_samples_leaf=2`, `max_features='sqrt'`, `bootstrap=True`, `class_weight='balanced'`, `random_state=42`. |
| **D15** | **Two-block 1D CNN; width choices 32/64, 64/128, 128/256.** | Each block: convolution (`kernel=5`, `stride=1`, `padding=2`), batch normalization, ReLU, max-pool (`2`). Then global-average-pool, dropout `0.3`, 11-logit linear layer. |
| **D16** | **Single-layer, unidirectional LSTM; hidden sizes 32, 64, 128.** | `input_size=18`, `num_layers=1`, `batch_first=True`; use final hidden state, **separate** dropout `0.3`, 11-logit linear layer. |
| **D17** | **Same NN optimization settings.** | `Adam(lr=0.001, weight_decay=0.0001)`, batch size 64, global gradient-norm clipping at `1.0`, class-weighted cross-entropy, no learning-rate scheduler. |
| **D18** | **Fold-specific, training-only per-channel z-score normalization** shared by all models. | Fit 18 means and 18 standard deviations on training windows only; apply unchanged to train/validation/test. RF's 72 features come from normalized windows. Guard against zero variance. |
| **D19** | **One fixed seed, 42, for primary runs.** | Seed Python, NumPy, PyTorch, RF, and DataLoader shuffle generator; use supported deterministic settings and record their limitations, library versions, and hardware. |
| **D20** | **Mandatory preprocessing quality gate** before any model training. | Enforce shape, label, continuity, missingness, interpolation, finite-values, train/validation class coverage, and participant-disjointness checks; save detailed audit by subject/activity/rejection reason. |
| **D21** | **Seven evaluation outputs plus activity-pair error analysis.** | Produce pooled scores, subject scores, class metrics, raw and normalized confusion matrices, saved OOF predictions, configuration-selection tables, and NN loss/F1 learning curves. Analyze each model's three most confused activity pairs. |
| **D22** | **Descriptive, participant-aware model comparison.** | Rank by pooled macro-F1; show absolute score differences and paired held-out-subject comparisons; no unsupported claims of statistical significance or universal model superiority. |
| **D23** | **RF sensor-channel permutation importance is the required core interpretability method.** | For each selected RF/fold, jointly permute the four features of one channel on held-out test windows, **five repeats per channel**, measure participant macro-F1 decrease, summarize 18 channels by hand/chest/ankle. Neural attribution/ablation optional pending instructor clarification. |
| **D24** | **Four-section final report, 10-minute presentation, reproducibility ZIP, and computational comparisons.** | Report: Introduction; Methods; Results; Conclusion and Summary. Slides mirror this structure with roughly equal presenter speaking time. Include training time and model size in secondary results. |
| **D25** | **Freeze precise windowing/interpolation rules, conditional on actual-data verification.** | Nominal 100 Hz; 200 consecutive samples/window; 0% overlap; no boundary crossing; reject adjacent timestamp gap `>0.02 s`; ≤5 consecutive missing samples/channel; ≤1% missing sensor cells (≤36/3600); within-window linear interpolation only; no edge extrapolation; final values finite. |
| **D26** | **Deterministic validation assignment contingency.** | Preserve all eight test subjects. If a scheduled validation subject lacks a class after cleaning, choose a non-test participant with all 11 classes and valid six-subject training coverage; maximize its minimum per-class eligible-window count; tie-break by lowest subject ID. If impossible, stop and revise before training. |
| **D27** | **No post-selection retraining.** | Test the RF selected and fitted on six training subjects, or the best CNN/LSTM checkpoint from those six. Never refit on training+validation. |
| **D28** | **Specified computational-efficiency measurements.** | Log wall time for all 72 fits; sum three-config search costs; five-repeat CPU inference timing after warm-up (batches up to 64; include RF feature extraction); serialized model MB; NN parameter counts/RF tree and node counts; hardware/software details. |
| **D29** | **Freeze experimental protocol before test evaluation.** | After preprocessing passes, version frozen configs/splits/metrics; forbid test-driven changes; document genuine bugs and rerun **all affected experiments consistently**; exact validation-score ties prefer simpler RF/CNN/LSTM configuration. |

### Material departures from the earlier proposal

1. **12 → 11 activities:** the November 10 proposal included rope jumping; D01 excludes it because preliminary audits found inadequate usable coverage. This is a deliberate, pre-modeling revision, not selection by observed model performance.
2. **Provisional → specific:** the proposal left window length, overlap, interpolation limits, model widths, hyperparameter grids, selection rules, and run budget partly open. The interview now defines them explicitly.
3. **Core vs optional:** the original proposal discussed full-sensor versus wrist-only ablation and Integrated Gradients. The core experiment is the full-sensor three-model comparison; those extensions are **not** required unless instructor guidance changes the interpretation requirement.
4. **The comparison is between modeling pipelines**, not a clean isolated causal comparison of neural architectures: the RF uses 72 engineered statistics, while CNN/LSTM learn directly from sequences.

## 2. Data schema, labels, and signal contract

### Dataset inputs

- Source: **PAMAP2 Physical Activity Monitoring** (UCI repository), original **Protocol** files `subject101.dat` through `subject108.dat`. Keep raw files unchanged; record repository URL, version if identifiable, acquisition date, and data checksums when feasible.
- The source readme describes each `.dat` row as **54 columns**, including timestamp in seconds (column 1), activity ID (column 2), heart rate (column 3), then 17 IMU fields each for hand, chest, and ankle. Sample rate is approximately 100 Hz; do **not** infer that every timestamp increment equals exactly 0.01 s.
- Use only the **±16g accelerometer** (`m/s²`) and **gyroscope** (`rad/s`) from each IMU, retaining a stable channel order. The original readme describes orientation fields as invalid.

**Candidate raw channel mapping** from PAMAP2 readme and the existing audit script (`audit_missing_runs.py`); cross-check against a parsed test row before training:

| IMU | ±16g accelerometer (1-based raw columns) | Gyroscope (1-based raw columns) | Corresponding zero-based indices |
|---|---|---|---|
| Hand/wrist | 5–7 | 11–13 | `[4,5,6,10,11,12]` |
| Chest | 22–24 | 28–30 | `[21,22,23,27,28,29]` |
| Ankle | 39–41 | 45–47 | `[38,39,40,44,45,46]` |

**Primary activity labels (original PAMAP2 IDs):**

| Original ID | Activity | Original ID | Activity |
|---|---|---|---|
| 1 | Lying | 2 | Sitting |
| 3 | Standing | 4 | Walking |
| 5 | Running | 6 | Cycling |
| 7 | Nordic walking | 12 | Ascending stairs |
| 13 | Descending stairs | 16 | Vacuum cleaning |
| 17 | Ironing | — | — |

Store an explicit deterministic encoding from those 11 original IDs to contiguous neural-network class IDs `0..10`. Preserve the **original** activity ID in metadata and all human-readable reports. No participant ID, test fold identity, timestamp, activity label, or other target-derived metadata may be used as a predictive model feature.

### Canonical per-window record

Each eligible window should carry at least:

- A stable `window_id`, `subject_id`, source filename, contiguous-segment ID, start/end source-row indices (end exclusive), timestamps, original activity ID, encoded activity ID, and 18-channel sequence `float32[200,18]`.
- Missingness and interpolation diagnostics: originally missing cell count/fraction, maximum missing run, endpoint missingness, timestamp-gap flag, eligibility decision, and rejection reason(s).
- The final 18 channels in one **documented fixed order** and the same 200 source time steps across the three model inputs.

For every folded evaluation, preserve `window_id` and split membership for traceability, not as predictor variables.

## 3. Subject-independent evaluation design

### Primary LOSO roster [CONFIRMED, subject to D26 quality gate]

| Fold | Test subject | Validation subject | Training subjects (six) |
|---:|---:|---:|---|
| 1 | 101 | 105 | 102, 103, 104, 106, 107, 108 |
| 2 | 102 | 106 | 101, 103, 104, 105, 107, 108 |
| 3 | 103 | 108 | 101, 102, 104, 105, 106, 107 |
| 4 | 104 | 101 | 102, 103, 105, 106, 107, 108 |
| 5 | 105 | 108 | 101, 102, 103, 104, 106, 107 |
| 6 | 106 | 105 | 101, 102, 103, 104, 107, 108 |
| 7 | 107 | 101 | 102, 103, 104, 105, 106, 108 |
| 8 | 108 | 106 | 101, 102, 103, 104, 105, 107 |

**Preflight split assertions:** eight folds; each `test_subject` appears once; each row has exactly eight distinct subjects; training six, validation one, test one; train∩validation=train∩test=validation∩test=∅; all three models use the same **final saved** fold roster and window IDs. Training and validation each retain all 11 classes. A test participant need **not** exhibit all 11 activities; this reflects actual study coverage.

**D26 replacement algorithm (before fitting models):** If a scheduled validation subject lacks any of the 11 classes after final cleaning, evaluate candidates among the seven non-test subjects. Keep only candidates with all 11 classes who also leave all 11 classes in the other six training subjects. Select the candidate maximizing `min(number of eligible windows for each of 11 activities)`; break ties by ascending numeric subject ID. Record `original_validation_subject`, `replacement_subject`, coverage evidence, and reason. If none qualifies, **stop and explicitly revise the protocol**, including the selection and metric implications, before model evaluation. Never use validation/test model scores for this decision.

### Metric definitions

**Primary:** For each *model family*, concatenate its selected-model out-of-fold `y_true` and `y_pred` over all eight test subjects. Compute per-class F1 for the fixed ordered set of 11 labels and take their unweighted arithmetic mean:

\[
F_{1,\mathrm{macro,pooled}}=\frac{1}{11}\sum_{c=1}^{11}\frac{2P_cR_c}{P_c+R_c}.
\]

Use a clearly documented zero-division policy (e.g., `zero_division=0` in scikit-learn), and preserve support values. This is **not** the average of eight subject-level macro-F1 scores.

**Secondary per subject:** calculate F1 and average only over class IDs that appear in that subject's **ground-truth** windows; report exactly which and how many classes are present. Predicting a class absent from the subject's truth is still an error on the true class's recall and must not be erased or relabeled. Also report per-subject accuracy, per-class precision/recall/F1/support, pooled accuracy, raw confusion matrices and row-normalized confusion matrices (denominators documented). The 11-class per-subject metric should not quietly substitute for the supported-class definition.

**Comparison:** rank RF/CNN/LSTM by their primary pooled macro-F1; report score differences and per-subject paired wins/losses/ties. Summarize the three most frequent **off-diagonal** activity-pair confusions for each model, with counts and adequate support context. Distinguish asymmetric directed confusions from an unordered pair if aggregating both directions. No default window-level p-values or claims of significant/universal superiority. Windows are clustered within only eight independent participants.

## 4. Preprocessing specification and acceptance gate

### Deterministic source-to-window procedure [D20 + D25]

1. Load and validate recording schema and 18 exact columns. Restrict to subjects 101–108 and 11 predefined activity IDs. Keep excluded/transition rows as **segment boundaries**, not bridges between disjoint activity runs.
2. Partition each subject recording into contiguous runs **without crossing** participant, file, activity-label changes, or unacceptable timestamp discontinuities. Adjacent time increments must be positive and no greater than **0.02 s**; avoid false rejection from floating-point roundoff by using a documented small tolerance. Confirm threshold feasibility against empirical timestamp distributions **before training**.
3. Create chronological **nonoverlapping blocks of exactly 200 consecutive source samples**, starting at the beginning of each qualifying run. Discard fewer-than-200-sample tails rather than joining activities or using padding. Each block represents approximately two seconds at nominal 100 Hz, not guaranteed exactly two elapsed seconds.
4. Calculate missing/nonfinite status on each raw `200 × 18` selected-sensor block **before** filling. Reject if any channel has more than **five consecutive missing samples**, if more than **36 of 3,600** values are missing (more than 1%), or if the first/last sample of any channel is missing. Reject otherwise unrepairable or nonfinite blocks.
5. For eligible blocks, fill internal missing runs with **linear interpolation along time within that block and channel only**. Do not interpolate over activity boundaries, between windows or subjects, or extrapolate at window edges. Use the recorded timestamp coordinate consistently if time spacing is not perfectly uniform; document the exact interpolation implementation.
6. Assert every resulting block has shape `(200,18)`, exactly one allowed label, finite data, and valid source provenance. Preserve original and cleaned window identifiers and the complete audit trail.
7. Compute retained/rejected counts by subject, class, recording, and specific rejection reason. Check all planned fold train and validation class coverage; apply D26 only if required. **Training is forbidden before this gate passes.**

**Clarification:** The stated thresholds are confirmed *methodological choices*, but the `0.02 s` continuity threshold is **conditional on observed data feasibility**. If it fails unexpectedly, examine and document the cause and propose a revised protocol **before testing**; do not silently loosen it to rescue model performance.

### Audit evidence — preliminary, not final model data

The existing exploratory PAMAP2 audit files provide diagnostics, **not proof of actual imputation**:

- For subjects **101–108**, previous screening counted **9,627 candidate windows**, of which **5,796** were strictly complete. Under a trial ≤5-consecutive-gap/≤1%-missing/edge-valid diagnostic, **8,506** were *potentially recoverable*; this includes rope-jumping windows and does **not** establish eligibility under the now-frozen timestamp rule.
- Removing the **213** rope-jumping candidate windows from that exploratory tally leaves **9,414 candidate 11-class windows**; the corresponding trial estimate is **8,437 potentially recoverable** before the final timestamp checks and actual interpolation. **Do not report 8,437 as a measured final retained-window count.**
- Class-specific missingness is uneven; walking, running, and Nordic walking lose substantial coverage under strict complete-case filtering. This supports auditing the interpolation strategy before modeling, but does **not** establish that interpolation preserves genuine movement features.
- Some participants do not perform every class (for example, participant 103 lacks some locomotor activities and 104 lacks running), so absent classes on **test** subjects are not grounds to drop test folds.

**Required acceptance assertions:** raw-to-clean source reconciliation; time monotonicity; label purity; exact `200×18` shape; missing-run ≤5; missing count ≤36; no edge extrapolation; no NaN/Inf; class support in every train and validation split; participant disjointness; one test fold per subject; saved audit with counts and representative before/after waveforms. Any failed check blocks training until explained and resolved.

### Fold-specific scaling [D18]

After qualifying windows and assigning participants, for each fold fit **18** channel-wise means and standard deviations from **training-window samples only** (across the time and window dimensions). For channel `c`:

\[
z_{t,c}=(x_{t,c}-\mu^{\mathrm{train}}_c)/\sigma^{\mathrm{train}}_c.
\]

Apply the same per-fold means and scales to training, validation, and test windows. If a training channel has zero or numerically negligible variance, use a documented stable fallback (e.g., divisor 1 for that channel) and log it. Save all 18 means and effective standard deviations for every fold; validation/test distributions must **never** be used to update them.

**Implementation convention to verify:** fix data type (`float32` for neural inputs), zero-variance epsilon, and whether `std`/RF feature statistics use population (`ddof=0`) or sample (`ddof=1`) definitions; use the same rule on every fold. These mathematical conventions were **not** separately selected in the interview.

## 5. Model implementations and selection

### Shared contracts

| Model | Per-example input | Batch interface | Output |
|---|---|---|---|
| RF | 72 statistics from normalized sequence | `[B,72]` | 11-class IDs; optionally class probabilities |
| CNN | Normalized motion sequence | `[B,18,200]` | `[B,11]` raw logits |
| LSTM | Same normalized motion sequence, time-major within example | `[B,200,18]` with `batch_first=True` | `[B,11]` raw logits |

Use one fixed label mapping, window ID list, participant splits, and class-support accounting across all models. CNN/LSTM use **raw logits**, not softmaxed inputs to `CrossEntropyLoss`.

### RF: 72 statistics and depth search [D13–D14]

For each of 18 standardized channels in fixed order, compute **mean, standard deviation, minimum, maximum** from its 200 samples. Preserve a feature-name map such as `hand_acc_x_mean` through `ankle_gyro_z_max` and retain mapping from each sensor channel to its **four** feature columns for interpretation.

| RF configuration | `max_depth` | All shared parameters |
|---|---|---|
| RF-1 | `10` | `n_estimators=200`, `min_samples_leaf=2`, `max_features='sqrt'`, `class_weight='balanced'`, `bootstrap=True`, `random_state=42` |
| RF-2 | `20` | Same |
| RF-3 | `None` | Same |

Select highest validation macro-F1. On an **exact** tie, prefer RF-1, then RF-2, then RF-3. Test the chosen **already-fitted** forest, with no seven-subject retraining.

### CNN: two convolution blocks and width search [D15]

`input [B,18,200] → Conv1d(18,f1,k=5,p=2,s=1) → BatchNorm1d → ReLU → MaxPool1d(2) → Conv1d(f1,f2,k=5,p=2,s=1) → BatchNorm1d → ReLU → MaxPool1d(2) → AdaptiveAvgPool1d(1) → flatten → Dropout(0.3) → Linear(f2,11)`.

| Configuration | `f1` | `f2` | Tensor after first pool | Tensor after second pool |
|---|---:|---:|---|---|
| CNN-1 | 32 | 64 | `[B,32,100]` | `[B,64,50]` |
| CNN-2 | 64 | 128 | `[B,64,100]` | `[B,128,50]` |
| CNN-3 | 128 | 256 | `[B,128,100]` | `[B,256,50]` |

The exact tie preference is CNN-1 → CNN-2 → CNN-3. Use the best validation-epoch checkpoint on the held-out test subject.

### LSTM: single layer and hidden-size search [D16]

`input [B,200,18] → nn.LSTM(input_size=18,hidden_size=h,num_layers=1,batch_first=True,bidirectional=False) → final hidden state [B,h] → nn.Dropout(0.3) → Linear(h,11)`.

| Configuration | Hidden size `h` | Direction/layers | Final-state dropout |
|---|---:|---|---|
| LSTM-1 | 32 | Unidirectional / 1 | 0.3 |
| LSTM-2 | 64 | Unidirectional / 1 | 0.3 |
| LSTM-3 | 128 | Unidirectional / 1 | 0.3 |

**PyTorch safeguard:** `dropout=` inside `nn.LSTM` is ineffective for a single recurrent layer; apply explicit `nn.Dropout(0.3)` to its final hidden representation. Exact tie preference: LSTM-1 → LSTM-2 → LSTM-3.

### NN training loop [D09–D12, D17, D19, D27]

- At the start of **each** configuration/fold, explicitly establish the seed-42 setup and log device, deterministic-algorithm settings, DataLoader generator state/seed convention, and selected configuration. Do not let model order accidentally define undocumented random initialization.
- Determine `n_c` and `N_train` on that fold's **training** windows only; set weighted `torch.nn.CrossEntropyLoss` with `w_c = N_train/(11*n_c)`. Validation metric is **unweighted macro-F1** (selection target). If `n_c=0`, fail the quality gate rather than divide by zero.
- Optimizer: **`torch.optim.Adam`**, **not AdamW**, learning rate `1e-3`, `weight_decay=1e-4`; batch size 64; no learning-rate scheduler.
- On each minibatch: set train mode, forward, weighted loss, backward, `torch.nn.utils.clip_grad_norm_(parameters, max_norm=1.0)`, optimizer step. During validation: `eval()` plus `torch.no_grad()`; use every held-out validation window, without gradient updates.
- For each epoch save training loss, validation loss, and validation macro-F1. If F1 strictly improves, save checkpoint and reset patience; if equal or worse, increment no-improvement counter. Choose **earliest epoch** for exact tied F1. Stop at patience 10 or epoch 60 and restore the best checkpoint.
- Among the three configurations, choose highest **best-epoch validation macro-F1**; on an exact tie choose the smaller configuration. Evaluate **once per selected model/fold** on its held-out test subject; no post-selection train+validation refit.
- Save the three validation scores, selected configuration, checkpoint epoch, early-stop reason, random seed, class weights, and training/validation curves. No test performance feedback may affect any of these choices.

**Feasibility caveat:** A single, validation-covered participant does not eliminate variance or distribution shift. One random seed does not establish stability over random initializations. Do not claim eight LOSO folds are eight independent hyperparameter experiments; the training cohorts overlap heavily.

## 6. Outputs, analyses, and performance interpretation

### Seven required evaluation outputs [D21]

1. **Pooled held-out macro-F1** for RF, CNN, LSTM, with pooled accuracy as secondary context.
2. **Per-participant** macro-F1 (supported ground-truth classes) and accuracy; paired model score differences across eight participants.
3. **Per-class** precision, recall, F1, and support for each model.
4. **Raw and row-normalized confusion matrices** for each model, with class names and support displayed.
5. **Machine-readable out-of-fold predictions** tied to `window_id`, participant, fold, actual/predicted class, selected configuration, model, and optionally class scores.
6. **Validation-selection records** for all three configurations within each of eight folds, including tied-score outcomes and selection reason.
7. **CNN/LSTM training diagnostics**: training and validation loss curves, plus validation macro-F1 by epoch, with accurately named folds/configurations.

**Targeted error analysis:** for each model, identify the three highest-count off-diagonal activity confusion pairs from pooled OOF results; include relevant directionality and class supports, with tentative physiological/sensor explanations labeled as **hypotheses**, not proven causes.

### Interpretation and comparison [D22–D23]

- The **highest pooled 11-class macro-F1** model is the *best observed performer under this fixed protocol*, not necessarily the universally superior architecture.
- Report absolute score gaps, eight paired participant scores and wins/losses, under-supported classes, and the possibility that class-distribution differences affect pooled and per-subject summaries. Avoid significance claims based on treating thousands of correlated windows as independent people.
- For each of eight **selected RF models**, on the respective held-out subject's **normalized** windows and RF features, jointly permute the four features for a chosen sensor channel using **one shared row permutation per repeat**. Compute the drop in **that subject's supported-class macro-F1** relative to its unpermuted score, repeat **five times**, and record individual scores, average, and variation. Repeat for all **18 sensor channels**. Summarize channels and hand/chest/ankle location groups across subjects with clear aggregation definitions.
- **Do not** use held-out permutation-importance outcomes to prune sensors, reselect hyperparameters, choose a new model, or revise primary evaluation. Interpret importance as **model reliance under perturbation**, not a causal sensor effect. Correlated signals/features can obscure each other's apparent importance.
- **Optional after core study:** Integrated Gradients for neural predictions (with justified baseline) and retrained full-sensor versus wrist-only sensor ablation, unless instructor requires neural-specific interpretation.

### Computational-efficiency report [D24 + D28]

| Quantity | Measurement and context |
|---|---|
| Fit wall time | Time all **72 fits**; for NN include epoch validation and checkpointing. Store per-fold/per-config values. |
| Tuning cost | Sum durations of **three configurations per fold** (RF / CNN / LSTM separately); report time by held-out participant and aggregate with explicit units. |
| Inference latency | Evaluate **selected models** on CPU with batches up to 64; warm up, then time **five repetitions**, median milliseconds per window, with number of measured windows. Include RF **72-feature extraction**; exclude shared prior cleaning/windowing/normalization. |
| Model size | Record serialized model artifact size in **MB**, including any required model weights/forest structure; record serialization format. |
| Architecture complexity | NN trainable parameter counts; RF number of trees and total/per-tree node counts. |
| Context | CPU model, GPU model (if any), training device, inference device, Python/PyTorch/scikit-learn versions, thread settings when controlled. |

Training runtime on potentially different hardware is a practical **workflow** measure, not a fair isolated hardware-normalized algorithm ranking. CPU batch inference does not prove wearable-device deployment speed. The chosen inference batch rule and warm-up timing implementation should be explicitly recorded.

## 7. Protocol freeze, reproducibility, and acceptance tests [D19–D20, D26–D29]

### Before the first primary fit — mandatory exit criteria

- [ ] Verify public data provenance, file inventory, original readme column indexing and activity mapping; raw files remain unchanged.
- [ ] Run the actual interpolation/window pipeline and save **final** retained/rejected counts by class and subject; no NaN/Inf or label/temporal boundary violations.
- [ ] Confirm or transparently amend the `0.02 s` timestamp tolerance based on data inspection, **before any held-out model evaluation**.
- [ ] Check all eight LOSO assignments, six/train one/validation one/test, strict subject disjointness, 11 train classes, and 11 validation classes; apply documented D26 replacement only if necessary.
- [ ] Confirm tensor shape contracts, label encoding, RF feature count/names, and channel order; test a CNN/LSTM forward/backward minibatch with finite weighted loss.
- [ ] Fix validation scoring (`zero_division`, fixed label order, supported-class rule), complete configuration grid, seed behavior, and fold-specific scaling procedure.
- [ ] Version and save the **frozen experiment configuration**, preprocessing audit, split roster, dependency versions, and code commit/hash, plus reasons for any earlier deviations from the proposal.

### Frozen execution sequence

`raw files → schema/coverage/timestamp audit → predefined eligible segments → eligible nonoverlapping windows + bounded local interpolation → quality gate → finalized/frozen participant splits → fit fold-specific 18-channel z-scores on training only → model-specific input generation → three RF/CNN/LSTM configurations per fold → validation-only selection → selected-model held-out predictions → pooled evaluation → RF interpretation + computational timing → report/slides/submission`.

**No test-driven changes.** Once the protocol is frozen, never revise feature selection, imputation, model hyperparameters, learning rates, epochs, class definitions, participant exclusions, or evaluation metrics in reaction to held-out test performance. When a **genuine code or data-processing bug** is found, document the defect and fix, declare which outputs are affected, rerun **all affected folds/configurations consistently**, retain correction/provenance records, and distinguish the corrected run from the original. Exploratory sensitivity experiments, if any, are labeled *post hoc* and cannot replace primary results.

### Reproducibility artifacts (machine-readable preferred)

Suggested relative locations (filenames are implementation suggestions, not existing files or course requirements):

```text
configs/
  protocol_frozen.yaml                  # classes, channels, thresholds, models, seed
  loso_folds.csv                        # final train/validation/test roster
results/
  data_audit/                           # file manifest, quality counts, rejection reasons
  preprocessing/                        # window provenance, selected column mapping
  normalization/                        # 18 means/scales per outer fold
  training_runs.csv                     # all 72 fits, settings, losses, runtime, status
  selection.csv                         # every fold/config validation score and winner
  oof_predictions.csv                   # model/fold/subject/window/labels/predictions
  metrics/                               # pooled, per-subject, per-class scores
  plots/                                 # loss/F1 curves, confusion matrices, importance
  interpretability/                     # 5-repeat, 18-channel RF importance per fold
  efficiency/                           # fit runtime, latency, model size, hardware
  experiment_log.md                     # decisions, deviations, bugs, reruns
models/                                  # selected RF and NN checkpoints, if feasible
README.md                                # environment, inputs, commands, output inventory
requirements.txt or environment.yml     # pinned/recorded dependencies
AI_USE_LOG.md                            # AI assistance and subsequent verification
INTERVIEW_DECISIONS.md                   # this governing decisions record
```

A reproducibility README should list exact setup commands, required Python version, data acquisition/placement, execution order, run environment, expected file schema, and commands to rebuild evaluation tables/plots. Keep predictions/results independent of presentation spreadsheets; recompute metrics from saved predictions and cross-check reported values.

**Reproducibility boundary:** deterministic algorithms may depend on hardware and backend support. State whether CUDA/cuDNN and deterministic-mode settings were active, along with limitations. Preserve code/seed/splits to allow scientific re-execution; do not guarantee cross-hardware bitwise identity.

## 8. Course report, presentation, packaging, and team coordination

### Course-facing required components [COURSE]

**Final PDF report:** publication-ready, for a general scientific audience; include exactly the required conceptual sections **Introduction**, **Methods**, **Results**, and **Conclusion and Summary** (subsections allowed). Cover research question, data acquisition/preprocessing and participant splits, deep-learning and baseline architectures, hyperparameter/training choices, report-ready performance comparisons, **training/validation loss curves**, **model interpretability analysis**, main findings, limitations, and biological/public-health relevance. Do not dump raw training logs or partial unformatted data displays.

**Presentation:** **10 minutes**, on December 11, structured in the same four broad sections. Prioritize readable architecture diagrams, performance curves/tables, interpretability visuals, and explicit reasons for model choices. Both members should speak for approximately equal durations and prepare for questions about split validity, model interpretation, and health relevance. **8–10 slides** is the team's *recommendation*, not an official slide-count requirement.

**Canvas package:** final report **PDF**, slides, optional supplementary PDF, and a **compressed ZIP of code and data used**. Per `project.pdf`, **exclude data files larger than 1 GB from the ZIP** and include a link to an external repository/location for them in the report. Validate package contents, setup instructions, and file sizes before upload. The handout does not mandate particular filenames; suggested deliverable names are `WearSense_Report.pdf`, `WearSense_Presentation.pptx` (or another supported slides format), and `WearSense_Code_and_Data.zip`.

**Proposed collaboration from the team's November 10 proposal:** one member leads data engineering and CNN; the other leads LSTM and evaluation; RF, design, interpretation, and final communications are shared. Both should be able to explain the split, leakage controls, all models, and key figures. The *exact allocation of upcoming coding tasks* is a team management matter, not an additional methodological decision.

### Reporting limitations (explicitly include)

1. Only **eight independent test participants**; many windows do not confer person-level independence.
2. Controlled laboratory activity benchmark, not a patient cohort or free-living deployment study.
3. Unequal subject/activity coverage and possible bias introduced by exclusion of rope jumping, participant 109, and missing-data filtering.
4. Interpolation may smooth or distort short movement events; a feasibility audit does not prove signal fidelity.
5. One seed, a single validation subject in each outer fold, and a small predefined hyperparameter grid limit claims of training robustness.
6. The RF has engineered summary features while CNN/LSTM receive sequences; observed gaps cannot be attributed solely to architecture.
7. Sensor correlation limits interpretability; RF permutation importance does not establish causation, and neural-specific attribution is optional/pending instructor guidance.
8. Hardware-dependent computational measurements and offline batch inference do not imply real-time usability.

## 9. Remaining items to confirm or verify

### TO CONFIRM WITH INSTRUCTOR — course or policy questions

1. **Neural-specific model interpretability:** Does the required interpretability analysis in `project.pdf` accept **RF permutation importance plus CNN/LSTM error analyses**, or must the team also explain a deep-learning model directly (e.g., Integrated Gradients)? Do not silently interpret the handout as answering this.
2. **Proposal changes and approval conditions:** Was the November 10 proposal formally approved, and does changing the primary task from **12 to 11 activities** or dropping the optional sensor ablation require notice/approval? The inspected proposal contains no signed approval message or approval conditions.
3. **AI-use permission/annotation:** Confirm what forms of generative-AI assistance may appear in submitted code, analysis, report, and slides; whether/how to cite them; and the required level/location of AI-use annotation. The uploaded course guide calls for an explanation of AI use, but does not settle every final-project use case. Maintain an **AI-use log** and independently verify all AI-assisted material.
4. **Updated course directions:** Check Canvas/instructor messages for any newer grading rubric, submission format detail, presentation amendment, or additional project requirement. No such update was accessible during this consolidation.

### VERIFY WITH DATA / IMPLEMENTATION — not instructor-policy gaps

- Verify `0.02 s` adjacent-timestamp threshold against actual recordings, including precision/tolerance and no nonmonotonic timestamps; **rerun actual window extraction** before declaring final class support.
- Recompute final retention totals **after** exclusion of rope jumping, time-gap checks, and real interpolation. Make representative signal plots before/after filling, especially for high-missingness locomotor classes.
- Confirm all scheduled validation participants really have 11 usable classes and all corresponding six-subject training groups do too; apply D26 deterministically when necessary.
- Verify raw channel positions, sensor units, label IDs, 54-field source schema, normalization variance handling, and the exact choice of standard-deviation convention (`ddof`). Record consistently.
- Verify saved label mapping, zero-division behavior, per-subject macro-F1 support definition, confusion-pair aggregation, feature-permutation implementation, stable `window_id`, and fit/metric provenance.
- Perform an end-to-end smoke test and realistic runtime/storage estimate on the intended hardware before the full **72-fit** study. If resources fail, preserve the core protocol or formally document a pre-test revision; **do not claim experiments are complete** because a script runs.
- Ensure the code ZIP and report include legal, verifiable dataset acquisition instructions and do not inadvertently package oversized source files.

### Optional, not part of the frozen primary study

Wrist-only sensor ablation; Integrated Gradients; more class sets; alternative window lengths/overlaps; more seeds; greater tuning budget; CNN/LSTM architecture families; advanced spectral RF features; deployment, dashboards, and clinical validation. Any such work must be distinguished from the predefined primary analysis and cannot be used to retroactively select favorable test outcomes.

## 10. Final review checklist

- [ ] The team has reviewed all 29 decisions and confirmed the final model/data contracts.
- [ ] Final preprocessing audit has passed and the class/participant roster remains defensible.
- [ ] The experimental configuration and code commit are frozen before held-out test evaluation.
- [ ] All 72 predefined fits have either completed or their failures are transparently reported; each selected model has one OOF prediction set per test subject.
- [ ] Pooled and participant-level metrics, confusion matrices, learning curves, and RF permutation importance are computed from frozen outputs.
- [ ] Efficiency and interpretability analyses are accompanied by appropriate qualifications.
- [ ] Report, slides, ZIP, reproducibility instructions, and AI-use documentation meet the applicable instructor rules.
- [ ] Any updated instructor requirements and post-freeze bug corrections are documented, dated, and traced to rerun outputs.

---

### Source and evidence register

**Governing course instruction:** `project.pdf`, pp. 1–2 (due date, required report sections/content, presentation, Canvas submission/ZIP).  
**Initial scientific plan:** `BIOSTAT 664 WearSense Final Project Proposal.md`, §§3–7, 10–12, 15 (research objectives, PAMAP2 inputs, original 12-class proposal, models, LOSO plan, interpretation, team responsibilities, preliminary AI-use disclosure).  
**Earlier specification for context:** `PROJECT_DESCRIPTION.md`, especially §§5–10, 12–16 (pre-interview recommended/open implementation choices and risk register).  
**Course policy context:** `Syllabus - BIOSTAT 664 (Artificial Intelligence in the Health Sciences).md`, especially §9 (course-success-guide summary of AI/academic-integrity rules).  
**PAMAP2 schema source:** `readme.pdf` (54 columns, sensor positions/units, activity IDs, missing-data notes); `audit_missing_runs.py` and exploratory `summary_by_subject.csv`, `summary_by_activity.csv` (candidate/recoverability **diagnostics**, not finalized cleaning).  
**Decision source:** the project's 29-step **WearSense Grilling Interview**, confirmed interactively by the project owner through Decision 29. The later interview's confirmed design supersedes conflicting earlier *proposals* while remaining subordinate to newer instructor instructions.

**Change-control note:** This document should be placed under version control. After the preprocessing quality gate passes, preserve a dated, immutable experiment-config snapshot. Subsequent editorial updates to this narrative must not silently change the executed protocol.


---

## Addendum 2026-12-09 (appended; earlier decisions D01-D29 unchanged)

Division of responsibilities for the post-training work was communicated by Member 1 on behalf of both students. Full text and open items: `results/experiment_log.md`, section "Final division of responsibilities and sequence". It changes ownership of T32 (now Member 2) and of the `analyze` command (now Member 2). It changes no scientific decision.

**Addendum 2026-12-09 (second):** the numerical Integrated Gradients protocol (CNN and LSTM, all test windows, true-class logit, zero baseline in standardized space, 32 steps with a 32-versus-64 convergence check) was approved by both students on 2026-12-09, as communicated by Member 1. Text: `results/experiment_log.md`, section "CORRECTION". It affects no primary-study decision.
