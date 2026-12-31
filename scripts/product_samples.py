"""Write the three demonstration lots and the home page data. Lots use test grains, so the pipeline has not seen them."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from beans.common import ROOT, load_features, unlock_labels
import json
import numpy as np
import pandas as pd
from screening.pipeline import Screener

X = load_features("test"); y = unlock_labels(X.index); S = Screener(); OUT = ROOT / "app" / "samples"; OUT.mkdir(parents=True, exist_ok=True)


def scaled(rows, k):
    """A made-up bean: the same outline, k times longer and wider. Lengths grow by k and areas by k squared."""
    r = rows.copy()
    for c in ("Perimeter", "MajorAxisLength", "MinorAxisLength", "EquivDiameter"):
        r[c] *= k
    for c in ("Area", "ConvexArea"):
        r[c] *= k * k
    r["ShapeFactor1"] /= k; r["ShapeFactor2"] /= k
    return r


def lot(name, declared, parts, seed):
    """parts: list of (true name, variety to draw from, count, scale). Real grains within a lot are distinct."""
    rng = np.random.default_rng(seed); used, frames, truth = set(), [], []
    for true, source, n, k in parts:
        ids = rng.choice([i for i in y.index[y == source] if i not in used or k != 1], n, replace=False); used |= set(ids)
        frames.append(scaled(X.loc[ids], k) if k != 1 else X.loc[ids]); truth += [true] * n
    f = pd.concat(frames); order = rng.permutation(len(f)); f = f.iloc[order]; truth = np.array(truth)[order]
    f.insert(0, "grain_id", [f"G{i:03d}" for i in range(1, len(f) + 1)])
    f.to_csv(OUT / f"{name}.csv", index=False, float_format="%.6g", lineterminator="\n")
    r = S.screen((OUT / f"{name}.csv").read_text(), declared); flagged = {g["i"] for g in r["flagged"]}; foreign = truth != declared
    print(name, r["verdict"], r["reason"], r["notes"], f"purity {r['purity']:.3f} true {1 - foreign.mean():.3f} novel {r['novel']} flagged {len(flagged)} foreign {foreign.sum()} caught {sum(foreign[i] for i in flagged)}")
    return r, foreign


lot("pure_seker", "SEKER", [("SEKER", "SEKER", 400, 1)], 1)
r, foreign = lot("mixed_dermason", "DERMASON", [("DERMASON", "DERMASON", 340, 1), ("SIRA", "SIRA", 24, 1), ("SEKER", "SEKER", 24, 1), ("HOROZ", "HOROZ", 12, 1)], 1)
lot("unfamiliar_horoz", "HOROZ", [("HOROZ", "HOROZ", 372, 1), ("UNKNOWN", "HOROZ", 28, 1.45)], 1)
f = {g["i"] for g in r["flagged"]}
home = json.dumps({**{k: r[k] for k in ("verdict", "reason", "declared", "target", "n", "purity", "low", "high", "counts", "mix")}, "varieties": S.varieties, "foreign": int(foreign.sum()), "foreign_flagged": int(sum(foreign[i] for i in f)), "flagged": len(f),
           "grains": [[g["a"], g["b"], g["v"], int(i in f), int(foreign[i])] for i, g in enumerate(r["grains"])]}, separators=(",", ":"))
(ROOT / "app" / "static" / "home.json").write_text(home + "\n", encoding="utf-8", newline="\n")
