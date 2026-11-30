# WearSense — AI Use Log

**Purpose:** Internal record of generative-AI assistance, human verification, and disclosure status (SPEC REQ-044, §12.3, §12.5).  
**Maintained by:** both team members. Add one row per assistance episode. Entries describe what the AI produced; they do not claim that anyone reviewed or approved it unless a named person has recorded that review.

## 1. Instructor permission status

| Item | Status |
|---|---|
| AI-generated **code** for the final project | **Reported by Member 1 (recorded Nov 24, 2026):** the instructor approved AI-generated code, provided the team can explain its implementation choices during the December 11 presentation. **Exact date of approval: PENDING CONFIRMATION.** **Communication method (email/Canvas/in person): PENDING CONFIRMATION.** Recommended: save the original message with the project records. |
| **General AI use on this project** | **Reported by Member 1 (recorded Nov 29, 2026):** the professor explicitly stated that AI may be used on this project, provided the team can explain its implementation choices (made with or without AI) and the project as a whole during the December 11, 2026 presentation. Date and channel of the statement: **PENDING CONFIRMATION** (owner: Member 1). Supersedes the code-only scope of the row above. |
| AI-generated **report text, scientific interpretation, slides** | General permission reported (row above). The project rule is unchanged: these remain **student-authored and independently verified** (SPEC §2.3 item 7, §12.5). Any change needs an explicit owner decision. |
| Attribution of AI-generated code (file headers / README / none) | **TO CONFIRM WITH INSTRUCTOR** |
| Location and level of detail of the AI disclosure in the report | **TO CONFIRM WITH INSTRUCTOR** |
| Whether this log must be included in the submission ZIP | **TO CONFIRM WITH INSTRUCTOR** |
| Whether AI-written plotting code may produce report figures | **TO CONFIRM WITH INSTRUCTOR** |
| AI co-author trailers in git commits | **Not added** until attribution requirements are clarified (Member 1 decision, Nov 24, 2026). |

Open items marked TO CONFIRM or PENDING CONFIRMATION in this table are owned by **Member 1**.

## 2. Assistance episodes

| Date | Tool / model | Task | Purpose | AI-produced or AI-revised content | Human verification (who, what, evidence) | Disclosure status |
|---|---|---|---|---|---|---|
| 2026-11-19 to 2026-11-20 | Generative AI (tool to be recorded by the team) | Planning | Drafting PEP documents | `docs/PROJECT_DESCRIPTION.md`, `docs/INTERVIEW_DECISIONS.md`, `docs/SPEC.md`, `docs/PLAN.md`, `docs/CLAUDE_PROMPTS.md` describe themselves as AI-assisted planning drafts | Decisions D01–D29 confirmed by the project owner (per `INTERVIEW_DECISIONS.md`); exact tool and verification details: **PENDING (team to complete)** | Pending |
| 2026-11-24 | Claude Code (Claude Opus 5.5) | S00 | Read-only repository inspection and planning | Inspection report; proposed `CLAUDE.md` | Member 1 reviewed and approved findings and the CLAUDE.md proposal (Nov 24, 2026) | Pending |
| 2026-11-24 | Claude Code (Claude Opus 5.5) | T01 | Environment and repository governance | `requirements.txt` (rewritten, pinned), `tests/test_environment.py`, `.gitignore` additions, `README.md`, `docs/ENVIRONMENT.md`, `AI_USE_LOG.md`, `results/experiment_log.md`, `CLAUDE.md`, Python-deviation note in `docs/SPEC.md` §4.1 | Automated: `pytest` 24 passed in `.venv` and in a clean reinstall venv. Member 1 approved the existing T01 implementation (Nov 29, 2026). **Member 2 review and environment reproduction: DEFERRED** (G0) | Pending |
| 2026-11-29 | Claude Code (Claude Sonnet 5.5) | Administration | Record AI-use clarification, ownership/review override, T01 closure | Edits to `CLAUDE.md`, `planning/ASSIGNMENT_INSTRUCTIONS.md`, `AI_USE_LOG.md`, `results/experiment_log.md`, `README.md`; new `TASK_STATUS.md` | Decisions supplied by Member 1; **review of these edits: PENDING** | Pending |
| 2026-11-29 | Claude Code (Claude Sonnet 5.5) | T04 | Source inventory and hashing | `wearsense/data.py`, `tests/test_inventory.py`, `results/data_audit/source_manifest.csv` (generated on re-run); T04 notes in `results/experiment_log.md` | Automated tests only (inventory tests 15/15, including saved manifest against the real files). **Member 1 review (G1): PENDING; Member 2: DEFERRED** | Pending |
| 2026-11-29 | Claude Code (Claude Haiku 5.5) | T03 | Thin CLI, status and synthetic-fixture scaffolding | `wearsense/__main__.py`, `wearsense/storage.py`, `tests/fixtures/synthetic_pamap2.py`, `tests/test_cli.py`, `tests/test_storage.py`, `tests/test_synthetic_fixtures.py`; README command note | Automated tests only. **Member 1 review (G1): PENDING; Member 2: DEFERRED** | Pending |
| 2026-11-29 | Claude Code (Claude Opus 5.5) | T06 | Segmentation and timestamp-gap audit | `wearsense/preprocessing.py`, `tests/test_segments.py`; T06 notes in `results/experiment_log.md`; real audit in `results/data_audit/segmentation/` | Automated tests only (full suite 224 passed after the real audit was generated on re-run). **Member 1 review (G2): PENDING** | Pending |
| 2026-11-29 | Claude Code (Claude Sonnet 5.5) | T09 | Timestamp-aware within-window interpolation and cleaned windows | Cleaning functions in `wearsense/preprocessing.py`; `tests/test_interpolation.py`; T09 notes in `results/experiment_log.md` | Automated tests only (`tests/test_interpolation.py` 48 passed, including the eight real cohort files). **Member 1 review (G2, waveforms): PENDING; Member 2 waveform review: DEFERRED** | Pending |
| 2026-11-29 | Claude Code (Claude Sonnet 5.5) | T08 | Missingness and nonfinite eligibility with reason codes | Screening functions in `wearsense/preprocessing.py`; `tests/test_missingness.py`; T08 notes in `results/experiment_log.md` | Automated tests only (`tests/test_missingness.py` 89 passed, including the eight real cohort files). **Member 1 review (G2): PENDING** | Pending |
| 2026-11-29 | Claude Code (Claude Sonnet 5.5) | T07 | Canonical nonoverlapping 200-sample windows | Window builder and index writer in `wearsense/preprocessing.py`; `tests/test_windows.py`; T07 notes in `results/experiment_log.md` | Automated tests only (`tests/test_windows.py` 28 passed, including the eight real cohort files). **Member 1 review (G2): PENDING** | Pending |
| 2026-11-29 | Claude Code (Claude Sonnet 5.5) | T05 | Row parser, channel and label mapping | Parser additions to `wearsense/data.py`; `tests/test_parsing.py`; T05 notes in `results/experiment_log.md` | Automated tests only (full suite 191 passed, including the eight real cohort files). **Member 1 review (G1): PENDING; Member 2 mapping cross-check: DEFERRED** | Pending |
| 2026-11-29 | Claude Code (Claude Sonnet 5.5) | T02 | Encode and validate the protocol configuration | `configs/protocol.json`, `wearsense/__init__.py`, `wearsense/config.py`, `tests/test_config.py`; T02 notes in `README.md` and `results/experiment_log.md` | Automated tests only. **Member 1 review (G1): PENDING; Member 2: DEFERRED** | Pending |
