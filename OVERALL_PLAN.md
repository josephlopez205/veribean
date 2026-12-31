# Research Plan: Finding Bean Varieties Without Labels

**Course unit:** 8, Unsupervised Learning Techniques
**Dataset:** [UCI Dry Bean](https://archive.ics.uci.edu/dataset/602/dry+bean+dataset) (13,611 grains, 16 features, 7 varieties, CC BY 4.0)
**Duration:** 4 weeks
**Owner(s):** _to fill in_
**Feeds into:** `data-product-plan.md`

Part letters (A to H) match the project handout.

## 1. Goal

Find out how far bean varieties can be identified from shape measurements when labels are missing or scarce, and whether an unknown variety can be detected.

## 2. Research questions and hypotheses

| # | Question | Hypothesis to test | Main evidence | Part |
|---|---|---|---|---|
| RQ1 | How much variety structure can clustering recover? | Full-covariance Gaussian mixtures match the varieties better than k-means, because the groups are elongated and unequal in size | ARI, NMI | B, D, E |
| RQ2 | Which 50 grains should an expert label? | Grains nearest k-means centroids beat 50 random grains | Accuracy, macro-F1 over 10+ seeds | G |
| RQ3 | Can an unseen variety be detected? | Bombay is easy, even from Area alone; other varieties are harder | Average precision, ROC AUC | F |

A rejected hypothesis is a valid result. Report it as clearly as a supported one.

## 3. Data rules

1. **One split, saved once.** A script makes a stratified split with a fixed seed and saves the row IDs. Nobody looks at the labels while doing this.

   | Set | Share | Use |
   |---|---|---|
   | Development | 80% | All fitting and model choices |
   | Test | 20% | Final scores only |

2. **Labels stay locked** in Parts A, B, D and E until the choice for that part is committed to Git. Then score once and do not retune.
3. **Scalers and PCA are fitted on training rows only.**
4. **Duplicates** are checked before splitting, so copies of one grain cannot fall on both sides.
5. **Part F has its own setup.** For novelty detection, train on the development rows without Bombay. Test on the non-Bombay test rows plus all Bombay rows. The 1% contamination experiment stands alone and must not influence any other choice.

## 4. Work plan

### Week 1: Foundation and k-means (Parts A, B)
- [x] Set up the repository, environment and seeds; record the data source and file checksum
- [x] Check ranges, duplicates and skew; check spelling of variety names by script
- [x] Save the split
- [x] Study feature correlation; choose the scaling and feature set
- [x] Write k-means in NumPy; match scikit-learn's best inertia to within 1%
- [x] Compare k = 2 to 15; commit to one k
- [x] Show two limits of k-means; unlock labels and score

**Done when:** the NumPy version passes the 1% check and the chosen k was committed before scoring.

### Week 2: Segmentation and density (Parts C, D)
- [x] Segment the sample image by colour, then by colour and position
- [x] Draw the k-distance plot; map clusters and noise over `eps` and `min_samples`
- [x] Commit to a DBSCAN setting, or document why none works
- [x] Add the k-nearest neighbours step for new points
- [x] Run one further algorithm; score both

**Done when:** a parameter map supports the DBSCAN conclusion, positive or negative.

### Week 3: Mixtures and novelty (Parts E, F)
- [x] Fit 1 to 15 components with four covariance types; compare BIC and AIC
- [x] Derive the parameter count for the full-covariance model
- [x] Fit Bayesian mixtures under three concentration priors
- [x] Commit to a model; score it; complete the RQ1 comparison table
- [x] Run the anomaly and novelty experiments with three or more detectors and the Area baseline
- [x] Repeat novelty detection with each variety held out in turn (the handout asks for one extra; the product needs all seven)

**Done when:** the RQ1 and RQ3 tables are complete.

### Week 4: Fifty labels, writing, handoff (Parts G, H)
- [x] Compare the five labelling strategies over 10+ seeds
- [ ] Optional bonus: autoencoder against PCA (skipped by choice)
- [x] Write the report (at most 10 pages) and the page for the cooperative
- [x] Run everything from a clean environment
- [x] Complete the handoff in Section 7

**Done when:** a clean run reproduces every number in the report.

## 5. Evaluation

- **Clustering:** ARI and NMI, plus a cluster-by-variety table. State how noise points were counted.
- **Few-label learning:** accuracy and macro-F1, as mean and standard deviation across seeds.
- **Detection:** average precision and ROC AUC, plus precision and recall when 2% of training data is flagged.
- **Every comparison includes a simple baseline:** random 50 labels, or Area only.

## 6. Risks

| Risk | Response |
|---|---|
| Redundant features make covariance estimates unstable | Use PCA or drop features; tune `reg_covar` |
| DBSCAN finds one large cluster because varieties overlap | Report it as a finding; do not tune against labels |
| Bombay makes detection look better than it is | Lead with results for the harder varieties |
| Knowledge of the 7 varieties influences k | Commit the choice and its evidence before scoring |
| Time runs short | Drop the bonus first, then extra detectors; never the clean run |

## 7. Deliverables and handoff

**For the class:** report (PDF), notebook or scripts, README, one-page decision log, contribution statement.

**For the data product:**

- [x] Saved split (row IDs)
- [x] Preprocessing choice, with its reason
- [x] Recommended variety model, both with 50 labels and with all labels
- [x] Confusion matrix on development data, from cross-validation
- [x] Recommended novelty detector, with results for each held-out variety
- [x] List of variety pairs that the models confuse

**Decision at handoff:** proceed if the evidence supports at least one of the product's outputs (variety mix, or unfamiliar-bean alerts). Otherwise narrow the product to the part that works.