"""Purity of a lot, corrected for the classifier's known errors, with a bootstrap interval."""
import numpy as np


def simple_correction(q, s, f):
    """purity = (q - f) / (s - f), limited to 0..1."""
    return np.clip((q - f) / np.maximum(s - f, 1e-6), 0, 1)


def resample_confusion(cm, n_boot, rng, batch=None):
    """Redraw each true variety's row from its own error rates.

    batch gives the number of grains per variety to redraw. By default it is the number measured. A smaller
    number widens the interval, to allow for error rates that differ between batches of grain.
    """
    n = (cm.sum(1) if batch is None else np.asarray(batch)).astype(int)
    return np.stack([rng.multinomial(n[i], cm[i] / cm[i].sum(), size=n_boot) for i in range(len(cm))], axis=1) / n[:, None]


def purity_interval(counts, cm, declared, n_boot=2000, seed=0, method="matrix", level=0.95, batch=None):
    """counts: grains predicted as each variety. cm: calibration counts, rows true, columns predicted."""
    rng = np.random.default_rng(seed)
    counts, cm = np.asarray(counts, float), np.asarray(cm, float)
    total = counts.sum()
    rates = cm / cm.sum(1, keepdims=True)
    lots = rng.multinomial(int(total), counts / total, size=n_boot) / total
    boots = resample_confusion(cm, n_boot, rng, batch)
    others = np.arange(len(cm)) != declared
    if method == "simple":
        point = simple_correction(counts[declared] / total, rates[declared, declared], rates[others, declared].mean())
        dist = simple_correction(lots[:, declared], boots[:, declared, declared], boots[:, others, declared].mean(1))
        mix = None
    else:
        # Observed shares = (error rates transposed) x true shares. Solving for the true shares applies
        # the same correction to all varieties at once, so f follows from the contaminants actually seen.
        solved = np.clip(np.linalg.solve(rates.T, counts / total), 0, None)
        mix = solved / solved.sum()
        d = np.linalg.solve(boots.transpose(0, 2, 1), lots[..., None])[..., 0]
        dist = np.clip(d[:, declared], 0, 1)
        point = float(np.clip(np.linalg.solve(rates.T, counts / total)[declared], 0, 1))
    lo, hi = np.quantile(dist, [(1 - level) / 2, (1 + level) / 2])
    return {"purity": float(point), "low": float(lo), "high": float(hi), "raw": float(counts[declared] / total), "mix": mix}
