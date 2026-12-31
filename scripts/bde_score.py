"""Unlock labels once and score the committed choices of Parts B, D and E."""
import sys
import warnings
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from beans.common import COLORS, N_JOBS, SEED, load_decision, load_features, plt, save_fig, save_result, unlock_labels
import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.cluster import DBSCAN, HDBSCAN, KMeans
from sklearn.metrics import adjusted_rand_score, normalized_mutual_info_score
from sklearn.mixture import GaussianMixture
from sklearn.neighbors import KNeighborsClassifier, NearestNeighbors
from beans.kmeans import NumpyKMeans
from beans.representation import make_representation

warnings.filterwarnings("ignore")
B, D, E = (load_decision(p) for p in "bde")
Xdev, Xte = load_features("dev"), load_features("test")
rep = make_representation().fit(Xdev)
Z, Zt = rep.transform(Xdev), rep.transform(Xte)

# Fit everything first; read labels only afterwards.
km = NumpyKMeans(B["k"], n_init=B["n_init"], random_state=SEED).fit(Z)
gm = GaussianMixture(E["k"], covariance_type=E["covariance_type"], n_init=E["n_init"], max_iter=500, random_state=SEED).fit(Z)
db = DBSCAN(**D["dbscan"]).fit(Z)
hd = HDBSCAN(**D["hdbscan"], copy=True).fit(Z)


def extend(points, labels, cutoff, new):
    """Assign new points by k nearest neighbours; beyond the cut-off they are noise (-1)."""
    knn = KNeighborsClassifier(D["knn"]["n_neighbors"]).fit(points, labels)
    out = knn.predict(new)
    out[knn.kneighbors(new, n_neighbors=1)[0][:, 0] > cutoff] = -1
    return out


core = db.core_sample_indices_
db_test = extend(Z[core], db.labels_[core], D["dbscan"]["eps"], Zt)
kept = hd.labels_ >= 0
hd_cut = np.quantile(NearestNeighbors(n_neighbors=1).fit(Z[kept]).kneighbors()[0], .99)
hd_test = extend(Z[kept], hd.labels_[kept], hd_cut, Zt)

y, yt = unlock_labels(Xdev.index), unlock_labels(Xte.index)
ari, nmi = adjusted_rand_score, normalized_mutual_info_score


def score(name, dev, test):
    c, ct = dev >= 0, test >= 0
    return {"model": name, "clusters": len(set(dev[c])), "noise_pct_dev": 100 * (~c).mean(), "noise_pct_test": 100 * (~ct).mean(),
            "ari_dev": ari(y, dev), "nmi_dev": nmi(y, dev), "ari_test": ari(yt, test), "nmi_test": nmi(yt, test),
            "ari_dev_clustered_only": ari(y[c], dev[c]), "nmi_dev_clustered_only": nmi(y[c], dev[c])}


gm_dev, gm_test = gm.predict(Z), gm.predict(Zt)
rows = [score("k-means, k = 3", km.labels_, km.predict(Zt)), score("DBSCAN", db.labels_, db_test),
        score("HDBSCAN", hd.labels_, hd_test), score("Gaussian mixture, 15 full", gm_dev, gm_test)]
tables = {n: pd.crosstab(pd.Series(lab, index=y.index, name="cluster"), y)
          for n, lab in (("kmeans", km.labels_), ("dbscan", db.labels_), ("hdbscan", hd.labels_), ("gmm", gm_dev))}


def matched(k, s):
    g = GaussianMixture(k, random_state=s, max_iter=500).fit(Z)
    m = KMeans(k, n_init=1, random_state=s).fit(Z)
    return [{"k": k, "seed": s, "model": n, "fit": f, "ari": ari(y, p), "nmi": nmi(y, p)}
            for n, f, p in (("gmm", g.lower_bound_, g.predict(Z)), ("kmeans", -m.inertia_, m.labels_))]


