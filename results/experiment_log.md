# WearSense — Experiment and Decision Log

Chronological record of protocol decisions, deviations, overrides, failures, corrections, reruns, and human reviews (SPEC §12.2–12.3, REQ-036/037).
Entries are append-only; correct an earlier entry by adding a new dated entry that references it.

**Status labels:** VERIFIED (evidence exists) · APPROVED (named human decision) · PENDING (awaiting confirmation) · RECOMMENDATION.

No primary experiment has been run. No protocol has been frozen. No scientific results exist.

---

## 2026-11-24 — S00 inspection (Claude Code, read-only)

- VERIFIED: repository at commit `1bd1df9`; no `wearsense/` package, tests, configs, or teammate branches on `origin`.
- VERIFIED: raw PAMAP2 present at `data/PAMAP2_Dataset/` (Protocol 101–109, Optional 5 files, PDFs) and git-ignored.
- VERIFIED: `results/data_audit/` and `results/data_audit_missing_runs/` hold **preliminary 12-class** feasibility estimates (include rope jumping `24` and subject 109). They are **not** canonical 11-class results (SPEC §6.4).
- APPROVED (Member 1): S00 findings accepted; T01 authorized.

## 2026-11-24 — Decisions recorded at the start of T01 (Member 1)

1. **Python deviation.** APPROVED: keep CPython 3.11.18 instead of SPEC §4.1's 3.10.x target. Python 3.10 compatibility is **not verified**. Deviation note added to `docs/SPEC.md` §4.1 at Member 1's explicit direction. PENDING: Member 2 review.
2. **Ownership override of PLAN §I1.** APPROVED (Member 1): Member 1 owns T01–T13 and T15; Member 2 owns T14 and T16; T17 is joint; later tasks TBD. Each member reviews the other's contributions. PENDING: Member 2 confirmation. Note: PLAN §I1 lists T11 and T15 for Member 2 and T14/T16 as "Shared"; `docs/PLAN.md` is unchanged.
3. **Module separation (equivalent layout under SPEC §5.1).** APPROVED by Member 1, **PENDING Member 2 confirmation**: `wearsense/normalization.py` (T13, Member 1) instead of placing the normalizer in `features.py`; `wearsense/features.py` (T14, Member 2, RF 72 features only); `wearsense/rf.py` (T16, Member 2, RF factory/candidate fitting). Shared scoring/selection interfaces must stay consistent across T15, T16, and T22. Not implemented in T01.
4. **Preliminary audit outputs.** APPROVED: preserve all preliminary scripts and outputs unchanged. RECOMMENDATION for T10: propose moving them to `results/preliminary_audit/` with provenance notes so the canonical 11-class audit can use `results/data_audit/`.
5. **Compute.** APPROVED: CPU-only PyTorch for local development. Hardware is a 2-core/4-thread i7-8665U with 11 GiB RAM and no GPU. Feasibility of the 72-fit run is **undetermined** until the T17/T23 smoke tests.
6. **AI attribution.** APPROVED: no AI co-author trailers on commits until attribution requirements are clarified. Instructor approval of AI-generated code is reported by Member 1; date, method, and attribution requirements are PENDING (see `AI_USE_LOG.md`).

## 2026-11-24 — T01 implementation (Claude Code)

- VERIFIED: installed `torch==2.15.0+cpu`, `scikit-learn==1.9.1`, `joblib==1.6.0`, `pytest==9.2.0` (plus transitive dependencies) into `.venv`; `pip check` reports no broken requirements; existing numpy/pandas/matplotlib pins unchanged.
- VERIFIED: a fresh venv created from `requirements.txt` reproduces an identical `pip freeze`; `pytest tests/` gives 24 passed in both environments.
- PENDING: G0 human review (Member 1 and Member 2); environment reproduction on Member 2's machine.
