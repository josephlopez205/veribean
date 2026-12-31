"""The representation committed in Part A."""
from sklearn.decomposition import PCA
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from beans.common import load_decision


def make_representation():
    return make_pipeline(StandardScaler(), PCA(load_decision("a")["n_components"], svd_solver="full"))
