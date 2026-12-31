"""Part D, label-free half: k-distance plot, DBSCAN map, HDBSCAN sweep."""
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from beans.common import COLORS, N_JOBS, load_features, plt, save_fig, save_result
import numpy as np
from joblib import Parallel, delayed
from sklearn.cluster import DBSCAN, HDBSCAN
from sklearn.neighbors import NearestNeighbors
from beans.representation import make_representation

EPS = [0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2, 1.4, 1.6]
MIN_SAMPLES = [5, 10, 20, 40, 80, 160]
Z = make_representation().fit_transform(load_features("dev"))
n = len(Z)


def describe(lab):
    sizes = np.sort(np.bincount(lab[lab >= 0]))[::-1] if (lab >= 0).any() else np.array([0])
    return {"clusters": int((sizes > 0).sum()), "clusters_over_1pct": int((sizes >= .01 * n).sum()),
            "noise_pct": 100 * float((lab < 0).mean()), "largest_pct": 100 * sizes[0] / n,
            "second_pct": 100 * (sizes[1] if len(sizes) > 1 else 0) / n, "sizes": sizes[:8]}


dist = NearestNeighbors(n_neighbors=161).fit(Z).kneighbors()[0]
fig, ax = plt.subplots(figsize=(4.6, 2.7))
for m, c in zip((5, 20, 80), COLORS):
    ax.plot(np.sort(dist[:, m - 2]), color=c, label=f"min_samples = {m}")
ax.set(xlabel="Grains, sorted", ylabel="Distance to neighbour", ylim=(0, 3)); ax.legend()
save_fig(fig, "d_kdistance")


def knee(m):
    y = np.sort(dist[:, m - 2]); x = np.linspace(0, 1, len(y)); yy = (y - y[0]) / (y[-1] - y[0])
    return float(y[np.argmax(x - yy)])


grid = Parallel(N_JOBS)(delayed(lambda e, m: {"eps": e, "min_samples": m, **describe(DBSCAN(eps=e, min_samples=m).fit_predict(Z))})(e, m)
                        for e in EPS for m in MIN_SAMPLES)
fig, ax = plt.subplots(1, 3, figsize=(10, 2.9))
for a, key, title, fmt in zip(ax, ("clusters_over_1pct", "noise_pct", "largest_pct"),
                              ("Clusters with at least 1% of grains", "Noise (%)", "Largest cluster (%)"), ("{:.0f}",) * 3):
    M = np.array([g[key] for g in grid]).reshape(len(EPS), len(MIN_SAMPLES)).T
    a.imshow(M, aspect="auto", cmap="viridis"); a.grid(False)
    a.set_xticks(range(len(EPS)), EPS, fontsize=7); a.set_yticks(range(len(MIN_SAMPLES)), MIN_SAMPLES)
    a.set(xlabel="eps", ylabel="min_samples", title=title)
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            a.text(j, i, fmt.format(M[i, j]), ha="center", va="center", fontsize=6.5,
                   color="black" if M[i, j] > (M.min() + M.max()) / 2 else "white")
fig.tight_layout(); save_fig(fig, "d_dbscan_map")

hdb = []
for mcs in (25, 50, 100, 200, 400):
    for ms in (5, 10, 25, 50):
        t = time.perf_counter()
        lab = HDBSCAN(min_cluster_size=mcs, min_samples=ms, copy=True).fit_predict(Z)
        hdb.append({"min_cluster_size": mcs, "min_samples": ms, "seconds": round(time.perf_counter() - t, 1), **describe(lab)})
timeless = [{k: v for k, v in r.items() if k != "seconds"} for r in hdb]
save_result("part_d_select", {"knee_eps": {m: knee(m) for m in MIN_SAMPLES}, "dbscan": grid, "hdbscan": timeless})
print({m: round(knee(m), 2) for m in MIN_SAMPLES})
for g in grid + hdb:
    print({k: (np.round(v, 1).tolist() if isinstance(v, (float, np.ndarray)) else v) for k, v in g.items()})
