# Submission checklist (deadline Fri Dec 11, 2026, 3:30 PM Eastern)

## Files to submit on Canvas
1. **Report PDF:** `report/report.pdf`
2. **Slides:** `slides/slides.pdf` (and optionally the editable `slides/slides.tex`)
3. **ZIP of code (and small results):** `~/backups/wearsense/share/wearsense-code-and-results-<commit>.zip` built by `scripts/make_submission_zip.sh` from the final commit (code + small results from the committed HEAD, the 8 raw PAMAP2 files used (101-108, hash-verified; instructor asks for "code and data that you used", only files >1 GB excluded, none here), and the 24 selected model files (not required by the instructor; included for reproducibility); report links the dataset DOI and the GitHub repo).
4. *(Optional supplementary PDF: none prepared.)*

## Overleaf
Shirley's shared Overleaf project already exists; it was not accessed. Upload-ready packages (built by `scripts/make_overleaf_packages.sh`):
- `wearsense-overleaf-report-<commit>.zip` → Overleaf "New Project → Upload Project" (or upload into a *new* folder of the shared project so existing work is not overwritten). Main file `report.tex`, compiler pdfLaTeX.
- `wearsense-overleaf-slides-<commit>.zip` → separate Overleaf project; main file `slides.tex`, pdfLaTeX.

## Must be done personally by the students
- **Both:** read `report/report.pdf` and the slides end to end; check every number you will say; rehearse once with a timer (`submission/SPEAKER_NOTES.md`); read `submission/STUDY_GUIDE.md`.
- **Both:** fill in the personal attestations at the end of `submission/AI_USE_DISCLOSURE.md` (if you choose to), and confirm the AI-use statement matches what the instructor required (check Canvas for any AI annotation field on Dec 11).
- **Both:** G6–G9 sign-offs (`TASK_STATUS.md`). G6: Member 2 PASS recorded 2026-12-10; Member 1 still to sign. G7–G9: nothing recorded.
- **Member 2:** ~~finish the independent audit of the 16 neural checkpoints~~ done 2026-12-10 (T29 PASS, `results/audit/audit_member2.json`); confirm in writing the approvals reported on your behalf.
- **Member 1:** give the instructor access to the GitHub repository (or make it public); copy `~/backups/wearsense/` off the laptop if not done; submit on Canvas before 3:30 PM ET.
- Verify the references' volume/page details in the report's bibliography before relying on them.
