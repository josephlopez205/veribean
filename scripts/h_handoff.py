"""Handoff models: choose the all-label classifier by cross-validation on development rows."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from beans.common import N_JOBS, SEED, load_features, plt, save_fig, save_result, unlock_labels
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from beans.representation import make_representation

X, Xt = load_features("dev"), load_features("test")
y, yt = unlock_labels(X.index), unlock_labels(Xt.index)
cv = StratifiedKFold(5, shuffle=True, random_state=SEED)
models = {
    "Logistic regression, 7 components": make_pipeline(make_representation(), LogisticRegression(max_iter=5000)),
    "Logistic regression, 16 features": make_pipeline(StandardScaler(), LogisticRegression(max_iter=5000)),
    "RBF SVM, 7 components": make_pipeline(make_representation(), SVC()),
    "RBF SVM, 16 features": make_pipeline(StandardScaler(), SVC()),
    "Random forest, 16 features": RandomForestClassifier(300, random_state=SEED),
}
oof = {n: cross_val_predict(m, X, y, cv=cv, n_jobs=N_JOBS) for n, m in models.items()}
cvs = {n: {"accuracy": accuracy_score(y, p), "macro_f1": f1_score(y, p, average="macro")} for n, p in oof.items()}
best = max(cvs, key=lambda n: cvs[n]["macro_f1"])
names = sorted(y.unique())
cm = confusion_matrix(y, oof[best], labels=names)
pt = models[best].fit(X, y).predict(Xt)

rate = cm / cm.sum(1, keepdims=True)
fig, ax = plt.subplots(figsize=(4.6, 3.9))
ax.imshow(rate, cmap="Blues", vmin=0, vmax=1); ax.grid(False)
ax.set_xticks(range(7), [n.title() for n in names], rotation=45, ha="right"); ax.set_yticks(range(7), [n.title() for n in names])
for i in range(7):
    for j in range(7):
        ax.text(j, i, cm[i, j], ha="center", va="center", fontsize=7, color="white" if rate[i, j] > .5 else "black")
ax.set(xlabel="Predicted", ylabel="True"); save_fig(fig, "h_confusion")
pairs = sorted(({"pair": [names[i], names[j]], "errors": int(cm[i, j] + cm[j, i]),
                 "pct_of_both": 100 * (cm[i, j] + cm[j, i]) / (cm[i].sum() + cm[j].sum())}
                for i in range(7) for j in range(i)), key=lambda r: -r["errors"])
save_result("part_h_handoff", {"cv": cvs, "recommended": best, "classes": names, "confusion_cv": cm, "confused_pairs": pairs[:6],
                               "total_cv_errors": int(cm.sum() - np.trace(cm)),
                               "test": {"accuracy": accuracy_score(yt, pt), "macro_f1": f1_score(yt, pt, average="macro")}})
print(cvs, best, pairs[:6], accuracy_score(yt, pt), f1_score(yt, pt, average="macro"), sep="\n")
