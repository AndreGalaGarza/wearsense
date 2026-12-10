# Study guide — both students must be able to explain all of this

All numbers come from `results/` (run `ff1a7a24e9cd4f56`). Source tables are named in the report captions.

## 1. The study in one paragraph
Eight PAMAP2 participants (101–108) → 8,437 non-overlapping 2-second windows, 18 inertial channels, 11 activities. Eight leave-one-subject-out folds (6 train / 1 validation / 1 test person). Three model families (random forest on 72 summary features; 1D-CNN; LSTM), three candidate configurations each, 72 fits, validation-only selection, one test pass. RF 0.876 pooled macro-F1, CNN 0.753, LSTM 0.707.

## 2. Preprocessing decisions (and why)
- **200 samples, stride 200, no overlap:** keeps windows independent; no padding or resampling so no invented data.
- **Hard boundaries** at person/recording/label/time-gap: a window must be one activity from one continuous stretch.
- **Missing data:** reject if an endpoint is NaN, >5 consecutive NaNs in a channel, or >36 NaNs in a window; otherwise linear interpolation on real timestamps. 977 of 9,414 windows rejected (194 endpoint, 122 run, 661 total).
- **Standardisation:** per-channel z-score, **fitted on the fold's training windows only** (avoids leakage), shared by all models.
- **Why 11 classes / 8 people:** the frozen design (rope jumping and participant 109 dropped for coverage). Participants 103 and 104 lack classes; their per-person F1 uses only classes they performed.

## 3. Splits and leakage controls
- Test person never used for fitting, scaling, class weights, epoch choice or configuration choice.
- Validation person (different from test) picks epoch (strictly best validation macro-F1, earliest on ties) and configuration.
- No retraining after selection; seed 42; grids and rules frozen before fitting (protocol hash recorded).
- Why not random window splits: adjacent windows of the same recording are nearly identical → inflated scores.

## 4. Models
- **RF:** features = mean, SD, min, max per channel (72). 200 trees, min leaf 2, sqrt features, balanced class weights; depth 10 / 20 / none.
- **CNN:** 2 × [Conv1d k=5 → BatchNorm → ReLU → MaxPool 2], global pooling, dropout 0.3, linear(11); filters (32,64) / (64,128) / (128,256). Selected CNN-1 has 14,123 parameters.
- **LSTM:** 1 layer, unidirectional, hidden 32 / 64 / 128, final hidden state, dropout 0.3, linear(11).
- **Training:** Adam lr 1e-3, weight decay 1e-4, batch 64, grad clip 1.0, ≤60 epochs, patience 10, class-weighted cross-entropy with weight n/(K·n_c) from training labels.
- Why these: standard, small, comparable-capacity baselines fixed in advance; three candidates per family so each gets a fair, equal tuning budget (3 fits per fold).

## 5. Metrics
- **Primary:** pooled out-of-fold macro-F1, fixed 11 classes (all 8,437 test predictions concatenated, class-wise F1, unweighted mean). It is **not** the mean of per-person F1 (0.869 / 0.752 / 0.694 for RF / CNN / LSTM — secondary).
- Per-person F1 uses only classes present for that person ("supported").
- No confidence intervals or significance tests (8 people); win counts and medians are descriptive.

## 6. Results to know
- Pooled macro-F1 / accuracy: RF 0.876 / 0.870; CNN 0.753 / 0.756; LSTM 0.707 / 0.709.
- RF > CNN and RF > LSTM for 8/8 people; CNN > LSTM for 7/8 (108 the exception).
- Weakest classes: CNN Sitting 0.52, Running 0.55; LSTM Sitting 0.59, Descending stairs 0.58; RF lowest Standing 0.795.
- Top confusions: Sitting↔Standing (RF 146, CNN 234); LSTM Sitting→Ironing 200/901; Vacuum↔Ironing; RF Nordic walking→Walking 100/765.
- Validation (selected) mean macro-F1: RF 0.858, CNN 0.766, LSTM 0.720.
- **Participant 108:** CNN 0.209, LSTM 0.340, RF 0.798. CNN: 115/120 Lying→Running, 112/123 Nordic walking→Running, 68/73 Walking→Descending stairs. Also low when 108 was the validation person (CNN val-F1 0.52, 0.47; LSTM 0.43, 0.39; RF 0.86, 0.84). Cause **not established**; hypothesis: sensor placement/orientation or movement style. Not tested.
- Cost: selected fits RF 51 s, CNN 1163 s, LSTM 2292 s; CPU ms/window RF 0.72, CNN 0.26, LSTM 0.73; size RF 20.6 MB, CNN 0.06 MB, LSTM 0.20 MB (shared laptop, timing noisy).

## 7. Interpretability
- **RF grouped permutation** (4 features of a channel permuted together, 5 repeats × 18 channels × 8 people = 720): drop in the person's supported-class macro-F1. Top: ankle_acc_x 0.072, hand_acc_x 0.066, ankle_gyro_z 0.059. Positive for all 8 people for the top six. 97/720 repeats negative (all in channels with mean drop <0.03). Post-selection, descriptive, non-causal; correlated channels substitute; permuted features can be unrealistic.
- **CNN Integrated Gradients:** true-class logit, zero baseline in standardised space (training mean), 32 midpoint steps, all test windows, share of |attribution| per class. Converged at 32 vs 64 steps (median completeness error 0.002). Top: hand_acc_x 9.3%, chest_acc_z 8.9%, hand_acc_z 7.8%, ankle_acc_x 7.5%.
- **LSTM IG:** did not converge up to 256 vs 512 steps (median completeness error 0.51 at 32 steps) → *not computed/interpreted* (Option A). RF permutation and CNN IG numbers are not comparable.

## 8. Questions to expect (short answers)
1. *How did you split train/test?* Fixed leave-one-subject-out; 6/1/1 people; test person used once; scaler/weights from training only.
2. *Why is deep learning not better?* Hypotheses only: ~6,100–6,500 training windows from six people, small grids, no augmentation, validation loss rising in several folds (fits training people). We did not test these; more data/tuning could change the ranking.
3. *Why DL at all?* It learns from raw windows with no hand-made features; here it did not beat the baseline on unseen people — an honest negative result.
4. *Is RF significantly better?* Not tested (n=8). It was higher for 8/8 people, which is consistent but descriptive.
5. *What is macro-F1 and why pooled?* Unweighted mean of class F1 over 11 classes on all test predictions; every class counts equally, and per-person scores are noisy/undefined for missing classes.
6. *Why does 108 fail?* Unknown; see §6; point to the hypothesis and that RF is robust.
7. *Can we trust the saliency?* CNN IG converged; interpret as exploratory and non-causal. LSTM did not converge, so we do not interpret it.
8. *Clinical relevance?* None claimed; healthy adults, scripted lab tasks; a validated wearable system would need testing in its target population.
9. *Reproducibility?* Pinned environment, frozen protocol/hashes, run id ff1a7a24e9cd4f56; 586 tests passed in a clean clone; neural training not guaranteed bitwise identical across hardware.
10. *What did AI do?* See `submission/AI_USE_DISCLOSURE.md`.

## 9. Where to find things
Report `report/report.pdf` (source `report/report.tex`); slides `slides/slides.pdf`; metrics `results/metrics/`; figures `results/plots/` (+ `figure_sources.csv`); RF importance `results/interpretability/rf_permutation_*`; IG `results/interpretability/`; run log `results/experiment_log.md`; status `TASK_STATUS.md`.
