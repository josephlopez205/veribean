# Handoff to the data product

**Decision: proceed with the variety mix. Narrow the unfamiliar-bean alerts to a batch-level warning.** Variety naming works with 50 labels and better with all labels. Alerts are reliable for a variety that looks different (Bombay), but miss most grains of one that looks intermediate (Sira).

| Item | Where or what |
|---|---|
| Saved split | `splits/dev_ids.csv`, `splits/test_ids.csv` (zero-based row numbers in the UCI Excel file) |
| Preprocessing | {{ dec.a.choice }} Reason: {{ dec.a.evidence }} |
| Variety model, 50 labels | k-means with k = 50, label the grain nearest each centroid, copy labels to the cluster, logistic regression. Test accuracy {{ G['Propagated to all'].accuracy.mean|f3 }} ± {{ G['Propagated to all'].accuracy.sd|f3 }} |
| Variety model, all labels | {{ H.recommended }}, scikit-learn defaults. Cross-validated accuracy {{ H.cv[H.recommended].accuracy|f3 }}, macro-F1 {{ H.cv[H.recommended].macro_f1|f3 }}; test accuracy {{ H.test.accuracy|f3 }}, macro-F1 {{ H.test.macro_f1|f3 }} |
| Novelty detector | {{ F.recommended }} (`novelty=True`, 20 neighbours), trained on known varieties only |

The 50-label strategy was chosen by accuracy on unlabelled development grains ({{ G['Propagated to all'].dev_accuracy.mean|f3 }}, against {{ G['Representative 50'].dev_accuracy.mean|f3 }} without copying). The all-label model was chosen by cross-validated macro-F1. The candidates were close, so a simpler model is a reasonable substitute.

## Novelty detector by held-out variety

The threshold flags 2% of training grains.

| Held out | ROC AUC | Average precision | Share of test that is novel | Recall | False alarms |
|---|---|---|---|---|---|
{% for v in F.order_hard_to_easy %}
{% set r = nv[v][F.recommended] %}
| {{ v|title }} | {{ r.auc|f3 }} | {{ r.ap|f3 }} | {{ r.prevalence|p0 }} | {{ r.recall|p0 }} | {{ r.false_alarm|p1 }} |
{% endfor %}

## Confusion matrix, all labels

Five-fold cross-validation on development grains. Rows are true varieties, columns are predictions. The matrix for the 50-label model is in `results/part_g.json` under `dev_confusion_all_seeds`.

| |{% for c in H.classes %} {{ c|title }} |{% endfor %}

|---|{% for c in H.classes %}---|{% endfor %}

{% for c in H.classes %}
| {{ c|title }} |{% for n in H.confusion_cv[loop.index0] %} {{ n }} |{% endfor %}

{% endfor %}

## Pairs the model confuses most

| Pair | Errors | Share of both varieties |
|---|---|---|
{% for p in H.confused_pairs %}
| {{ p.pair[0]|title }} and {{ p.pair[1]|title }} | {{ p.errors }} | {{ p.pct_of_both|f1 }}% |
{% endfor %}

## Before relying on it

- Do not train the detector on unchecked grain. With 1% Bombay in its training data, its ROC AUC for Bombay fell to {{ F.anomaly_mean['Local outlier factor'].auc|f2 }}.
- If 1% of grains are unfamiliar, most single-grain alerts are false. Compare the alert rate of a batch with the 2% expected.
- All grains come from one imaging setup. Test on another before use.
