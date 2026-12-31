# Business case: VeriBean seed lot screening

**Recommendation:** do not adopt the tool on savings alone yet. Run it beside the expert first, and measure what an "inspect" really costs. That one figure decides whether the tool pays.

The tool screens a 400-grain sample and advises accept, inspect or reject. On simulated lots it cuts the grains an expert must check by 86%, and it accepted no lot with 10% or 20% foreign grains from a known variety. Its weakness is caution: it accepts only 49% of good lots outright, against 95% for a full hand check, and sends nearly all the others to inspection.

## Cost per lot

| | Expert time and running cost | Good lots held up | Bad lots accepted | Total |
|---|---|---|---|---|
| VeriBean | ₱35 | ₱692 | ₱4 | **₱731** |
| Expert checks all 400 grains | ₱300 | ₱65 | ₱0 | **₱365** |
| No check | ₱0 | ₱0 | ₱1,500 | **₱1,500** |

With these assumptions the tool costs ₱365 more per lot than a hand check, and saves ₱769 against no check. It beats the hand check when holding up a good lot costs less than about ₱626. If "inspect" only means that the expert then checks the full sample by hand (₱300), the tool saves ₱136 per lot.

## Assumptions

None of these comes from a real cooperative. All can be changed on the "Is it worth it?" page.

| Input (A) | Value | Net value at half and at 1.5 times |
|---|---|---|
| Cost of holding up a good lot | ₱1,500 | −₱52 and −₱679 |
| Grains checked per hour by hand | 400 | −₱95 and −₱455 |
| Expert cost per hour | ₱300 | −₱501 and −₱230 |
| Share of lots that are bad | 10% | −₱396 and −₱334 |
| Cost of accepting a bad lot | ₱15,000 | −₱363 and −₱367 |
| Running cost per lot | ₱5 | −₱363 and −₱368 |

No single change of 50% makes the tool cheaper than a hand check. A quarter of bad lots are assumed to contain a variety the tool does not know. The expert is assumed never to miss a bad lot. If experts miss some, the tool looks better: at these costs it breaks even when they miss about 24% of bad lots.

## Method

Net value per lot = expert time saved + losses avoided on bad lots − good lots held up − bad lots accepted − running cost. "Good" means 0% or 2% foreign grains, "bad" means 10% or 20%. Lots with 5% are borderline and left out. Rates come from the single test in `results/product_evaluation.json`. The alert limit (3.5% unfamiliar grains) was chosen on calibration lots to minimize this same expected cost.
