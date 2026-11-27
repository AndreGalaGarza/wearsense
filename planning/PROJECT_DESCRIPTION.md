# WearSense: Cross-Subject Human Activity Recognition Using Deep Learning

**Project:** BIOSTAT 664 — Artificial Intelligence in the Health Sciences, Fall 2026  
**Project type:** Two-person, comparative applied deep-learning study  
**Document:** `PROJECT_DESCRIPTION.md`  
**Status:** Implementation-oriented description for team review; **not** an assertion that the system, analyses, or deliverables have been completed  
**Prepared:** November 19, 2026  
**Submission deadline:** **Friday, December 11, 2026, 3:30 p.m. Eastern Time**

> **One-sentence definition:** WearSense will compare a compact 1D CNN, a compact LSTM, and a random forest on the same labeled PAMAP2 motion-sensor windows, using participant-independent evaluation to measure how well each pipeline recognizes activities performed by people not seen during its training.

## How to read this document: authority, commitments, and recommendations

The sources reviewed for this document are:

| Source | What it establishes | Important limitation |
|---|---|---|
| `project.pdf`, **Final Project**, pp. 1–2 | Direct final-project instructions: research question, required analysis/report components, submission package, presentation, and deadline | This is a project **instruction sheet**, not a point-by-point scoring rubric; no numerical scoring breakdown appears in it |
| `BIOSTAT 664 WearSense Final Project Proposal.md`, dated November 10, 2026 | Team's planned scientific question, dataset, models, experimental protocol, interpretation strategy, responsibilities, and five-phase execution plan | Uses future-tense language; it does **not** establish that data processing, models, or experiments have been completed |
| `Syllabus - BIOSTAT 664 (Artificial Intelligence in the Health Sciences).md` | Course-level objectives, final-project context, and summarized academic-integrity/AI-use policy | The uploaded file identifies itself as a **Course Success Guide** combining syllabus information and earlier course updates; it is not an independently provided copy of the original official syllabus |

**Source precedence.** Direct project instructions govern course requirements. The proposal governs the team's intended design unless a newer instructor-approved change supersedes it. The course success guide supplies broader policy context. **No newer Canvas announcement, instructor email, approval message, or updated grading rubric was provided for inspection**. The project owner describes the proposal as approved, but the inspected proposal file does not itself document approval or any approval conditions. These are **TO CONFIRM WITH INSTRUCTOR** if material.

**Claim-status labels used throughout:**

- **[COURSE]**: explicitly stated in `project.pdf` or the uploaded course guide.
- **[PROPOSAL]**: promised or provisionally planned in the November 10 WearSense proposal, not an independent course requirement.
- **[MVP]**: the smallest complete study inferred here from the proposal's expressed priorities and five-phase plan. The proposal does **not** separately name a formally approved “MVP.”
- **[RECOMMENDED]**: an implementation choice proposed in this document; the team must review and adopt it before treating it as fixed.
- **[OPEN]**: unresolved decision or fact that must be validated.

The distinctions matter: an optional enhancement should not consume time needed for a course-required interpretability result, but minimizing scope must not remove the promised CNN–LSTM–random-forest comparison or the participant-independent evaluation on which the research question depends.

---

## 1. Project title and overview

**WearSense: Cross-Subject Human Activity Recognition Using Deep Learning** investigates multiclass human activity recognition (HAR) from wearable inertial-sensor recordings. It is an **offline research workflow**, not a consumer app, monitoring service, or clinical device.

**[PROPOSAL]** Using the publicly available PAMAP2 Physical Activity Monitoring dataset, the team will build and compare:

1. A small **one-dimensional convolutional neural network (1D CNN)** that learns local temporal patterns directly from multichannel sensor windows.
2. A small **unidirectional, many-to-one long short-term memory (LSTM)** network that summarizes the same windows sequentially.
3. A **random forest** using engineered statistics from the same windows as a traditional machine-learning baseline.

**[PROPOSAL]** The principal evaluation is **leave-one-subject-out (LOSO)** testing, with a separate held-out validation participant inside every outer fold. All three approaches will use identical participant assignments, target activities, and underlying sensor windows. The principal endpoint is **pooled out-of-fold macro-F1**, complemented by accuracy, class-level errors, and differences between test participants.

**[MVP]** The deliverable is a reproducible experiment and an evidence-based comparison. It is not a claim that deep learning must beat the random forest, nor a demonstration of real-time deployment.

## 2. Motivation and problem statement

Wearable accelerometers and gyroscopes capture motion that varies with walking, running, cycling, postural activities, and other movements. HAR may eventually support physical-activity research, rehabilitation studies, and mobility assessment. However, the accuracy of a classifier on windows from a participant it has already encountered is not necessarily a useful estimate of its accuracy on a new participant.

**Problem:** Sensor recordings from the same individual may share movement style, posture, sensor fit, and recording-specific patterns. A random split of individual sensor measurements or overlapping windows can therefore put correlated observations from the same participant into training and test sets. This risks answering the wrong question: recognition of familiar people or recordings rather than **generalization to unseen people**.

**Research contribution:** WearSense will compare two distinct deep-learning approaches and one engineered-feature baseline under a common subject-independent protocol. It will determine whether any apparent advantage is broad across people and activities or driven by a small number of favorable test cases. The study will make qualified conclusions about these **specific trained pipelines**, not universal claims about CNNs, LSTMs, or clinical usefulness.

**Boundary:** PAMAP2 is a controlled benchmark of labeled activities. The project will **not** demonstrate generalization to patients, community populations, unseen sensor hardware, free-living conditions, diagnoses, or health outcomes.

