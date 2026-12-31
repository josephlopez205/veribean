"""Part B, label-free half: NumPy k-means check, k = 2..15, and two limits of k-means."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from beans.common import COLORS, N_JOBS, SEED, load_features, plt, save_fig, save_result
import numpy as np
from joblib import Parallel, delayed
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score, silhouette_samples
from beans.kmeans import NumpyKMeans
from beans.representation import make_representation

KS = list(range(2, 16))
X = load_features("dev")
Z = make_representation().fit_transform(X)


def one_k(k):
    ours = NumpyKMeans(k, n_init=10, random_state=SEED).fit(Z)
    ref = KMeans(k, n_init=10, random_state=SEED).fit(Z)
    s = silhouette_samples(Z, ours.labels_)
    # Stability: agreement of partitions from bootstrap samples, each applied to all rows.
    parts = []
    for b in range(10):
        rows = np.random.default_rng(1000 + b).integers(len(Z), size=len(Z))
        parts.append(KMeans(k, n_init=5, random_state=b).fit(Z[rows]).predict(Z))
    stab = [adjusted_rand_score(parts[i], parts[j]) for i in range(10) for j in range(i)]
    return ours, ref.inertia_, s, float(np.mean(stab)), float(np.std(stab))


fits = dict(zip(KS, Parallel(N_JOBS)(delayed(one_k)(k) for k in KS)))
table = [{"k": k, "inertia_numpy": o.inertia_, "inertia_sklearn": r, "gap_pct": 100 * (o.inertia_ / r - 1),
          "silhouette": s.mean(), "stability_ari": st, "stability_sd": sd,
          "smallest_cluster": np.bincount(o.labels_).min()} for k, (o, r, s, st, sd) in fits.items()]

fig, ax = plt.subplots(1, 3, figsize=(9, 2.7))
for a, key, title in zip(ax, ("inertia_numpy", "silhouette", "stability_ari"),
                         ("Inertia", "Mean silhouette", "Bootstrap stability (ARI)")):
    a.plot(KS, [t[key] for t in table], "o-", color=COLORS[0])
    a.set(xlabel="k", title=title)
fig.tight_layout()
save_fig(fig, "b_choose_k")

top3 = sorted(sorted(KS, key=lambda k: -fits[k][2].mean())[:3])
fig, ax = plt.subplots(1, 3, figsize=(9, 3), sharex=True)
for a, k in zip(ax, top3):
    s, lab, base = fits[k][2], fits[k][0].labels_, 0
    for j in range(k):
        v = np.sort(s[lab == j])
        a.fill_betweenx(np.arange(base, base + len(v)), 0, v, color=COLORS[j % 7])
        base += len(v) + 100
    a.axvline(s.mean(), color="black", ls="--", lw=.8)
    a.set(title=f"k = {k} (mean {s.mean():.3f})", xlabel="Silhouette", yticks=[])
fig.tight_layout()
save_fig(fig, "b_silhouettes")


# Limits, shown for a range of k so that they do not depend on the final choice.
def init_study(k):
    pp = NumpyKMeans(k, n_init=50, random_state=1).fit(Z).all_inertias_
    rd = NumpyKMeans(k, n_init=50, init="random", random_state=1).fit(Z).all_inertias_
    return pp, rd


init_ks = [3, 4, 5, 6, 7, 8]
studies = dict(zip(init_ks, Parallel(N_JOBS)(delayed(init_study)(k) for k in init_ks)))
init = {}
for k, (pp, rd) in studies.items():
    best = min(pp.min(), rd.min())
    init[k] = {n: {"pct_runs_over_1pct_worse": 100 * (v > 1.01 * best).mean(),
                   "worst_excess_pct": 100 * (v.max() / best - 1)} for n, v in (("kmeans++", pp), ("random", rd))}

scaling = {}
for k in init_ks:
    raw = KMeans(k, n_init=10, random_state=SEED).fit(X.to_numpy()).labels_
    area = KMeans(k, n_init=10, random_state=SEED).fit(X[["Area"]].to_numpy()).labels_
    scaling[k] = {"raw_vs_area_only_ari": adjusted_rand_score(raw, area),
                  "raw_vs_committed_ari": adjusted_rand_score(raw, fits[k][0].labels_)}

shape = {}
for k in init_ks:
    lab = fits[k][0].labels_
    shape[k] = []
    for j in range(k):
        ev = np.linalg.eigvalsh(np.cov(Z[lab == j].T))[::-1]
        shape[k].append({"size": int((lab == j).sum()), "axis_ratio_1_to_3": float(np.sqrt(ev[0] / ev[2])),
                         "total_variance": float(ev.sum())})

save_result("part_b_select", {"table": table, "silhouette_top3": top3, "init": init, "scaling": scaling, "shape": shape})
for t in table:
    print({a: round(float(v), 4) for a, v in t.items()})
print("init", init, "\nscaling", scaling)
