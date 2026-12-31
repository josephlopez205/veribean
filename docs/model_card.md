# Model card: VeriBean screening pipeline 1.0.0

**Purpose.** Advise a quality manager whether a sample of dry beans fits its declared variety. A person makes the final decision. The tool must not reject a lot automatically, and is not for real purchasing decisions at this stage.

**Input.** 16 shape measurements per grain, in pixels, for 100 to 5,000 grains, and the declared variety: Barbunya, Bombay, Cali, Dermason, Horoz, Seker or Sira.

**Method.** A support vector machine names each grain's variety. A local outlier factor detector flags grains unlike the training grains. The observed variety counts are corrected with the model's cross-validated error rates. A bootstrap of the lot and the error rates gives a 95% purity range. A lot is accepted when the whole range meets the target and at most 3.5% of grains are unfamiliar, rejected when the whole range misses the target, and otherwise sent to inspection.

**Data.** UCI Dry Bean dataset (CC BY 4.0), duplicates removed: 8,125 grains to fit, 2,709 to calibrate and 2,709 for one final test.

**Results on 1,960 simulated lots** (targets committed before the test)

| Measure | Target | Result |
|---|---|---|
| Pure lots rejected | at most 5% | 0% |
| Lots with 20% foreign grains accepted | at most 5% | 0% |
| Purity ranges that contain the true purity | at least 90% | 95.2% |
| Fewer grains for the expert to check | at least 50% | 85.6% |
| Time for 400 grains | under 10 s | 0.25 s |
| New users who finish a check without help | 4 of 5 | not tested yet |

| Variety | Pure lots accepted | Range contains true purity |
|---|---|---|
| Barbunya | 4% | **86%, below target** |
| Bombay | 100% | 95% |
| Cali | 82% | 98% |
| Dermason | 41% | 93% |
| Horoz | 96% | 99% |
| Seker | 91% | 96% |
| Sira | 48% | 99% |

**Unknown varieties.** With each variety hidden in turn, lots with 10% of the hidden variety raised an alert in 65% of cases, and 2% were accepted. The alert almost never fires for beans shaped like Sira (0%) or Cali (2%).

**Limits.** Lots are simulated by drawing grains with replacement, so they overlap and look cleaner than deliveries. Contamination was not tested below 2%. A different camera, scale or season needs recalibration. Cracks, moisture and disease are not seen.

**Fairness.** Barbunya, Dermason and Sira growers would face more manual inspections. Offer every rejected grower a second inspection, and review error rates by variety.

**Before real use.** Recalibrate for the site's camera, then run beside an expert with no effect on decisions. Watch purity error, alert rate and expert overrides.