## 3. Main research questions and software objectives

### Primary research question **[PROPOSAL]**

**How do a 1D CNN and an LSTM compare in classifying PAMAP2 physical activities for previously unseen participants, and does either outperform a random forest baseline?**

The comparison is evaluated using held-out participants, not merely random held-out windows. Evidence is based on pooled out-of-fold macro-F1 plus participant-level consistency, activity-level error patterns, and training cost where practical.

### Secondary research question within the MVP **[PROPOSAL]**

**How does recognition performance vary across participants and activity classes?** This includes identifying recurring confusions and showing whether a model's overall score obscures weakness for particular participants or activities.

### Conditional research question **[OPTIONAL PROPOSAL]**

**Does using wrist, chest, and ankle signals improve recognition compared with a wrist-only input?** This requires retraining models with a changed sensor set and is **not** needed to answer the primary question.

### Implementation objectives **[MVP]**

- Convert source recordings into well-defined, labeled, traceable windows without crossing participant, activity, or recording boundaries.
- Apply subject-level train/validation/test assignments consistently and fit any learned preprocessing **only on the training participants**.
- Train and evaluate the three proposed classifiers; preserve their fold-specific predictions and diagnostics.
- Produce the tables, figures, interpretation, reproducibility materials, and course deliverables necessary to explain and defend the results.

**Non-objective:** Hitting a predetermined accuracy or F1 threshold. The project can succeed scientifically even if the random forest wins or the two neural architectures tie.

## 4. Intended users and use cases

The primary users are the **two student researchers**, the **BIOSTAT 664 instructor**, and the scientific audience reviewing the report and presentation.

| User or audience | Intended use |
|---|---|
| Team members | Run a controlled experiment, check data quality, compare models, and trace each figure to saved predictions and configuration |
| Instructor and classmates | Assess whether the research question, data partitioning, neural methods, comparisons, and interpretation are defensible |
| Future academic reader | Reproduce the experiment from the documented dataset and code, and understand its limitations |

There is **no end-user interface requirement**. A local batch workflow that writes metrics, plots, and model artifacts is sufficient. Health-monitoring or clinical deployment is a motivation, not an implemented use case.

## 5. Required inputs, dataset, and assumptions

### 5.1 Dataset and provenance

**[PROPOSAL]** Input is the public **PAMAP2 Physical Activity Monitoring** dataset, sourced from the UCI Machine Learning Repository, using the original protocol recordings. The proposal describes recordings from nine participants, multiple labeled activities, body-worn inertial units, timestamped observations, and missing data. These are **source-document descriptions**, not findings from an ingestion audit performed for this document.

**Dataset reference supplied in the proposal:** <https://doi.org/10.24432/C5NW2H>  
**PAMAP2 documentation link supplied in the proposal:** <https://archive.ics.uci.edu/ml/machine-learning-databases/00231/readme.pdf>

**[OPEN]** Before modeling, confirm the downloaded dataset version, file inventory, column order, measurement units, activity-label mapping, missingness, available participants, and recording continuity against the original documentation and raw files. Record the data source and acquisition date; retain raw files unchanged.

### 5.2 Primary labels

**[PROPOSAL]** The planned target is the **12 standardized protocol activities**:

| Activity | Activity | Activity |
|---|---|---|
| Lying | Sitting | Standing |
| Walking | Running | Cycling |
| Nordic walking | Ascending stairs | Descending stairs |
| Vacuum cleaning | Ironing | Rope jumping |

Exclude the six nonstandard/optional activities from the primary study, as well as label `0` (transition/other), consistent with the proposal. **[OPEN]** Confirm support for each class within each candidate participant before freezing the target label set. If a class is materially unavailable, document and decide a consistent, pre-modeling inclusion rule rather than deleting it because a model predicts it poorly.

### 5.3 Sensor inputs

**[PROPOSAL]** Primary analysis uses **18 motion channels**: for each of wrist/hand, chest, and ankle, use three axes of the **±16g accelerometer** and three axes of the **gyroscope**. This gives 6 channels × 3 locations = 18 channels.

The proposal intentionally excludes heart rate, magnetometer, temperature, the second accelerometer, and orientation measurements. These exclusions keep the core study focused and avoid introducing disparate sampling rates or extra features.

**[OPEN]** Validate the 18 raw column positions and their units against the dataset readme before computing any statistics; do not rely on positional column guesses.

### 5.4 Eligible participants

**[PROPOSAL]** Candidate population: participants **101–108**, with **109 provisionally excluded** owing to incomplete standardized-activity coverage. The proposal does **not** treat this exclusion as final. A participant-by-activity coverage audit must precede final cohort selection.

If eight participants remain eligible, the proposed outer LOSO analysis has eight test folds. If eligibility changes, the number of folds and the training/validation allocation must change consistently and be documented. Do not write “eight folds completed” until they have actually been run.

### 5.5 Assumptions and prerequisites to check

| Assumption or prerequisite | Verification before training |
|---|---|
| Activity labels and timestamps align with selected sensor measurements | Inspect file schema and a few labeled transitions |
| Each retained class has adequate usable recordings for a defensible evaluation | Participant-by-activity count/duration table after quality filtering |
| Signals are sufficiently continuous to form fixed-length windows | Inspect timestamp gaps and missingness by participant/channel |
| Entire people can be segregated into training, validation, and test sets | Inspect participant identifiers and verify disjoint sets |
| Proposed training is feasible on available computing resources | One representative CNN/LSTM smoke run and fold runtime estimate |
| Original data can be legally accessed and cited | Preserve public repository URL, citation, version, and any usage conditions |

