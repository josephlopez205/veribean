"""The screening tool: bad files, wrong units, the rule, the purity correction and the web server."""
import csv
import io
import json
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.main import MAX_BYTES, app
from product.simulate import draw_lot
from screening.pipeline import recommend
from screening.purity import purity_interval
from screening.schema import FEATURES, FileProblem, read_csv

ROOT = Path(__file__).resolve().parents[1]
PURE = (ROOT / "app/samples/pure_seker.csv").read_text()
web = TestClient(app)


def check(text, variety="Seker", target="95"):
    body = text if isinstance(text, bytes) else text.encode()
    return web.post("/api/check", params={"variety": variety, "target": target}, content=body)


def edit(change):
    rows = list(csv.reader(io.StringIO(PURE)))
    out = io.StringIO(); csv.writer(out).writerows(change(rows)); return out.getvalue()


def times(rows, power):
    """Multiply lengths by k and areas by k squared, as a unit change would."""
    k = {"Perimeter": 1, "MajorAxisLength": 1, "MinorAxisLength": 1, "EquivDiameter": 1, "Area": 2, "ConvexArea": 2}
    return [rows[0]] + [[str(float(c) * power ** k[h]) if h in k else c for h, c in zip(rows[0], r)] for r in rows[1:]]


@pytest.mark.parametrize("text, words", ids=lambda _: "", argvalues=[
    ("", "empty"), ("  \n \n", "empty"), ("hello\nworld\n", "column names"),
    (edit(lambda r: [x[:-1] for x in r]), "ShapeFactor4"), (edit(lambda r: r[:50]), "At least 100"),
    (edit(lambda r: r[:5] + [["G", "n/a"] + r[5][2:]] + r[6:]), "Row 6, column Area"), (edit(lambda r: r[:5] + [["G", ""] + r[5][2:]] + r[6:]), "is empty"),
    (edit(lambda r: r[:5] + [["G", "-4"] + r[5][2:]] + r[6:]), "above zero"), (edit(lambda r: r[:5] + [["G", "nan"] + r[5][2:]] + r[6:]), "above zero"),
    (edit(lambda r: r[:5] + [r[5][:4]] + r[6:]), "is empty"), (edit(lambda r: [x + [x[1]] for x in r]), "more than once"),
    (edit(lambda r: times(r, .06)), "millimeters"), (edit(lambda r: [r[0]] + [[x[0], str(float(x[1]) / 100)] + x[2:] for x in r[1:]]), "do not agree"),
    (edit(lambda r: [r[0]] + r[1:] * 13), "limit is 5,000"), (b"PK\x03\x04stuff", "Excel")])
def test_bad_files_get_a_clear_message(text, words):
    r = check(text)
    assert r.status_code == 422 and words in r.json()["problem"]


def test_unknown_variety_and_bad_target():
    r = check(PURE, "Pinto"); assert r.status_code == 422 and "Barbunya" in r.json()["problem"]
    assert all(check(PURE, target=t).status_code == 422 for t in ("abc", "nan", "0", "100", "inf"))


def test_oversized_body():
    assert check(b"x" * (MAX_BYTES + 1)).status_code == 413


def test_column_order_case_and_semicolons_do_not_matter():
    a, _ = read_csv(PURE)
    b, _ = read_csv(edit(lambda r: [[c.upper().replace("ASPECTRATION", "Aspect Ratio") for c in reversed(r[0])]] + [x[::-1] for x in r[1:]]))
    c, _ = read_csv(PURE.replace(".", ",,").replace(",", ";").replace(";;", ","))
    assert np.array_equal(a, b) and np.array_equal(a, c) and a.shape == (400, len(FEATURES))


@pytest.mark.parametrize("name, variety, verdict", [("pure_seker", "Seker", "accept"), ("mixed_dermason", "Dermason", "reject"), ("unfamiliar_horoz", "Horoz", "inspect")])
def test_sample_lots(name, variety, verdict):
    d = check((ROOT / f"app/samples/{name}.csv").read_bytes(), variety).json()
    assert d["verdict"] == verdict and d["low"] <= d["purity"] <= d["high"] and len(d["grains"]) == 400 and d["reason"]
    assert (d["novel_share"] > d["alert_limit"]) == (name == "unfamiliar_horoz")


def test_home_page_shows_the_pipeline_result():
    h = json.loads((ROOT / "app/static/home.json").read_text()); d = check((ROOT / "app/samples/mixed_dermason.csv").read_bytes(), "Dermason").json()
    assert h["counts"] == d["counts"] and h["flagged"] == len(d["flagged"]) and np.allclose([h["low"], h["high"]], [d["low"], d["high"]])


@pytest.mark.parametrize("low, high, novel, want", [(.95, 1, .035, "accept"), (.96, 1, .036, "inspect"), (.94, .95, 0, "inspect"), (.8, .949, 0, "reject"), (.8, .9, .5, "reject")])
def test_rule(low, high, novel, want):
    assert recommend(low, high, novel, .035)[0] == want


def test_correction_undoes_known_errors():
    cm = np.array([[900, 100, 0], [50, 900, 50], [0, 20, 980]]); true = np.array([.8, .15, .05])
    e = purity_interval(10000 * true @ (cm / 1000), cm, 0)
    assert abs(e["purity"] - .8) < 1e-9 and e["low"] < .8 < e["high"] and np.allclose(e["mix"], true)


def test_simulated_lot_has_the_stated_contamination():
    y = np.repeat(["A", "B", "C"], 50); lots = [draw_lot(y, "A", .1, "mix", np.random.default_rng(i), varieties=["A", "B", "C"]) for i in range(200)]
    assert all(len(l) == 400 for l in lots) and abs(np.mean([(y[l] != "A").mean() for l in lots]) - .1) < .005


def test_pages_and_headers():
    for path in ("/", "/check", "/evidence", "/business", "/api/health", "/api/evidence", "/samples/pure_seker.csv"):
        r = web.get(path); assert r.status_code == 200 and "default-src 'self'" in r.headers["content-security-policy"]
    assert web.get("/nope").status_code == 404 and web.get("/static/../main.py").status_code == 404 and check(PURE).headers["cache-control"] == "no-store"
