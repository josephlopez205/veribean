"""Part G: which 50 grains to label. Same classifier everywhere, 20 seeds, one saved test set."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from beans.common import N_JOBS, load_features, plt, save_fig, save_result, unlock_labels
import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from scipy.stats import wilcoxon
from sklearn.cluster import KMeans
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from beans.representation import make_representation

SEEDS = range(20)
Xdev, Xte = load_features("dev"), load_features("test")
rep = make_representation().fit(Xdev)
Z, Zt = rep.transform(Xdev), rep.transform(Xte)
y, yt = unlock_labels(Xdev.index).to_numpy(), unlock_labels(Xte.index).to_numpy()
classes = np.unique(y)


def evaluate(strategy, seed, rows, labels, labelled):
    clf = LogisticRegression(max_iter=5000).fit(Z[rows], labels)
    p, rest = clf.predict(Zt), np.setdiff1d(np.arange(len(Z)), labelled)
    return {"strategy": strategy, "seed": seed, "accuracy": accuracy_score(yt, p), "macro_f1": f1_score(yt, p, average="macro"),
            # Agreement on the unlabelled development rows; used for the handoff choice instead of the test set.
            "dev_accuracy": accuracy_score(y[rest], clf.predict(Z[rest])) if len(rest) else np.nan,
            "dev_confusion": confusion_matrix(y[rest], clf.predict(Z[rest]), labels=classes) if len(rest) else None,
            "wrong_labels": len(rows) - int((labels == y[rows]).sum()),
            "wrong_sira_dermason": int(((labels != y[rows]) & np.isin(labels, ["SIRA", "DERMASON"]) & np.isin(y[rows], ["SIRA", "DERMASON"])).sum()),
            "varieties_seen": len(np.unique(y[labelled])), "propagated_wrong_pct": 100 * (labels != y[rows]).mean(), "n_train": len(rows)}


def one_seed(s):
    rnd = np.random.default_rng(s).choice(len(Z), 50, replace=False)
    km = KMeans(50, n_init=3, random_state=s).fit(Z)
    d = km.transform(Z)
    reps = d.argmin(0)
    own = d[np.arange(len(Z)), km.labels_]
    prop = y[reps][km.labels_]
    near = own <= np.array([np.median(own[km.labels_ == j]) for j in range(50)])[km.labels_]
    all_rows = np.arange(len(Z))
    return [evaluate("Random 50", s, rnd, y[rnd], rnd), evaluate("Representative 50", s, reps, y[reps], reps),
            evaluate("Propagated to all", s, all_rows, prop, reps), evaluate("Propagated to nearest 50%", s, all_rows[near], prop[near], reps)]


R = pd.DataFrame(sum(Parallel(N_JOBS)(delayed(one_seed)(s) for s in SEEDS), []))
confusion = {s: sum(R[R.strategy == s].dev_confusion) for s in R.strategy.unique()}
R = R.drop(columns="dev_confusion")
full = evaluate("All labels", 0, np.arange(len(Z)), y, np.arange(len(Z)))
full.pop("dev_confusion")
P = R[R.strategy == "Propagated to all"]
order = ["Random 50", "Representative 50", "Propagated to all", "Propagated to nearest 50%"]
agg = R.groupby("strategy")[["accuracy", "macro_f1", "dev_accuracy", "varieties_seen", "propagated_wrong_pct", "n_train"]].agg(["mean", "std"]).loc[order]
W = R.pivot(index="seed", columns="strategy", values="accuracy")
F = R.pivot(index="seed", columns="strategy", values="macro_f1")
paired = {s: {"mean_gain_acc": (W[s] - W["Random 50"]).mean(), "sd_gain_acc": (W[s] - W["Random 50"]).std(),
              "wins_of_20": int((W[s] > W["Random 50"]).sum()), "p_wilcoxon": wilcoxon(W[s], W["Random 50"]).pvalue,
              "mean_gain_f1": (F[s] - F["Random 50"]).mean()} for s in order[1:]}
fig, ax = plt.subplots(1, 2, figsize=(8.4, 2.7), sharey=True)
for a, m in zip(ax, ("accuracy", "macro_f1")):
    for i, s in enumerate(order):
        v = R[R.strategy == s][m]
        a.scatter(v, i + np.linspace(-.2, .2, len(v)), s=12, color="#2a6f97", alpha=.6)
        a.plot([v.mean()] * 2, [i - .3, i + .3], color="#d1603d", lw=2)
    a.axvline(full[m], ls="--", color="black", lw=.8); a.set(yticks=range(4), yticklabels=order, xlabel={"accuracy": "Accuracy", "macro_f1": "Macro-F1"}[m] + " on test (dashed: all labels)")
for a in ax: a.xaxis.set_major_locator(plt.MaxNLocator(5))
ax[0].invert_yaxis(); fig.tight_layout(); save_fig(fig, "g_fifty")
save_result("part_g", {"summary": {s: {c: {"mean": agg.loc[s, (c, "mean")], "sd": agg.loc[s, (c, "std")]} for c in agg.columns.levels[0]} for s in order},
                       "all_labels": full, "paired_vs_random": paired, "runs": R.to_dict("records"),
                       "classes": classes, "sira_dermason_share_of_propagation_errors": float(P.wrong_sira_dermason.sum() / P.wrong_labels.sum()), "dev_confusion_all_seeds": confusion})
print(agg.round(3).T.to_string()); print(full); print(pd.DataFrame(paired).round(4).to_string())
