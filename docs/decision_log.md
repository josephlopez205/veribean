# Decision log

Each choice was committed to Git before the labels were used to score it. `unlock_labels` in `beans/common.py` refuses to load labels until the choices for Parts A, B, D and E are all committed. The first scores for Parts B, D and E were committed in 9eab55a (2026-12-31 18:21).

| Part | Choice | Evidence | Committed |
|---|---|---|---|
| A | Remove 68 exact duplicate rows before splitting. Standardise all 16 features, then keep the first 7 principal components (unwhitened). Fit both steps on training rows only. | Seven is the smallest number of components that explains at least 99% of standardised variance (6 give 98.9%, 7 give 99.6%). On all 16 features the correlation matrix has a condition number near 5 million, so a full covariance matrix would be close to singular. Extreme values are the tail of large grains, not errors, so they are kept and not transformed. | 1d5748a (2026-12-31 18:11), before labels |
| B | k-means with k = 3, k-means++ and 10 restarts, on the Part A representation. | Over k = 2 to 15, k = 3 has the highest mean silhouette (0.406) and the highest bootstrap stability (ARI 0.990). k = 2 and k = 6 are the next best by silhouette, but k = 6 is unstable (0.79). k = 5 is stable but has a lower silhouette (0.359). | 81e5fa4 (2026-12-31 18:17), before labels |
| D | DBSCAN with eps = 1.4 and min_samples = 10, reported as a negative result. HDBSCAN with min_cluster_size = 100 and min_samples = 10 as the further algorithm. | The k-distance knee for min_samples = 10 is at 1.44. No setting on the 66-cell map gives several sizeable clusters with little noise: a small eps marks most grains as noise and a large eps joins at least 87% of them. HDBSCAN finds the same two groups for every min_cluster_size from 25 to 200. | 81e5fa4 (2026-12-31 18:17), before labels |
| E | Gaussian mixture with 15 full-covariance components, best of 5 initialisations by likelihood. | Full covariance has the lowest BIC at every k from 2 to 15, and k = 15 has the lowest BIC overall. AIC picks the same model. | 81e5fa4 (2026-12-31 18:17), before labels |
| F | Five detectors with fixed, untuned settings plus an Area-only baseline, on the Part A representation refitted on each training set. Predicted harder variety: Sira. | Mixture settings are carried over from Part E, the others are library defaults or follow the 2% flag rate. Sira is predicted to be harder than Bombay because its mean size and shape lie between those of the other varieties and k-means spreads it over two clusters (Part B table). | 9eab55a (2026-12-31 18:21), before any Part F result (4e86e47 (2026-12-31 18:33)) |
| G | Logistic regression with default regularisation on the Part A representation; 20 seeds. | Fixed in the script before its first run. Same classifier for every strategy, as the handout requires. | First run together with the B, D and E scores |

**Notes**

- We knew the data holds seven varieties. That is why the choice follows two label-free measures and not our expectation.
- The minimum is at the edge of the allowed range, so 15 is a limit of the search and not an estimate of the number of groups. We keep the BIC rule because choosing a smaller k by eye could be steered by knowing there are seven varieties.
- After unlocking, k-means and full-covariance mixtures are also scored at every k from 2 to 15, so that algorithm and k can be separated for RQ1. This does not change the committed model.
- Main score: all noise points count as one extra cluster. Also reported: score on clustered points only.
- The BIC and AIC check beyond 15 components was added after scoring. It uses no labels and changed no choice.
- No committed choice was changed after its score was seen.