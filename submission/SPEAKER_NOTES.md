# Speaker notes — 10-minute presentation (`slides/slides.pdf`)

Suggested split (swap names freely; keep the times roughly equal): **Speaker A** = slides 1–6 + the "Key findings" half of slide 16; **Speaker B** = slides 7–15 + the "Limitations" half of slide 16. Target ≈ 5:00 each. Slides 17–21 are backup for questions.

| # | Slide | Who | Time | Say (key points) |
|---|---|---|---|---|
| 1 | Title | A | 0:10 | Names, course, topic: does a deep model beat a random forest on a *new person*? |
| 2 | Introduction | A | 0:50 | Wearables track activity; a model must work on people it never saw because sensor placement and movement style differ. PAMAP2: IMUs on hand, chest, ankle; 8 participants; 11 activities. Question + primary score (pooled macro-F1 over 11 classes). |
| 3 | Data and preprocessing | A | 0:55 | 18 channels at 100 Hz. 2-second non-overlapping windows that never cross person/recording/label/gap boundaries. Missing-data rules; 9,414 candidate → 8,437 kept. 109 excluded (coverage); 103 and 104 lack some classes. |
| 4 | Leave-one-subject-out | A | 0:55 | 8 folds: 6 train / 1 validation / 1 test person. Validation person picks the configuration and epoch; test person used once. Scaler and class weights from training only. Everything frozen before fitting; no retraining after selection. Why not random window splits: neighbouring windows leak. |
| 5 | Model families | A | 1:00 | RF on 72 summary features (mean, SD, min, max × 18). CNN: two conv blocks. LSTM: one layer, final hidden state. Three candidates each (depth / filters / hidden size) = 72 fits, 24 selected models, 48 neural histories. Adam, weighted cross-entropy, early stopping. |
| 6 | Selection and evaluation | A | 0:50 | Strictly best validation macro-F1 epoch; best of 3 configs. Pooled out-of-fold macro-F1 is primary; also accuracy, per-class, confusion, per-person; paired and descriptive only. RF permutation and CNN IG are post-selection. |
| 7 | Main result | B | 0:40 | RF 0.876, CNN 0.753, LSTM 0.707. RF above both networks for all 8 people. Dots are individual people, not bar components. 8 people → descriptive, no CI. |
| 8 | Paired comparison | B | 0:30 | Same 8 people; RF−CNN median +0.054, RF−LSTM +0.131; CNN above LSTM for 7/8 (exception: 108). |
| 9 | Per class | B | 0:35 | RF every class >0.79. Networks weakest on Sitting, Running, Descending stairs. Biggest confusions: Sitting↔Standing; LSTM Sitting→Ironing; Vacuum↔Ironing; RF Nordic walking→Walking. |
| 10 | RF confusion matrix | B | 0:20 | Rows = true class with support; diagonal strong; point at the Sitting/Standing block. (CNN, LSTM matrices in backup.) |
| 11–12 | Loss curves | B | 0:45 | Training loss falls everywhere; validation loss flat in some folds, rising early in others → fits the six training people. Kept epoch chosen by validation F1. All runs stopped by early stopping. |
| 13 | Participant 108 | B | 0:35 | CNN 0.209 / LSTM 0.340 / RF 0.798. Systematic errors (Lying→Running…). Also hard as a validation person. Hypothesis only (placement/style); not tested. |
| 14 | RF permutation | B | 0:30 | Ankle x-acc, hand x-acc, ankle z-gyro give the biggest drops; positive for all 8 people. Caveats: non-causal, correlated channels. |
| 15 | CNN IG | B | 0:30 | Accelerometer channels dominate; Lying uses chest z / ankle x. CNN converged at 32 steps. **LSTM IG not reported — did not converge (up to 256 vs 512 steps), so we do not interpret it.** |
| 16 | Conclusion | A then B | 0:40 | A: findings (RF best, 8/8, weak classes, accelerometers, cheap baseline). B: limitations (8 people, small grids, no CI, 108, non-causal, no clinical claim). |

Rehearse once with a timer; if over 10 min, drop speaking on slide 10 and shorten slides 11–12 to one sentence.

Likely questions: see `submission/STUDY_GUIDE.md` ("Questions to expect").
