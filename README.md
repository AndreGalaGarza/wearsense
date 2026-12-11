# WearSense

**WearSense: Cross-Subject Human Activity Recognition Using Deep Learning** — BIOSTAT 664, Fall 2026.

An offline, reproducible comparison of a 1D CNN, an LSTM, and a random forest on the PAMAP2 Protocol recordings (subjects 101–108, 11 activity classes, 18 IMU channels) with leave-one-subject-out evaluation.

> **Status (Dec 10, 2026):** the frozen primary run `ff1a7a24e9cd4f56` (release `066cfe4`, 72 fits, 24 selected models) is COMPLETE. T30–T32 tables are generated (`results/metrics/`, `results/interpretability/rf_permutation_*`) and the T34 figures are rendered (`results/plots/`; sources and hashes in `results/plots/figure_sources.csv`). Member 2's independent T29 audit (all 24 selected models reloaded, saved predictions reproduced exactly) passed on Dec 10 and Member 2 signed G6; Member 1's G6 sign-off and G7 are **pending**; no result has been interpreted. Dataset: https://doi.org/10.24432/C5NW2H. Repository: https://github.com/AndreGalaGarza/wearsense. Contract: [`planning/SPEC.md`](planning/SPEC.md); tasks: [`planning/PLAN.md`](planning/PLAN.md).

## Project documents

| File | Role |
|---|---|
| `planning/SPEC.md` | Authoritative technical specification (11-class study) |
| `planning/PLAN.md` | Ordered implementation tasks T01–T38 and review gates G0–G9 |
| `planning/INTERVIEW_DECISIONS.md` | Approved methodological decisions D01–D29 |
| `planning/PROJECT_DESCRIPTION.md` | Earlier project rationale (its 12-class scope is superseded by SPEC) |
| `planning/CLAUDE_PROMPTS.md` | Per-task implementation prompts |
| `planning/ENVIRONMENT.md` | Tested environment, hardware, deviations |
| `results/experiment_log.md` | Decisions, deviations, reviews, reruns |
| `AI_USE_LOG.md` | AI assistance and disclosure record |
| `CLAUDE.md` | Working rules for the coding assistant |

## Setup

Requires Linux or WSL with **Python 3.11** (tested: 3.11.18; Python 3.10 is not verified). The environment is CPU-only.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip==26.3
python -m pip install -r requirements.txt   # includes the CPU-only PyTorch index
python -m pip check
python -m pytest -q
```

See `planning/ENVIRONMENT.md` for the exact pinned versions and hardware notes.

## Data

**Dataset:** PAMAP2 Physical Activity Monitoring, UCI Machine Learning Repository, DOI <https://doi.org/10.24432/C5NW2H>.

Download it yourself and place it so that this layout exists (relative to the repository root):

```text
data/PAMAP2_Dataset/
├── Protocol/subject101.dat … subject109.dat
├── Optional/…
└── readme.pdf (and the other PDFs)
```

- `data/` is **git-ignored. Never commit or push the raw dataset.** Treat it as read-only.
- The primary study uses only `Protocol/subject101.dat`–`subject108.dat`. Subject 109 and `Optional/` are excluded.
- File-checksum recording (SHA-256) is implemented in task T04.

## Protocol configuration

`configs/protocol.json` is the single source of the study constants. `wearsense.config.load_protocol` accepts it only if the schema, consistency checks and pinned canonical SHA-256 all pass. Validate it with:

```bash
python -m wearsense.config configs/protocol.json   # exit 0 = valid; nonzero = rejected
```

Changing any value requires a reviewed protocol revision (new `protocol_version`, new `APPROVED_PROTOCOL_SHA256`, and an entry in `results/experiment_log.md`). The pin detects changes; it is not the pre-test freeze, which is added in T24/T25.

## Commands

Primary run: `ff1a7a24e9cd4f56` (72 fits COMPLETE; do not rerun). `freeze` records the G5 approval; `run` refuses without a matching freeze and is resumable. `analyze` (Member 2) recomputes the T30 metrics (pooled, per-participant and per-class scores, confusion matrices) from the run's saved `oof_predictions.csv` only, never training or reading raw data, and writes them to `<out>/metrics/`; it refuses unless the run is COMPLETE and the OOF file matches its manifest hash.

```bash
python -m wearsense preflight --data-root data/PAMAP2_Dataset --out results
python -m wearsense freeze    --help
python -m wearsense run       --data-root data/PAMAP2_Dataset --out results
python -m wearsense analyze   --out results                       # T30 metrics from saved OOF -> results/metrics/ (only after G6)
python -m wearsense.run_audit --out <results dir of the run>      # read-only audit of a finished run
python -m wearsense.efficiency --out <run results>                # T33 measurements (CPU, 5 timed passes)
python -m wearsense.efficiency --summarize-only --out results     # per-family summary, no re-measurement
python -m wearsense.comparisons                                # T31 ranking/paired/top-confusion tables -> results/metrics/
python -m wearsense.interpretation --out results --out-dir results/interpretability   # T32 RF permutation (needs the 8 saved forests)
python -m wearsense.reporting --out results                       # all T34 figures + figure_sources.csv
python scripts/verify_loss_curves.py results <run results>        # curves trace to the 48 recorded histories
python -m wearsense.attribution --family cnn --out results --run-root <run results>   # supplementary IG
python -m pytest -q
```

Model checkpoints (`*.pt`, RF forests) are git-ignored and live under `<run results>/primary/ff1a7a24e9cd4f56/models/`; hashes are in `results/manifest.json`.

## Supplementary Integrated Gradients (exploratory, noncausal)

Protocol (approved 2026-12-09, `results/experiment_log.md`): selected checkpoints, all held-out windows, true-class pre-softmax logit, zero baseline in standardized space, 32 midpoint steps, 32-vs-64 convergence check on a deterministic subset with thresholds fixed in `wearsense/attribution.py`. **CNN: converged (results in `results/interpretability/cnn_*`). LSTM: did not meet the convergence criteria up to 256-vs-512 steps; no LSTM attributions are reported** (diagnostics: `results/interpretability/lstm_ig_convergence_diagnostics.json`). IG is not used for selection and is not comparable with RF permutation importance.

## Repository layout (current)

```text
planning/    PEP documents, assignment instructions and decision records
configs/     protocol.json (frozen study constants)
wearsense/   package: parsing, preprocessing, splits, preflight, normalization, features, RF/CNN/LSTM,
             training, selection, runner, audit, analysis (T30), comparisons (T31), interpretation (T32),
             attribution (IG), efficiency (T33), reporting (T34 figures)
