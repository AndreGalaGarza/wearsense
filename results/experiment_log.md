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

## 2026-11-29 — Owner decisions: teammate inactivity, AI use, T01 closure (Member 1)

Updates the 2026-11-24 entries.

1. APPROVED: Member 1 may implement every task independently, including those assigned to Member 2 or both members. Supersedes the 2026-11-24 ownership override (item 2) and its cross-review condition.
2. APPROVED: Member 1 may personally conduct technical and scientific reviews. Independent or joint reviews may be deferred, recorded as pending, and do not block subsequent implementation. Scientific requirements, tests, data-quality and leakage controls, procedures, release criteria and course requirements are unchanged.
3. APPROVED: the existing T01 implementation and the previously documented technical decisions (2026-11-24 items 1, 3, 4 preservation of preliminary outputs, 5, 6; D01–D29 remain as recorded). The T10 relocation of preliminary outputs remains a RECOMMENDATION. Member 2 review of items 1 and 3 is DEFERRED.
4. Professor's AI-use clarification recorded in `AI_USE_LOG.md` and `planning/ASSIGNMENT_INSTRUCTIONS.md`.
5. **T01: CLOSED. G0: PASS for T01 by Member 1; Member 2 review DEFERRED.** G0 is revisited before T25 and T38.
   - VERIFIED today: `.venv/bin/python -m pytest -q` → 24 passed; `.venv/bin/python -m pip check` → no broken requirements.
   - Prior evidence, not rerun: clean-venv reinstall with identical `pip freeze` (2026-11-24).
   - DEFERRED: environment reproduction on Member 2's machine (the T01 "second team member" criterion; a human check, not met).
   - Not verified: Python 3.10 (covered by the approved 3.11.18 deviation).
   - Open policy questions have owner Member 1 (`AI_USE_LOG.md` §1).
   - Files at base commit `e876229` (SHA-256 computed at recording): `requirements.txt` `837b01b1550f6ecc994b44eb44d6e3f183d0f9f03a6e4f3e4e31c6c567c505d0`; `tests/test_environment.py` `c01f9277c7049061a585282145d0e6be2318b69b968bb183d169a8784918bad0`; `.gitignore` `e8fec1576dd781262c23c671a5a6f2a206c51c4e07f43caffdc6c445832f13b8`; `planning/ENVIRONMENT.md` `e3dc424a6bdcc903efdff5e7a26a575f0ae15232e762174e1e23112ec5785261`.
6. KNOWN LIMITATION: the external `do-all` tool still requires two distinct names to approve G5, which blocks T26–T28. Not changed. Resolve before T26; do not enter a name for a person who has not approved.

## 2026-11-29 — T02 protocol configuration (Claude Code)

- VERIFIED: `configs/protocol.json` version `1.0.0` loads through `wearsense.config.load_protocol`; canonical SHA-256 (key-sorted compact UTF-8 JSON) `3f3699db18e98d18e71327ec9d79f98bf2fa8afcb498768e7e96a281f9069012`, pinned in `wearsense/config.py`.
- VERIFIED: `.venv/bin/python -m pytest -q` → 95 passed; `compileall -q wearsense` and `pip check` clean. Expected constants in `tests/test_config.py` were written from SPEC §§6–8 and D01–D29.
- Engineering conventions are listed in `provenance.engineering_conventions`, separately from course statements (`provenance.instructor_mandates`). No numeric method constant is an instructor mandate.
- NOT FROZEN: the pin rejects unreviewed changes; the pre-test freeze and manifest (REQ-036) remain for T24/T25. The config holds the initial roster only; the audited roster is T11.
- Left to the owning tasks, not decided here: the derivation of the permutation RNG stream from seed 42 (T32) and the per-candidate reseeding point (T20). Adding either to the protocol is a pre-freeze revision.
- PENDING: G1 review by Member 1 (G1 also covers T03–T05). DEFERRED: joint sign-off (Member 2).

## 2026-11-29 — T03 CLI and synthetic-fixture scaffold (Claude Code)

- Added `python -m wearsense {preflight,run,analyze}` with argparse help. Each action validates the protocol, then exits 1 because it is not implemented. `preflight` writes nothing; `run` is refused without a non-synthetic PASS `preflight_manifest.json`; `analyze` needs saved OOF predictions.
- Added `storage.py` (atomic JSON writes, status validation, PASS gate). Synthetic status records must sit under a `smoke/` directory and are marked NON-SCIENTIFIC.
- Added `tests/fixtures/synthetic_pamap2.py` (54-column seeded rows; subject IDs ≥900; refuses output under `data/`).
- No real preflight, training or model code exists. Nothing here is a result.
- Pending: G1 review (Member 1); DEFERRED joint sign-off (Member 2).

## 2026-11-29 — T10 reconciled preprocessing audit (Claude Code) — COMPLETED on re-run

- UPDATE: the saved audit now exists. This invocation found it on disk from the interrupted earlier T10 run and regenerated it with `.venv/bin/python -m wearsense.audit --data-root data/PAMAP2_Dataset` (exit 0: 9,414 candidates = 8,437 accepted + 977 rejected). Then `.venv/bin/python -m pytest -q` → 406 passed, including the comparison of the saved CSV tables, window index and summary with a fresh computation (byte-for-byte; the PNG is only checked for existence). No code or test file was changed in this invocation.
- Outputs: `results/data_audit/preprocessing/` (five CSV tables, `audit_summary.json`, `raw_vs_filled_waveforms.png`) and `results/preprocessing/window_index.csv`. Table and index SHA-256 values are in `audit_summary.json`; the summary and PNG have no recorded hash.
- Measured totals: raw rows 2,864,056 = excluded 970,544 + accepted 1,687,400 + rejected 195,400 + tail 10,712. Missing cells in candidates 121,164 = 37,956 filled in accepted windows + 83,208 in rejected windows. Primary reasons: missing endpoint 194, run limit 122, total limit 661, `Inf` 0, interpolation 0. The 8,437 accepted equals the earlier exploratory estimate and is now a measurement.
- Class coverage: subject 103 retains no running, cycling or Nordic walking window (no source rows for these); subject 104 retains no running window (one source row). All other subject/class cells are nonzero. Relevant to D26 (T11).
- Class loss for G2: running 147 of 489 candidates rejected (subject 102: 29 of 46; subject 107: 9 of 18, leaving 9); subject 102 Nordic walking 71 of 148 rejected. No threshold was changed.
- Waveform figure viewed by Claude Code (not a student inspection): filled points lie on straight lines between the neighboring observed readings, in gaps of 2–5 rows. LIMITATION: several examples, notably running and ascending stairs, show only a low-amplitude `ankle_acc_x` signal, and the cycling and Nordic walking zooms fall in quiet stretches, so they say little about smoothing during vigorous movement. Why those stretches are quiet was not investigated. The reviewer may ask for more examples. Colors were not run through a palette validator.
- PENDING: G2 review of counts, class loss and waveforms (Member 1); DEFERRED (pending Member 2): joint signal inspection. The original partial entry below is kept as the record.

## 2026-11-29 — T10 reconciled preprocessing audit (Claude Code) — PARTIAL (superseded above)

- Added `wearsense/audit.py` (accounting by recording and original activity, reconciliation, window index, class-support matrix, per-channel missingness, raw-versus-filled waveform values and figure; fails before writing if totals do not reconcile or a raw file differs from the source manifest). Tests: `tests/test_audit.py`.
- VERIFIED (`.venv/bin/python -m pytest -q`: 404 passed, 1 failed), computing the real audit for 101–108 into a temporary directory: 9,414 candidates = 8,437 accepted + 977 rejected; primary reasons missing endpoint 194, run limit 122, total limit 661, `Inf` 0, interpolation 0; 10,712 tail rows; 2,653 accepted windows contain filled values; raw = excluded + accepted + rejected + tail rows; raw hashes equal the T04 manifest; per-recording rows and segments equal the T06 summary; per-subject/activity candidate, accepted and missing-cell counts equal the exploratory diagnostics script; plotted values for the chosen windows equal the raw files. The accepted total equals the earlier exploratory estimate; it is now measured after interpolation.
- NOT DONE: the saved audit under `results/data_audit/preprocessing/` and `results/preprocessing/window_index.csv` has not been generated, because the audit CLI was not on this run's approved command list. `test_saved_real_audit_matches_fresh_computation` fails until it is. It is left failing on purpose. No figure has been viewed, and the figure colors were not run through a palette validator.
- To complete: run `.venv/bin/python -m wearsense.audit --data-root data/PAMAP2_Dataset`, rerun the suite, then inspect the class-support matrix, accounting tables and waveform figure.
- Timestamp distributions: the T06 files in `results/data_audit/segmentation/` remain the histogram record; `source_accounting.csv` adds step minimum, median, maximum and break counts.
- ENGINEERING CONVENTIONS (for review): the window index lists all candidates with an `eligible` flag (consumers must filter on it); waveform examples are one window per active activity (IDs 4, 5, 6, 7, 12, 13, 16) with the longest gap, then most missing cells, lowest subject and row; outputs use a new `preprocessing/` subfolder so exploratory `results/data_audit/` files stay untouched.
- PENDING: G2 review of counts, class loss and waveforms (Member 1); DEFERRED (pending Member 2): joint signal inspection.

## 2026-11-29 — T09 within-window interpolation and cleaned windows (Claude Code)

