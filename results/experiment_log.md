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
