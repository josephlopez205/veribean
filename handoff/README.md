# Handoff to the data product

**Decision: proceed with the variety mix. Narrow the unfamiliar-bean alerts to a batch-level warning.** Variety naming works with 50 labels and better with all labels. Alerts are reliable for a variety that looks different (Bombay), but miss most grains of one that looks intermediate (Sira).

| Item | Where or what |
|---|---|
| Saved split | `splits/dev_ids.csv`, `splits/test_ids.csv` (zero-based row numbers in the UCI Excel file) |
| Preprocessing | Remove 68 exact duplicate rows before splitting. Standardise all 16 features, then keep the first 7 principal components (unwhitened). Fit both steps on training rows only. Reason: Seven is the smallest number of components that explains at least 99% of standardised variance (6 give 98.9%, 7 give 99.6%). On all 16 features the correlation matrix has a condition number near 5 million, so a full covariance matrix would be close to singular. Extreme values are the tail of large grains, not errors, so they are kept and not transformed. |
| Variety model, 50 labels | k-means with k = 50, label the grain nearest each centroid, copy labels to the cluster, logistic regression. Test accuracy 0.885 ± 0.014 |
| Variety model, all labels | RBF SVM, 16 features, scikit-learn defaults. Cross-validated accuracy 0.931, macro-F1 0.943; test accuracy 0.921, macro-F1 0.933 |
| Novelty detector | Local outlier factor (`novelty=True`, 20 neighbours), trained on known varieties only |

The 50-label strategy was chosen by accuracy on unlabelled development grains (0.891, against 0.886 without copying). The all-label model was chosen by cross-validated macro-F1. The candidates were close, so a simpler model is a reasonable substitute.

## Novelty detector by held-out variety

The threshold flags 2% of training grains.

| Held out | ROC AUC | Average precision | Share of test that is novel | Recall | False alarms |
|---|---|---|---|---|---|
| Sira | 0.846 | 0.841 | 55% | 14% | 1.9% |
| Seker | 0.954 | 0.951 | 47% | 68% | 2.1% |
| Cali | 0.909 | 0.839 | 41% | 29% | 2.1% |
| Dermason | 0.887 | 0.940 | 64% | 54% | 1.9% |
| Barbunya | 0.960 | 0.945 | 35% | 77% | 2.2% |
| Horoz | 0.973 | 0.969 | 44% | 76% | 1.8% |
| Bombay | 1.000 | 1.000 | 17% | 100% | 2.1% |

## Confusion matrix, all labels

Five-fold cross-validation on development grains. Rows are true varieties, columns are predictions. The matrix for the 50-label model is in `results/part_g.json` under `dev_confusion_all_seeds`.

| | Barbunya | Bombay | Cali | Dermason | Horoz | Seker | Sira |
|---|---|---|---|---|---|---|---|
| Barbunya | 970 | 0 | 57 | 0 | 4 | 3 | 23 |
| Bombay | 0 | 418 | 0 | 0 | 0 | 0 | 0 |
| Cali | 27 | 0 | 1246 | 0 | 19 | 1 | 11 |
| Dermason | 0 | 0 | 0 | 2634 | 4 | 40 | 159 |
| Horoz | 3 | 0 | 21 | 11 | 1422 | 0 | 31 |
| Seker | 7 | 0 | 0 | 33 | 1 | 1537 | 43 |
| Sira | 3 | 0 | 2 | 192 | 33 | 20 | 1859 |

## Pairs the model confuses most

| Pair | Errors | Share of both varieties |
|---|---|---|
| Sira and Dermason | 351 | 7.1% |
| Cali and Barbunya | 84 | 3.6% |
| Seker and Dermason | 73 | 1.6% |
| Sira and Horoz | 64 | 1.8% |
| Sira and Seker | 63 | 1.7% |
| Horoz and Cali | 40 | 1.4% |

## Before relying on it

- Do not train the detector on unchecked grain. With 1% Bombay in its training data, its ROC AUC for Bombay fell to 0.52.
- If 1% of grains are unfamiliar, most single-grain alerts are false. Compare the alert rate of a batch with the 2% expected.
- All grains come from one imaging setup. Test on another before use.