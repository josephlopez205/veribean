"""Final evaluation on simulated lots of test grains. Runs only when the pipeline and criteria are committed."""
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from beans.common import N_JOBS, ROOT, SPLITS, check_committed, load_features, load_json, save_result, unlock_labels
import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from scipy.stats import beta
from product.lots import fit_parts, lot_results, score_grains
from product.simulate import draw_lot, plan_lots
from screening.pipeline import Screener, recommend
from screening.purity import purity_interval

for f in ("models/pipeline.json", "models/pipeline.joblib", "product/criteria.json", "product/assumptions.json", "screening/pipeline.py", "screening/purity.py", "product/lots.py"):
    check_committed(ROOT / f)
C = load_json(ROOT / "product" / "criteria.json"); S = Screener(); V, meta = S.varieties, S.meta
Xt = load_features("test"); y = unlock_labels(Xt.index).to_numpy(); names = list(Xt.columns); Xt = Xt.to_numpy()
fit = pd.read_csv(SPLITS / "fit_ids.csv")["row_id"]; Xf = load_features("dev").loc[fit].to_numpy(); yf = unlock_labels(fit).to_numpy()
batch, limit, rate, T = meta["batch"], meta["alert_limit"], meta["grain_flag_rate"], C["purity_target"]


def exact(k, n):
    return (beta.ppf(.025, k, n - k + 1) if k else 0.0), (beta.ppf(.975, k + 1, n - k) if k < n else 1.0)


def area_cm(d):
    """True variety by (fits the declared area range, does not), in the shape purity_interval expects."""
    lo, hi = np.quantile(Xf[yf == d, 0], [.025, .975]); k = V.index(d); o = (k + 1) % len(V)
    cm = np.zeros((len(V), len(V)))
    for i, v in enumerate(V):
        a = Xf[yf == v, 0]; cm[i, k] = ((a >= lo) & (a <= hi)).sum(); cm[i, o] = len(a) - cm[i, k]
    return lo, hi, cm, k, o


