# VeriBean: finding bean varieties without labels

How far can seven bean varieties be identified from 16 shape measurements when labels are missing or scarce, and can an unknown variety be noticed? Unit 8 project on the [UCI Dry Bean dataset](https://archive.ics.uci.edu/dataset/602/dry+bean+dataset) (CC BY 4.0, https://doi.org/10.24432/C50S4B).

- **Seed lot screening tool:** a web app built on the results, described [below](#screening-tool)
- **Business case, model card and demo:** [docs/business_case.md](docs/business_case.md), [docs/model_card.md](docs/model_card.md), [docs/demo_script.md](docs/demo_script.md)
- **Decision log:** [docs/decision_log.md](docs/decision_log.md)
- **Handoff to the data product:** [handoff/README.md](handoff/README.md)

## Screening tool

Upload the measurements of a bean sample, and VeriBean advises accept, inspect or reject, with a purity range, a reason and the grains an expert should check. It is a class prototype tested on simulated lots only.

Run it on your computer with Python 3.11:

```
python -m venv .venv
.venv\Scripts\activate          (Windows)
source .venv/bin/activate       (macOS, Linux)
pip install -r app/requirements.txt
uvicorn app.main:app --port 8000
```

Then open http://localhost:8000. With Docker: `docker build -f Dockerfile.vercel -t veribean .` and `docker run -p 8000:80 veribean`.

Deploy to Vercel, which builds `Dockerfile.vercel` as a container (a beta feature): run `npx vercel login`, then `npx vercel deploy --prod` in this folder. Only the files allowed by `.vercelignore` are uploaded.

| Path | Contents |
|---|---|
| `screening/` | File checks, purity correction, recommendation rule |
| `app/` | Web server, pages and three sample lots |
| `models/` | Frozen pipeline 1.0.0 |
| `product/` | Lot simulator, success criteria and cost assumptions |
| `scripts/product_*.py` | Data split, purity check, training, test evaluation, sample lots |

`product_evaluate.py` refuses to run unless the pipeline and criteria are committed. To retrain, run `product_split.py`, then `product_train.py`.

## Run the research

You need Python 3.11. The paper is kept out of this repository, and its steps are skipped when the `paper/` folder is missing. To rebuild its PDFs you need that folder and [Tectonic](https://tectonic-typesetting.github.io), on the PATH or named by the `TECTONIC` environment variable.

```
python -m venv .venv
.venv\Scripts\activate          (Windows)
source .venv/bin/activate       (macOS, Linux)
pip install -r requirements.txt
python run_all.py
```

This downloads the data (not stored here), checks its SHA-256, runs the tests and all parts, and repeats the screening tool's evaluation. It takes about 20 minutes on a four-core laptop. All seeds are fixed. To compare the new numbers with the committed ones, run `python scripts/check_reproduction.py`.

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

`beans.common.unlock_labels` raises an error unless the choices for Parts A, B, D and E are committed to Git.
