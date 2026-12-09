# WearSense

**WearSense: Cross-Subject Human Activity Recognition Using Deep Learning** — BIOSTAT 664, Fall 2026.

An offline, reproducible comparison of a 1D CNN, an LSTM, and a random forest on the PAMAP2 Protocol recordings (subjects 101–108, 11 activity classes, 18 IMU channels) with leave-one-subject-out evaluation.

> **Status (Dec 9, 2026):** the frozen primary run `ff1a7a24e9cd4f56` (release `066cfe4`, 72 fits, 24 selected models) is COMPLETE; Member 1's audit passed (`results/audit/`). Pooled metrics, paired comparisons and RF importance (T30–T32, Member 2) and the independent audit are **not done yet**. No result has been interpreted. Dataset: https://doi.org/10.24432/C5NW2H. Repository: https://github.com/AndreGalaGarza/wearsense. Contract: [`planning/SPEC.md`](planning/SPEC.md); tasks: [`planning/PLAN.md`](planning/PLAN.md).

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

Public commands (SPEC §4.2). `preflight` never trains. `freeze` records both students' G5 approval; `run` refuses without a matching freeze and is resumable. `analyze` is not implemented yet.

```bash
python -m wearsense preflight --data-root data/PAMAP2_Dataset --out results
python -m wearsense run       --data-root data/PAMAP2_Dataset --out results
python -m wearsense analyze   --out results
python -m pytest -q

python -m wearsense.normalization   # rerun preflight, save the eight fold scalers
python -m wearsense.smoke           # NON-SCIENTIFIC synthetic RF end-to-end check
```

## Repository layout (current)

```text
planning/    PEP documents and environment record
scripts/     Preliminary, exploratory 12-class audit scripts (not the canonical pipeline)
results/     data_audit*/ = preliminary 12-class feasibility estimates (not final results);
             experiment_log.md
configs/     protocol.json (study constants)
wearsense/   package: parsing, preprocessing, splits, preflight, normalization, features, scoring, RF
tests/       pytest suite (unit, synthetic and real-data checks)
```

The preliminary audit outputs in `results/data_audit/` and `results/data_audit_missing_runs/` are **diagnostic estimates only** (they include rope jumping and subject 109). They must not be used as final counts.

## Generated artifacts and git

Ignored: `data/`, `.venv/`, `results/smoke/` (synthetic, non-scientific), `models/`, and binary arrays/models (`*.npy`, `*.npz`, `*.pt`, `*.pth`, `*.joblib`). Small scientific records (`results/**/*.csv|json`, logs, `configs/`) remain committable; `tests/test_environment.py` checks this.

## Team responsibilities

Since Dec 7, 2026 the original `planning/PLAN.md` ownership applies again (Member 1: CNN; Member 2: LSTM and evaluation). The Nov 29 override is superseded; see `CLAUDE.md` and `results/experiment_log.md`.
