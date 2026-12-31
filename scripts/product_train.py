"""Fit the released pipeline on the fit rows and tune the alert limit on calibration lots. No test rows."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from beans.common import N_JOBS, ROOT, SPLITS, load_features, load_json, plt, save_json, save_result, unlock_labels
import joblib
import numpy as np
import pandas as pd
import sklearn
from joblib import Parallel, delayed
from product.lots import fit_parts, lot_results, score_grains
from product.simulate import LEVELS, plan_lots
from screening.schema import FEATURES

X = load_features("dev"); y = unlock_labels(X.index); assert list(X.columns) == FEATURES
fit, cal = (pd.read_csv(SPLITS / f"{n}_ids.csv")["row_id"] for n in ("fit", "cal"))
V = sorted(y.unique()); Xf, yf, Xc, yc = X.loc[fit].to_numpy(), y.loc[fit].to_numpy(), X.loc[cal].to_numpy(), y.loc[cal].to_numpy()
batch = {v: int((yc == v).sum()) for v in V}
A = load_json(ROOT / "product" / "assumptions.json")
RATES = [.0025, .005, .01, .02, .03, .05]


def one(hidden):
    """hidden=None is the release. Otherwise the pipeline never sees that variety, and lots contain it."""
    keep = np.ones(len(yf), bool) if hidden is None else yf != hidden
    W = [v for v in V if v != hidden]
    parts, cm, train_scores = fit_parts(Xf[keep], yf[keep], W)
    pred, nov = score_grains(parts, Xc)
    plans = plan_lots(V, 3) if hidden is None else [(d, l, hidden, r) for d in W for l in LEVELS[2:] for r in range(5)]
    rows = lot_results(plans, yc, pred, nov, cm, [batch[v] for v in W], W, 7, V)
    cuts = np.quantile(train_scores, [1 - r for r in RATES])
    for r in rows:
        r.update(hidden=hidden, shares=(r.pop("novelty")[:, None] > cuts).mean(0), other=r["other"].mean())
    return rows, (parts, cm, cuts)


res = Parallel(N_JOBS)(delayed(one)(h) for h in [None, *V])
L = pd.DataFrame(sum((r for r, _ in res), []))
parts, cm, cuts = res[0][1]
p, u, hand = A["contaminated_share"], A["unfamiliar_share_of_contaminated"], A["expert_cost_per_hour"] / A["grains_per_hour_by_hand"]
good = L.hidden.isna() & (L.level <= .02); bad = L.hidden.isna() & (L.level >= .1); strange = L.hidden.notna() & (L.level >= .1)
grid = []
for j, rate in enumerate(RATES):
    share = np.stack(L.shares)[:, j]
    for limit in np.r_[np.arange(.005, .1501, .0025), 1.0]:
        accept = (L.low >= .95) & (share <= limit)
        cost = np.where(accept, np.where(L.level >= .1, A["missed_lot_cost"], 0), np.where(L.level <= .02, A["false_alarm_cost"], 0)) + 400 * hand * np.minimum(share + L.other, 1)
        grid.append({"rate": rate, "limit": limit, "cost": (1 - p) * cost[good].mean() + p * ((1 - u) * cost[bad].mean() + u * cost[strange].mean()),
                     "accept_good": accept[good].mean(), "accept_bad": accept[bad].mean(), "accept_unfamiliar": accept[strange].mean()})
G = pd.DataFrame(grid); b = G.loc[G.cost.idxmin()]
off = G[G.limit == 1].iloc[0]; j = RATES.index(b.rate)
print(G.sort_values("cost").head(8).round(4).to_string()); print("no alerts:", off.round(4).to_dict())
meta = {"version": "1.0.0", "trained_on": {"set": "fit", "grains": len(yf)}, "scikit_learn": sklearn.__version__, "varieties": V, "features": FEATURES,
        "confusion": cm, "batch": [batch[v] for v in V], "novelty_threshold": float(cuts[j]), "grain_flag_rate": float(b.rate), "alert_limit": round(float(b.limit), 4),
        "purity_target": .95, "low": Xf.min(0), "high": Xf.max(0)}
save_json(meta, ROOT / "models" / "pipeline.json"); joblib.dump(parts, ROOT / "models" / "pipeline.joblib", compress=3)
save_result("product_tuning", {"grid": G.to_dict("records"), "chosen": b.to_dict(), "without_alerts": off.to_dict(), "assumptions": A,
            "novel_share_pure_by_variety": {v: float(np.stack(L[L.hidden.isna() & (L.level == 0) & (L.declared == v)].shares)[:, j].mean()) for v in V},
            "novel_share_pure_max": {v: float(np.stack(L[L.hidden.isna() & (L.level == 0) & (L.declared == v)].shares)[:, j].max()) for v in V}})
s = np.stack(L.shares)[:, j]
print({v: round(s[(L.hidden.isna() & (L.level == 0) & (L.declared == v)).to_numpy()].mean(), 4) for v in V})
print(L.assign(a=(L.low >= .95) & (s <= b.limit), q=(L.low >= .95))[L.hidden.notna()].groupby(["hidden", "level"])[["q", "a"]].mean().round(2).unstack().to_string())
