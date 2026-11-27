# WearSense — AI Use Log

**Purpose:** Internal record of generative-AI assistance, human verification, and disclosure status (SPEC REQ-044, §12.3, §12.5).  
**Maintained by:** both team members. Add one row per assistance episode. Entries describe what the AI produced; they do not claim that anyone reviewed or approved it unless a named person has recorded that review.

## 1. Instructor permission status

| Item | Status |
|---|---|
| AI-generated **code** for the final project | **Reported by Member 1 (recorded Nov 24, 2026):** the instructor approved AI-generated code, provided the team can explain its implementation choices during the December 11 presentation. **Exact date of approval: PENDING CONFIRMATION.** **Communication method (email/Canvas/in person): PENDING CONFIRMATION.** Recommended: save the original message with the project records. |
| AI-generated **report text, scientific interpretation, slides** | Not covered by the reported approval. These remain **student-authored and independently verified** (SPEC §2.3 item 7, §12.5). |
| Attribution of AI-generated code (file headers / README / none) | **TO CONFIRM WITH INSTRUCTOR** |
| Location and level of detail of the AI disclosure in the report | **TO CONFIRM WITH INSTRUCTOR** |
| Whether this log must be included in the submission ZIP | **TO CONFIRM WITH INSTRUCTOR** |
| Whether AI-written plotting code may produce report figures | **TO CONFIRM WITH INSTRUCTOR** |
| AI co-author trailers in git commits | **Not added** until attribution requirements are clarified (Member 1 decision, Nov 24, 2026). |

## 2. Assistance episodes

| Date | Tool / model | Task | Purpose | AI-produced or AI-revised content | Human verification (who, what, evidence) | Disclosure status |
|---|---|---|---|---|---|---|
| 2026-11-19 to 2026-11-20 | Generative AI (tool to be recorded by the team) | Planning | Drafting PEP documents | `docs/PROJECT_DESCRIPTION.md`, `docs/INTERVIEW_DECISIONS.md`, `docs/SPEC.md`, `docs/PLAN.md`, `docs/CLAUDE_PROMPTS.md` describe themselves as AI-assisted planning drafts | Decisions D01–D29 confirmed by the project owner (per `INTERVIEW_DECISIONS.md`); exact tool and verification details: **PENDING (team to complete)** | Pending |
| 2026-11-24 | Claude Code (Claude Opus 5.5) | S00 | Read-only repository inspection and planning | Inspection report; proposed `CLAUDE.md` | Member 1 reviewed and approved findings and the CLAUDE.md proposal (Nov 24, 2026) | Pending |
| 2026-11-24 | Claude Code (Claude Opus 5.5) | T01 | Environment and repository governance | `requirements.txt` (rewritten, pinned), `tests/test_environment.py`, `.gitignore` additions, `README.md`, `docs/ENVIRONMENT.md`, `AI_USE_LOG.md`, `results/experiment_log.md`, `CLAUDE.md`, Python-deviation note in `docs/SPEC.md` §4.1 | Automated: `pytest` 24 passed in `.venv` and in a clean reinstall venv. **Human review by Member 1 and Member 2: PENDING** (G0) | Pending |