- Added to `wearsense/preprocessing.py`: `interpolate_signal`, `clean_window`, `build_windows`, `Window` (SPEC §5.2 record), `BuiltWindows`, `InterpolationError`, and the reason `interpolation_or_nonfinite_output` (one new screening-audit column). Tests: `tests/test_interpolation.py`.
- Each eligible block is filled per channel, linearly against its own actual timestamps, between observed readings; then cast to a read-only `float32` copy. Ineligible blocks are refused. A nonfinite filled or cast value rejects the window with the new reason. No smoothing, extrapolation, resampling or normalization; source arrays are unchanged.
- VERIFIED: hand case t=(0,.01,.03), v=(2,NaN,8) → 4. Changing rows outside a window does not change its output. On the real files (101–108) all 8,437 eligible windows are finite `float32[200,18]`; observed readings equal their `float32` cast; filled values match a separate two-point reference; retained start rows, missing counts and longest runs equal the exploratory diagnostics; no window failed at interpolation. That file's 11-class rows have 5,784 retained windows with no missing cell, so 2,653 retained windows contain filled values.
- Waveform peaks: for every retained window and channel, cleaned maximum and minimum equal the raw observed maximum and minimum (as `float32`).
- STUDY LIMITATION: linear filling cannot exceed the bracketing readings, so a true peak inside a gap is unrecoverable and active movements may be dampened. The peak check above does not measure this.
- Not done: waveform plots, the reconciled audit and any saved window index (T10). Pre-existing `results/data_audit/` files untouched.
- PENDING: G2 review including waveforms (Member 1); DEFERRED (pending Member 2): sample waveform review.

## 2026-11-29 — T08 missingness and nonfinite eligibility (Claude Code)

- Added to `wearsense/preprocessing.py`: `screen_signal`, `screen_windows`, `eligible_windows`, `Screening`, `ScreenedWindow`, `screening_row` (`SCREENING_COLUMNS`). Tests: `tests/test_missingness.py`.
- Rules (SPEC §6.3, limits and precedence from the protocol): reject selected-channel `Inf`, any `NaN` at time step 0 or 199, a per-channel `NaN` run above 5, or more than 36 `NaN` cells; 5 and 36 are accepted. All four flags are stored; the primary reason is the first failed rule in the order above.
- ENGINEERING CONVENTION (for review): `Inf` is not missing data. It is counted separately, adds nothing to the `NaN` total and ends a `NaN` run.
- VERIFIED on the real files (101–108): for every one of the 9,414 candidate windows, `NaN` count, longest run, endpoint flag and eligibility equal the exploratory `results/data_audit_missing_runs/window_gap_diagnostics.csv`; no candidate window holds `Inf`. It follows from that file's 11-class rows that 8,437 windows are eligible and 977 rejected, with primary reasons: missing endpoint 194, run limit 122, total limit 661, `Inf` 0. The 8,437 equals the SPEC §6.4 estimate.
- These are screening counts, **not** final retained windows: interpolation and the output check (T09) can still reject, and the reconciled audit with participant/class coverage is T10. No real audit file was written.
- PENDING: G2 review (Member 1).

## 2026-11-29 — T07 canonical candidate windows (Claude Code)

- Added to `wearsense/preprocessing.py`: `CandidateWindow`, `SegmentTail`, `RecordingWindows`, `build_candidate_windows`, `make_window_id`, `write_window_index`. Tests: `tests/test_windows.py`.
- `window_id` is `<source_file>:<start_row>-<stop_row>` (0-based, stop exclusive). `signal` is a read-only `float64` view of the 18 raw channels; no screening, filling, casting or normalization (T08–T09).
- VERIFIED on the real files (101–108): 9,414 candidate 11-class windows; 10,712 discarded tail rows; 200 × 9,414 + 10,712 = 1,893,512 allowed rows. Windows (tail rows) per subject: 101 1178 (1445), 102 1244 (1287), 103 866 (1138), 104 1150 (1421), 105 1317 (1309), 106 1243 (1240), 107 1157 (1376), 108 1259 (1496).
- References: counts summed by hand from the T06 `segments.csv`; every window re-read from the raw files (200 consecutive rows, one allowed activity, valid steps, 18 values, end times); row spans and activities identical to the 11-class rows of the exploratory `results/data_audit/candidate_windows.csv`. The total agrees with the SPEC §6.4 estimate of about 9,414. These are candidates, **not** eligible or retained windows.
- Subject 104's one-row running segment yields no window (all tail), so subject 104 has no running candidate window (relevant to coverage and D26).
- No real index file was written: `write_window_index` is exercised on synthetic data only, and the saved audit belongs to T10. Pre-existing `results/data_audit/` files untouched.
- PENDING: G2 review (Member 1).

## 2026-11-29 — T06 segmentation and timestamp audit (Claude Code) — COMPLETED on re-run

- UPDATE: generated the audit on re-invocation with `.venv/bin/python -m wearsense.preprocessing --data-root data/PAMAP2_Dataset --out-dir results/data_audit/segmentation`. Output: 8 recordings, 102 segments. Four files were written: `segments.csv`, `timestamp_discontinuities.csv`, `timestamp_step_histogram.csv` and `segmentation_summary.csv`.
- Real step distribution: in all eight files every adjacent step (2,864,048 in total) falls in (0.009, 0.011] s. Min, median and max are 0.010000000 s in every file. There are 0 non-increasing steps, 0 steps above 0.02+1e-6 s and 0 time-only breaks, so the 0.02 s rule causes no fragmentation. Every segment boundary is a label change (`activity_change`, mostly together with `excluded_activity` at the 0/24 transitions). Segments per subject: 13 for 101, 102 and 104–108; 11 for 103.
- One segment is shorter than 200 rows: subject 104 rows 329575–329576, 1 row of activity 5 (running). It is the last row of the file and follows excluded rows. Subject 104 has no other activity-5 segment. This is a source fact; T07 will produce no window from it. It also bears on class coverage and the D26 contingency (T09). Nothing was removed or adjusted.
- VERIFIED: `tests/test_segments.py` 33 passed. Full suite 224 passed. `test_saved_real_audit_matches_fresh_computation` now passes.
- G2 evidence: the threshold looks feasible on these data. The G2 decision is still Member 1's (PENDING). The original partial entry below is kept as the record.

## 2026-11-29 — T06 segmentation and timestamp audit (Claude Code) — PARTIAL (superseded above)

- Added `wearsense/preprocessing.py`: `segment_recording` splits each recording into same-activity runs of allowed rows. A break happens at the file boundary, any activity change (including into or out of excluded rows), a step ≤0, or a step >0.02+1e-6 s. Rows are never reordered, deleted, repaired or bridged. Every adjacent pair with a label change or an out-of-range step is recorded with its reasons. The CLI `python -m wearsense.preprocessing` writes `segments.csv`, `timestamp_discontinuities.csv`, `timestamp_step_histogram.csv` and `segmentation_summary.csv` to `results/data_audit/segmentation/`. Tests: `tests/test_segments.py`.
- VERIFIED: full suite 223 passed, 1 failed. Synthetic tests cover 0/24 transitions, duplicate and reversed timestamps, steps of 0.02/0.0200005 (kept) and 0.020002/0.021 (split), file boundaries, and agreement with an independent row-by-row loop on random recordings. On all eight real files (101–108), every segment has one activity, has every step in (0, 0.02+1e-6] s, and the segments together cover exactly the allowed rows.
- NOT DONE: the real timestamp-feasibility audit was not generated or inspected. The audit CLI is not on this run's approved command list, and reading the test's temporary output was denied. `test_saved_real_audit_matches_fresh_computation` fails until the audit is generated. It is left failing on purpose.
- To complete: run `.venv/bin/python -m wearsense.preprocessing --data-root data/PAMAP2_Dataset --out-dir results/data_audit/segmentation`, rerun the suite, and inspect the step histogram, time-only breaks and short-segment rows before G2. Pre-existing files in `results/data_audit/` are untouched.
- No threshold was changed. PENDING: G2 review (Member 1).

## 2026-11-29 — T05 row parser, 18 channels, 11 labels (Claude Code)

- Added to `wearsense/data.py`: `RowSchema` (channel dictionary and label mapping, from the protocol only), `parse_recording`, `load_cohort_recording`, read-only `Recording`, `ParseError` with file and line. Tests: `tests/test_parsing.py`.
- VERIFIED: `.venv/bin/python -m pytest -q` → 191 passed, none skipped. All eight cohort files (101–108) parse under the 54-field rules; line counts, every 997th row and the last row match an independent reading of the 18 columns; no selected-channel `Inf`; all activity IDs are listed in the readme; file hashes equal the T04 manifest afterwards. Subject 101 lying rows have median accelerometer norm within 8.8–10.8 m/s² and median gyroscope norm below 0.5 rad/s at all three IMUs.
- Mapping cross-checked by Claude Code against the local `readme.pdf` §II.1–II.2 (1-based columns 5–7, 11–13, 22–24, 28–30, 39–41, 45–47; the 11 activity IDs and names). This is not the Member 2 cross-check, which is DEFERRED.
- ENGINEERING CONVENTIONS (for review): every one of the 54 fields must be numeric; only the exact token `NaN` marks a missing value; any integral activity ID outside the mapping is excluded rather than rejected; the parser stops at the first invalid row; `Inf` in an unselected column is not logged; signals stay `float64` until the T09 cast to `float32`.
- Not done here: timestamp order and gaps (T06), windows and missingness (T07–T08), the preflight audit (T10, T12). No result files written.
- PENDING: G1 review (Member 1).

## 2026-11-29 — T04 source inventory (Claude Code) — COMPLETED on re-run

- UPDATE: the manifest was generated on re-invocation with `.venv/bin/python -m wearsense.data --data-root data/PAMAP2_Dataset --out results/data_audit/source_manifest.csv`. Output: 8 source files selected; `Protocol/subject109.dat` reported present but excluded. Full suite: 150 passed. Hashes in `results/data_audit/source_manifest.csv` (subject101 80b3fffd…, subject108 81ce6b21…; full values in the file). The original partial entry below is kept as the record.
- Provenance: source UCI PAMAP2, DOI <https://doi.org/10.24432/C5NW2H>. Acquisition date and dataset version label of the local copy: UNKNOWN (not recorded; Member 1 may supply them). The local `readme.pdf` is identified by its size and SHA-256 in the manifest. Authenticity against a publisher-issued checksum was not checked; the hashes identify the local files.
- PENDING: G1 review (Member 1); DEFERRED joint sign-off (Member 2).

## 2026-11-29 — T04 source inventory (Claude Code) — PARTIAL (superseded above)

