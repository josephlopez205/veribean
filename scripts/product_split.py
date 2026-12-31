"""Divide the research development set into fit (75%) and calibration (25%) rows."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pandas as pd
from sklearn.model_selection import train_test_split
from beans.common import SEED, SPLITS, load_features, unlock_labels
X = load_features("dev")
fit, cal = train_test_split(X.index.to_numpy(), test_size=.25, random_state=SEED, stratify=unlock_labels(X.index))
for n, ids in (("fit", fit), ("cal", cal)):
    pd.Series(sorted(ids), name="row_id").to_csv(SPLITS / f"{n}_ids.csv", index=False, lineterminator="\n")
print(len(fit), len(cal))
