# WearSense

**WearSense: Cross-Subject Human Activity Recognition Using Deep Learning** — BIOSTAT 664, Fall 2026.

An offline, reproducible comparison of a 1D CNN, an LSTM, and a random forest on the PAMAP2 Protocol recordings (subjects 101–108, 11 activity classes, 18 IMU channels) with leave-one-subject-out evaluation.

> **Status (Nov 24, 2026):** environment and repository setup only (PLAN task T01). No preprocessing pipeline, models, or results exist yet. The binding technical contract is [`docs/SPEC.md`](docs/SPEC.md); the task order is [`docs/PLAN.md`](docs/PLAN.md).

## Project documents

| File | Role |
|---|---|
| `docs/SPEC.md` | Authoritative technical specification (11-class study) |
| `docs/PLAN.md` | Ordered implementation tasks T01–T38 and review gates G0–G9 |
| `docs/INTERVIEW_DECISIONS.md` | Approved methodological decisions D01–D29 |
| `docs/PROJECT_DESCRIPTION.md` | Earlier project rationale (its 12-class scope is superseded by SPEC) |
| `docs/CLAUDE_PROMPTS.md` | Per-task implementation prompts |
| `docs/ENVIRONMENT.md` | Tested environment, hardware, deviations |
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

See `docs/ENVIRONMENT.md` for the exact pinned versions and hardware notes.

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

## Commands

Planned public commands (SPEC §4.2). They are **not implemented yet**; the CLI is added in T03 and later tasks.

```bash
python -m wearsense preflight --data-root data/PAMAP2_Dataset --out results
python -m wearsense run       --data-root data/PAMAP2_Dataset --out results
python -m wearsense analyze   --out results
python -m pytest -q
```

## Repository layout (current)

```text
docs/        PEP documents and environment record
scripts/     Preliminary, exploratory 12-class audit scripts (not the canonical pipeline)
results/     data_audit*/ = preliminary 12-class feasibility estimates (not final results);
             experiment_log.md
tests/       pytest suite (currently environment checks)
```

The preliminary audit outputs in `results/data_audit/` and `results/data_audit_missing_runs/` are **diagnostic estimates only** (they include rope jumping and subject 109). They must not be used as final counts.

## Generated artifacts and git

Ignored: `data/`, `.venv/`, `results/smoke/` (synthetic, non-scientific), `models/`, and binary arrays/models (`*.npy`, `*.npz`, `*.pt`, `*.pth`, `*.joblib`). Small scientific records (`results/**/*.csv|json`, logs, `configs/`) remain committable; `tests/test_environment.py` checks this.

## Team responsibilities (working division; see `results/experiment_log.md`)

- Member 1: T01–T13, T15 (infrastructure, configuration, preprocessing, LOSO, normalization, metrics)
- Member 2: T14, T16 (RF features, RF candidates and validation-only selection)
- Joint: T17 (synthetic RF end-to-end slice). Later tasks: to be decided.
