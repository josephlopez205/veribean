"""Simulated lots: 400 grains drawn at a stated contamination rate from labelled grains."""
import numpy as np

LEVELS = (0.0, 0.02, 0.05, 0.10, 0.20)
N_GRAINS = 400


def draw_lot(y, declared, level, contaminant, rng, n=N_GRAINS, varieties=None):
    """Row positions of one lot. The number of foreign grains is binomial, as in a real sample.

    contaminant is a variety name, or 'mix' for equal chances of every other variety.
    Grains are drawn with replacement, so repeated lots are not fully independent.
    """
    k = rng.binomial(n, level)
    own = rng.choice(np.flatnonzero(y == declared), n - k)
    if contaminant == "mix":
        kinds = rng.choice([v for v in varieties if v != declared], k)
    else:
        kinds = np.full(k, contaminant)
    foreign = [rng.choice(np.flatnonzero(y == v)) for v in kinds]
    return np.r_[own, np.array(foreign, int)]


def plan_lots(varieties, per_cell):
    """Every declared variety x level x contaminant, per_cell lots each (7 contaminants: six single, one mix)."""
    return [(d, l, c, r) for d in varieties for l in LEVELS for c in [*(v for v in varieties if v != d), "mix"] for r in range(per_cell)]
