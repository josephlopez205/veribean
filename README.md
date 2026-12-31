# VeriBean: finding bean varieties without labels

How far can seven bean varieties be identified from 16 shape measurements when labels are missing or scarce, and can an unknown variety be noticed? Unit 8 project on the [UCI Dry Bean dataset](https://archive.ics.uci.edu/dataset/602/dry+bean+dataset) (CC BY 4.0, https://doi.org/10.24432/C50S4B).

- **Report:** [report/report.pdf](report/report.pdf)
- **Decision log:** [docs/decision_log.md](docs/decision_log.md)
- **Handoff to the data product:** [handoff/README.md](handoff/README.md)

## Run it

You need Python 3.11 and, for the PDF, Chrome or Edge.

```
python -m venv .venv
.venv\Scripts\activate          (Windows)
source .venv/bin/activate       (macOS, Linux)
pip install -r requirements.txt
python run_all.py
```

This downloads the data (not stored here), checks its SHA-256, runs the tests and all parts, and rebuilds the report. It takes about RUNTIME on a four-core laptop. All seeds are fixed. To compare the new numbers with the committed ones, run `python scripts/check_reproduction.py`.

Library versions are pinned in [requirements.txt](requirements.txt): NumPy 1.26.4, pandas 2.3.3, SciPy 1.16.3, scikit-learn 1.9.0, Matplotlib 3.10.9.

## Layout

| Path | Contents |
|---|---|
| `beans/kmeans.py` | k-means in NumPy |
| `beans/common.py` | Paths, seeds and the label lock |
| `scripts/` | One script per part; `*_select.py` never reads labels |
| `decisions/` | Committed choices, made before scoring |
| `splits/` | Row IDs of the development and test sets |
| `results/`, `figures/` | Every number and figure in the report |

`beans.common.unlock_labels` raises an error unless the choices for Parts A, B, D and E are committed to Git.
