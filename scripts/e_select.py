"""Part E, label-free half: Gaussian mixtures by BIC/AIC and Bayesian mixtures."""
import sys
import warnings
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from beans.common import COLORS, N_JOBS, load_features, plt, save_fig, save_result
import numpy as np
from joblib import Parallel, delayed
from sklearn.mixture import BayesianGaussianMixture, GaussianMixture
from beans.representation import make_representation

KS, TYPES, SEEDS = list(range(1, 16)), ("full", "tied", "diag", "spherical"), range(5)
Z = make_representation().fit_transform(load_features("dev"))


def fit(t, k, s):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        g = GaussianMixture(k, covariance_type=t, random_state=s, max_iter=500).fit(Z)
    return {"type": t, "k": k, "seed": s, "bic": g.bic(Z), "aic": g.aic(Z), "loglik": g.score(Z) * len(Z),
            "params": g._n_parameters(), "converged": g.converged_, "min_weight": g.weights_.min()}


def bayes(prior, s):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        g = BayesianGaussianMixture(n_components=15, weight_concentration_prior=prior, max_iter=1000,
                                    random_state=s).fit(Z)
    return {"prior": prior, "seed": s, "kept": int((g.weights_ > .01).sum()), "converged": g.converged_,
            "weights": np.sort(g.weights_)[::-1]}


jobs = [delayed(fit)(t, k, s) for k in KS[::-1] for t in TYPES for s in SEEDS]
jobs = [delayed(bayes)(p, s) for p in (1e-3, 1.0, 1e3) for s in SEEDS] + jobs
res = Parallel(N_JOBS)(jobs)
bgm, runs = res[:15], res[15:]

fig, ax = plt.subplots(1, 2, figsize=(9, 3), sharey=True)
best = {}
for t, c in zip(TYPES, COLORS):
    for a, crit in zip(ax, ("bic", "aic")):
        v = np.array([[r[crit] for r in runs if r["type"] == t and r["k"] == k] for k in KS]) / 1000
        a.plot(KS, v.min(1), "o-", ms=3, color=c, label=t)
        a.fill_between(KS, v.min(1), v.max(1), color=c, alpha=.2)
        a.set(xlabel="Components", title=crit.upper() + " (thousands, lower is better)")
        best[f"{t}_{crit}"] = {k: float(x * 1000) for k, x in zip(KS, v.min(1))}
ax[0].legend(); fig.tight_layout(); save_fig(fig, "e_bic_aic")
save_result("part_e_select", {"best": best, "runs": runs, "bayesian": bgm})
for t in TYPES:
    print(t, "BIC", [round(best[f"{t}_bic"][k] / 1000, 2) for k in KS])
print("full AIC", [round(best["full_aic"][k] / 1000, 2) for k in KS])
print("full BIC spread", [round(np.ptp([r["bic"] for r in runs if r["type"] == "full" and r["k"] == k])) for k in KS])
print("not converged", sum(not r["converged"] for r in runs))
for b in bgm:
    print(b["prior"], b["seed"], b["kept"], b["converged"])
