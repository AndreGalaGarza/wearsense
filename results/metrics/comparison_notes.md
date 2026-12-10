# T31 comparison notes (run `ff1a7a24e9cd4f56`)

Generated from the T30 metric files. Descriptive only: no significance test was run, because the windows are clustered within eight participants (SPEC 8.6, D22).

## Ranking by pooled fixed-11 macro-F1

- Rank 1: RF, macro-F1 0.8761, accuracy 0.8700 (best observed under this protocol)
- Rank 2: CNN, macro-F1 0.7529, accuracy 0.7564
- Rank 3: LSTM, macro-F1 0.7075, accuracy 0.7090

## Pooled differences (first minus second)

- RF - CNN: macro-F1 +0.1232, accuracy +0.1135
- RF - LSTM: macro-F1 +0.1686, accuracy +0.1610
- CNN - LSTM: macro-F1 +0.0454, accuracy +0.0474

## Same eight participants, paired

- RF vs CNN (macro_f1_supported): RF higher for 8 of 8, lower for 0, tied 0; differences +0.0115 to +0.5889 (median +0.0537)
- RF vs CNN (accuracy): RF higher for 8 of 8, lower for 0, tied 0; differences +0.0095 to +0.5616 (median +0.0445)
- RF vs LSTM (macro_f1_supported): RF higher for 8 of 8, lower for 0, tied 0; differences +0.0386 to +0.4572 (median +0.1307)
- RF vs LSTM (accuracy): RF higher for 8 of 8, lower for 0, tied 0; differences +0.0475 to +0.4232 (median +0.1033)
- CNN vs LSTM (macro_f1_supported): CNN higher for 7 of 8, lower for 1, tied 0; differences -0.1316 to +0.1899 (median +0.0599)
- CNN vs LSTM (accuracy): CNN higher for 7 of 8, lower for 1, tied 0; differences -0.1384 to +0.1539 (median +0.0486)

## Three largest activity-pair confusions per model

- RF #1: Sitting (2) and Standing (3): 146 windows; Sitting called Standing 69 of 901 (7.7%), Standing called Sitting 77 of 902 (8.5%)
- RF #2: Vacuum cleaning (16) and Ironing (17): 114 windows; Vacuum cleaning called Ironing 52 of 869 (6.0%), Ironing called Vacuum cleaning 62 of 1161 (5.3%)
- RF #3: Walking (4) and Nordic walking (7): 104 windows; Walking called Nordic walking 4 of 685 (0.6%), Nordic walking called Walking 100 of 765 (13.1%)
- CNN #1: Sitting (2) and Standing (3): 234 windows; Sitting called Standing 134 of 901 (14.9%), Standing called Sitting 100 of 902 (11.1%)
- CNN #2: Sitting (2) and Ironing (17): 194 windows; Sitting called Ironing 141 of 901 (15.6%), Ironing called Sitting 53 of 1161 (4.6%)
- CNN #3: Vacuum cleaning (16) and Ironing (17): 132 windows; Vacuum cleaning called Ironing 67 of 869 (7.7%), Ironing called Vacuum cleaning 65 of 1161 (5.6%)
- LSTM #1: Sitting (2) and Ironing (17): 277 windows; Sitting called Ironing 200 of 901 (22.2%), Ironing called Sitting 77 of 1161 (6.6%)
- LSTM #2: Sitting (2) and Standing (3): 211 windows; Sitting called Standing 122 of 901 (13.5%), Standing called Sitting 89 of 902 (9.9%)
- LSTM #3: Cycling (6) and Ironing (17): 196 windows; Cycling called Ironing 118 of 776 (15.2%), Ironing called Cycling 78 of 1161 (6.7%)

## Hypotheses (to be written and agreed by both students)

Possible movement-based explanations for the confusions above are hypotheses, not established causes; this analysis cannot test them. Record each with the evidence that would support or weaken it.

- _Pending._
