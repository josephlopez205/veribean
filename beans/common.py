"""Paths, seeds, data access and the label lock shared by every script."""
import json
import os
import subprocess
from pathlib import Path

# One BLAS thread per process: the scripts parallelise across processes instead.
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, PROC = ROOT / "data" / "raw", ROOT / "data" / "processed"
SPLITS, DECISIONS = ROOT / "splits", ROOT / "decisions"
RESULTS, FIGURES = ROOT / "results", ROOT / "figures"
SEED = 42
N_JOBS = int(os.environ.get("BEANS_JOBS", max(1, min(4, (os.cpu_count() or 2) - 1))))

plt.rcParams.update({
    "figure.dpi": 110, "savefig.dpi": 170, "savefig.bbox": "tight",
    "font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.alpha": 0.25, "axes.axisbelow": True,
})
COLORS = ["#2a6f97", "#d1603d", "#4f9d69", "#8e5ea2", "#c99a2e", "#5b5b5b", "#c2477f"]


def _plain(o):
    if isinstance(o, np.generic):
        return o.item()
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(type(o))


def save_json(obj, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, default=_plain) + "\n", encoding="utf-8", newline="\n")


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def save_result(name, obj):
    save_json(obj, RESULTS / f"{name}.json")


def load_result(name):
    return load_json(RESULTS / f"{name}.json")


def save_fig(fig, name):
    FIGURES.mkdir(exist_ok=True)
    fig.savefig(FIGURES / f"{name}.png")
    plt.close(fig)


def load_decision(part):
    return load_json(DECISIONS / f"part_{part}.json")


def load_features(which="dev"):
    """Raw features, indexed by row_id, for 'dev', 'test' or 'all'. Never returns labels."""
    X = pd.read_csv(PROC / "features.csv", index_col="row_id")
    if which == "all":
        return X
    return X.loc[pd.read_csv(SPLITS / f"{which}_ids.csv")["row_id"]]


class LabelsLocked(RuntimeError):
    pass


def check_committed(path):
    """Raise unless `path` exists in HEAD and is unchanged since."""
    path = Path(path)
    if not path.exists():
        raise LabelsLocked(f"{path.name} does not exist; make and commit the decision first")
    if not (ROOT / ".git").exists():
        print(f"warning: no Git history here, cannot verify that {path.name} was committed")
        return
    rel = path.relative_to(ROOT).as_posix()
    inside = subprocess.run(["git", "cat-file", "-e", f"HEAD:{rel}"], cwd=ROOT, capture_output=True)
    clean = subprocess.run(["git", "diff", "--quiet", "HEAD", "--", rel], cwd=ROOT)
    if inside.returncode or clean.returncode:
        raise LabelsLocked(f"{rel} is not committed; commit it before unlocking labels")


# Every label-free choice (A, B, D, E) must be committed before any label is read,
# so a score in one part cannot leak into a choice in another.
LOCKED_PARTS = ("a", "b", "d", "e")


def unlock_labels(index):
    for part in LOCKED_PARTS:
        check_committed(DECISIONS / f"part_{part}.json")
    y = pd.read_csv(PROC / "labels_locked.csv", index_col="row_id")["variety"]
    return y.loc[index]
