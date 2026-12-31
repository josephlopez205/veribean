"""Draw the paper's figures in IEEE format from results/, recomputing only what is not stored there."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from beans.common import ROOT, SEED, load_decision, load_features, load_result, plt, unlock_labels
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.datasets import load_sample_image
from sklearn.metrics import silhouette_samples
from sklearn.neighbors import NearestNeighbors
from beans.kmeans import NumpyKMeans
from beans.representation import make_representation

OUT = ROOT / "paper" / "figures"
if not OUT.parent.exists():
    sys.exit(print("No paper/ folder (it is kept out of Git): nothing to draw."))
OUT.mkdir(parents=True, exist_ok=True)
COL, PAGE = 3.5, 7.16  # IEEE column and text widths, inches
TNR = "Times New Roman"
plt.rcParams.update({
    "font.family": "serif", "font.serif": [TNR, "Liberation Serif", "Nimbus Roman", "STIXGeneral"], "font.size": 8,
    "axes.labelsize": 8, "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 7, "axes.linewidth": .5,
    "mathtext.fontset": "custom", "mathtext.rm": TNR, "mathtext.it": f"{TNR}:italic", "mathtext.bf": f"{TNR}:bold",
    "xtick.direction": "in", "ytick.direction": "in", "xtick.major.width": .5, "ytick.major.width": .5,
    "axes.spines.top": True, "axes.spines.right": True, "axes.grid": False, "legend.frameon": True, "legend.fancybox": False,
    "legend.edgecolor": "black", "legend.framealpha": 1, "patch.linewidth": .5, "lines.linewidth": 1, "lines.markersize": 3,
    "pdf.fonttype": 42, "savefig.bbox": None, "savefig.dpi": 600, "figure.constrained_layout.use": True})
C = ["#0072B2", "#D55E00", "#009E73", "#7B3F99", "#B8860B", "#4D4D4D", "#CC79A7"]
M, LS = ["o", "s", "^", "D", "v", "P", "X"], ["-", "--", "-.", ":", "-", "--", "-."]
K = r"Number of clusters, $k$"


def save(fig, name):
    fig.savefig(OUT / f"{name}.pdf", metadata={"CreationDate": None})
    plt.close(fig)


def panel(ax, i, xlabel=""):
    ax.set_xlabel(f"{xlabel}\n({'abcdefgh'[i]})" if xlabel else f"({'abcdefgh'[i]})")


def heat(ax, V, xt, yt, fmt, size, light, **kw):
    im = ax.imshow(V, aspect="auto", **kw)
    ax.set_xticks(range(len(xt)), xt); ax.set_yticks(range(len(yt)), yt); ax.tick_params(length=0)
    for (i, j), v in np.ndenumerate(np.asarray(V)):
        ax.text(j, i, fmt.format(v), ha="center", va="center", fontsize=size, color="white" if light(v) else "black")
    return im


X = load_features("dev")
rep = make_representation().fit(X)
Z = rep.transform(X)

# Correlation matrix
corr = X.corr()
names = {"AspectRation": "AspectRatio", "roundness": "Roundness"}
lab = [names.get(c, c) for c in corr.columns]
fig, ax = plt.subplots(figsize=(COL, 3.15))
im = ax.imshow(corr, cmap="RdBu_r", vmin=-1, vmax=1)
ax.set_xticks(range(16), lab, rotation=90); ax.set_yticks(range(16), lab); ax.tick_params(length=0)
fig.colorbar(im, ax=ax, shrink=.85, label="Pearson correlation")
save(fig, "correlation")

# Selection of k
T = load_result("part_b_select")["table"]
ks = [t["k"] for t in T]
fig, ax = plt.subplots(1, 3, figsize=(PAGE, 1.75))
for i, (key, lab_, f) in enumerate((("inertia_numpy", r"Inertia ($\times 10^3$)", 1e-3), ("silhouette", "Mean silhouette", 1), ("stability_ari", "Bootstrap stability (ARI)", 1))):
    ax[i].plot(ks, [t[key] * f for t in T], marker=M[0], color=C[0]); ax[i].set_ylabel(lab_); ax[i].set_xticks(range(2, 16, 2))
    ax[i].axvline(3, color="black", lw=.6, ls=":"); panel(ax[i], i, K)
save(fig, "choose_k")

fig, ax = plt.subplots(1, 3, figsize=(COL, 1.8))
for i, k in enumerate((2, 3, 6)):
    m = NumpyKMeans(k, n_init=10, random_state=SEED).fit(Z)
    s, base = silhouette_samples(Z, m.labels_), 0
    for j in range(k):
        v = np.sort(s[m.labels_ == j])
        ax[i].fill_betweenx(np.arange(base, base + len(v)), 0, v, color=C[j], lw=0, rasterized=True); base += len(v) + 120
    ax[i].axvline(s.mean(), color="black", ls="--", lw=.7); ax[i].set(yticks=[], xlim=(-.25, .8), xticks=[0, .4, .8]); panel(ax[i], i, "Silhouette")
ax[0].set_ylabel("Grains, grouped by cluster")
save(fig, "silhouettes")

# Image segmentation: same settings as scripts/c_segment.py
img = load_sample_image("flower.jpg") / 255.0
h, w, _ = img.shape
pix = img.reshape(-1, 3)
rr, cc = np.mgrid[0:h, 0:w]
pos = np.c_[rr.ravel(), cc.ravel()] / max(h, w)
rows = np.random.default_rng(SEED).choice(len(pix), 20000, replace=False)


def segment(F, k):
    L = KMeans(k, n_init=5, random_state=SEED).fit(F[rows]).predict(F)
    return np.array([pix[L == j].mean(0) for j in range(k)])[L].reshape(h, w, 3)


def pictures(ims, shape, size, name):
    fig, ax = plt.subplots(*shape, figsize=size)
    for i, (a, im) in enumerate(zip(ax.flat, ims)):
        a.imshow(np.clip(im, 0, 1), interpolation="none"); a.set(xticks=[], yticks=[]); panel(a, i)
    save(fig, name)


pictures([img] + [segment(pix, k) for k in (2, 4, 6, 8, 10)], (1, 6), (PAGE, 1.0), "seg_color")
pictures([segment(np.c_[pix, wt * pos], 6) for wt in (0, .3, 1, 3)], (2, 2), (COL, 2.6), "seg_position")

# Density
dist = NearestNeighbors(n_neighbors=80).fit(Z).kneighbors()[0]
fig, ax = plt.subplots(figsize=(COL, 2.0))
for i, m in enumerate((5, 10, 20, 80)):
    ax.plot(np.sort(dist[:, m - 2]), color=C[i], ls=LS[i], label=f"min_samples = {m}")
ax.axhline(1.4, color="black", lw=.6); ax.text(200, 1.45, "eps = 1.4", fontsize=7)
ax.set(xlabel="Grains, sorted by distance", ylabel="Distance to neighbor", ylim=(0, 3), xlim=(0, len(Z))); ax.legend(loc="upper center")
save(fig, "kdistance")

G = pd.DataFrame(load_result("part_d_select")["dbscan"])
fig, ax = plt.subplots(1, 3, figsize=(PAGE, 1.9))
for i, key in enumerate(("clusters_over_1pct", "noise_pct", "largest_pct")):
    V = G.pivot(index="min_samples", columns="eps", values=key)
    heat(ax[i], V, V.columns, V.index, "{:.0f}", 6.5, lambda v, hi=V.values.max(): v > .55 * hi, cmap="Greys", vmin=0, vmax=V.values.max() * 1.1)
    panel(ax[i], i, "eps")
ax[0].set_ylabel("min_samples")
save(fig, "dbscan_map")

# Mixture selection
E, X2 = load_result("part_e_select")["best"], load_result("part_e_extended")
fig, ax = plt.subplots(1, 3, figsize=(PAGE, 2.0))
for i, crit in enumerate(("bic", "aic")):
    for j, t in enumerate(("full", "tied", "diag", "spherical")):
        ax[i].plot(range(1, 16), [v / 1e3 for v in E[f"{t}_{crit}"].values()], color=C[j], ls=LS[j], marker=M[j], label=t)
    ax[i].set_ylabel(crit.upper() + r" ($\times 10^3$)"); ax[i].set_xticks(range(1, 16, 2)); panel(ax[i], i, "Number of components")
ax[0].legend()
for j, crit in enumerate(("bic", "aic")):
    ax[2].plot(X2["k"], np.array(X2[crit]) / 1e3, color=C[j], ls=LS[j], marker=M[j], label=crit.upper())
ax[2].axvline(15, color="black", lw=.6, ls=":"); ax[2].set_ylabel(r"Criterion ($\times 10^3$)"); ax[2].legend(); panel(ax[2], 2, "Number of components")
save(fig, "bic_aic")

S = load_result("part_bde_scores")
y = unlock_labels(X.index).to_numpy()
fig, ax = plt.subplots(figsize=(COL, 3.0))
for i, v in enumerate(sorted(set(y))):
    m = y == v
    ax.scatter(Z[m, 0], Z[m, 1], s=1.6, color=C[i], marker=M[i], lw=0, alpha=.55, rasterized=True, label=v.title())
u = X.index.get_indexer([r["row_id"] for r in S["uncertain"]])
ax.scatter(Z[u, 0], Z[u, 1], s=16, facecolor="white", edgecolor="black", lw=.8, label="Most uncertain")
ax.set(xlabel="First principal component", ylabel="Second principal component")
leg = fig.legend(loc="outside upper center", ncol=4, handletextpad=.2, columnspacing=.8)
for q in leg.legend_handles[:7]: q.set_sizes([14]); q.set_alpha(1)
save(fig, "scatter")

fig, ax = plt.subplots(1, 2, figsize=(COL, 1.95))
for i, metric in enumerate(("ari", "nmi")):
    for j, (m, n) in enumerate((("gmm", "Mixture"), ("kmeans", "k-means"))):
        v = [r[metric] for r in S["matched_best"][m].values()]
        kw = dict(color=C[j], ls=LS[j], marker=M[j], label=n)
        if metric == "ari": ax[i].errorbar(np.arange(2, 16) + (j - .5) * .16, v, yerr=list(S["matched_seed_sd"][m].values()), elinewidth=.5, capsize=1.2, capthick=.5, **kw)
        else: ax[i].plot(range(2, 16), v, **kw)
    ax[i].set_ylabel(metric.upper(), labelpad=1); ax[i].set_xticks(range(2, 16, 4)); panel(ax[i], i, r"$k$")
ax[1].legend(loc="lower right")
save(fig, "matched_k")

# Detection
F = load_result("part_f")
det = ["Gaussian mixture", "Isolation forest", "Local outlier factor", "One-class SVM", "PCA error", "Area only"]
order = F["order_hard_to_easy"]
fig, ax = plt.subplots(1, 2, figsize=(PAGE, 1.9), sharey=True)
for i, m in enumerate(("auc", "ap")):
    heat(ax[i], [[F["novelty_mean"][v][d][m] for v in order] for d in det], [v.title() for v in order], det, "{:.2f}", 7, lambda v: v > .6, cmap="Greys", vmin=0, vmax=1.15)
    panel(ax[i], i, "Held-out variety")
save(fig, "novelty")

fig, ax = plt.subplots(figsize=(COL, 2.0))
kk = [int(k) for k in F["components"]]
for i, (m, n) in enumerate((("ap", "Average precision"), ("auc", "ROC AUC"), ("bombay_captured", "Bombay concentration"))):
    r = [v[m] for v in F["components"].values()]
    ax.errorbar(kk, [q["mean"] for q in r], yerr=[q["sd"] for q in r], color=C[i], ls=LS[i], marker=M[i], elinewidth=.5, capsize=1.5, capthick=.5, label=n)
ax.set(xlabel="Number of components", ylabel="Value", ylim=(-.05, 1.1)); ax.legend(loc="center right")
save(fig, "components")

R = load_result("part_g")
runs = pd.DataFrame(R["runs"])
st = ["Random 50", "Representative 50", "Propagated to all", "Propagated to nearest 50%"]
fig, ax = plt.subplots(2, 1, figsize=(COL, 2.9))
for i, (m, n) in enumerate((("accuracy", "Test accuracy"), ("macro_f1", "Test macro-F1"))):
    for j, s in enumerate(st):
        v = runs[runs.strategy == s][m].to_numpy()
        ax[i].plot(v, j + np.linspace(-.22, .22, len(v)), ls="", marker=M[j], ms=2.4, color=C[j]); ax[i].plot([v.mean()] * 2, [j - .36, j + .36], color="black", lw=1.3)
    ax[i].axvline(R["all_labels"][m], color="black", ls="--", lw=.7); ax[i].set_yticks(range(4), ["Random", "Representative", "Propagated, all", "Propagated, half"]); ax[i].invert_yaxis(); ax[i].set_xlim(.71, .945); panel(ax[i], i, n)
save(fig, "labeling")
print("drew", len(list(OUT.glob("*.pdf"))), "figures")