- Added `wearsense/data.py` (read-only inventory of Protocol subjects 101–108 from the protocol cohort; streamed SHA-256; fails on missing, empty, non-file or unreadable sources; reports 109/Optional files as present-but-excluded) and `tests/test_inventory.py`.
- VERIFIED: 149 of 150 tests pass, including 14 inventory tests on synthetic trees.
- NOT DONE: `results/data_audit/source_manifest.csv` has not been generated. Running the CLI was denied by the session's permission mode, so no real raw-file hashes exist yet. The regression test `test_committed_manifest_matches_real_files` therefore fails until the manifest is generated. It is left failing on purpose.
- To complete: `.venv/bin/python -m wearsense.data --data-root data/PAMAP2_Dataset --out results/data_audit/source_manifest.csv`, then rerun the suite. Record the eight hashes here.
- PENDING: G1 review; DEFERRED joint sign-off (Member 2).

## 2026-12-07 — T11–T17 direct implementation batch (Claude Code)

- APPROVED (owner instruction, 2026-12-07): direct implementation without do-all; no pauses for administrative review between T11 and T17; automated acceptance tests and recorded evidence instead. No primary experiments in this batch. This is **not** a recorded G3 or G4 human approval.
- T11: recovered split work integrated (`6820396`). Roster and audit tables regenerated byte-identical. 8 folds, no D26 replacement. Test subject 103 has 8 of 11 classes, 104 has 10.
- T12: `python -m wearsense preflight` on real data: PASS, 9,414 candidates = 8,437 eligible + 977 rejected; no models fitted. Record: `results/preflight_manifest.json`.
- T13–T14: eight training-only scalers in `results/normalization/`; feature map in `results/preprocessing/rf_feature_map.json`; no zero-variance channel. T15: `wearsense/evaluation.py`. T16: `wearsense/rf.py`. No real-data model fit.
- T17: `python -m wearsense.smoke` (NON-SCIENTIFIC, 10-tree forests, synthetic data, git-ignored `results/smoke/rf/`). Its score of 1.000 reflects separable synthetic classes only.
- Engineering choices: `normalization.py`, `features.py`, `rf.py` separation as recorded 2026-11-24 item 3; added `preflight.py`, `synthetic.py`, `smoke.py`; preflight record is `results/preflight_manifest.json` (PLAN names `results/manifest.json`, left for T24).
- `tests/test_cli.py`: assertions that preflight is an unimplemented stub were replaced by assertions on its FAIL behavior, because T12 implemented the command. `run` and `analyze` refusals unchanged.
- OPEN: SPEC §10.3 item 4 (neural smoke minibatch loss and gradient) cannot run before T18–T21; required before G5. The preflight manifest records code hashes but is not the freeze (T24–T25).
- PENDING: owner review of G2–G4 evidence. DEFERRED (pending Member 2): split, preprocessing and metric cross-review.

## 2026-12-07 — Team ownership restored (owner instruction)

- Reported by Member 1: Member 2 confirmed participation, asked to follow original PLAN.md ownership and will implement the LSTM and other assigned tasks independently. No written statement from Member 2 is stored in the repository.
- Supersedes the 2026-11-29 ownership and review override going forward. Joint approval is required again at G5.
- For Member 2 to review: under the override, AI-assisted implementation already covered T11 and T15 (Member 2 owner in PLAN) and the shared T14, T16, T17. These are not Member 2 work and are not Member 2 approved.
- Member 1 development branch: `member1/cnn`, from `main` at `b2356b7`.

## 2026-12-07 — T18, T20 (Member 1 part), T21 (independent part) (Claude Code, branch `member1/cnn`)

- DEVIATION/ENGINEERING CONVENTION (pending Member 2 review): neural training uses 1 PyTorch CPU thread. With 2 threads, identical seeded CNN-1 runs ended with different weights (max difference 3.8e-05 after two epochs of 200 synthetic windows); 1 thread, or oneDNN disabled, gave identical results over 6 runs. 1 thread was faster than disabling oneDNN. The failing repeatability test was fixed at the cause, not loosened. LSTM determinism is not yet tested.
- Seeding point: `seed_everything(42)` immediately before constructing each fold/candidate model; loader generator seeded 42. Not added to `configs/protocol.json`.

## 2026-12-07 to 2026-12-08 — Member 2: environment, data, G4 status, T19 (Claude Code, branch `member2/lstm`)

