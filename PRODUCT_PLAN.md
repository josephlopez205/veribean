# Data Product Plan: Seed Lot Screening Tool

**Stage:** class prototype on simulated lots, not for real purchasing decisions
**Duration:** 2 weeks, after the 4-week research project
**Owner(s):** _to fill in_
**Depends on:** the handoff in `research-plan.md`, Section 7

Values marked **(A)** are assumptions. Replace them with figures from a real cooperative if one is available.

## 1. Product in one sentence

A quality manager uploads the measurements of a sample from a delivery, and the tool recommends **accept, inspect or reject** and lists the grains an expert should look at.

## 2. User and problem

| | |
|---|---|
| **User** | Quality manager at a seed cooperative |
| **Decision** | Is this lot pure enough for its declared variety? |
| **Current process (A)** | An expert inspects a random sample by eye |
| **Pain (A)** | Slow and expensive; mixed lots can slip through |
| **Better outcome** | Expert time goes to doubtful lots and grains only |

## 3. Scope

**In the prototype**
- CSV upload with the 16 features, plus the declared variety
- Estimated purity with a 95% interval, and the variety mix
- Unfamiliar-bean alerts
- Recommendation with its reason, and a downloadable list of flagged grains

**Not included**
- Photographs, defects, moisture, disease or overall quality grading
- Automatic rejection: a person makes the final decision
- User accounts, database or live integration

## 4. How it works

1. **Check the file.** Stop with a clear message if columns are missing, values are invalid or the sample is too small.
2. **Classify each grain** with the variety model.
3. **Flag unfamiliar grains** with the novelty detector.
4. **Estimate purity,** corrected for known model errors.
5. **Recommend:**

| Recommendation | Rule |
|---|---|
| **Accept** | The whole purity interval is at or above the target, and unfamiliar grains are below the alert limit |
| **Reject** | The whole purity interval is below the target |
| **Inspect** | Everything else |

Defaults: 95% purity target **(A)**, 400-grain sample **(A)**. At 95% purity, 400 grains gives about ±2 percentage points from sampling alone. Model error widens this.

### Why purity must be corrected

If the model misreads 8% of grains, a perfectly pure lot looks only 92% pure and would fail a 95% target. Raw counts are therefore not usable. Correct them with:

`purity = (q - f) / (s - f)`, limited to the range 0 to 1

- `q`: share of the lot predicted as the declared variety
- `s`: share of true declared-variety grains that the model gets right
- `f`: share of other grains wrongly predicted as the declared variety

Estimate `s` and `f` on calibration data, and bootstrap both the lot and the calibration data to get the interval. `f` depends on which variety is mixed in, so test with several contaminants. **This correction is the main technical risk; test it first.**

## 5. Data

| Set | Source | Use |
|---|---|---|
| Fit (60%) | Three quarters of the research development set | Train the models |
| Calibration (20%) | The rest of the development set | Error rates, thresholds, tuning lots |
| Test (20%) | The research test set | Final evaluation lots only |

Retrain the chosen models on the fit set, so that calibration grains are unseen.

**Simulated lots:** 400 grains of a declared variety with 0, 2, 5, 10 or 20% contamination, from one variety or a mix. Create at least 50 lots for each variety and level. Small varieties must be sampled with replacement, so repeated lots are not fully independent; say this when reporting.

**Unfamiliar beans:** the released detector knows all seven varieties. Estimate its ability to catch an unknown one by leaving out each variety in turn.

## 6. Success criteria

Proposed targets **(A)**. Agree on them before opening the test set.

| Measure | Target |
|---|---|
| Lots at 0% contamination wrongly rejected | at most 5% |
| Lots at 20% contamination wrongly accepted | at most 5% |
| 95% purity intervals that contain the true purity | at least 90% |
| Expert grains checked, compared with the current process | at least 50% fewer |
| Time to process a 400-grain file | under 10 seconds |
| New user completes a lot check without help | 4 of 5 testers |

Report results **by variety**, not only on average. Compare against two baselines: an expert checking a random sample, and an Area-only rule.

## 7. Business case

**Net value per lot** = expert time saved + losses avoided on bad lots - false alarm cost - missed contamination cost - running cost

| Input | Value |
|---|---|
| Expert cost per hour | _(A) to fill in_ |
| Grains checked per hour by hand | _(A) to fill in_ |
| Cost of a false alarm (repeat inspection, delay) | _(A) to fill in_ |
| Cost of accepting a contaminated lot | _(A) to fill in_ |
| Share of deliveries that are contaminated | _(A) to fill in_ |

- Set the novelty alert limit on calibration lots to minimize expected cost. This replaces the fixed 2% rate used in the research.
- Vary each input by ±50% and show which one changes the decision to adopt the tool.
- Assume an expert is perfect only if you say so; human error is also a cost.

## 8. Work plan

### Week 5: Core and proof
- [x] Receive the handoff; retrain on the fit set
- [x] Build the lot simulator
- [x] Test the purity correction on calibration lots
- [x] **Go or no-go** (see below)
- [x] Tune the alert limit with the cost model; write the recommendation rule
- [x] Save one versioned pipeline: scaler, models, error rates, thresholds

**Go or no-go:** continue with purity if the intervals contain the true value in at least 90% of calibration lots and are narrow enough to separate 0% from 20% contamination. If not, choose one fallback:
1. Merge varieties that are often confused into one reported group.
2. Ship only the ranked list of grains for expert review, with no accept or reject advice.

### Week 6: App, evaluation and pitch
- [x] Build the app: upload, lot report, download (FastAPI in a Docker container for Vercel, in place of Streamlit)
- [x] Add tests for bad files, wrong units, an empty file and an unknown declared variety
- [x] Freeze everything, then run the test lots once
- [ ] Try it with 5 classmates and fix the main confusion
- [ ] Write the business case and model card; rehearse the demo

**Done when:** the app runs from a clean install by following the README, and all criteria in Section 6 are reported, met or not.

## 9. Suggested repository

```text
bean-screening/
  README.md
  research-plan.md
  data-product-plan.md
  requirements.txt
  data/           # split IDs and sample lots only; link to UCI for the data
  research/       # notebooks for Parts A to H
  src/            # validate, predict, purity, novelty, recommend, simulate
  models/         # versioned pipeline
  app/            # Streamlit app
  tests/
  docs/           # business case, model card, decision log
```

## 10. Risks

| Risk | Response |
|---|---|
| Model error hides small contamination | Correct purity, show the interval, use "inspect" when unsure |
| Simulated lots look cleaner than real ones | Label all results as simulated; plan a pilot before real use |
| A different camera changes the measurements | Compare new data with the training ranges; recalibrate for each site |
| Users trust the recommendation too much | Always show the interval and reason; require human sign-off |
| Rejections harm growers unfairly | Offer manual re-inspection; review error rates by variety |

## 11. After the class

1. **Shadow pilot:** run the tool beside the expert on real lots, with no effect on decisions.
2. **Monitor** purity error, alert rate, expert overrides and shifts in measurements.
3. **Retrain** when a new variety, site or camera is added, using the 50-label method from the research.

## 12. Deliverables

- [x] Working app and three sample lots (pure, mixed, unfamiliar bean)
- [x] Versioned pipeline with tests
- [x] One-page business case with the assumptions listed
- [x] One-page model card
- [ ] 5-minute demo