Do not invent participant counts by class, usable window totals, class balance, actual model speed, or sensor quality until those values have been measured.

## 6. Expected outputs

The experiment must leave a reproducible record rather than only screenshots or terminal messages.

| Output | Minimum content and purpose | Status |
|---|---|---|
| Dataset audit | Source manifest, channel mapping, candidate participants, per-subject/per-class duration or count, missing-data summary, inclusion decisions | **[MVP]** |
| Frozen experiment specification | Eligible subjects/classes, sensor channels, window length/stride, gap and missingness rules, fold assignments, metrics, configuration identifiers | **[MVP]** |
| Model fit artifacts | Three trained classifier types, or reproducible commands/configurations to reconstruct each fold's fits; recorded training selections and environment | **[MVP]** |
| Out-of-fold predictions | One row per test window: test subject, fold, true label, predicted label, model, optional class scores, and non-sensitive window provenance | **[MVP]** |
| Comparison table | Pooled macro-F1 (primary), accuracy, and clearly defined supporting summary metrics for all three models | **[MVP]** |
| Participant-level table/plot | Paired model scores for each held-out participant; variation and direction of differences | **[MVP]** |
| Activity-level diagnostics | Per-class precision, recall, F1/support and confusion matrices for each model | **[MVP]** |
| Neural-network training diagnostics | Training and validation loss curves for CNN and LSTM (appropriately labeled by fold or with a clearly defined summary) | **[COURSE + MVP]** |
| Interpretability analysis | At minimum, proposal's random-forest permutation importance, alongside neural-model error analyses; discuss limits of correlated features | **[COURSE + PROPOSAL]** |
| Computational summary | At least basic model parameter counts/structure and measured training time with hardware context if resources allow | **[PROPOSAL]** |
| Final report, slides, submission ZIP | Publication-quality explanation, visuals, code/data package and documented instructions | **[COURSE]** |

**[RECOMMENDED]** Save machine-readable metrics and predictions before building plots, so numbers in report tables match the underlying evaluations. Store enough metadata to trace each output back to its fold and configuration; there is no need for a database.

## 7. Major components and end-to-end workflow

### 7.1 Pipeline

**Raw protocol files → schema/coverage audit → predetermined subject-level split plan → within-recording cleaning and segmentation → fold-specific model preprocessing → random forest / CNN / LSTM training with validation → one-time held-out-subject predictions → pooled and paired evaluation → interpretability and figures → report/slides/submission.**

This is a **logical flow**, not proof that any stage has already run.

| Component | Responsibilities | Key handoff or safeguard |
|---|---|---|
| A. Source loader and audit | Read recordings; map participant, timestamp, label, and 18 sensor columns; summarize missingness and class coverage | Source observations stay traceable to original participant and recording |
| B. Protocol/configuration | Record eligible cohort, classes, windowing, data rules, fold assignments, tuning budget, seeds | Decisions are written down **before using held-out test performance** |
| C. Window builder | Retain unambiguous, contiguous single-activity windows; preserve subject/recording/time provenance | No window crosses activity, person, recording, or large timestamp discontinuity |
| D. Fold-specific preprocessing | Estimate CNN/LSTM channel statistics from training subjects; apply fixed transforms to validation and test; build RF features | No fitting on validation/test participants; deterministic record-local cleaning may be applied using predefined rules |
| E. Model training | Fit random forest, 1D CNN, and LSTM to the same fold's training windows; use its validation subject for bounded selection | All models share window IDs, labels, training/test people, and the validation rule |
| F. Prediction and scoring | Produce one frozen prediction set per model per held-out test person; aggregate only after completing the defined protocol | Test subjects have no role in early stopping, tuning, or later feature selection |
| G. Interpretation and packaging | Generate loss plots, confusion matrices, participant plots, feature-importance summaries, report, presentation and ZIP | Results are traceable, caveated, and reproducible |

### 7.2 Data interfaces and tensor contracts

For a window of length `T` time steps and `C = 18` selected channels:

| Consumer | Expected batch input | Expected prediction |
|---|---|---|
| 1D CNN (`PyTorch`) | `[B, 18, T]` | `[B, K]` logits |
| LSTM (`PyTorch`, `batch_first=True`) | `[B, T, 18]` | `[B, K]` logits |
| Random forest (`scikit-learn`) | `[B, F]`, engineered features from the **same windows** | `B` predicted class IDs; optional class probabilities |

