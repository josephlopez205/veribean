# VeriBean: finding bean varieties without labels

How far can seven bean varieties be identified from 16 shape measurements when labels are missing or scarce, and can an unknown variety be noticed? Unit 8 project on the [UCI Dry Bean dataset](https://archive.ics.uci.edu/dataset/602/dry+bean+dataset) (CC BY 4.0, https://doi.org/10.24432/C50S4B).

- **Paper (IEEE format):** [paper/paper.pdf](paper/paper.pdf), source [paper/paper.tex](paper/paper.tex)
- **Page for the cooperative:** [paper/cooperative.pdf](paper/cooperative.pdf)
- **Decision log:** [docs/decision_log.md](docs/decision_log.md)
- **Handoff to the data product:** [handoff/README.md](handoff/README.md)

## Run it

You need Python 3.11. To rebuild the PDFs you also need [Tectonic](https://tectonic-typesetting.github.io), on the PATH or named by the `TECTONIC` environment variable. Without it, the `.tex` files are still written and can be compiled in Overleaf by uploading `paper/paper.tex` with the `paper/figures` folder. Figures use Times New Roman and fall back to a similar font if it is missing.

```
python -m venv .venv
.venv\Scripts\activate          (Windows)
source .venv/bin/activate       (macOS, Linux)
pip install -r requirements.txt
python run_all.py
```

This downloads the data (not stored here), checks its SHA-256, runs the tests and all parts, and rebuilds the paper. It takes about 20 minutes on a four-core laptop. All seeds are fixed. To compare the new numbers with the committed ones, run `python scripts/check_reproduction.py`.

Library versions are pinned in [requirements.txt](requirements.txt): NumPy 1.26.4, pandas 2.3.3, SciPy 1.16.3, scikit-learn 1.9.0, Matplotlib 3.10.9.

## Layout

| Path | Contents |
|---|---|
| `beans/kmeans.py` | k-means in NumPy |
| `beans/common.py` | Paths, seeds and the label lock |
| `scripts/` | One script per part; `*_select.py` never reads labels |
| `decisions/` | Committed choices, made before scoring |
| `splits/` | Row IDs of the development and test sets |
| `results/`, `figures/` | Every reported number, and working plots |
| `paper/` | Paper, cooperative page, templates and IEEE figures. Edit the `*.template.tex` files, because the `.tex` files are generated |

`beans.common.unlock_labels` raises an error unless the choices for Parts A, B, D and E are committed to Git.
