"""Go or no-go: does the purity correction work on calibration lots? Test grains are not touched.

The development rows are divided 75/25 many times. In each repeat a model is fitted on the larger part, its
error rates are measured, and lots are drawn from the smaller part. Three ways to build the interval compete:
  half      rates from half of the calibration grains (first attempt; lots come from the other half)
  crossfit  rates by 5-fold cross-validation on the fit grains
  batch     as crossfit, but redrawn at the size of a calibration batch, which adds batch-to-batch variation
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from beans.common import N_JOBS, load_features, save_result, unlock_labels
import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.metrics import confusion_matrix
from sklearn.model_selection import cross_val_predict, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from product.simulate import draw_lot, plan_lots
from screening.purity import purity_interval

X = load_features("dev"); y = unlock_labels(X.index)
V = sorted(y.unique()); X = X.to_numpy(); y = y.to_numpy()


def repeat(s):
    a, b = train_test_split(np.arange(len(y)), test_size=.25, random_state=1000 + s, stratify=y)
    model = make_pipeline(StandardScaler(), SVC())
    cm_fit = confusion_matrix(y[a], cross_val_predict(model, X[a], y[a], cv=5), labels=V)
    pred, yc = model.fit(X[a], y[a]).predict(X[b]), y[b]
    h1, h2 = train_test_split(np.arange(len(b)), test_size=.5, random_state=s, stratify=yc)
    cm_half = confusion_matrix(yc[h1], pred[h1], labels=V)
    batch, out = np.array([(yc == v).sum() for v in V]), []
    for i, (d, level, c, r) in enumerate(plan_lots(V, 1)):
        for name, cm, pool, nb in (("half", cm_half, h2, None), ("crossfit", cm_fit, np.arange(len(b)), None), ("batch", cm_fit, np.arange(len(b)), batch)):
            lot = pool[draw_lot(yc[pool], d, level, c, np.random.default_rng([s, i]), varieties=V)]
            counts = np.array([(pred[lot] == v).sum() for v in V])
            for m in ("simple", "matrix"):
                e = purity_interval(counts, cm, V.index(d), 500, i, m, batch=nb)
                out.append({"rates": name, "method": m, "declared": d, "level": level, **{k: e[k] for k in ("raw", "purity", "low", "high")}})
    return out


R = pd.DataFrame(sum(Parallel(N_JOBS)(delayed(repeat)(s) for s in range(20)), []))
R["truth"] = 1 - R.level
R["covered"] = (R.low <= R.truth + 1e-9) & (R.high >= R.truth - 1e-9); R["width"] = R.high - R.low
R["accept"], R["reject"] = R.low >= .95, R.high < .95
z = {}
for (n, m), g in R.groupby(["rates", "method"]):
    a, b = g[g.level == 0], g[g.level == .2]
    z[f"{n}_{m}"] = {"lots": len(g), "coverage": g.covered.mean(), "worst_variety": g.groupby("declared").covered.mean().min(), "width": g.width.mean(), "bias": (g.purity - g.truth).mean(),
                     "accept_at_0": a.accept.mean(), "reject_at_0": a.reject.mean(), "accept_at_20": b.accept.mean(), "reject_at_20": b.reject.mean(),
                     "coverage_by_level": g.groupby("level").covered.mean().to_dict(), "coverage_by_variety": g.groupby("declared").covered.mean().to_dict(), "raw_by_level": g.groupby("level").raw.mean().to_dict(), "purity_by_level": g.groupby("level").purity.mean().to_dict(),
                     "max_low_at_20": b.high.max(), "accept_at_0_by_variety": a.groupby("declared").accept.mean().to_dict()}
save_result("product_purity_check", z)
print(pd.DataFrame(z).T.iloc[:, :9].astype(float).round(3).to_string())
print(pd.DataFrame({k: v["coverage_by_variety"] for k, v in z.items()}).round(2).to_string()); print(pd.DataFrame({k: v["coverage_by_level"] for k, v in z.items()}).round(2).to_string())
print(z["batch_matrix"]["accept_at_0_by_variety"])