KS = range(2, 16)
runs = pd.DataFrame(sum(Parallel(N_JOBS)(delayed(matched)(k, s) for k in reversed(KS) for s in range(10)), []))
best = runs.loc[runs.groupby(["model", "k"])["fit"].idxmax()].set_index(["model", "k"])
fig, ax = plt.subplots(1, 2, figsize=(8.4, 2.8))
for a, metric in zip(ax, ("ari", "nmi")):
    for (name, label), c in zip((("gmm", "Gaussian mixture, full"), ("kmeans", "k-means")), COLORS):
        g = runs[runs.model == name].groupby("k")[metric]
        a.plot(list(KS), best.loc[name][metric], "o-", ms=3, color=c, label=label)
        a.fill_between(list(KS), g.min(), g.max(), color=c, alpha=.18)
    a.set(xlabel="k", title=f"{metric.upper()} at matched k (band: 10 seeds)")
ax[0].legend(); fig.tight_layout(); save_fig(fig, "e_matched_k")

# Twenty most uncertain grains: highest entropy of the membership probabilities.
P = gm.predict_proba(Z)
ent = -(P * np.log(np.clip(P, 1e-300, None))).sum(1)
idx = np.argsort(-ent)[:20]
major = tables["gmm"].idxmax(axis=1)
top2 = np.argsort(-P[idx], axis=1)[:, :2]
unc = [{"row_id": int(y.index[i]), "variety": y.iloc[i], "entropy": ent[i], "p1": P[i, a], "p2": P[i, b],
        "component_varieties": [major[a], major[b]], "log_density_percentile": float((gm.score_samples(Z) < gm.score_samples(Z[[i]])[0]).mean() * 100)}
       for i, (a, b) in zip(idx, top2)]
names = sorted(y.unique())
fig, ax = plt.subplots(1, 2, figsize=(9, 3.4), sharey=True)
for v, c in zip(names, COLORS):
    m = (y == v).to_numpy(); ax[0].scatter(Z[m, 0], Z[m, 1], s=2, color=c, alpha=.4, label=v.title(), rasterized=True)
ax[0].legend(markerscale=4, fontsize=7); ax[0].set(xlabel="PC1", ylabel="PC2", title="True varieties (after unlocking)")
ax[1].scatter(Z[:, 0], Z[:, 1], s=2, c="#cccccc", rasterized=True)
ax[1].scatter(Z[idx, 0], Z[idx, 1], s=22, color="#c0392b", edgecolor="black", lw=.4, label="20 most uncertain")
ax[1].legend(fontsize=7); ax[1].set(xlabel="PC1", title="Least certain memberships")
fig.tight_layout(); save_fig(fig, "e_uncertain")

prob_top = P.max(1)
axis_ratio = {}
for v in names:
    ev = np.linalg.eigvalsh(np.cov(Z[(y == v).to_numpy()].T))[::-1]
    axis_ratio[v] = float(np.sqrt(ev[0] / ev[2]))
means = Xdev.groupby(y)[["Area", "AspectRation", "roundness", "Compactness"]].mean()
save_result("part_bde_scores", {
    "scores": rows, "tables": {n: t.to_dict("index") for n, t in tables.items()},
    "matched_best": {m: best.loc[m][["ari", "nmi"]].to_dict("index") for m in ("gmm", "kmeans")},
    "matched_seed_sd": runs.groupby(["model", "k"])["ari"].std().unstack(0).to_dict(),
    "uncertain": unc, "share_top_probability_below_0.9": float((prob_top < .9).mean()),
    "same_variety_pairs_in_top20": sum(len(set(u["component_varieties"])) == 1 for u in unc),
    "variety_axis_ratio_1_to_3": axis_ratio, "variety_means": means.to_dict("index"), "bic_15": gm.bic(Z)})
print(pd.DataFrame(rows).round(3).to_string())
for n, t in tables.items(): print(n); print(t.to_string())
print(best["ari"].unstack(0).round(3).T.to_string()); print(means.round(3).to_string())
print(pd.DataFrame(unc).round(2).to_string())
