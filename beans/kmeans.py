"""k-means in NumPy: k-means++ seeding, Lloyd iterations, restarts, convergence test."""
import numpy as np


def sq_distances(X, C):
    d = (X ** 2).sum(1)[:, None] - 2 * X @ C.T + (C ** 2).sum(1)[None]
    return np.maximum(d, 0)


def init_plus_plus(X, k, rng):
    """Each new centre is drawn with probability proportional to its squared distance to the nearest one."""
    centers = [X[rng.integers(len(X))]]
    d = sq_distances(X, centers[0][None])[:, 0]
    for _ in range(k - 1):
        p = d / d.sum() if d.sum() > 0 else None
        centers.append(X[rng.choice(len(X), p=p)])
        d = np.minimum(d, sq_distances(X, centers[-1][None])[:, 0])
    return np.array(centers)


def init_random(X, k, rng):
    return X[rng.choice(len(X), k, replace=False)].copy()


def lloyd(X, centers, max_iter=300, tol=1e-4):
    """Alternate assignment and mean steps until the centres move less than tol * mean variance."""
    centers = centers.copy()
    k, threshold = len(centers), tol * X.var(0).mean()
    for it in range(1, max_iter + 1):
        d = sq_distances(X, centers)
        labels = d.argmin(1)
        counts = np.bincount(labels, minlength=k)
        # An empty cluster restarts at the point worst served by the current centres.
        nearest = d[np.arange(len(X)), labels]
        for j in np.flatnonzero(counts == 0):
            far = nearest.argmax()
            labels[far], nearest[far] = j, -1
        counts = np.bincount(labels, minlength=k)
        sums = np.column_stack([np.bincount(labels, weights=col, minlength=k) for col in X.T])
        new = np.where(counts[:, None] > 0, sums / np.maximum(counts, 1)[:, None], centers)
        shift = ((new - centers) ** 2).sum()
        centers = new
        if shift <= threshold:
            break
    d = sq_distances(X, centers)
    labels = d.argmin(1)
    return centers, labels, float(d[np.arange(len(X)), labels].sum()), it


class NumpyKMeans:
    def __init__(self, n_clusters, n_init=10, init="k-means++", max_iter=300, tol=1e-4, random_state=0):
        self.n_clusters, self.n_init, self.init = n_clusters, n_init, init
        self.max_iter, self.tol, self.random_state = max_iter, tol, random_state

    def fit(self, X):
        X = np.asarray(X, dtype=float)
        rng = np.random.default_rng(self.random_state)
        start = init_plus_plus if self.init == "k-means++" else init_random
        runs = [lloyd(X, start(X, self.n_clusters, rng), self.max_iter, self.tol) for _ in range(self.n_init)]
        self.all_inertias_ = np.array([r[2] for r in runs])
        self.cluster_centers_, self.labels_, self.inertia_, self.n_iter_ = min(runs, key=lambda r: r[2])
        return self

    def predict(self, X):
        return sq_distances(np.asarray(X, dtype=float), self.cluster_centers_).argmin(1)
