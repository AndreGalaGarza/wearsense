# Post-run handoff to Member 2 (from Member 1's side, 2026-12-09)

Run `ff1a7a24e9cd4f56`, release `066cfe4`, COMPLETE: 72 fits, 24 selected. Branch `integration/primary`. **Primary outputs are immutable; do not rerun training.**

## In Git (pull `integration/primary`)
`results/{manifest.json,training_runs.csv,selection.csv,oof_predictions.csv,neural_epochs.csv}`, `results/primary/ff1a7a24e9cd4f56/` (freeze, fit records, scalers, per-fold predictions, histories, logs), `results/audit/`, `results/efficiency/`, `results/interpretability/`, `results/plots/`.

## Not in Git: model files (171 MB)
For T32 you only need the 8 RF files: `rf-models-ff1a7a24e9cd4f56.tar.gz` (29 MB) plus its `.sha256`, on Member 1's laptop in `~/backups/wearsense/share/`. Member 1 sends it by a channel you both choose. Extract into `results/primary/ff1a7a24e9cd4f56/` (it contains `models/`), then `sha256sum` each file against `results/manifest.json` (`model_sha256`). Raw PAMAP2 data comes from your own copy; `preflight` must PASS with the same hashes. Your Linux container uses different hardware, so reloaded predictions should match within tolerance; Member 1's audit reproduced all saved predictions exactly on this laptop.

## Your open items
- **T29 independent audit** (G6). Member 1's version for comparison: `python -m wearsense.run_audit --out <run results dir>` (read-only, needs the models). Result `results/audit/audit_member1.json`: PASS.
- **T30-T32** metrics, paired comparisons, 720-repeat grouped RF permutation importance; `analyze` is still not implemented.
- **T33 review** of timing denominators (`results/efficiency/`; one thread, one laptop, a background audit may have run just before).
- **Update 2026-12-09:** G5, T22 and supplementary IG for **both CNN and LSTM** are recorded as approved by both of you (see `results/experiment_log.md`). Open: agree the attribution settings and implement/run LSTM IG (`REMAINING_WORK.md`).
- **Supplementary CNN Integrated Gradients** (`wearsense/attribution.py`, `results/interpretability/`): rule fixed before running (all test windows, true-class logit, zero baseline, 32 steps). Scope approved; the numerical settings still need to be agreed.
- Written confirmation: received 2026-12-09 via Member 1 and recorded in `results/experiment_log.md`. Nothing further needed for it.
- T34 figures that need your tables: performance, paired, confusion, importance.

## Ownership agreed 2026-12-09 (Member 1 on behalf of both; see `results/experiment_log.md`)
Yours: T29 audit, T30, T31, T32, and the **`analyze` command with its verification** (moved from Member 1). Member 1: RF file delivery, T34 figures, CNN and LSTM IG, T35 excluding `analyze`, T33. Both: report, slides, AI-use disclosure. Still wanted from you: written confirmation of the 2026-12-08 launch approval. Checklist: `REMAINING_WORK.md`.

## Correction 2026-12-09 (later): IG numerical protocol approved
Member 1 reports that both of you approved the complete numerical IG protocol on 2026-12-09 (target = true-class logit, zero baseline, 32 steps with a 32-versus-64 convergence check, all windows, both networks). It is recorded in `results/experiment_log.md` ("CORRECTION"). This replaces the earlier "settings still need to be agreed" lines above. Not yet done: LSTM IG, the convergence check, the diagnostics. No direct statement from you is in the repo.

## Update 2026-12-09 (latest)
Your written confirmation of the 2026-12-08 launch approval and of the IG protocol agreement is recorded verbatim in `results/experiment_log.md`. Your technical tasks and reviews are unchanged.
