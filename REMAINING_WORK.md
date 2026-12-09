# Remaining work (updated 2026-12-09, after joint approvals)

Deadline: Fri 2026-12-11, 3:30 PM Eastern. Primary run `ff1a7a24e9cd4f56` is COMPLETE; do not rerun it. [ ] = open.

## Analysis (Member 2 leads T29-T32)
- [ ] T29 independent audit (Member 1 side done: `results/audit/audit_member1.json`, PASS) -> G6
- [ ] T30 pooled/subject/class metrics and confusion matrices
- [ ] T31 paired comparisons and top-3 confusions
- [ ] T32 RF grouped permutation importance (needs the 8 RF files; 720 repeats)
- [ ] `analyze` command (recreate tables and figures from saved results, no refitting)

## Supplementary Integrated Gradients (approved scope, both networks; exploratory)
- [x] CNN IG implemented and run (`wearsense/attribution.py`, `results/interpretability/`), settings not yet jointly agreed
- [ ] Agree one attribution protocol for CNN **and** LSTM (baseline, target, steps, convergence check, aggregation)
- [ ] Generalize `attribution.py` to the LSTM and add tests (LSTM gradients need train-mode-off cuDNN-free CPU run; check completeness)
- [ ] Run LSTM IG on the 8 selected LSTM checkpoints; rerun CNN only if the agreed protocol differs
- [ ] IG figures for both networks (channel x class heatmap per network; no side-by-side numeric comparison with RF importance)
- [ ] Verify before use: selected checkpoints hash-match the manifest (done in audit), scalers match

## Figures (T34) and cost (T33)
- [x] loss curves CNN and LSTM, efficiency figure (`results/plots/`)
- [ ] performance, paired, confusion, RF importance, IG figures once tables exist
- [ ] Member 2 reviews T33 timing denominators

## Reproducibility (T35)
- [x] clean-clone check (579 passed; 2 setup-caused failures; Python 3.11.9) in `results/audit/`
- [ ] Member 2 follows the steps independently; rerun the check after the final code (IG code, `analyze`)
- [ ] README: commands, run ID, links

## Written by the students (T36-T38)
- [ ] Report PDF: Introduction, Methods, Results (tables, loss curves, RF importance **and CNN/LSTM IG as exploratory**), Conclusion
- [ ] Slides, 10 minutes, equal speaking, same sections; add the IG figures
- [ ] AI-use disclosure; both can explain every choice

## Submission
- [ ] Instructor access to the private repo, or make it public; put the repo link and dataset link (https://doi.org/10.24432/C5NW2H) in the report
- [ ] ZIP: `scripts/make_submission_zip.sh` (rebuild after the final commit); submit on Canvas
- [ ] Copy `~/backups/wearsense/` off the laptop (Windows C: has only about 15 GB free)