def known(part):
    pred, _, nov = S.grains(Xt); pred, novel = np.array(V)[pred], nov > meta["novelty_threshold"]
    plans, out = plan_lots(V, C["lots_per_variety_and_level"] // 7), []
    for i in range(part, len(plans), N_JOBS):
        d, level, c, _ = plans[i]; k = V.index(d); rng = np.random.default_rng([2026, i])
        lot = draw_lot(y, d, level, c, rng, varieties=V); is_d = y[lot] == d; flag = novel[lot] | (pred[lot] != d)
        e = purity_interval(np.array([(pred[lot] == v).sum() for v in V]), np.array(meta["confusion"]), k, 2000, 0, "matrix", batch=batch)
        row = {"declared": d, "level": level, "contaminant": c, "purity": e["purity"], "low": e["low"], "high": e["high"], "raw": e["raw"], "flagged": flag.mean(), "novel": novel[lot].mean(),
               "foreign_flagged": flag[~is_d].mean() if (~is_d).any() else np.nan, "tool": recommend(e["low"], e["high"], novel[lot].mean(), limit, T)[0]}
        n = max(1, int(flag.sum())); row["expert_same_effort"] = recommend(*exact(int(rng.choice(is_d, n, replace=False).sum()), n), 0, 1, T)[0]
        row["expert_full_sample"] = recommend(*exact(int(is_d.sum()), len(lot)), 0, 1, T)[0]
        lo, hi, cm, kk, o = area_cm(d); q = int(((Xt[lot, 0] >= lo) & (Xt[lot, 0] <= hi)).sum()); counts = np.zeros(len(V)); counts[kk], counts[o] = q, len(lot) - q
        a = purity_interval(counts, cm, kk, 1000, 0, "simple", batch=batch); row["area_only"] = recommend(a["low"], a["high"], 0, 1, T)[0]
        out.append(row)
    return out


def unknown(hidden):
    keep = yf != hidden; W = [v for v in V if v != hidden]
    parts, cm, scores = fit_parts(Xf[keep], yf[keep], W); pred, nov = score_grains(parts, Xt); cut = np.quantile(scores, 1 - rate)
    plans = [(d, l, hidden, r) for d in W for l in (.05, .1, .2) for r in range(9)]
    rows = lot_results(plans, y, pred, nov, cm, [batch[V.index(v)] for v in W], W, 2027, V)
    return [{"hidden": hidden, "declared": r["declared"], "level": r["level"], "alert": bool((r["novelty"] > cut).mean() > limit),
             "tool": recommend(r["low"], r["high"], (r["novelty"] > cut).mean(), limit, T)[0], "grain_recall": float((nov[y == hidden] > cut).mean())} for r in rows]


runs = Parallel(N_JOBS)([delayed(known)(p) for p in range(N_JOBS)] + [delayed(unknown)(h) for h in V])
R, U = pd.DataFrame(sum(runs[:N_JOBS], [])), pd.DataFrame(sum(runs[N_JOBS:], []))
R["covered"] = (R.low <= 1 - R.level + 1e-9) & (R.high >= 1 - R.level - 1e-9)
METHODS = ["tool", "expert_same_effort", "expert_full_sample", "area_only"]


def shares(g, m):
    return {k: float((g[m] == k).mean()) for k in ("accept", "inspect", "reject")}


def block(g):
    return {"lots": len(g), "wrong_reject_at_0": float((g[g.level == 0].tool == "reject").mean()), "accept_at_0": float((g[g.level == 0].tool == "accept").mean()), "accept_at_10": float((g[g.level == .1].tool == "accept").mean()),
            "wrong_accept_at_20": float((g[g.level == .2].tool == "accept").mean()), "reject_at_20": float((g[g.level == .2].tool == "reject").mean()), "coverage": float(g.covered.mean()),
            "mean_error": float((g.purity - 1 + g.level).abs().mean()), "width": float((g.high - g.low).mean()), "grain_saving": float(1 - g.flagged.mean()), "flagged": float(g.flagged.mean()), "foreign_flagged": float(g.foreign_flagged.mean())}


rng = np.random.default_rng(1); lot = draw_lot(y, "SIRA", .1, "mix", rng, varieties=V)
text = pd.DataFrame(Xt[lot], columns=names).to_csv(index=False); times = []
for _ in range(20):
    t = time.perf_counter(); S.screen(text, "SIRA"); times.append(time.perf_counter() - t)
all_ = block(R); by = {v: block(g) for v, g in R.groupby("declared")}
res = {"overall": all_, "by_variety": by, "by_level": {f"{l:.2f}": {**{m: shares(g, m) for m in METHODS}, "coverage": float(g.covered.mean()), "flagged": float(g.flagged.mean())} for l, g in R.groupby("level")},
       "unfamiliar": {h: {"grain_recall": float(g.grain_recall.iloc[0]), **{f"{l:.2f}": {"alert": float(q.alert.mean()), "accepted": float((q.tool == "accept").mean())} for l, q in g.groupby("level")}} for h, g in U.groupby("hidden")},
       "unfamiliar_overall": {f"{l:.2f}": {"alert": float(q.alert.mean()), "accepted": float((q.tool == "accept").mean())} for l, q in U.groupby("level")},
       "false_unfamiliar_alert_at_0": float((R[R.level == 0].novel > limit).mean()), "seconds_400_grains": {"median": float(np.median(times)), "max": float(max(times))}}
res["criteria"] = [
    {"measure": "Pure lots wrongly rejected", "target": "at most 5%", "value": all_["wrong_reject_at_0"], "met": all_["wrong_reject_at_0"] <= C["max_wrong_reject_at_0"]},
    {"measure": "Lots with 20% foreign grains wrongly accepted", "target": "at most 5%", "value": all_["wrong_accept_at_20"], "met": all_["wrong_accept_at_20"] <= C["max_wrong_accept_at_20"]},
    {"measure": "Purity ranges that contain the true purity", "target": "at least 90%", "value": all_["coverage"], "met": all_["coverage"] >= C["min_interval_coverage"]},
    {"measure": "Fewer grains for the expert to check", "target": "at least 50%", "value": all_["grain_saving"], "met": all_["grain_saving"] >= C["min_expert_grain_saving"]},
    {"measure": "Seconds to screen 400 grains", "target": "under 10", "value": res["seconds_400_grains"]["max"], "met": max(times) < C["max_seconds_400_grains"]},
    {"measure": "New users who finish a check without help", "target": "4 of 5", "value": None, "met": None}]
save_result("product_evaluation", res)
print(pd.DataFrame(res["criteria"]).to_string()); print(pd.DataFrame(by).T.round(3).to_string())
for l, d in res["by_level"].items():
    print(l, {m: {k: round(x, 2) for k, x in d[m].items()} for m in METHODS}, round(d["coverage"], 3), round(d["flagged"], 3))
print(pd.DataFrame({h: {"recall": d["grain_recall"], **{f"{l} {k}": d[l][k] for l in ("0.05", "0.10", "0.20") for k in ("alert", "accepted")}} for h, d in res["unfamiliar"].items()}).round(2).to_string()); print(res["false_unfamiliar_alert_at_0"], res["unfamiliar_overall"])
