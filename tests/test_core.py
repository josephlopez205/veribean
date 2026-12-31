import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
import pandas as pd
import pytest
from sklearn.cluster import KMeans
from sklearn.datasets import make_blobs
from sklearn.mixture import GaussianMixture

from beans import common
from beans.kmeans import NumpyKMeans, lloyd


def test_matches_sklearn():
    X, _ = make_blobs(2000, 5, centers=6, cluster_std=2.5, random_state=0)
    ours = NumpyKMeans(6, n_init=10).fit(X)
    ref = KMeans(6, n_init=10, random_state=0).fit(X)
    assert abs(ours.inertia_ / ref.inertia_ - 1) < 0.01
    assert (ours.predict(X) == ours.labels_).all()


def test_inertia_never_rises():
    X, _ = make_blobs(500, 3, centers=4, cluster_std=3, random_state=1)
    inertias = [lloyd(X, X[:4], max_iter=i, tol=0)[2] for i in range(1, 15)]
    assert (np.diff(inertias) <= 1e-8).all()


def test_empty_cluster_is_refilled():
    X, _ = make_blobs(200, 2, centers=2, random_state=2)
    start = np.vstack([X[:2], [[1e6, 1e6]]])
    _, labels, _, _ = lloyd(X, start)
    assert len(np.unique(labels)) == 3


def test_split_is_disjoint_complete_and_without_duplicates():
    dev, test = common.load_features("dev"), common.load_features("test")
    assert not set(dev.index) & set(test.index)
    both = pd.concat([dev, test])
    assert len(both) == len(common.load_features("all")) and not both.duplicated().any()


def test_label_lock_refuses_uncommitted_decision():
    path = common.DECISIONS / "part_zz_test.json"
    path.write_text("{}")
    try:
        with pytest.raises(common.LabelsLocked):
            common.check_committed(path)
    finally:
        path.unlink()


@pytest.mark.parametrize("k,d", [(1, 3), (4, 7), (9, 2)])
def test_full_covariance_parameter_count(k, d):
    X = np.random.default_rng(0).normal(size=(300, d))
    gm = GaussianMixture(k, random_state=0).fit(X)
    assert gm._n_parameters() == (k - 1) + k * d + k * d * (d + 1) // 2
