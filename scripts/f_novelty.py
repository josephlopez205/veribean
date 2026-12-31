"""Part F: anomaly detection with 1% Bombay, and novelty detection with each variety held out."""
import sys
import warnings
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from beans.common import COLORS, DECISIONS, N_JOBS, check_committed, load_decision, load_features, plt, save_fig, save_result, unlock_labels
import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.ensemble import IsolationForest
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.mixture import GaussianMixture
from sklearn.neighbors import KernelDensity, LocalOutlierFactor
from sklearn.svm import OneClassSVM
from beans.representation import make_representation

check_committed(DECISIONS / "part_f.json")
C = load_decision("f")
Xdev, Xte, Xall = load_features("dev"), load_features("test"), load_features("all")
yall = unlock_labels(Xall.index)
ydev, yte = yall.loc[Xdev.index], yall.loc[Xte.index]
VARIETIES, SEEDS = sorted(yall.unique()), range(5)
DETECTORS = ["Gaussian mixture", "Isolation forest", "Local outlier factor", "One-class SVM", "PCA error", "Area only"]


def gmm(Z, k, s):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return GaussianMixture(k, covariance_type=C["gmm"]["covariance_type"], max_iter=500, random_state=s).fit(Z)


def anomaly_scores(name, train, test, seed, novelty):
    """Higher means more unusual. Returns (training scores, test scores)."""
    rep = make_representation().fit(train)
    Z, Zt = rep.transform(train), rep.transform(test)
    if name == "Gaussian mixture":
        m = gmm(Z, C["gmm"]["n_components"], seed)
        return -m.score_samples(Z), -m.score_samples(Zt)
    if name == "Isolation forest":
        m = IsolationForest(random_state=seed, **C["isolation_forest"]).fit(Z)
        return -m.score_samples(Z), -m.score_samples(Zt)
    if name == "Local outlier factor":
        m = LocalOutlierFactor(novelty=novelty, **C["lof"]).fit(Z)
        tr = -m.negative_outlier_factor_
        return tr, (-m.score_samples(Zt) if novelty else tr)
    if name == "One-class SVM":
        m = OneClassSVM(**C["ocsvm"]).fit(Z)
        return -m.decision_function(Z), -m.decision_function(Zt)
    scaler, pca = rep[0], rep[1]
    S, St = scaler.transform(train), scaler.transform(test)
    if name == "PCA error":
        return tuple(((s - pca.inverse_transform(z)) ** 2).sum(1) for s, z in ((S, Z), (St, Zt)))
    a, at = S[:, [0]], St[:, [0]]
    kde = KernelDensity(bandwidth=len(a) ** -.2).fit(a)
    return -kde.score_samples(a), -kde.score_samples(at)


def measure(tr, te, truth):
    flag = te > np.quantile(tr, 1 - C["flag_rate"])
    return {"ap": average_precision_score(truth, te), "auc": roc_auc_score(truth, te),
            "precision": truth[flag].mean() if flag.any() else 0.0, "recall": flag[truth == 1].mean(),
            "false_alarm": flag[truth == 0].mean()}


def novelty_run(v, name, s):
    train = Xdev[ydev != v]
    known, novel = Xte[yte != v], Xall[yall == v]
    truth = np.r_[np.zeros(len(known)), np.ones(len(novel))]
    tr, te = anomaly_scores(name, train, pd.concat([known, novel]), s, True)
    return {"variety": v, "detector": name, "seed": s, "prevalence": truth.mean(), **measure(tr, te, truth)}


def contaminated(s):
    bombay = np.random.default_rng(s).choice(Xall.index[yall == "BOMBAY"], 130, replace=False)
    X = Xall.loc[np.r_[Xall.index[yall != "BOMBAY"], bombay]]
    return X, (yall.loc[X.index] == "BOMBAY").to_numpy().astype(float)


def anomaly_run(name, s):
    X, truth = contaminated(s)
    tr, te = anomaly_scores(name, X, X, s, False)
    return {"detector": name, "seed": s, **measure(tr, te, truth)}


