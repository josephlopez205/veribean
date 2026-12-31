"""Download the UCI Dry Bean data, verify it, remove duplicates and save the split.

Labels are used here only by code (spelling check, stratification). Nothing about
their relation to the features is computed or printed.
"""
import hashlib
import io
import sys
import urllib.request
import zipfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
from sklearn.model_selection import train_test_split
from beans.common import PROC, RAW, SEED, SPLITS, save_result

URL = "https://archive.ics.uci.edu/static/public/602/dry+bean+dataset.zip"
SHA256 = "0a64eff5be87f48c3dbbfc0a12a56c5d5b5167ef8e61cd45d69b3e7c7130c06f"
EXPECTED = {"DERMASON": 3546, "SIRA": 2636, "SEKER": 2027, "HOROZ": 1928,
            "CALI": 1630, "BARBUNYA": 1322, "BOMBAY": 522}

RAW.mkdir(parents=True, exist_ok=True)
PROC.mkdir(parents=True, exist_ok=True)
SPLITS.mkdir(exist_ok=True)
zip_path = RAW / "dry_bean.zip"
if not zip_path.exists():
    urllib.request.urlretrieve(URL, zip_path)
digest = hashlib.sha256(zip_path.read_bytes()).hexdigest()
if digest != SHA256:
    raise SystemExit(f"checksum mismatch for {zip_path}: {digest}")

with zipfile.ZipFile(zip_path) as z:
    df = pd.read_excel(io.BytesIO(z.read("DryBeanDataset/Dry_Bean_Dataset.xlsx")))
df.index.name = "row_id"
y = df.pop("Class").str.strip().str.upper().rename("variety")
assert df.shape == (13611, 16) and not df.isna().any().any()
assert y.value_counts().to_dict() == EXPECTED, "unexpected variety spelling or count"

# Exact copies: keep the first, so no grain can sit on both sides of the split.
dup = df.duplicated(keep="first")
conflict = int((df.assign(v=y).groupby(list(df.columns))["v"].nunique() > 1).sum())
X, y = df[~dup], y[~dup]
X.to_csv(PROC / "features.csv")
y.to_csv(PROC / "labels_locked.csv")

dev, test = train_test_split(X.index.to_numpy(), test_size=0.2, random_state=SEED, stratify=y)
for name, ids in (("dev", dev), ("test", test)):
    pd.Series(sorted(ids), name="row_id").to_csv(SPLITS / f"{name}_ids.csv", index=False, lineterminator="\n")
save_result("data", {
    "url": URL, "sha256": digest, "rows_raw": len(df), "duplicates_removed": int(dup.sum()),
    "duplicate_groups_with_conflicting_labels": conflict, "rows_used": len(X),
    "n_dev": len(dev), "n_test": len(test), "seed": SEED,
    "dtypes": {c: str(t) for c, t in df.dtypes.items()}})
print(f"{len(X)} rows used, {dup.sum()} duplicates removed, dev {len(dev)}, test {len(test)}")
