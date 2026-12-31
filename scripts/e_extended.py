"""Part E diagnostic: BIC and AIC beyond the allowed 15 components. Label-free; changes no choice."""
import sys
import warnings
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from beans.common import COLORS, N_JOBS, load_features, plt, save_fig, save_result
import numpy as np
from joblib import Parallel, delayed
from sklearn.mixture import GaussianMixture
from beans.representation import make_representation

Z = make_representation().fit_transform(load_features("dev"))
KS = [10, 15, 20, 30, 40, 50, 60, 80]


def fit(k, s):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        g = GaussianMixture(k, random_state=s, max_iter=300).fit(Z)
    return g.bic(Z), g.aic(Z)


jobs = [(k, s) for k in KS[::-1] for s in range(2)]
res = dict(zip(jobs, Parallel(N_JOBS)(delayed(fit)(*j) for j in jobs)))
bic, aic = ([min(res[k, s][i] for s in range(2)) for k in KS] for i in (0, 1))
fig, ax = plt.subplots(figsize=(4.4, 2.5))
ax.plot(KS, np.array(bic) / 1000, "o-", color=COLORS[0], label="BIC"); ax.plot(KS, np.array(aic) / 1000, "o-", color=COLORS[1], label="AIC")
ax.axvline(15, color="grey", ls="--", lw=.8); ax.set(xlabel="Components (dashed: search limit)", ylabel="Thousands"); ax.legend()
save_fig(fig, "e_extended")
save_result("part_e_extended", {"k": KS, "bic": bic, "aic": aic, "bic_best_k": KS[int(np.argmin(bic))], "aic_best_k": KS[int(np.argmin(aic))]})
print(np.round(bic), np.round(aic))