- Branch: `member2/lstm` created from `member1/cnn` at `d7a17f3` as `HANDOFF_MEMBER2.md` specifies; `member1/cnn` and `origin/member1/cnn` still at `d7a17f3` after `git fetch` (2026-12-08).
- Environment (Member 2): macOS 15.8.3 on Intel x86_64 cannot install the pinned `torch==2.15.0+cpu` (no macOS x86_64 wheel after torch 2.2.2). Member 2 chose a Linux container. Installed with Member 2's approval: colima 0.10.3 and Docker CLI 29.10.1 (VM: 2 CPUs, 4 GiB). Image `wearsense-dev:py3.11.18` = `python:3.11.18-slim` (linux/amd64) plus `git` (the environment tests call git). `.venv` built in the container from the unchanged `requirements.txt` with pip 26.3: Python 3.11.18, torch 2.15.0+cpu, numpy 2.2.6, scikit-learn 1.9.1, pandas 2.2.3; `pip check` clean; CUDA unavailable. Same Linux wheels as Member 1; a different CPU and container host, so bitwise equality with Member 1's runs is not claimed. Tests run as root in the container, so `tests/test_inventory.py:83` (mode-000 file) always skips there.
- Data (Member 2, 2026-12-08): PAMAP2 downloaded by Member 2 to `data/PAMAP2_Dataset/` per README (git-ignored; mounted read-only for tests). Verified with `shasum -a 256` and file sizes: `Protocol/subject101.dat`–`subject108.dat` and `readme.pdf` match `results/data_audit/source_manifest.csv` exactly. `subject109.dat` and `Optional/` are present and excluded as specified.
- DECISION (Member 2, 2026-12-07): T19 proceeds while G4 (T13–T17) is unsigned. G4 status for T19: **CONDITIONAL**. G4 is not passed: the owner's G2–G4 review is still PENDING and no student has recorded G4 PASS. Basis: T19 is model code tested on random tensors and does not consume T13–T17 outputs. Condition: G4 must be signed (PASS) before T23, the first task that feeds T13–T17 outputs into the LSTM, and in any case before G5. Member 1 agreement to this sequencing: **not yet obtained**.
- T19 (REQ-018): LSTM section of `wearsense/models.py` (`SensorLSTM`, `make_lstm`; line-by-line comments at Member 2's request; CNN section unchanged) and `tests/test_lstm.py`. One forward-only `nn.LSTM(18, h, num_layers=1, batch_first=True)`, h = 32/64/128; final hidden state `h_n[-1]` → separate `Dropout(0.3)` → `Linear(h, 11)` raw logits; zero initial state on every call. The factory refuses protocol settings other than the approved single-layer, forward-only, final-hidden-state, state-reset design (not checked by `config.py`).
- T19 evidence (container): `pytest -q tests/test_lstm.py` 13 passed (shapes, layer settings, independent parameter count, finite weighted-CE gradients, hand-computed 200-step LSTM recurrence matches the model, no state carried between batches or windows, head dropout ~30% in train() and identity in eval(), rejected layouts/candidates/unapproved settings). Three deliberately broken variants (mean-pooling, dropout removed, state carried between batches) were each caught. Full suite before T19 without data: 455 passed, 51 skipped; after T19 without data: 468 passed, 51 skipped; after T19 **with real data: 518 passed, 1 skipped (root-only skip above), 0 failed** (2 h 09 min). `configs/`, `planning/`, `wearsense/training.py`, `wearsense/storage.py` unchanged; `configs/protocol.json` SHA-256 `700a11cc4f871cc780c82320ebf15baeace1774fc256ed83c1987d3c97705425` unchanged. Reviewed file hashes: `wearsense/models.py` `857330e974cccf65d8f3383a81058afb0888992a974174c26df7f4e240f39547`, `tests/test_lstm.py` `3f07c33640352c0329bb1e5a401031bf1388ba88fc8df52acee5db7deb44637d`.
- T19 review: **APPROVED by Member 2 (student reviewer), 2026-12-08**, as reported by Member 2 to Claude Code. Member 2 is the task owner; the code was written by Claude Code under Member 2's direction, and PLAN's usual cross-review by the other model lead was not used, by Member 2's choice. This approves the T19 task only: it is **not** a G4 or G5 sign-off. G5 still needs both students.
- OUT OF T19 SCOPE, still open: rerun `tests/test_training.py` and the repeatability test with the real LSTM and add it to the SPEC 10.3 item 4 loss/gradient check (`HANDOFF_MEMBER2.md` integration items 2–3; T20/T21 acceptance). Member 1 to be informed of the `models.py` edit.
- Preflight (Member 2 instruction, 2026-12-08): rerun in the pinned container environment (`.venv/bin/python -m wearsense preflight --data-root data/PAMAP2_Dataset --out results`, data mounted read-only): **PASS**, 9,414 candidates = 8,437 eligible + 977 rejected, 8 folds, no models fitted. `results/preflight_manifest.json` rewritten at 2026-12-08T14:18:05Z; its environment block records the pinned set (Python 3.11.18, numpy 2.2.6, scikit-learn 1.9.1, joblib 1.6.0, torch 2.15.0+cpu). Relative to the committed manifest only `created_utc` and the `models.py` code hash (T19 version, `857330e9…`) differ. Not a G3 or G5 approval. `.gitignore` now ignores `.DS_Store`.

## 2026-12-08 — T22: strict-best epochs, three-way selection, fit logs (Claude Code, branch `member2/lstm`)

- Scope: REQ-022, REQ-023, REQ-024, REQ-030. Owner Member 2; reviewer per PLAN: Member 1. No primary fits; no real data used by T22 code or tests.
- Preconditions: T16 implemented (under G4, still unsigned; Member 2's recorded condition requires G4 PASS before T23). T20 and T21 implemented by Member 1 but **not accepted**: Member 2's T20 statistics check and T21 LSTM cross-review are outstanding. No hard gate blocked T22; T22 acceptance depends on those reviews.
- ENGINEERING CHOICE (pending Member 1 review): new module `wearsense/selection.py` instead of a section in `wearsense/training.py` (PLAN path), as `HANDOFF_MEMBER2.md` allows, so Member 1's shared file is unchanged. `training.py`, `storage.py`, `rf.py`, `configs/` and `planning/` unchanged. Line-by-line code comments at Member 2's request.
- Implemented: `EpochPolicy`/`scan_history` (strict `>` improvement, earliest tied epoch kept, ties and drops count toward patience 10, cap 60); `train_candidate` (calls T21 `run_epoch`, saves a checkpoint only on strict improvement, fills `checkpoint_saved` and `stop_reason`, restores the best-epoch weights, records NaN/Inf loss, logits, gradient or score as FAILED with no score); `choose_candidate`/`select_family` (highest best-epoch validation macro-F1, exact ties to the simplest configuration, all losing scores and reasons kept; refuses missing, duplicate, unknown or mixed-fold candidates, scored FAILED candidates, invalid scores and missing or changed NN checkpoints); `rf_results` (RF single validation score per candidate, same winner and reason as `rf.select_candidate`); `TRAINING_RUN_COLUMNS`, `SELECTION_COLUMNS`, `training_run_row` (six training subjects, separate validation subject, nonnegative runtime, per-candidate `config_sha256`), `expected_keys_for_fold`, `fit_key_problems`, `write_log_csv` (exact schema; synthetic only under `smoke/`). No function takes test data; selection cannot train or refit.
- INTERPRETATION (pending review): SPEC §9 states the all-candidates-failed case (fold-family INCOMPLETE, no winner). For a partial failure, T22 selects among the completed candidates and names the FAILED ones in the winning reason. Patience reached at epoch 60 is recorded as `patience`. Best weights are restored from an in-memory copy verified identical to the saved checkpoint; T25 should reload the checkpoint from disk before test inference.
- Evidence (pinned container): `pytest -q tests/test_selection.py` **26 passed** (89 s). Independent reference rule (best = first epoch holding the prefix maximum; stop when epoch − best = 10, or at 60) agrees on 500 random tie-heavy histories and on scripted cases (ties, epoch-1 winner, improvement on the 10th stale epoch, cap). Five deliberately broken variants (≥ instead of >, patience off by one, no restore, ties to the most complex candidate, missing-checkpoint check removed) were all caught. Full suite with real-data tests skipped (empty `data/` mount): **494 passed, 51 skipped, 0 failed**; the 51 data-pipeline tests are UNEXECUTED for this change (T22 does not touch that code). `compileall` and `git diff --check` clean.
- Synthetic mini-fits (NON-SCIENTIFIC; 66 training / 33 validation synthetic windows, seed 42, real CNN/LSTM, real checkpoints under a temporary `smoke/`): CNN-1/2/3 stopped by patience at epochs 19/15/12 with best epochs 9/5/2, all F1 1.0 → exact three-way tie → CNN-1 (simplest). LSTM-1 cap 60, best epoch 54 (0.5740; last 0.5506); LSTM-2 cap 60, best 56 (0.9688); LSTM-3 patience at 26, best 16 (0.6465; last 0.5701) → LSTM-2. For every candidate the reference rule gave the same best and stop epochs, the restored model re-scored exactly its best F1, the checkpoint reloaded from disk had identical weights, optimizer steps = epochs run × 2 batches, and selection ran with training and RF fitting blocked.
- Hashes: `wearsense/selection.py` `5ac5e07d59ca387cfad14d349177f2687522868ceb70e6a084c12fb69b256d87`, `tests/test_selection.py` `8e5f1d75a9d5a5599b88f67f3fcfb4fdbf04b7dd061438412fc5d70bf0d5d98e`; `configs/protocol.json` unchanged (`700a11cc…`).
- Status: T22 ready for review. Member 1 review: **PENDING**. G5 checkpoint for T22: **CONDITIONAL** (needs Member 1's T22 review and Member 2's T20/T21 reviews; G5 itself needs both students). Not a G4 or G5 sign-off.
- Open: `results/preflight_manifest.json` code hashes do not yet include `selection.py` (next preflight run adds it); Member 1 to be told about the new module and asked whether it should move into `training.py`.

## 2026-12-08 — Member 2 review of T11–T17; G3 PASS, G4 PASS (branch `member2/lstm`)

- Review: Member 2 reviewed T11–T17 (built by Member 1 with Claude Code while Member 2 was recorded inactive; listed in `HANDOFF_MEMBER2.md` and `EXECUTION_CHECKPOINT.md`). Result: **APPROVED by Member 2, 2026-12-08**, as reported by Member 2 to Claude Code. Items examined were not itemized for this record. Reviewed state: commit `99d89cf`. The files below are unchanged since Member 1's `d7a17f3`, except `results/preflight_manifest.json`, rewritten by Member 2's 2026-12-08 preflight rerun (PASS, 8,437/9,414; only `created_utc` and the `models.py` code hash differ; see the 2026-12-07 to 2026-12-08 entry).
- T11: the approval covers the committed roster (`configs/loso_folds.csv`), which was regenerated byte-identical after the interrupted 2026-12-01 run (`EXECUTION_CHECKPOINT.md`). It does not cover the interrupted run itself.
- Files and SHA-256 hashes checked (computed 2026-12-08 at `99d89cf`, working tree clean for these paths):
  - T11: `configs/loso_folds.csv` `4fd5033130bea1e1a87d26aa3ef5d358eaf300527248a0ebd9db80f13cb2748f`; `results/data_audit/splits/d26_candidates.csv` `0d70f24293cb03981d4b92adc567193b5e4517ac9d5e14b595f71914592b822a`; `results/data_audit/splits/fold_class_support.csv` `8d82d9298d586536974214c1e07488580e0ff6d94bb1d86a50355a893d4549c5`; `wearsense/splits.py` `80e179b21cbd29fbb756774b452f7c5f5b255c2c2bc86ae7ca3d570d0a48a4ed`; `tests/test_splits.py` `3d7562ad51fa96d67a2e9e8a336e3058581654da57ce092672263f001ebf825e`
  - T12: `wearsense/preflight.py` `e71b65028f1510fb960e16022cd351a06eb0c27bec2f6efa3d6bf6acd04e06c8`; `tests/test_preflight.py` `394ce2efc38927b1728b031cde0718242b6f41fd4c61a9aa9d662f34b1ddaf56`; `results/preflight_manifest.json` `0c3ad9e78cc6db15a5e04ef87fd03b24476644d8558b548216fba5a6413aa9f6`
  - T13: `wearsense/normalization.py` `1bdeceab869a279b4b49c640b0345d338746a96902dcc86fd5bba7c3ae91b684`; `tests/test_normalization.py` `19b21d46be6a928a11595aa14ca993558841ab14d471ed6ea1a2e92af446b05e`; `results/normalization/fold_101.json` `bcae9a0c9ea79af2ae31482a744470eaeeb596c586b58b597ac3cc32edc0d915`; `fold_102.json` `a4016bf7f4ae80513af925327f59813b3fb2e38df5ab86601b559ea0924b5d8b`; `fold_103.json` `69f22856b23d93ec6a4ce010f8f32ff875c521955dd36e7290fd8d90fab09950`; `fold_104.json` `34f2d67241e023c4924f0d5223b631b46f762bdb4ebe9ec47e5b020a068550e9`; `fold_105.json` `bcf57babedbc8b03b02d651b5ba4895d8ad9bbdb086bd1341d4b4f021bf285f2`; `fold_106.json` `3dfe58fff16386f89a868e4b01e393d74dd4ee8d335767112b53b310fa74d900`; `fold_107.json` `9d7304f0dfbf0538e51a1b98c5c63b28ce2731167c922aaea76739ea91fa2781`; `fold_108.json` `95aa8fac16a85a096826d0e9958653dad7f0edc9771d14a528b5300aefc68db6`
  - T14: `wearsense/features.py` `356fa2dba82787d2d138513858ff553c583733d751776eb6e12b895fa9d18107`; `results/preprocessing/rf_feature_map.json` `2e3eef7b8de24c4b27d4cc0d4a5510fcab58e4d75f2570827228e21c6dc8560c`; `tests/test_features.py` `e723704eb3a5b1ae94a539c39da3b175ff4b310dd393a5cd791f0f45f725ec4e`
  - T15: `wearsense/evaluation.py` `2dcbf961823969ceb73ec2eb7c4df660363fb3c07ae9e125532de28a09365d46`; `tests/test_metrics.py` `befed6502c19acf765b7daac846c214c17557721d3c378aeb954cb47a07b90b2`
  - T16: `wearsense/rf.py` `fbd334aa70b3d8a5e98d66d6ce2946b30115f1edad2ef9408c45f4172c52fe2d`; `tests/test_rf.py` `203756cf70491bdc1313ed67dc5fa9c45d230ea12c6fbf0de72f97ad530ad956`
  - T17: `wearsense/smoke.py` `2f994550be4dd9f90d6a06dfa52f97b6a972ce796440f8aaf814c7ed672f5139`; `tests/test_rf_smoke.py` `807c0ec90e42f266ec433bd319ca0c45acf9978813bceae9d1fbd99338a5d61f`
- **G3 — Real preflight and split validity (T11–T12): PASS**, recorded by Member 2, 2026-12-08. Evidence: committed eight-row 6/1/1 roster with 0 D26 replacements, fold class support (11 classes in every training and validation set), preflight PASS 8,437/9,414 in the pinned container on 2026-12-08.
- **G4 — Shared baseline and metrics (T13–T17): PASS**, recorded by Member 2, 2026-12-08.
- Member 1 built T11–T17. Member 2 records both PASS decisions; Member 1 to be informed.
- The CONDITIONAL G4 status recorded for T19 and T22 (G4 PASS required before T23) is now cleared. The other conditions on T22 are unchanged: Member 1's T22 review is still pending, and so are Member 2's T20 statistics check and T21 LSTM cross-review.
- Not a G5 sign-off. Synthetic RF results remain NON-SCIENTIFIC.

## 2026-12-08 — Member 2 review of T20 and T21; LSTM integration checks (branch `member2/lstm`)

- Review: T20 (training-only class weights, seeding) and T21 (shared NN epoch loop), built by Member 1. Result: **PASS, recorded by Member 2, 2026-12-08**, as reported by Member 2 to Claude Code. Items examined were not itemized for this record.
- Member 2 accepts the 1-CPU-thread neural training convention (Member 1, 2026-12-07); the DEVIATION/ENGINEERING CONVENTION pending Member 2 review is now reviewed.
- LSTM integration (`HANDOFF_MEMBER2.md` items 2–3; SPEC 10.3 item 4): new `tests/test_lstm_training.py` (Member 1's test files unchanged). It reruns the `tests/test_training.py` shared-loop checks with the real LSTM-1/2/3 instead of `_StandIn` (one epoch, clip after backward and before step in train mode, dataset-wide weighted validation CE in eval mode, non-finite output raises), checks seeded LSTM repeatability on the `tests/test_loss_seed.py` pattern (bit-identical loss, initialization and final weights for each candidate, independent of candidate order and unrelated RNG use; 1 thread), and adds the LSTM to the real-batch loss/gradient check (64 fold-1 training windows, all three candidates, finite logits, loss and gradients; no step, no fit).
- Evidence (pinned container): without data, 9 passed, 1 skipped (real-data test); with real data, **10 passed** (299 s). Three deliberately broken copies of `training.py` (evaluation in train mode, no PyTorch seed, step before clip) failed 4, 3 and 1 tests; the unchanged copy passed. `wearsense/training.py` and `wearsense/models.py` unchanged.
- Hashes: `tests/test_lstm_training.py` `2fc9a06d869130833876038e78bc34f9302cefd6ddf0332c949e52996d5fb874`; reviewed `wearsense/training.py` `045d057532f42a96b38f7d4d58003074260669c90d1e06cd3c754ceabc7664f9`, `tests/test_training.py` `ba8ddc411d923c1b4ac5d8c06119c1d10c456f251dbfe284a0fb37a922bfc760`, `tests/test_loss_seed.py` `8f9c0fd0feef5929d2dc6494d7ccf7ec266c44dcfdc861e50921110e8827a300`; `wearsense/models.py` `857330e9…` (T19, unchanged).
- T22 conditions: the Member 2 T20/T21 reviews are now done. Member 1's T22 review is still PENDING. Not a G5 sign-off.

## 2026-12-08 — Integration and pre-freeze engineering (Claude Code for Member 1, branch `integration/primary`)

- `integration/primary` created from `member2/lstm` at `478fb6c` (contains `member1/cnn` `d7a17f3`). Member branches and PR #1 left unchanged. This is not Member 1's T22 review.
- ENGINEERING CONVENTION (needs both students' acceptance at G5): `seed_everything` now calls `torch.set_flush_denormal(True)`. Random-data timing, 1 thread: LSTM-128 about 2.0 s per 64-window batch without and 0.13 s with it; LSTM-64 0.56 vs 0.046 s; LSTM-32 0.18 vs 0.016 s. Only values below the float32 normal range are affected. Changes `training.py` after Member 2's T20/T21 review hash.

## 2026-12-08 — Instructor decisions (reported by Member 1 from a conversation with the professor)

1. AI-generated implementation and figure-generation code are permitted if the students understand and can explain the work.
2. Direct neural-network interpretability is preferred.
3. 11 instead of 12 activity classes is acceptable.
4. Omitting the optional sensor comparison is acceptable.
5. Linking to the original UCI dataset instead of including it is acceptable; include the GitHub repository link in the submission.
6. The original proposal was received and approved.
7. No answer was given about a contingency if all primary fits cannot be completed.

Not covered: AI-written report prose or slides, and disclosure format.

## 2026-12-08 — T23, T25, G5 preparation (Claude Code for Member 1)

- `wearsense/runner.py`, `freeze` and `run` commands, `tests/test_full_smoke.py`. Synthetic (NON-SCIENTIFIC) eight-fold rehearsal: 72 fit keys, 24 selections, identical OOF window sets; interruption and resume reproduce the uninterrupted predictions. T23/T25 are shared tasks: **neither student has reviewed this code**.
- T24: `results/manifest.json` is assembled by the runner. Member 2 provenance validation is still open.
- `tests/test_cli.py`: the "run is not implemented" assertion became "run refuses without a freeze".
- Interrupted neural candidates restart from epoch 1 (no mid-fit resume); finished fits are skipped after hash verification.
- Compute estimate from random-data timing (1 thread, denormals flushed): per epoch CNN about 3/6/15 s, LSTM about 2/5/14 s; about 3 h for all fits at 30 epochs, 6 h at 60. Actual epochs unknown.
- **G5: NOT APPROVED.** Request: `G5_APPROVAL_REQUEST.md`. `scripts/g5_watch_and_launch.sh` freezes and launches only on both students' own approval comments.

## 2026-12-08 (night) — release candidate and post-run tools

- Release candidate `066cfe4`: real preflight PASS (8,437 of 9,414 windows), 570 tests passed, `pip check` clean. Launch path rehearsed in a scratch worktree with TEST-FIXTURE names up to the first unit; nothing was fitted; worktree removed.
- Approval watcher started 21:45 (tmux `wearsense`). G5 still NOT APPROVED.
- Added after the release commit, not part of it: `wearsense/{efficiency,attribution,reporting}.py`, `tests/test_postrun.py` (3 passed; tools also ran on a NON-SCIENTIFIC synthetic run). The full suite was not rerun after adding them. Integrated Gradients is supplementary and needs Member 2's agreement.

## 2026-12-08 (about 22:10 EST) — G5 APPROVED (verbal), release `066cfe4`

Recorded by Claude Code from Member 1's answers in the session. No GitHub comment, review or signature exists for G5.

- **Member 1:** approved freezing and launching release `066cfe4`, and stated that the T22 (`selection.py`) review and the G1/G2 data reviews are done, accepting: all fits on Member 1's laptop, flush-to-zero of denormals, the new runner, the frozen protocol.
- **Member 2:** gave verbal approval in person. **As reported by Member 1**, it covers those same four points: all 72 fits including T28 LSTM on Member 1's laptop; denormal flush; the new runner; freezing the protocol (11 classes, 8 folds, 3 configurations per family, preflight 8,437 of 9,414 windows). Member 2 has not confirmed this in writing; a written confirmation is recommended.
- Not claimed: a line-by-line code review of `runner.py` by either student.
- Instructor AI-use disposition: see the Dec 8 decisions above.
- The GitHub-comment requirement in `G5_APPROVAL_REQUEST.md` was a tooling choice, not a SPEC/PLAN rule; PLAN G5 says "Both students sign freeze" without prescribing a form.

## 2026-12-09 — Primary run ff1a7a24e9cd4f56 finished

Runner exit 0 at 00:27 EST. manifest.json: COMPLETE, 72 fits, 24 selected, no problems. Tables, ledger, scalers, histories, predictions and logs committed. Model files (171 MB, hashes in manifest.json) are not committed: ~/backups/wearsense/runs/primary/ and ~/backups/wearsense/runs/results-20261209T052711Z.tar.gz. Not yet audited (T29); no results interpreted.

## 2026-12-09 — Post-run evidence (Claude Code for Member 1; nothing here modifies primary outputs)

- T29 Member 1 part (`wearsense/run_audit.py`): **PASS**. 72 fit rows COMPLETE, one selection per fold and family, 8 scalers equal fresh training-only fits, 24 selected artifacts match manifest hashes and reproduce the saved held-out predictions, OOF has 25,311 rows = 3 x 8,437 identical window IDs with labels equal to the cohort. Freeze re-verified against the frozen source in `~/projects/wearsense-run`. Member 2's independent audit is still required for G6.
- T33 (`wearsense/efficiency.py`): `results/efficiency/`. 1 CPU thread, one warm-up and five timed passes, single laptop. The audit ran just before and may have left some background load; treat timings as descriptive.
- Supplementary CNN Integrated Gradients (`results/interpretability/`): rule fixed in `wearsense/attribution.py` before running (all test windows, true-class logit, zero baseline in normalized space, 32 steps). Median completeness error 0.010, maximum 0.055 (per-window absolute, summed attribution). Attribution is not causal importance. **Not agreed by Member 2.**
- T34 partial: loss curves for selected CNN and LSTM and an efficiency figure in `results/plots/`. Performance, confusion, paired and importance figures wait for T30-T32 (Member 2).
- Snapshot `~/backups/wearsense/20261209T154920Z` (repo bundle, worktree, run results with models; restore diffed).

## 2026-12-09 — Clean-clone reproducibility check (T35, partial; Member 1 side)

Fresh clone of `integration/primary` at `aa4b946`, new virtualenv from `requirements.txt` (system **Python 3.11.9**, not the pinned-tested 3.11.18: a deviation), real-data `preflight` PASS (8,437 of 9,414), `pytest`: 579 passed, 2 failed. Both failures (`test_raw_data_is_git_ignored`, `test_writing_under_raw_data_tree_is_refused`) came from my setup, which symlinked `data/`; both pass with a real `data/` directory. Log: `results/audit/clean_env_check_aa4b946.log`. Not done: `analyze` from frozen logs (not implemented; T30-T32), independent run by Member 2, tamper tests on the real run.

## 2026-12-09 — Joint approvals recorded (G5, T22, supplementary Integrated Gradients for CNN and LSTM)

Reported by Member 1 on 2026-12-09 (afternoon, after training finished): **both** students reviewed and confirmed the experimental methodology and explicitly approved (1) G5, (2) T22, and (3) supplementary Integrated Gradients (IG) for **both CNN and LSTM**. Recorded by Claude Code from that report; no separate written statement from Member 2 exists in the repository.

- **Timing is not changed.** These confirmations date from 2026-12-09. The primary run `ff1a7a24e9cd4f56` (2026-12-08 22:12 to 2026-12-09 00:27 EST) was launched under the verbal approval recorded on 2026-12-08. The 12-08 record stays as written.
- **Approved:** the frozen methodology as run (11 classes, subjects 101-108, 8 LOSO folds 6/1/1, 18 channels, 200-sample windows, seed 42, three configurations per family, validation-only selection, strict-best checkpoint, no refit). T22 (`wearsense/selection.py`) as implemented, including its two interpretations (partial candidate failure selects among completed ones; patience reached at the epoch cap is recorded as `patience`) and keeping it separate from `training.py`.
- **Interpretability scope now:** RF grouped permutation importance (primary, 8x18x5 = 720 repeats, unchanged); CNN IG (supplementary); LSTM IG (supplementary). IG is exploratory, not causal, and its scores are not comparable with RF permutation importance scores. IG never feeds model selection, tuning or sensor choice.
- **Approval is not implementation or completion.** Not recorded as done: LSTM IG (not implemented, not run); any T30-T32 output; Member 2's T29 audit; line-by-line review of `runner.py`.

### IG settings: what exists and what is NOT yet agreed

The approval covers the analysis scope. The numerical settings below were **not** separately agreed.
- **CNN IG, as implemented and already run** (`wearsense/attribution.py`, `results/interpretability/`; rule written by Claude Code, run 2026-12-09 before this approval): every held-out test window of each fold; target = logit of the true class; baseline = zeros in normalized space (training-set channel means); 32 midpoint steps on the straight path; summary = mean absolute attribution per channel, summed over 200 time steps, per fold and true class; completeness error recorded (median 0.010, max 0.055).
- **LSTM IG: proposed default, not implemented:** the same rule on each fold's selected LSTM checkpoint, so the two networks are treated alike. Open points to settle before running: the LSTM's completeness error and step count (convergence check, e.g. compare 32 vs 64 steps), and whether to report true-class or predicted-class target.
- Sample selection is deterministic (all windows), so no sampling seed is involved.

## 2026-12-09 — Final division of responsibilities and sequence (communicated by Member 1 on behalf of both students)

Recorded by Claude Code from Member 1's message on 2026-12-09. No separate written statement from Member 2 exists in the repository. This is an assignment record, not a record of completion or review.

**Member 2:** T29 independent audit; T30 (overall F1 per model, per-participant and per-activity scores, confusion matrices); T31 (participant-level comparisons, most common confusions); T32 (grouped RF permutation importance using the 8 saved RF models from Member 1); the `analyze` command that recreates scores and plots from saved results, **including its verification (the `analyze` part of T35 moves from Member 1 to Member 2)**.

**Member 1:** deliver the 8 RF model files and required artifacts to Member 2; T34 remaining figures from Member 2's tables and interpretability results (model comparison, per-participant scores, confusion matrices, sensor importance); supplementary Integrated Gradients for CNN and LSTM; coordinate with Member 2 on acceptability and interpretation of the neural attribution results (the instructor prefers direct neural interpretability); T35 remaining reproducibility checks and README, excluding `analyze`.

**Both, personally:** final report PDF (Introduction, Methods, Results, Conclusion, with loss curves and interpretability results), slides for a 10-minute talk with roughly equal speaking time, and the AI-use disclosure. Both must be able to explain every methodological, implementation and scientific decision. This record authorizes no AI-written report prose, slides or attestations.

**Administrative:** Member 2 gives written confirmation of approval of the 2026-12-08 launch (not yet received; not to be substituted); give the instructor access to the private repository, or make it public only if authorized and consistent with course and data rules; dataset link and repository link in the report; final ZIP via `scripts/make_submission_zip.sh`; Canvas submission; independent off-laptop protection of `~/backups/wearsense/` and other unique contents (**not yet established**: every backup is on this laptop).

**Sequence:** training complete, none planned. Member 2's tables precede dependent figures; final figures and interpretability results precede the Results section and its slides; Introduction and Methods writing starts now, in parallel; independent technical tasks run concurrently; integration, review, rehearsal, packaging and submission before 2026-12-11 3:30 PM Eastern.

**Preserved, not reopened:** G5, T22, the CNN and LSTM IG scope, the primary methodology and all earlier scientific decisions.

**Discrepancy to resolve (not decided here):** the message above refers to a "previously jointly approved" numerical IG protocol. The repository's 2026-12-09 record shows approval of the **scope** only. The CNN settings exist as implemented (all test windows, true-class logit, zero baseline, 32 midpoint steps, per-channel mean absolute attribution) and the LSTM settings are a proposed default, with two open points: the convergence check and the attribution target. Until the students identify where the numerical protocol was agreed, the implemented CNN settings plus the proposed LSTM default stand as the working protocol, and the open points stay open.

**Earlier tasks not covered by this agreement (still required, nothing reopened):** T33 efficiency (computed; Member 2 review of timing denominators pending); G6, G7, G8 and G9 sign-offs; Member 2's review of the T23/T25 runner and Member 1's review of T29/T30-T32 outputs, both per the PLAN cross-review; T36-T38 review gates; official-requirement check against the Canvas instructions on 2026-12-11.

## 2026-12-09 — CORRECTION: numerical Integrated Gradients protocol approved (communicated by Member 1 for both students)

Corrects the earlier entries of 2026-12-09 ("IG settings: what exists and what is NOT yet agreed" and "Discrepancy to resolve"), which stay in place as the historical record. Member 1 later on 2026-12-09 stated that both students explicitly approved the complete numerical protocol on 2026-12-09. Recorded by Claude Code from that statement; **no direct statement from Member 2 exists in the repository**, and the approval is dated 2026-12-09 (after training), not earlier. The discrepancy is closed: the earlier remark that the repository showed scope-only approval described the repository at that time.

**Approved protocol (supplementary, exploratory, noncausal):**
1. Both CNN and LSTM; all eight selected checkpoints per architecture.
2. All held-out test windows of each fold (deterministic; no sampling).
3. Target: the true-class pre-softmax logit.
4. Baseline: zeros in standardized (fold-scaled) input space.
5. 32 integration steps initially.
6. Convergence check: 32 versus 64 steps on a deterministic, representative subset.
7. Scientifically justified numerical completeness and attribution-stability diagnostics; raise the step count if material convergence problems appear.
8. Consistent aggregation and visualization across both architectures.
9. Reuse existing valid CNN results (the 32-step run in `results/interpretability/`, completeness error median 0.010, maximum 0.055).
10. No additional primary training unless a verified defect requires it; no influence on model selection, tuning or sensors; not comparable with RF permutation importance.

Target choice and convergence protocol are **no longer pending approval**. Details delegated to implementation, to be fixed in code and recorded before any run: the definition of the "representative subset" (must be deterministic), the stability metrics and thresholds, and the aggregation formula (the CNN summary is the mean absolute attribution per channel, summed over time, per fold and true class).

**Status (approval is not implementation or verification):** CNN 32-step results exist; their convergence check against 64 steps has **not** been run, so they are not yet confirmed valid under the approved protocol. LSTM IG: not implemented, not run. Convergence and stability diagnostics: not implemented.

**Still outstanding (verification, not methodology):** Member 2's T29 audit, T30-T32, `analyze`; Member 2's review of `runner.py` and the T33 timing; G6-G9 sign-offs by both; Member 2's written confirmation of the 2026-12-08 launch; instructor repository access; off-laptop backup; report, slides and AI-use disclosure; Canvas submission.

## 2026-12-09 — Member 2 written confirmation received (G5 launch approval and IG protocol)

Member 1 provided on 2026-12-09 the following written confirmation, stated to have been received directly from Member 2. Recorded verbatim by Claude Code; it reached this repository through Member 1, not from Member 2's own account.

> I confirm that I reviewed and verbally approved the WearSense experimental methodology and training launch on December 8, 2026. I also confirm our subsequent agreement on the implementation decisions, including the Integrated Gradients protocol for both CNN and LSTM.

- **Received:** 2026-12-09, about the verbal approval given 2026-12-08. Dates are not changed: the launch (2026-12-08 22:12 EST) was made under the verbal approval, and the later approvals (G5/T22/IG scope and numerical IG protocol) remain dated 2026-12-09.
- **Satisfied:** the requirement for Member 2's written confirmation of the 2026-12-08 launch approval. Superseded wording: "not received" in the 2026-12-09 `TASK_STATUS.md` and handoff entries.
- **Not implied by this statement:** completion of any review or task. Still outstanding: Member 2's T29 audit, T30-T32 and `analyze`, review of `runner.py` and T33 timing, G6-G9 sign-offs, IG implementation and convergence verification, report, slides, AI-use disclosure, instructor access, off-laptop backup, submission.

## 2026-12-09 — PAUSE checkpoint: Integrated Gradients status (Claude Code, Member 1 session)

- **CNN IG: complete.** 32 vs 64 steps on the deterministic subset (<= 8 windows per class per fold at evenly spaced ranks): PASS on all four pre-declared criteria (completeness rel. error median 0.0024, p95 0.013; map rel. L1 change median 0.0018, p95 0.0054; profile Pearson r median 1.0000, p05 0.99997; class-mean profile change median 0.0010, max 0.0054). Final 32 steps, all held-out windows, 8 checkpoints. Files: `results/interpretability/cnn_*`. The earlier CNN CSV was regenerated by the same rule (previous version is in git history).
- **LSTM IG: NOT converged; no LSTM attribution table exists.** Thresholds were fixed in `wearsense/attribution.py` before the run and were NOT relaxed. Comparisons S vs 2S for S = 32, 64, 128, 256 all FAILED completeness, map-stability and profile-agreement criteria. Median completeness relative error fell only 0.51 -> 0.45 -> 0.35 -> 0.30; share of windows above 0.25 fell 0.68 -> 0.54; median profile r 0.989 -> 0.998 but 5th percentile only 0.68 -> 0.77. Folds 4 and 8 are worst. The all-window run (256 steps) was started automatically by the code and was stopped by the user's pause request before finishing. Details: `results/interpretability/lstm_ig_convergence_diagnostics.json`, per-window values `lstm_ig_convergence_windows.csv`.
- **Next (needs a decision, not more blind compute):** diagnose whether the failures are concentrated in windows with small |F(x)-F(0)| (denominator) or reflect non-smooth LSTM gradients; any change to criteria or baseline is a protocol amendment requiring both students' approval before rerun. Otherwise report LSTM IG as "did not meet numerical convergence" and do not present LSTM attributions.
- Untested/unrun code at this checkpoint: `ig_heatmaps` (reporting.py) and `write_provenance` (attribution.py).

## 2026-12-09 — LSTM IG convergence diagnosis (Claude Code, Member 1 session); amendment PROPOSED, not approved

- **Test:** fold 4 selected LSTM, 17 deterministic subset windows, float32 vs float64, S = 32/128/512. Float64 reproduces float32 to 4+ digits (median absolute completeness error 1.476 / 0.537 / 0.562 at 32 / 128 / 512 steps; median |F(x)-F(0)| 2.55). So: **not a precision defect, not a denominator artefact** (error is large in absolute terms), and the error is **non-monotone in steps** (128 better than 512), i.e. the integrand along the straight path alpha*x is oscillatory/non-smooth for a 200-step LSTM (gates saturate as the whole sequence is scaled), not simply under-sampled. No code defect was found; the implementation is correct for the CNN and for a linear model (tests).
- **Conclusion under the approved protocol:** the straight-path, zero-baseline, true-class-logit IG for the LSTM does not meet the pre-declared numerical criteria at 32-512 steps. Thresholds unchanged. No LSTM attributions are reported.
- **Proposed amendment for both students (needs approval BEFORE any run):** Option A (recommended, cheapest): report LSTM IG as "numerical convergence not achieved; not interpreted", keep CNN IG. Option B: add a pre-declared alternative for the LSTM only (e.g. 1000+ steps on the representative subset only, to test whether the error eventually vanishes; if not, same as A). No criteria relaxation is proposed. Compute for B is about 1 h for the subset and was not run.

## 2026-12-09 — Member 1 decision: LSTM IG reported as "numerical convergence not achieved, not interpreted" (Option A)

- **Approval record:** Member 1 approved Option A in the session on 2026-12-09, recorded by Claude Code from that statement. **Member 2's approval is PENDING and not documented**; the decision is provisional until it is. No further LSTM IG experiments; criteria unchanged.
- **Artifacts:** `results/plots/integrated_gradients_heatmaps.png` (CNN panel; LSTM panel states non-convergence, no zeros drawn), `results/interpretability/ig_provenance.json` (all 16 checkpoint hashes verified against the units; protocol, CNN convergence stats, LSTM failure, limitations). Demonstrated: CNN passes at 32 steps; LSTM fails at every tested step count; float64 = float32 on a fold-4 subset. Hypothesis, untested: oscillatory/saturating gate behaviour along the straight path.

## 2026-12-09 — T35: raw-data-tree pollution found and removed; full-suite result (Claude Code, Member 1 session)

- **Defect (verified):** `data/PAMAP2_Dataset/Protocol/` contained `SYNTHETIC_NON_SCIENTIFIC.txt` and `synthetic_subject901.dat` (timestamps 2026-12-09 11:41:52), written by the clean-clone check run (its `data/` was a symlink to this tree, so the fixture's raw-tree guard compared different paths and did not refuse). Effects: any real-data preflight classified the data as synthetic (5 test errors) and `test_writing_under_raw_data_tree_is_refused` failed. **No effect on the primary run** (launched 2026-12-08, finished before the files existed; subject101-109 `.dat` files unchanged, mtime 2026-11-20) **or on IG/efficiency results.**
- **Action:** the two synthetic files (not PAMAP2 data) were moved, not deleted, to the session scratchpad quarantine; nothing else touched. Residual risk: a clean-clone check with a symlinked `data/` can recreate them; run it with a copied or read-only data directory.
- **Tests:** full suite after the IG changes: 578 passed, 2 failed, 5 errors; all 7 traced to the pollution (5, 1) or to the new 3-value return of `integrated_gradients` (1, test updated). After the fixes the affected files pass (test_postrun, test_preflight, test_normalization, test_training, test_lstm_training: 40 passed; test_synthetic_fixtures: 9 passed). A second complete-suite run was not repeated.

## 2026-12-09 — T29 Member 2 independent audit; G6 decision (Member 2)

Written by Claude Code under Member 2's direction. Primary run `ff1a7a24e9cd4f56` (release `066cfe4`). Code at `integration/primary` 09469b3. Run in the pinned container `wearsense-dev:py3.11.18` on real data. Nothing in `results/primary/` was changed.

- **Module:** `wearsense/audit_member2.py`, written separately from Member 1's `run_audit.py` (that file was not used or changed). Tests: `tests/test_audit_member2.py`, 24 tests. Run together with `tests/test_run_audit.py`: 38 passed. Three deliberately broken copies of the run outputs were each detected.
- **Result: PASS_WITH_LIMITATIONS, 0 problems** (`results/audit/audit_member2.json`, `oof_reconciliation.csv`, `artifact_checks_member2.csv`).
  - 72 fit records COMPLETE. 48 CNN/LSTM epoch histories checked. All 24 validation-only selections recomputed and matched.
  - 8 per-fold scalers refit on training data only; they match the saved ones exactly (max abs difference 0.0).
  - 25,311 out-of-fold rows = 3 models x 8,437 windows, reconciled to the cohort. The 8,437 eligible windows (of 9,414) also match an independent preflight run.
  - 8/8 RF models: the sha256 hashes match manifest.json, and on reload the saved held-out predictions are reproduced exactly. RF archive sha256 `c8c6f274…dd8e1d`.
- **Limitation:** the 16 selected CNN/LSTM `.pt` model files are not on Member 2's machine. They were **not** hash-checked or reloaded by Member 2.
- **T29 (Member 2 sign-off, given 2026-12-09): conditional PASS, covering everything except the CNN/LSTM model files.** Covered: run manifest and freeze, 72 fit records, 48 CNN/LSTM epoch histories, 24 selections, 8 fold scalers, 25,311 OOF rows for all three models, and the 8 RF model files (hash and reload). Not covered: the hash and reload checks of the 16 selected CNN/LSTM `.pt` files; they remain open until Member 2 verifies those files or the students agree to rely on Member 1's audit for them.
- **G6 (Member 2): CONDITIONAL approval.** Member 2 accepts the T29 audit. For the CNN/LSTM model files, Member 2 relies on Member 1's audit (`audit_member1.json`, PASS: selected artifacts match manifest hashes and reproduce saved predictions). **G6 is not recorded as passed until Member 1 also signs and accepts this split.**
- **Found, not fixed (Member 1's file):** `tests/test_postrun.py:27` fails. It is stale, because `integrated_gradients` now returns 3 values (`wearsense/attribution.py:69-82`). Full suite on 09469b3: 582 passed, 1 skipped (needs root), 1 failed (this test). Fixed by Member 1 the same day in `d280999` (not by Member 2).

## 2026-12-09 — T30, T31, T32 implemented and verified (Member 2); not yet published

Written by Claude Code under Member 2's direction, same run, code base and container as above. All three read the frozen run read-only and refit nothing. **Because G6 is not yet signed by both students (PLAN: hard gate before final pooled results), outputs were written to `../analyze_member2_check/` (outside the repository), not to `results/metrics/` or `results/interpretability/`.** Publishing is one command per task once G6 is signed.

**T30 — metrics from saved OOF (REQ-026/027/028).** `wearsense/analysis.py` (`python -m wearsense.analysis --out results`), `tests/test_analysis.py` (28 tests). Refuses unless the run is COMPLETE, not synthetic, and `oof_predictions.csv` matches its manifest hash; scores with the T15 `evaluation.py` (labels 0..10, zero division = 0). Outputs: `pooled.csv`, `by_subject.csv`, `by_class.csv`, 3 raw + 3 row-normalized confusion CSVs, `analysis_manifest.json`.
- Pooled fixed-11 macro-F1 / accuracy: RF 0.876127 / 0.869977; CNN 0.752878 / 0.756430; LSTM 0.707485 / 0.709020. Each equals scikit-learn computed directly from the OOF CSV. 8,437 windows per model; each raw matrix sums to 8,437; no class has zero pooled support.
- Hand check (LSTM, Running, class 4): TP 180, FP 23, FN 162, F1 = 360/545 = 0.660550, equal to `by_class.csv`.
- Participants 103 (8 classes present) and 104 (10 classes) exercise the supported-class rule. Mean participant F1 (secondary, not the primary score): RF 0.8687, CNN 0.7525, LSTM 0.6937.
- Output hashes: `pooled.csv` `270e1e55…`, `by_subject.csv` `b723ef4c…`, `by_class.csv` `e569e2b5…` (all in `analysis_manifest.json`).
- **Not done at first:** wiring into `python -m wearsense analyze` (changes Member 1's `__main__.py` and `tests/test_cli.py`). Done later the same day at Member 2's request; see "`analyze` command wired to T30" below. Confusion plots belong to T34 (Member 1). Member 1's independent check of the primary metric is pending.

**T31 — comparisons and confusions (REQ-032/033).** `wearsense/comparisons.py`, `tests/test_comparisons.py` (11 tests). Reads only the T30 files and checks their hashes; no significance tests. Conventions: differences are first minus second (RF−CNN, RF−LSTM, CNN−LSTM); a tie is |difference| ≤ 1e-12; confusion pairs ranked by CM[a,b]+CM[b,a], ties by ascending original activity IDs, pairs with zero errors excluded.
- Ranking by pooled macro-F1: RF (best observed under this protocol), CNN, LSTM. Pooled differences: RF−CNN +0.1232, RF−LSTM +0.1686, CNN−LSTM +0.0454.
- Same eight participants: RF higher than CNN 8/8 and than LSTM 8/8; CNN higher than LSTM 7/8 (exception participant 108: CNN 0.209, LSTM 0.340). RF−CNN participant differences range +0.0115 to +0.5889.
- Largest confused pair: RF and CNN, Sitting/Standing; LSTM, Sitting/Ironing (200 of 901 Sitting windows called Ironing). Full list with both directions and supports in `top_confusions.csv` and `comparison_notes.md`.
- **Hypotheses section of `comparison_notes.md` is empty on purpose:** explanations are for both students to write and agree, as hypotheses, not causes.

**T32 — grouped RF channel permutation importance (REQ-031).** `wearsense/interpretation.py`, `tests/test_permutation.py` (11 tests, including a full real-data run). Permutation per (participant s, channel c, repeat r): `numpy.random.default_rng([42, s, c, r]).permutation(n)`; its SHA-256 is saved per row. Signed delta = baseline − permuted supported-class macro-F1, never clipped.
- 720 unique repeat rows (8 × 18 × 5) and 8 baselines. Each baseline reproduces the saved RF OOF predictions window by window and equals scikit-learn's supported-class macro-F1 from the OOF CSV (range 0.7977, participant 108, to 0.9088, participant 103). 97 deltas negative (kept), 0 exactly zero. A second run produced byte-identical CSVs.
- Largest equal-weight mean drops: ankle_acc_x 0.072, hand_acc_x 0.066, ankle_gyro_z 0.059 (positive for all 8 participants); smallest ankle_acc_z 0.001. Mean of six channel scores per location (a summary of channel scores, **not** a whole-location permutation): ankle 0.026, hand 0.023, chest 0.015.
- Descriptive and post-selection only; did not and cannot influence any model, feature or selection choice. Caveats (noncausal, correlated channels, off-distribution feature combinations) are stored in `rf_permutation_manifest.json`.
- Output hashes: `rf_permutation_repeats.csv` `dbce00ad…`, `rf_permutation_baselines.csv` `dae3a898…`, `rf_permutation_channel_summary.csv` `4389bb97…`, `rf_permutation_location_summary.csv` `5d9f6083…`.
- **Pending:** Member 1's check of the feature-index grouping (PLAN T32); both students' review of the noncausal wording; importance figure (T34, Member 1).

**Tests:** each module was also run against four deliberately broken copies, and every copy was caught. Full suite after T32: 662 passed, 1 skipped, 1 failed (the stale `tests/test_postrun.py:27` above).

**G7 (T30–T32): not recorded.** Recommended to the students: CONDITIONAL (verified, not published, G6 pending, cross-checks above outstanding). Member 2 review of the code: PENDING.

## 2026-12-09 — `analyze` command wired to T30 (Member 2)

Written by Claude Code at Member 2's explicit request; Member 2 asked for the edits to Member 1's files below. **Member 1 has not yet been informed or reviewed them.**

- **`wearsense/__main__.py` (Member 1's file):** `cmd_analyze` no longer refuses as "not implemented". It validates the protocol, refuses with exit 1 if `<out>/manifest.json` or `<out>/oof_predictions.csv` is missing (checked before any numerical library is loaded), then calls `wearsense.analysis.analyze` (T30) and writes `<out>/metrics/`. Any refusal from T30 (not COMPLETE, synthetic, OOF hash mismatch, inconsistent rows) gives exit 1 with the reason. The module docstring, top-level description and `analyze --help` now state inputs, outputs and failure behaviour.
- **`tests/test_cli.py` (Member 1's file):** the parametrized refusal test was split. `run` keeps its refusal test unchanged. `analyze` now has three tests: refuses without a finished run (no "not implemented" message, nothing written); succeeds on a small fixture run and writes exactly the expected files (rf pooled macro-F1 = 2/11 by hand); refuses an OOF table whose hash does not match the manifest. Member 1's test that a refusal loads no numerical stack is unchanged and passes.
- **`README.md`:** the "`analyze` is not implemented yet" sentence now describes what the command does.
- **Checks (container):** `tests/test_cli.py`, `tests/test_analysis.py`, `tests/test_comparisons.py`: 61 passed. The public command on a copy of the real run, with the raw-data folder hidden (0 files visible), exited 0 and gave RF 0.876127, CNN 0.752878, LSTM 0.707485; all 9 CSVs were byte-identical to the T30 module output and to a second run. A tampered OOF row, an INCOMPLETE manifest, a missing OOF file and a missing protocol were each refused with exit 1 and nothing written. Three broken copies of `cmd_analyze` (never computing, eager numerical import, exit 0 on refusal) were each caught by `tests/test_cli.py`. Full suite: 664 passed, 1 skipped, 1 failed (the stale `tests/test_postrun.py:27`). The temporary copy used for these checks was deleted afterwards; `results/` was not touched.
- **Not run on `results/`:** `python -m wearsense analyze --out results` would write `results/metrics/`, i.e. publish the final metrics; it waits for G6 to be signed by both students.
- **Still open for T35 (`analyze` part, Member 2):** the clean-clone check that `analyze` regenerates identical outputs. Whether `analyze` should also produce the T31 comparisons and/or call the T34 figure code (the 12-09 agreement says "scores and plots") is for both students to decide.

## 2026-12-09 — T35 clean-clone recheck on final code daf076f (Claude Code, Member 1 session)

- Fresh clone at `daf076f`, fresh venv from `requirements.txt` (Python 3.11.18, `pip check` clean), **read-only copy** of `data/` (no symlink); `python -m wearsense preflight` PASS; full suite **586 passed, 0 failed** (401 s). SHA-256 of all raw-data files identical before and after (`16dddae2...caf5`) and no synthetic file appeared in the real data tree.
- Contamination guard hardened (`tests/fixtures/synthetic_pamap2.py`: refuses any `PAMAP2_Dataset` path or directory holding real subject files, independent of symlinks) with regression test `test_guard_refuses_symlinked_raw_tree`. Log: `results/audit/clean_clone_check_daf076f.log`.
- Reused, not repeated: 24-checkpoint hash/prediction reproduction (`results/audit/artifact_checks.csv`, all True). No primary training. Not verified: bitwise replay of neural training (backend nondeterminism; see SPEC) and Member 2's independent run of the steps.

## 2026-12-10 — T34 figures/tables (Claude Code, Member 1 session)
Ran `python -m wearsense analyze --out results`, `python -m wearsense.comparisons`, `python -m wearsense.interpretation --out results --out-dir results/interpretability` (RF forests copied read-only from `wearsense-run`; hashes checked by the loader; no training) and `python -m wearsense.reporting --out results`. Independent sklearn check of pooled/subject F1 and confusion matrices: PASS. Member 2 review and G7 pending; LSTM IG Option A still lacks Member 2 approval.

## 2026-12-10 — T29 Member 2 audit completed for the CNN/LSTM checkpoints; T29 and G6 PASS (Member 2)

Written by Claude Code under Member 2's direction. Primary run `ff1a7a24e9cd4f56`. Code at `integration/primary` 0f72ab1 plus uncommitted changes to `wearsense/audit_member2.py` and `tests/test_audit_member2.py`. Run in the pinned container `wearsense-dev:py3.11.18` on real data. Nothing in `results/primary/` was changed; nothing was refit.

- **Inputs:** the 16 selected CNN/LSTM checkpoints with their JSON sidecars and the 8 fold scalers, shared by Member 1 via Google Drive and extracted into `results/primary/ff1a7a24e9cd4f56/models/` (git-ignored). Both bundles pass their own `SHA256SUMS.txt` (32 + 1 and 8 files OK). The extracted copies are byte-identical to the top-level `models/` files, the shared scalers are byte-identical to the git-tracked `normalization/fold_1NN.json`, and the bundle's `selection.csv` is identical to `results/selection.csv`. The zip archives themselves were not on disk, so the archive-level hashes (`936f6b72…`, `0334f294…`) were not checked; every file inside was checked against `manifest.json` instead.
- **Code change:** the audit now reloads each selected CNN/LSTM checkpoint (`neural_reload`) through the run's own loader (`storage.load_checkpoint`, which refuses a hash, fold or scaler mismatch). It checks that the checkpoint record names the selected candidate, seed 42, status `primary` and the strict-best epoch recomputed by the audit from `neural_epochs.csv`. It then predicts on CPU and requires **exact** agreement with every saved held-out prediction (stricter than the REQ-035 tolerance). This replaces the earlier "NOT_AVAILABLE" outcome.
- **Result: PASS, 0 problems, 0 limitations** (`results/audit/audit_member2.json`). 72 fit keys; 48 neural histories; 24 selections recomputed; 8 scalers refit from training subjects only (max abs difference 0.0); 8,437 eligible windows (fresh raw parse = frozen window audit); 25,311 OOF rows = 3 × 8,437 with the same window set, original labels and class support for RF, CNN and LSTM.
- **Selected artifacts: 24/24 PASS.** 8 RF (as on 2026-12-09) and now 16 CNN/LSTM: hashes match, reload accepted, and every saved held-out prediction reproduced (8,437/8,437 per family) on the container's hardware, i.e. not Member 1's laptop. Checkpoint epochs (fold 1–8) CNN 44, 37, 6, 10, 6, 17, 11, 21; LSTM 27, 13, 10, 24, 11, 38, 8, 26.
- **Not on this machine, not required by G6/REQ-035:** the 32 non-selected CNN/LSTM checkpoints and their sidecars (counted as `fit_record_artifacts_not_present`).
- **Tests:** `tests/test_audit_member2.py` 39 passed (15 new: exact replay for CNN and LSTM, a changed prediction counted, a corrupted checkpoint, a wrong-fold checkpoint, a wrong scaler, and a wrong epoch, candidate or seed in the record, each refused). Full suite: **682 passed, 1 skipped**, 0 failed (22 min).
- **Output hashes:** `audit_member2.json` `5dc6669f1881ce727add81b63f5c801d051ebee71b85ae0ad4c6b857ac516c76`; `artifact_checks_member2.csv` `dceff7597af0a7b67a64389843f11e769bffcf57cc988abe8b94a7a655a96f65`; `oof_reconciliation.csv` `82da0c88ed20e7e02c91c023dc15ea54ae3320f374949d7fe78caaaee5d3c8e2` (unchanged from 2026-12-09). Audited inputs unchanged from 2026-12-09 (`manifest.json` `27ed401b…c30a`).
- **T29 (Member 2 sign-off, 2026-12-10): PASS.** Given by Member 2 in this session. This replaces the 2026-12-09 conditional PASS; the CNN/LSTM model files are now covered by Member 2's own check, not by reliance on Member 1's audit.
- **G6 (Member 2): PASS.** Replaces Member 2's 2026-12-09 CONDITIONAL approval. **Member 1's G6 sign-off is not recorded here**; G6 is complete once Member 1 signs.