scripts/     report-table generator, loss-curve check, submission ZIP builder (+ early exploratory audit scripts)
tests/       pytest suite
results/     primary run record: manifest, OOF predictions, selection/training tables, metrics/ (T30-T31),
             interpretability/, efficiency/, audit/, plots/ (+ figure_sources.csv), experiment_log.md
report/      report.tex, report.pdf, tables/ and figures/ (generated copies of results/ outputs)
slides/      slides.tex, slides.pdf (10-minute talk + backup slides)
submission/  AI-use disclosure, speaker notes, study guide, Overleaf/Canvas checklist
```

`results/data_audit/` and `results/data_audit_missing_runs/` hold preliminary audit estimates (including rope jumping and participant 109) and must not be used as final counts. Final data accounting is in `results/data_audit/preprocessing/`.

## Results at a glance (frozen primary run `ff1a7a24e9cd4f56`)

Pooled out-of-fold macro-F1, 11 classes, 8 leave-one-subject-out folds: **RF 0.876, CNN 0.753, LSTM 0.707** (`results/metrics/pooled.csv`). LSTM Integrated Gradients did not converge and are not reported. Full discussion and limitations: `report/report.pdf`.

## Reproducing the report and slides

```bash
python scripts/make_report_tables.py          # tables + figure copies from saved results (no fitting)
cd report && tectonic -X compile report.tex   # or upload report/ to Overleaf (pdfLaTeX)
cd ../slides && tectonic -X compile slides.tex  # slides use ../report/figures
```
Slides need the `report/figures/` folder next to `slides/` (they reference `../report/figures`); on Overleaf keep that layout or copy the figures into `slides/` and edit `\graphicspath`.

## Data and references

- PAMAP2 Physical Activity Monitoring dataset, UCI Machine Learning Repository, https://doi.org/10.24432/C5NW2H (CC BY 4.0, creator Attila Reiss; the Canvas ZIP includes the 8 Protocol files used, subjects 101-108, each < 1 GB, hash-verified against `results/data_audit/source_manifest.csv`; the Git repository does not contain raw data).
- A. Reiss and D. Stricker, "Introducing a new benchmarked dataset for activity monitoring", ISWC 2012; "Creating and benchmarking a new dataset for physical activity monitoring", PETRA 2012.
- Code repository: https://github.com/AndreGalaGarza/wearsense. Model checkpoints (`*.pt`, RF `*.joblib`) are git-ignored; the Canvas ZIP includes the 24 selected models (hashes in `results/manifest.json`). Build the ZIP with `scripts/make_submission_zip.sh`.

## AI use

See `AI_USE_LOG.md` and `submission/AI_USE_DISCLOSURE.md`.

## Generated artifacts and git

Ignored: `data/`, `.venv/`, `results/smoke/` (synthetic, non-scientific), `models/`, and binary arrays/models (`*.npy`, `*.npz`, `*.pt`, `*.pth`, `*.joblib`). Small scientific records (`results/**/*.csv|json`, logs, `configs/`) remain committable; `tests/test_environment.py` checks this.

## Team

Member 1: Andre Gala-Garza (repository owner, CNN lead, figures/packaging). Member 2: Shirley Toribio (LSTM, selection logs, evaluation/analysis, independent audit). Review and gate status: `TASK_STATUS.md`.
