"""The screening pipeline: classify, flag, correct, recommend."""
import json
from pathlib import Path

import joblib
import numpy as np

from screening.purity import purity_interval
from screening.schema import FileProblem, check_measurements, read_csv

MODELS = Path(__file__).resolve().parents[1] / "models"
TARGET = 0.95


def recommend(low, high, novel_share, limit, target=TARGET):
    """The rule from the product plan. Returns (recommendation, reason)."""
    t = f"{target:.0%}" if round(target * 1000) % 10 == 0 else f"{target:.1%}"
    if high < target:
        return "reject", f"Even the highest likely purity, {high:.1%}, is below the {t} target."
    if low >= target and novel_share <= limit:
        return "accept", f"The whole likely range, {low:.1%} to {high:.1%}, meets the {t} target, and unfamiliar beans are within the normal rate."
    if low >= target:
        return "inspect", f"Purity looks fine, but {novel_share:.1%} of the grains resemble no known variety. The limit is {limit:.1%}."
    extra = f" Also, {novel_share:.1%} of the grains resemble no known variety." if novel_share > limit else ""
    return "inspect", f"The likely range, {low:.1%} to {high:.1%}, includes the {t} target, so the sample cannot settle it.{extra}"


class Screener:
    def __init__(self, folder=MODELS):
        self.meta = json.loads((Path(folder) / "pipeline.json").read_text(encoding="utf-8"))
        self.m = joblib.load(Path(folder) / "pipeline.joblib")
        self.varieties = self.meta["varieties"]

    def grains(self, X):
        """Per grain: predicted variety index, margin over the runner-up for every variety, novelty score."""
        d = self.m["classifier"].decision_function(X)
        novelty = -self.m["novelty"].score_samples(self.m["representation"].transform(X))
        return d.argmax(1), d, novelty

    def report(self, X, ids, declared, target=TARGET, notes=()):
        k = self.varieties.index(declared)
        pred, d, novelty = self.grains(X)
        novel = novelty > self.meta["novelty_threshold"]
        counts = np.bincount(pred, minlength=len(self.varieties))
        e = purity_interval(counts, np.array(self.meta["confusion"]), k, 2000, 0, "matrix", batch=self.meta["batch"])
        verdict, reason = recommend(e["low"], e["high"], novel.mean(), self.meta["alert_limit"], target)
        gap = d[np.arange(len(X)), pred] - d[:, k]
        flagged = np.flatnonzero(novel | (pred != k))
        # Unfamiliar grains first, then the grains that differ most clearly from the declared variety.
        flagged = flagged[np.lexsort((-gap[flagged], -np.where(novel[flagged], novelty[flagged], 0)))]
        return {
            "verdict": verdict, "reason": reason, "declared": declared, "target": target, "n": len(X), "notes": list(notes),
            "purity": e["purity"], "low": e["low"], "high": e["high"], "raw": e["raw"],
            "mix": {v: float(s) for v, s in zip(self.varieties, e["mix"])}, "counts": {v: int(c) for v, c in zip(self.varieties, counts)},
            "novel": int(novel.sum()), "novel_share": float(novel.mean()), "alert_limit": self.meta["alert_limit"], "version": self.meta["version"],
            "grains": [{"id": ids[i], "v": int(pred[i]), "n": bool(novel[i]), "a": round(float(X[i, 2]), 1), "b": round(float(X[i, 3]), 1)} for i in range(len(X))],
            "flagged": [{"i": int(i), "id": ids[i], "looks_like": self.varieties[pred[i]], "unfamiliar": bool(novel[i]), "area": float(X[i, 0]), "length": float(X[i, 2]), "width": float(X[i, 3])} for i in flagged]}

    def screen(self, text, declared, target=TARGET):
        declared = str(declared).strip().upper()
        if declared not in self.varieties:
            raise FileProblem(f"The declared variety is not one the tool knows. Choose one of: {', '.join(v.title() for v in self.varieties)}.")
        if not .5 <= target <= .999:
            raise FileProblem("The purity target must be between 50% and 99.9%.")
        X, ids = read_csv(text)
        return self.report(X, ids, declared, target, check_measurements(X, np.array(self.meta["low"]), np.array(self.meta["high"])))
