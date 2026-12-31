"""Part C: k-means image segmentation by colour, then by colour and position."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from beans.common import SEED, plt, save_fig, save_result
import numpy as np
from sklearn.cluster import KMeans
from sklearn.datasets import load_sample_image

img = load_sample_image("flower.jpg") / 255.0
h, w, _ = img.shape
pixels = img.reshape(-1, 3)
rr, cc = np.mgrid[0:h, 0:w]
# Same scale on both axes, so position distance is isotropic; the long side spans 0..1.
pos = np.c_[rr.ravel(), cc.ravel()] / max(h, w)
fit_rows = np.random.default_rng(SEED).choice(len(pixels), 20000, replace=False)


def segment(F, k):
    km = KMeans(k, n_init=5, random_state=SEED).fit(F[fit_rows])
    lab = km.predict(F)
    means = np.array([pixels[lab == j].mean(0) for j in range(k)])
    return lab, means[lab].reshape(h, w, 3), means


def fragments(lab):
    """Share of neighbouring pixel pairs that fall in different segments."""
    L = lab.reshape(h, w)
    return float(((L[1:] != L[:-1]).mean() + (L[:, 1:] != L[:, :-1]).mean()) / 2)


def show(ax, im, title):
    ax.imshow(np.clip(im, 0, 1)); ax.set_title(title); ax.axis("off")


out = {"colour": {}, "position": {}}
fig, ax = plt.subplots(2, 3, figsize=(9, 4.3))
show(ax.flat[0], img, "Original")
for a, k in zip(ax.flat[1:], (2, 4, 6, 8, 10)):
    lab, rebuilt, means = segment(pixels, k)
    show(a, rebuilt, f"k = {k}")
    out["colour"][k] = {"rmse": float(np.sqrt(((rebuilt - img) ** 2).mean())), "boundary_share": fragments(lab),
                        "centroids": means, "shares": np.bincount(lab) / len(lab)}
fig.tight_layout(); save_fig(fig, "c_colour")

fig, ax = plt.subplots(1, 4, figsize=(9, 1.9))
for a, weight in zip(ax, (0, 0.3, 1, 3)):
    lab, rebuilt, _ = segment(np.c_[pixels, weight * pos], 6)
    show(a, rebuilt, f"position weight {weight}")
    out["position"][weight] = {"rmse": float(np.sqrt(((rebuilt - img) ** 2).mean())), "boundary_share": fragments(lab)}
fig.tight_layout(); save_fig(fig, "c_position")
save_result("part_c", out)
for g in out:
    print(g, {k: (round(v["rmse"], 4), round(v["boundary_share"], 4)) for k, v in out[g].items()})