def component_run(k, s):
    X, truth = contaminated(s)
    Z = make_representation().fit_transform(X)
    m = gmm(Z, k, s)
    lab = m.predict(Z)
    purity = max((truth[lab == j].mean() * (truth[lab == j].sum() / 130) for j in np.unique(lab)))
    return {"k": k, "seed": s, "bombay_captured": purity, **measure(-m.score_samples(Z), -m.score_samples(Z), truth)}


stochastic = {"Gaussian mixture", "Isolation forest"}
jobs = [delayed(novelty_run)(v, d, s) for d in DETECTORS for v in VARIETIES for s in (SEEDS if d in stochastic else [0])]
n1 = len(jobs)
jobs += [delayed(anomaly_run)(d, s) for d in DETECTORS for s in SEEDS]
n2 = len(jobs)
KS = [1, 2, 3, 5, 8, 10, 15, 20, 30]
jobs += [delayed(component_run)(k, s) for k in KS[::-1] for s in SEEDS]
res = Parallel(N_JOBS)(jobs)
N, A, K = pd.DataFrame(res[:n1]), pd.DataFrame(res[n1:n2]), pd.DataFrame(res[n2:])

cols = ["ap", "auc", "precision", "recall", "false_alarm"]
nm = N.groupby(["variety", "detector"])[cols + ["prevalence"]].mean()
ns = N.groupby(["variety", "detector"])[cols].std()
order = nm["auc"].groupby("variety").mean().sort_values().index.tolist()
fig, ax = plt.subplots(1, 2, figsize=(9.4, 3), sharey=True)
for a, m, t in zip(ax, ("auc", "ap"), ("ROC AUC", "Average precision")):
    M = nm[m].unstack("variety").loc[DETECTORS, order]
    a.imshow(M, cmap="viridis", vmin=0, vmax=1, aspect="auto"); a.grid(False)
    a.set_xticks(range(7), [f"{v.title()}\n({nm.loc[v]['prevalence'].iloc[0]:.0%})" for v in order], fontsize=7)
    a.set_yticks(range(6), DETECTORS); a.set_title(t + " by held-out variety (share of test)", fontsize=9)
    for i in range(6):
        for j in range(7):
            a.text(j, i, f"{M.iat[i, j]:.2f}", ha="center", va="center", fontsize=7.5, color="black" if M.iat[i, j] > .6 else "white")
fig.tight_layout(); save_fig(fig, "f_novelty")

g = K.groupby("k")
fig, ax = plt.subplots(figsize=(4.8, 2.7))
for m, l, c in (("ap", "Average precision", COLORS[0]), ("auc", "ROC AUC", COLORS[1]), ("bombay_captured", "Bombay held by its own component", COLORS[2])):
    ax.plot(KS, g[m].mean(), "o-", ms=3, color=c, label=l); ax.fill_between(KS, g[m].min(), g[m].max(), color=c, alpha=.15)
ax.set(xlabel="Mixture components", ylim=(-.03, 1.03)); ax.legend(fontsize=7); save_fig(fig, "f_components")

mean_ap = nm["ap"].groupby("detector").mean().sort_values(ascending=False)
save_result("part_f", {
    "novelty_mean": {v: nm.loc[v].to_dict("index") for v in VARIETIES}, "novelty_sd": {v: ns.loc[v].to_dict("index") for v in VARIETIES},
    "anomaly_mean": A.groupby("detector")[cols].mean().to_dict("index"), "anomaly_sd": A.groupby("detector")[cols].std().to_dict("index"),
    "components": {k: {c: {"mean": g[c].mean()[k], "sd": g[c].std()[k]} for c in cols + ["bombay_captured"]} for k in KS},
    "mean_ap": mean_ap.to_dict(), "mean_auc": nm["auc"].groupby("detector").mean().to_dict(), "recommended": mean_ap.index[0], "order_hard_to_easy": order})
for m in cols: print(m); print(nm[m].unstack("variety").loc[DETECTORS, order].round(3).to_string())
print(A.groupby("detector")[cols].agg(["mean", "std"]).round(3).to_string()); print(g[cols + ["bombay_captured"]].mean().round(3).to_string()); print(mean_ap)
