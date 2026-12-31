"""Shared by tuning and evaluation: fit pipelines with and without one variety, then score simulated lots."""
import numpy as np
from sklearn.metrics import confusion_matrix
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.neighbors import LocalOutlierFactor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

from beans.representation import make_representation
from product.simulate import draw_lot
from screening.purity import purity_interval


def fit_parts(X, y, V):
    clf = make_pipeline(StandardScaler(), SVC())
    cm = confusion_matrix(y, cross_val_predict(clf, X, y, cv=StratifiedKFold(5, shuffle=True, random_state=42)), labels=V)
    rep = make_representation().fit(X)
    lof = LocalOutlierFactor(n_neighbors=20, novelty=True).fit(rep.transform(X))
    return {"classifier": clf.fit(X, y), "representation": rep, "novelty": lof}, cm, -lof.negative_outlier_factor_


def score_grains(parts, X):
    return parts["classifier"].predict(X), -parts["novelty"].score_samples(parts["representation"].transform(X))


def lot_results(plans, y, pred, novelty, cm, batch, V, seed, all_varieties):
    """One row per plan (declared, level, contaminant, repeat)."""
    rows = []
    for i, (d, level, c, r) in enumerate(plans):
        lot = draw_lot(y, d, level, c, np.random.default_rng([seed, i]), varieties=all_varieties)
        e = purity_interval(np.array([(pred[lot] == v).sum() for v in V]), cm, V.index(d), 1000, i, "matrix", batch=batch)
        rows.append({"declared": d, "level": level, "contaminant": c, "raw": e["raw"], "purity": e["purity"], "low": e["low"], "high": e["high"],
                     "novelty": novelty[lot], "other": pred[lot] != d})
    return rows
