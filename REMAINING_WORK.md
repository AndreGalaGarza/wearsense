# Remaining work (updated 2026-12-09, after joint approvals and the ownership agreement)

Owners below follow the 2026-12-09 agreement (Member 1 on behalf of both). Assigned is not done.

Deadline: Fri 2026-12-11, 3:30 PM Eastern. Primary run `ff1a7a24e9cd4f56` is COMPLETE; do not rerun it. [ ] = open.

## Handoff and written confirmation
- [ ] **M1** send the 8 RF files and artifacts to Member 2 (archive ready in `~/backups/wearsense/share/`)
- [x] **M2** written confirmation of approval of the 2026-12-08 launch: received 2026-12-09 via Member 1 (verbatim in `results/experiment_log.md`)

## Analysis (Member 2 leads T29-T32)
- [x] **M2** T29 independent audit: PASS 2026-12-10, incl. reload of the 16 CNN/LSTM checkpoints (`results/audit/audit_member2.json`); Member 1 side PASS (`audit_member1.json`) -> G6
- [ ] **M2** T30 pooled/subject/class metrics and confusion matrices
- [ ] **M2** T31 paired comparisons and top-3 confusions
- [ ] **M2** T32 RF grouped permutation importance (needs the 8 RF files; 720 repeats)
- [ ] **M2** `analyze` command and its verification (moved from Member 1)

## Supplementary Integrated Gradients (approved scope, both networks; exploratory)
- [x] CNN IG implemented and run at 32 steps (`wearsense/attribution.py`, `results/interpretability/`); **numerical protocol approved by both 2026-12-09**; convergence check (32 vs 64 steps) not yet run
- [x] Numerical IG protocol approved (CNN and LSTM; see `results/experiment_log.md` "CORRECTION"). Approval only, not implementation
- [ ] **M1** Fix in code, then record, the delegated details: deterministic representative subset for 32 vs 64 steps, stability metrics and thresholds, aggregation formula
- [x] **M1** CNN converged at 32 steps; LSTM not converged (Option A, Member 1 approved; Member 2 approval pending)
- [ ] **M1** Generalize `attribution.py` to the LSTM and add tests (LSTM gradients need train-mode-off cuDNN-free CPU run; check completeness)
- [ ] **M1** Run LSTM IG on the 8 selected LSTM checkpoints; rerun CNN only if the agreed protocol differs
- [ ] **M1** IG figures for both networks (channel x class heatmap per network; no side-by-side numeric comparison with RF importance)
- [ ] Verify before use: selected checkpoints hash-match the manifest (done in audit), scalers match

## Figures (T34) and cost (T33)
- [x] loss curves CNN and LSTM, efficiency figure (`results/plots/`)
- [ ] **M1** performance, paired, confusion, RF importance, IG figures once tables exist
- [ ] **M2** reviews T33 timing denominators

## Reproducibility (T35)
- [x] clean-clone check (579 passed; 2 setup-caused failures; Python 3.11.9) in `results/audit/`
- [x] clean-clone recheck on final code (daf076f): 586 passed, data hash unchanged
- [ ] **M2** follows the steps independently
- [ ] **M1** README: commands, run ID, links

## Written by the students (T36-T38)
- [ ] **Both** Report PDF: Introduction, Methods, Results (tables, loss curves, RF importance **and CNN/LSTM IG as exploratory**), Conclusion
- [ ] **Both** Slides, 10 minutes, equal speaking, same sections; add the IG figures
- [ ] **Both** AI-use disclosure; both can explain every choice

## Submission
- [ ] **Human** Instructor access to the private repo, or make it public; put the repo link and dataset link (https://doi.org/10.24432/C5NW2H) in the report
- [ ] **Human** ZIP: `scripts/make_submission_zip.sh` (rebuild after the final commit); submit on Canvas
- [ ] **Human** (not established) Copy `~/backups/wearsense/` off the laptop (Windows C: has only about 15 GB free)

## Required earlier tasks not covered by the 2026-12-09 agreement
- [ ] T33 timing-denominator review (computed; M2 reviews)
- [ ] G6 (Member 2 PASS recorded 2026-12-10; **Member 1 sign-off outstanding**), G7 (figures/statistics), G8 (reproducibility), G9 (package) sign-offs by both
- [ ] Review of `runner.py` (T23/T25) by Member 2, and Member 1's cross-review of T30-T32 outputs
- [ ] Check Canvas requirements and AI-annotation instructions on 2026-12-11 before submitting