`B` is batch size; `F` is the finalized engineered feature count; `K` is the number of final included activity classes (**12 if the proposal's full target is retained**). Both neural models should return raw class logits suitable for multiclass cross-entropy, not a premature softmax when the loss already applies the appropriate transformation. Keep a single canonical window ID and label mapping across all models.

### 7.3 Team handoff

**[PROPOSAL]** Member 1 leads ingestion, common windowing/data-loading, and the CNN; Member 2 leads the LSTM, split/leakage review, and the statistical evaluation. The random forest, experiment design, interpretation, writing, presentation, and cross-review are shared. Neither person should have exclusive knowledge of the split logic or the other person's model.

**[RECOMMENDED]** Freeze and review the common window schema and split configuration before developing the two neural pipelines in parallel. Otherwise, independently written preprocessing can invalidate the comparison.

## 8. Core MVP functionality and acceptance boundary

### 8.1 What constitutes the minimum complete study **[MVP]**

1. **Audit and freeze one defensible dataset definition.** Establish included participants and classes, all 18 primary channels, documented missingness/gap rules, and one fixed windowing configuration.
2. **Run a common subject-independent protocol.** Prefer the proposed LOSO outer folds; hold out an additional, different participant for validation inside each outer fold; keep identical folds across three models.
3. **Fit all three promised pipelines.** A compact CNN, a one-layer unidirectional LSTM, and a statistical-feature random forest, each with a **small predefined** validation-driven tuning budget.
4. **Finish test evaluation without leakage.** Save out-of-fold predictions, pooled macro-F1, accuracy, class metrics/confusion matrices, participant-specific metrics, and meaningful paired comparisons.
5. **Meet interpretation and communication requirements.** Include CNN/LSTM training and validation loss plots, proposed baseline feature-importance analysis, error/limitation discussion, publication-quality figures, PDF report, presentation, and reproducible code/data submission.

### 8.2 Acceptance checklist

The MVP is scientifically complete when **all** of the following can be answered **yes**:

- [ ] Input files, labels, channel names, subject identifiers, exclusions, and data-quality decisions are documented.
- [ ] Every test participant is absent from its fold's training and validation sets; all three models use the same partitions and common window definitions.
- [ ] No test participant informs feature selection, normalizer fitting, hyperparameter selection, stopping epoch, or architecture revision.
- [ ] The CNN and LSTM are genuinely distinct implemented architectures, and the random forest uses engineered features from the same raw windows.
- [ ] Every eligible test participant has a final, traceable held-out prediction set for **each** model under the frozen protocol.
- [ ] The main metric can be recomputed from saved out-of-fold predictions, with consistent class definitions.
- [ ] Accuracy, class-level performance, confusion matrices, and participant-level differences are reported and interpreted.
- [ ] CNN and LSTM training/validation loss curves and a substantive model-interpretability analysis are included.
- [ ] Limitations, potential biological/health relevance, data leakage prevention, modeling choices, and reproducibility are explained.
- [ ] The course-required report, slides, and ZIP are ready for the specified Canvas deadline; both teammates can defend the workflow.

**No minimum macro-F1 score is imposed.** A well-controlled negative or mixed result still addresses the primary research question. Conversely, high accuracy with subject leakage does **not** meet the MVP.

### 8.3 What is *not* a prerequisite

The first complete experiment does not require wrist-only ablation, Integrated Gradients, full nested cross-validation, exhaustive architecture searches, a live interface, multiple datasets, model deployment, or a new neural architecture. Those cannot replace a missing core fold, missing loss curve, or missing interpretability analysis required by the course handout.

## 9. Scientific and statistical methodology

### 9.1 Study population and data-quality protocol

**[PROPOSAL]** Begin with original PAMAP2 protocol files. Report participant–class availability and retained usable time, not only total row counts. Inspect missing accelerometer/gyroscope values, label transitions, and time discontinuities. Confirm the provisional choice of participants 101–108 before treating it as the evaluation population.

**[RECOMMENDED]** Before any model score is used, write a single rule for minimum usable activity coverage and any exclusion thresholds. Preserve an audit of rows and windows removed, by participant/activity/reason. Change the population only for documented dataset-feasibility reasons, not for a model's poor held-out performance.

### 9.2 Missing data and gaps

**[PROPOSAL]** Use a transparent, reproducible policy: consider modest within-recording interpolation for short isolated missing intervals, and remove windows with substantial missingness or long gaps rather than fabricating motion trajectories. Rules remain undecided until the data audit.

**[RECOMMENDED]** The simplest defensible starting policy is to reject discontinuous or substantially incomplete windows, then apply a limited, deterministic short-gap rule **only if necessary** to retain adequate class coverage. Specify maximum gap length and missingness thresholds numerically before training. Never bridge an activity change, recording boundary, or subject boundary. Any imputer with estimated global parameters must be fit on training participants only. A deterministic offline interpolation of an individual held-out recording must not use its activity labels or results to change the policy.

### 9.3 Window definition

**[PROPOSAL]** Segment continuous, same-label recording stretches into equal-length time-series windows; never cross activity boundaries. A **two-second window** at the dataset's nominal 100 Hz is an **initial candidate** (`T ≈ 200`), not a validated final setting. Window overlap/stride remains open.

**[RECOMMENDED]** Start evaluation of feasibility with two-second **non-overlapping** windows because they simplify dependence and runtime. Retain this only if class support and performance feasibility are adequate; otherwise choose a documented fixed stride using training/validation evidence. Do not decide the window size or stride using held-out test scores. Record window IDs, start/end times, subject, activity, and source recording. Any overlap should be reported as creating correlated windows, not additional independent people.

### 9.4 Subject-independent train/validation/test design

**[PROPOSAL]** With eight eligible participants, execute **eight outer LOSO folds**. For outer fold `s`:

- **Test:** one participant `s`, never used in model fitting or selection.
- **Validation:** one *different* participant selected by a fixed, predeclared rule.
- **Training:** the other six participants.
- **Commonality:** identical subject assignments and source window IDs for CNN, LSTM, and random forest.

**[OPEN]** Fix the deterministic rotation or assignment of validation participants and confirm adequate activity coverage. A single validation person may give unstable model choices; this is acknowledged in the proposal. Inner subject-level cross-validation is an optional enhancement, not the initial design.

**[RECOMMENDED]** Preserve the same validation-participant rotation and tuning budget across all evaluated pipelines. Do not evaluate a model on the test participant, then revise preprocessing or tuning in response to that test result while continuing to label the experiment “final LOSO.” If revisions become unavoidable, log them as exploratory and provide a clean final protocol that has not been selected using the reported test outcomes.

### 9.5 Fold-specific normalization and features

For CNN and LSTM, standardize each of the 18 input channels using the **training participants'** mean and standard deviation from that fold, then apply those fixed parameters to validation/test windows. Document handling of near-zero channel variation.

The random forest receives engineered features computed from the **same sensor windows**. **[PROPOSAL]** Proposed features are channel-wise mean, standard deviation, minimum, maximum, root mean square, and signal energy; frequency summaries are optional. **[RECOMMENDED]** Use only the simple statistical features for the MVP. Record feature names; remove or safely handle nonfinite values with rules fit only on training data. Tree models need not use neural-network channel standardization if unnecessary, but the RF and neural models must share the same raw observations, class labels, and splits.

### 9.6 Models and fitting policy

| Model | Minimum architecture or feature set | Fit and selection |
|---|---|---|
| **1D CNN** | Small number of temporal convolution blocks with nonlinearity and pooling; compact pooling/classification head; `K` output logits | Multiclass cross-entropy, gradient-based optimizer (e.g. Adam), validation metric/loss monitoring, bounded hyperparameter choices |
| **LSTM** | **One-layer unidirectional, many-to-one LSTM, initially 64 hidden units**; final hidden state to a `K`-class linear/compact head | Same classification loss and optimization approach; validation-based selection; gradient clipping if needed; reset state for each independent window |
| **Random forest** | Scikit-learn forest on per-channel statistical window features | Limited candidate tree count/depth/leaf-size choices selected on the validation participant |

**[PROPOSAL]** The 64-unit LSTM is a proposed starting point, not an empirical optimum. The CNN's filter counts/kernel sizes and both networks' batch size, learning rate, epoch budget, and regularization remain to be specified. Do not use a built-in single-layer LSTM dropout setting under the mistaken assumption that it applies dropout between recurrent layers; if dropout is used for a one-layer network, apply it explicitly in the classification head.

**[RECOMMENDED]** Predeclare a small number of meaningful candidates per model; use a consistent selection metric (prefer validation macro-F1, with validation loss and stability as diagnostics), a maximum training budget, early-stopping rule, and random seed policy. A fair *practical pipeline* comparison does not require identical numbers of trainable parameters or identical algorithms, but it does require transparent resource and tuning differences.

### 9.7 Primary estimand and comparison logic

**[PROPOSAL]** Pool the frozen **out-of-fold test predictions** across eligible test participants and calculate multiclass macro-F1 across the final fixed class set:

\[
\mathrm{MacroF1}=\frac{1}{K}\sum_{k=1}^{K}\frac{2P_kR_k}{P_k+R_k},
\]

where a zero-denominator policy must be established in advance. Report accuracy, per-class precision/recall/F1 and supports as complementary analyses. Because pooled metrics weight activity observations in a way that depends on available windows, **also show every held-out participant separately**.

For participants, calculate paired model differences on the same person (CNN−LSTM, CNN−RF, LSTM−RF), emphasizing the size, sign, and consistency of the differences. **[OPEN]** Predefine how participant-level macro-F1 handles classes with zero true instances and how that affects cross-person comparability. Never present thousands of overlapping windows as thousands of independent test participants or use ordinary window-level significance tests to imply strong population-level inference.

### 9.8 Model interpretation and scientific boundaries

**[COURSE]** The results must include **model interpretability analysis**, and the presentation emphasizes interpretability plots.

**[PROPOSAL, CORE]** Produce **random-forest permutation importance** from evaluation data after model selection/predictions are frozen, preferably summarized by named signal feature/channel/body location. Explain that correlated features can share or obscure importance and that permutation changes are not causal effects. Pair this with CNN/LSTM class-level error patterns and participant comparisons.

**[OPEN — TO CONFIRM WITH INSTRUCTOR]** The handout does not say whether the interpretability analysis **must target a deep-learning model specifically**. The proposal treats random-forest feature importance as its minimum formal model-interpretability method and Integrated Gradients for neural networks as optional. Confirm that this satisfies the instructor. If it does not, allocate time for a **small, clearly justified neural-model attribution analysis** before optional sensor ablations.

**[OPTIONAL PROPOSAL]** Integrated Gradients for selected CNN/LSTM predictions, with a documented reference input, and retrained full-sensor-versus-wrist-only experiments are enhancements. Their outputs are exploratory and cannot establish causal sensor or movement importance.

## 10. Evaluation strategy and success criteria

### 10.1 Metrics and report-ready analyses

| Analysis | Required output | Interpretation guardrail |
|---|---|---|
| **Primary overall** | Pooled out-of-fold **macro-F1** for each of three models | Keep one frozen class set and an explicit zero-support policy |
| Overall secondary | Pooled accuracy | More sensitive to common activities; never substitute it for macro-F1 |
| Per class | Precision, recall, F1, support; confusion matrices | Missing true classes must be reported, not silently scored as model failures |
| Per held-out subject | Per-person accuracy and suitably defined macro-F1; paired model differences | Small number of independent people; display variability and avoid overclaiming |
| CNN and LSTM fit diagnostics | Training and validation loss across epochs | Distinguish optimization/overfitting from generalization to the final test person |
| Interpretability | Random-forest permutation-importance results with explanatory plot/table; neural-model error discussion | Feature importance is association with model performance, not causal relevance |
| Efficiency, if feasible | Training time per fold/model and CNN/LSTM parameter counts | State hardware and runtime conditions; do not equate runtime with general intrinsic superiority |

**[RECOMMENDED]** Use a compact model-comparison table, three confusion matrices, one held-out-participant comparison graphic, representative or aggregated CNN/LSTM loss curves with explicit fold labels, and a targeted feature-importance plot. These cover the core findings without overloading the report or 10-minute talk.

### 10.2 Interpretation of possible outcomes

- **CNN leads:** Local temporal feature learning may be useful *for this task and protocol*, if gains appear consistently across participants.
- **LSTM leads:** Recurrent temporal summarization may be helpful *for this task and protocol*, subject to fold-to-fold consistency and cost.
- **Both neural models tie:** Architecture choice may be less influential than shared data/protocol, or any difference may be too unstable to support a strong claim.
- **Random forest is competitive or leads:** Engineered statistics may be sufficient for this dataset; deep-learning complexity is not automatically justified.

None of these outcomes should be reframed as confirmation of an expected winner. Performance on a small, controlled dataset is not a clinical effectiveness claim.

### 10.3 Scientific success and completion criteria

Success means **(a)** the three promised pipelines are trained and compared under a defensible subject-independent design, **(b)** results can be recomputed from saved artifacts, **(c)** variation, errors, training behavior, and model interpretation are visibly analyzed, and **(d)** the team explains the results and limitations in the specified deliverables. No particular model ranking, minimum score, or statistical significance is necessary.

A **study limitation or failed fold** must be documented and resolved transparently. It must not be disguised by dropping a difficult test subject after inspecting performance. If missing activity coverage makes the original 12-class/eight-person plan infeasible, revise the frozen study definition openly before comparative modeling and identify the departure from the proposal.

## 11. Preliminary technology stack and repository structure

**[COURSE/PROPOSAL]** Use a modest Python scientific-computing stack:

| Layer | Preliminary choice | Purpose |
|---|---|---|
| Language and environment | Python, locally reproducible environment specification | Primary implementation |
| Neural networks | **PyTorch** | CNN, LSTM, loaders, losses, optimizers |
| Traditional model and scoring | **scikit-learn** | Random forest, standard metrics, permutation importance |
| Data transformations | **NumPy**, **pandas** | Raw recordings, windows, coverage audit, tabular outputs |
| Visualization | **Matplotlib** (optionally additional lightweight plotting utilities) | Publication-ready curves and error plots |
| Exploration/documentation | **Jupyter notebooks**, Markdown | EDA, methods checks, reproducibility notes |
| Version control | **Git/GitHub** or other team-shared Git repository | Collaboration, provenance, version history |
| Computing | Available local CPU/GPU; university resources only if needed | Train modest CNN/LSTM across outer folds |

No managed cloud services, web backend, application framework, dashboard, experiment database, or complex orchestration platform is necessary.

**[RECOMMENDED]** A small repository might organize responsibilities as follows (illustrative names, **not** a commitment that these files already exist):

```text
WearSense/
├── README.md                    # study, setup, reproducible run order
├── PROJECT_DESCRIPTION.md
├── environment.yml or requirements.txt
├── configs/                     # frozen splits, parameters, seeds
├── data/
│   ├── raw/                     # unchanged original files; exclude if too large
│   └── interim/                 # derived artifacts; optionally rebuildable
├── notebooks/                   # dataset audit and presentation exploration
├── src/
│   ├── data/                    # parsing, channel mapping, windowing, folds
│   ├── models/                  # CNN, LSTM, RF features/baseline
│   └── evaluation/              # predictions, scoring, plotting, attribution
├── results/                     # saved folds, metrics, plots, model metadata
├── tests/                       # leakage and shape checks
└── report/                      # final PDF and presentation assets
```

There is no need to establish every directory on day one. Create only the files that support the frozen pipeline and reports. Do not commit large raw data to Git if repository restrictions make that impractical.

## 12. Reproducibility, validation, and testing expectations

### 12.1 Reproducibility record **[MVP]**

Preserve, at minimum: source URL/version/download date; exclusions and activity-label mapping; exact motion-channel list; time-gap/missingness rules; window length and stride; participant fold roster; train-only normalizer parameters; RF feature definitions; CNN/LSTM architecture specifications; model selection budget and selected settings; random seeds; package versions; hardware information where relevant; and paths/commands to regenerate tables and figures.

Not every neural-network run is guaranteed to be bitwise deterministic on every device. **[RECOMMENDED]** Fix documented seeds and use deterministic settings when practical; distinguish repeatability from exact hardware-level identity.

### 12.2 Essential validation and testing checks **[MVP]**

| Test | Failure it prevents |
|---|---|
| Participant overlap assertions for every fold | Same individual appearing in train, validation, or test simultaneously |
| Fold-completeness check | Missing or duplicated test participants; model comparisons with different fold rosters |
| Window boundary check | Windows extending across recordings, activity labels, timestamp gaps, or people |
| Window-label test | Ambiguous labels or accidental inclusion of label `0`/optional activities |
| Feature and shape test | Incorrect channel ordering, `18×T` vs `T×18` mistakes, invalid output-class dimension |
| Missingness/nonfinite test | NaNs or infinities reaching optimizers/forests unintentionally |
| Fit-scope test | Normalization or other learned preprocessing estimated on validation/test data |
| Model smoke test | CNN/LSTM forward pass, finite loss, valid class-logit shape, successful small training step |
| Scoring consistency check | Identical label mapping across models and reproducible metric calculation from saved predictions |
| Report-to-result check | Printed metric values and plots generated from the same frozen experiment outputs |

### 12.3 Methodological safeguards

- Group by participant **before treating windows as observations for evaluation**. Window construction can be deterministic on recordings, but split membership must carry through every derived artifact.
- Estimate scale parameters only on training participants inside each fold. Do not fit a global normalizer before LOSO.
- Do not feed participant ID, activity label, or test-fold identity to a classifier as a predictive feature.
- Treat validation participants as model-selection data, not final tests. Treat test participants as untouched until the model's settings are frozen.
- Be explicit if hyperparameter selection is repeated within each outer fold; save the selected parameters for every fold.
- Do not use the independent-window assumption for inferential claims or confidence statements about subject generalization.
- Keep a short experiment log recording rejected runs, changes, and the reason for each change.

## 13. Required course deliverables

**[COURSE: `project.pdf`, pp. 1–2]** All submissions go through **Canvas** by **Friday, December 11, 2026, at 3:30 p.m. Eastern Time**:

1. **Final report, PDF.** Publication-ready for a general scientific audience in applied AI and health data science. Required sections are **Introduction**, **Methods**, **Results**, and **Conclusion and Summary**. Methods must explain data acquisition/preprocessing and train/test splits, deep-learning and baseline architectures, hyperparameters, and training. Results must include publication-quality performance comparisons, **training/validation loss curves**, and **model interpretability analysis**. Conclusion must discuss findings, limitations, and clinical/biological relevance. Avoid raw logs, unformatted code output, and partial dataset dumps.
2. **Presentation slides.** A **10-minute in-class presentation on December 11** following the same major sections as the report. Emphasize architecture visuals, performance curves, and interpretability figures. Justify choices and conclusions; both teammates should speak for approximately equal durations. Expect audience questions.
3. **Compressed ZIP of code and data used.** Include source and appropriate accompanying data/configuration or clear retrieval instructions. **Exclude individual large data files over 1 GB**; for excluded files, provide a link in the report to an external repository/location as the handout instructs. Preserve enough material to reproduce the analysis.
4. **Optional supplementary PDF**, if useful; **not required**.

The handout also refers to a **code repository** in its presentation instructions. **[RECOMMENDED]** Maintain the planned shared Git repository and submit the required ZIP even if a repository link is provided. **[OPEN]** Check Canvas for any later packaging or repository-link directions.

**[COURSE: uploaded course guide]** Generative AI is permitted **only within instructor/course rules**. The team's final writing and scientific judgment must be its own, submitted use of AI must be **annotated and properly referenced**, and ambiguous uses require instructor clarification. Keep an ongoing AI-use log covering planning, editing, coding/debugging, plots, and report preparation. This description is an AI-assisted **planning draft for review**, not preapproved submission prose. The permissibility of any later AI-generated code or final-report writing is **TO CONFIRM WITH INSTRUCTOR** where unclear.

## 14. Known constraints, dependencies, and deadlines

### 14.1 Constraints and risks

| Constraint | Consequence | Minimum mitigation |
|---|---|---|
| **Very few independent people** (nine in source description; eight proposed) | Generalization estimates are variable; window counts exaggerate apparent sample size | LOSO, subject-level plots, qualified conclusions |
| Unequal class coverage and missing data | Some classes may have weak support in certain test/validation subjects | Audit before modeling, predeclare exclusions and zero-support metric treatment |
| Correlated time windows | Independence assumptions for ordinary row-based inference are invalid | Subject-level folds and descriptive paired comparisons |
| Two neural architectures × multiple outer folds | Training and tuning may be expensive | Compact architectures, minimal searches, full-sensor experiment before ablations |
| Short time until submission | A missing primary model or missing required interpretation threatens course deliverables | Freeze common pipeline early; stagger models/report; avoid optional enhancements |
| Different RF vs neural feature representations | Results compare **pipelines**, not a pure isolated architecture effect | Explicitly document engineered vs learned features, tuning, and cost |
| No verified deployment setting | Clinical/real-world claims are not supported | Limit implications to potential future use |
| AI-use policy constraints | Improperly adopted AI-generated material can violate course rules | Human review, references, AI-use log, instructor confirmation when ambiguous |

### 14.2 Dependencies and critical path

The critical path is **data/label verification → final cohort/window/split specification → shared window IDs and fold preprocessing → at least one successful end-to-end baseline and neural smoke test → all outer-fold fits → frozen predictions and interpretation → report/slides → Canvas submission**.

Parallelism is safe only after the two members share the same frozen subject assignments, preprocessing contract, and label/window mapping. A working model under a different split does not count as a comparable experiment.

### 14.3 Timeline

**[COURSE]** The proposal was due **November 10, 2026, at 3:30 p.m. ET**, and the final submission/presentation are **December 11, 2026**. The proposal is dated November 10; **submission/approval and current implementation status are not independently verified** in the accessible files.

The following are **recommended internal planning checkpoints, not course deadlines**:

| Suggested window | Exit condition |
|---|---|
| **Nov. 19–22** | Data provenance verified; cohort/class coverage and missingness audited; window/stride, validation rotation, and basic rules frozen |
| **Nov. 23–28** | Common dataset/fold pipeline and RF baseline validated; CNN/LSTM smoke tests and shape/leakage checks pass |
| **Nov. 29–Dec. 3** | Primary three-model LOSO fits complete or feasible recovery plan recorded; all fold predictions/selection metadata saved |
| **Dec. 4–7** | Comparison tables, confusion matrices, participant plots, loss curves, and core interpretability results completed |
| **Dec. 8–10** | PDF and slides reviewed, reproduction test run, AI annotation finalized, ZIP verified, 10-minute talk rehearsed |
| **Dec. 11, before 3:30 p.m. ET** | Required files submitted on Canvas and team ready to present in class |

Avoid delaying report preparation until every experiment finishes: Methods, introduction, data provenance, and figure templates can be written/reviewed once the protocol is frozen. If compute resources become limited, remove **optional experiments** before reducing the core participant-independent comparison.

## 15. Explicitly excluded or postponed features

### Excluded from the primary study **[PROPOSAL]**

- A hybrid CNN–LSTM architecture, attention mechanism, Transformer, or more complex bidirectional recurrent model.
- Heart rate, magnetometer, temperature, orientation, and secondary accelerometer channels.
- Transition/other label `0` and six nonstandard optional activity classes.
- Streaming inference, personal-device deployment, diagnosis, clinical decision support, or claims about health outcomes.

### Postponed until the complete MVP is achieved **[OPTIONAL PROPOSAL]**

- **Wrist-only vs full-sensor ablation**, first for the two neural networks and possibly the random forest.
- **Integrated Gradients** explanations for selected neural-network predictions, unless the instructor determines a neural-specific interpretability method is required to meet the core report instruction.
- More inner held-out-subject validation folds, extensive window-length sweeps, multiple sensor combinations, extra frequency-domain features, and expanded model searches.

### Not necessary for this course project **[RECOMMENDED EXCLUSIONS]**

Web app/dashboard, REST API, model hosting, mobile app, database server, container orchestration, external experiment platform, automated deployment, real-time data collection, or custom algorithmic innovations. These would add complexity without directly answering the central research question.

## 16. Unresolved decisions and questions for the grilling interview

**The following questions are not answered by completed experiments in the reviewed materials. The team should resolve them before freezing its implementation.** Recommended defaults below are suggestions, not facts or instructor rules.

| Priority | Interview question | Proposed decision rule or safe default | Decision owner/status |
|---|---|---|---|
| **Critical** | **Which participants and activity classes actually have enough usable data?** Is exclusion of 109 justified? Do all 12 target activities survive cleaning? | Produce a participant × activity coverage matrix, set an objective inclusion threshold *before* scoring models, and document departures from 101–108 / 12 classes | **[OPEN]** Both team members |
| **Critical** | **What exact window and missing-data protocol is feasible?** Two seconds? What stride/overlap? How long a missing gap can be interpolated? | Audit timestamps and gaps; try a two-second non-overlapping window first; adopt numerical thresholds and one fixed rule before training | **[OPEN]** Data/CNN lead, reviewed by LSTM/evaluation lead |
| **Critical** | **How is the nested participant split organized?** Which validation subject is paired with each test subject? How are absent classes handled? | Write a deterministic LOSO test/validation roster and a fixed metric-label/support policy; lock before model selection or test results | **[OPEN]** Evaluation lead, cross-reviewed |
| **Critical** | **What is the realistic tuning and training budget?** Which CNN layers, LSTM capacity, RF parameters, stopping rules, seeds, and computing resources? | Begin compactly with proposal's one-layer 64-unit LSTM; define bounded and roughly comparable validation budgets; benchmark one fold, then schedule all outer folds | **[OPEN]** Both model leads |
| **Critical / instructor-facing** | **Does random-forest permutation importance satisfy the course's mandatory model-interpretability requirement, or is neural-network attribution required?** Are there later Canvas/AI-use instructions? | Confirm with instructor; reserve time for a small CNN/LSTM attribution if required; review Canvas submission and AI-use requirements | **[OPEN — TO CONFIRM WITH INSTRUCTOR]** Both members |
| High | Will the final protocol compute a subject-level macro-F1 over supported classes, fixed classes, or both? | Report supports and define absent-class treatment before compiling results; keep pooled fixed-class macro-F1 primary | **[OPEN]** Evaluation lead |
| High | How much feature engineering is justified for RF? | Use simple channel-wise statistics in MVP; add frequency features only with validation-supported reason | **[OPEN]** Both members |
| High | Which experiment artifacts will be retained and how large are they? | Preserve predictions/configuration and enough models or rerun instructions for verification; exclude >1 GB data files from Canvas ZIP per handout | **[OPEN]** Both members |
| High | Has the instructor explicitly approved the proposal, and are there later rubric changes? | Verify actual email/Canvas record; direct newer course instruction supersedes earlier team plans | **[OPEN]** Team |
| High | How will each team member demonstrate understanding and contribute to the 10-minute presentation? | Cross-review both architectures and split logic; divide speaking time roughly evenly and rehearse audience questions | **[OPEN]** Team |

### Five most consequential uncertainties to resolve next

1. **Final eligible participants and 12-class coverage.** These determine whether the promised dataset and number of LOSO folds are defensible.
2. **Frozen windowing and missing-data rules.** These determine the actual examples, class support, and risk of invalid temporal segments.
3. **Validation-subject rotation and absent-class metric policy.** These determine whether model selection and participant-level comparisons are reproducible and leakage-free.
4. **Compute capacity and strictly bounded training/tuning budget.** These determine whether the team can finish the full three-model, all-participant experiment before December 11.
5. **Instructor interpretation of mandatory interpretability and any updated Canvas/AI-use requirements.** These determine whether the proposed baseline permutation-importance MVP fully satisfies the final-project report instructions.

---

**Review status:** This is a **plan**, not an execution report. Data characteristics reproduced from the proposal require raw-data verification; hyperparameters and numerical thresholds explicitly marked open are not decided; no performance outcomes or completed software components are asserted. Changes should be reflected in a dated decision log and the final Methods section.

**Source references:** `project.pdf`, pp. 1–2; `BIOSTAT 664 WearSense Final Project Proposal.md`, §§1–15, especially §§4–7 and §§11–12; `Syllabus - BIOSTAT 664 (Artificial Intelligence in the Health Sciences).md`, especially §§7, 9, 15. These accessible sources contain **no later verified Canvas or instructor revisions**.
