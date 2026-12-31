"""Part A: checks, redundancy and evidence for the representation. Label-free, dev rows only."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
from beans.common import load_features, plt, save_fig, save_result

X = load_features("dev")
q1, q3 = X.quantile(.25), X.quantile(.75)
iqr = q3 - q1
summary = X.agg(["min", "median", "max", "std", "skew"]).T
summary["pct_outside_3iqr"] = 100 * ((X < q1 - 3 * iqr) | (X > q3 + 3 * iqr)).mean()

corr = X.corr()
fig, ax = plt.subplots(figsize=(6.4, 5.4))
im = ax.imshow(corr, cmap="RdBu_r", vmin=-1, vmax=1)
ax.set_xticks(range(16), corr.columns, rotation=90)
ax.set_yticks(range(16), corr.columns)
ax.grid(False)
for i in range(16):
    for j in range(16):
        ax.text(j, i, f"{corr.iat[i, j]:.1f}", ha="center", va="center", fontsize=5.5,
                color="white" if abs(corr.iat[i, j]) > .65 else "black")
fig.colorbar(im, shrink=.8, label="Pearson correlation")
save_fig(fig, "a_correlation")

Z = StandardScaler().fit_transform(X)
eig = np.linalg.eigvalsh(np.cov(Z.T))[::-1]
r2 = 1 - 1 / np.diag(np.linalg.inv(np.corrcoef(Z.T)))
pca = PCA().fit(Z)
cum = pca.explained_variance_ratio_.cumsum()
pairs = [(corr.columns[i], corr.columns[j], corr.iat[i, j])
         for i in range(16) for j in range(i) if abs(corr.iat[i, j]) > .99]

fig, ax = plt.subplots(1, 2, figsize=(8, 2.8))
ax[0].semilogy(range(1, 17), eig, "o-", color="#2a6f97")
ax[0].set(xlabel="Principal component", ylabel="Eigenvalue (log scale)", title="Correlation-matrix spectrum")
ax[1].plot(range(1, 17), 100 * cum, "o-", color="#d1603d")
ax[1].axhline(99, ls="--", color="grey")
ax[1].set(xlabel="Components kept", ylabel="Variance explained (%)", title="Cumulative variance")
fig.tight_layout()
save_fig(fig, "a_pca_spectrum")

save_result("part_a", {
    "summary": summary.round(6).to_dict("index"),
    "pairs_abs_corr_above_0.99": pairs,
    "r2_from_other_features": dict(zip(X.columns, r2)),
    "eigenvalues": eig, "condition_number": eig[0] / eig[-1], "cumulative_variance": cum,
    "raw_variance_share_area_convexarea": float(X[["Area", "ConvexArea"]].var().sum() / X.var().sum()),
    "loadings_first_5": {f"PC{i+1}": dict(zip(X.columns, pca.components_[i])) for i in range(5)}})
print(summary.round(4).to_string())
print("cum", cum.round(4), "\ncond %.3g" % (eig[0] / eig[-1]), "\nmin R2", r2.min().round(4))
print("pairs", pairs)
