"""Read and check an uploaded file. Every failure is a message a quality manager can act on."""
import csv
import io
import re

import numpy as np

FEATURES = ["Area", "Perimeter", "MajorAxisLength", "MinorAxisLength", "AspectRation", "Eccentricity", "ConvexArea", "EquivDiameter",
            "Extent", "Solidity", "roundness", "Compactness", "ShapeFactor1", "ShapeFactor2", "ShapeFactor3", "ShapeFactor4"]
ALIASES = {"aspectratio": "AspectRation"}
MIN_GRAINS, ADVISED_GRAINS, MAX_GRAINS = 100, 400, 5000


class FileProblem(ValueError):
    """The file cannot be screened. The message is shown to the user."""


def _key(name):
    return re.sub(r"[^a-z0-9]", "", name.lower())


LOOKUP = {**{_key(f): f for f in FEATURES}, **ALIASES}


def read_csv(text):
    """Return (n x 16 array, grain ids). Column order and letter case do not matter; other columns are ignored."""
    text = text.lstrip("\ufeff")
    if not text.strip():
        raise FileProblem("The file is empty. Export the measurements again and upload the new file.")
    first = text.lstrip().splitlines()[0]
    delimiter = max(",;\t", key=first.count)
    try:
        rows = [r for r in csv.reader(io.StringIO(text), delimiter=delimiter) if any(c.strip() for c in r)]
    except csv.Error:
        raise FileProblem("This does not look like a CSV file. Save the spreadsheet as CSV and try again.") from None
    names = [LOOKUP.get(_key(c)) for c in rows[0]]
    missing = [f for f in FEATURES if f not in names]
    if len(missing) == len(FEATURES):
        raise FileProblem("The first row must hold the column names, such as Area and Perimeter. None were found.")
    if missing:
        raise FileProblem(f"{len(missing)} column{'s are' if len(missing) > 1 else ' is'} missing: {', '.join(missing)}.")
    double = sorted({f for f in FEATURES if names.count(f) > 1})
    if double:
        raise FileProblem(f"These columns appear more than once: {', '.join(double)}.")
    body = rows[1:]
    if len(body) > MAX_GRAINS:
        raise FileProblem(f"The file has {len(body):,} grains. The limit is {MAX_GRAINS:,}.")
    where = [names.index(f) for f in FEATURES]
    id_col = next((i for i, c in enumerate(rows[0]) if _key(c) in ("grainid", "id", "grain", "rowid")), None)
    X, ids = np.empty((len(body), 16)), []
    for n, row in enumerate(body, start=2):
        for j, c in enumerate(where):
            cell = row[c].strip() if c < len(row) else ""
            if delimiter == ";":
                cell = cell.replace(",", ".")
            try:
                X[n - 2, j] = float(cell)
            except ValueError:
                what = "is empty" if not cell else f'holds "{cell[:20]}", which is not a number'
                raise FileProblem(f"Row {n}, column {FEATURES[j]} {what}.") from None
        ids.append((row[id_col].strip()[:40] if id_col is not None and id_col < len(row) else "") or str(n - 1))
    if len(body) < MIN_GRAINS:
        raise FileProblem(f"The sample has {len(body)} grains. At least {MIN_GRAINS} are needed, and {ADVISED_GRAINS} are advised.")
    bad = np.argwhere(~np.isfinite(X) | (X <= 0))
    if len(bad):
        i, j = bad[0]
        raise FileProblem(f"Row {i + 2}, column {FEATURES[j]} must be a number above zero.")
    return X, ids


def check_measurements(X, low, high):
    """Compare with the training grains. Raises for wrong units; returns softer warnings."""
    f = {n: X[:, i] for i, n in enumerate(FEATURES)}
    ok = (np.abs(f["EquivDiameter"] / np.sqrt(4 * f["Area"] / np.pi) - 1) < .02) & (np.abs(f["AspectRation"] / (f["MajorAxisLength"] / f["MinorAxisLength"]) - 1) < .02)
    if ok.mean() < .95:
        raise FileProblem("The columns do not agree with each other: area, diameter and axis lengths must share one unit. Check that lengths are in pixels and areas in square pixels.")
    area = np.median(f["Area"])
    if area < low[0] or area > high[0]:
        raise FileProblem(f"The typical grain has an area of {area:,.4g}, but the tool was built on grains between {low[0]:,.0f} and {high[0]:,.0f} pixels. The file may be in millimeters or come from a different camera.")
    margin = .02 * (high - low)
    outside = ((X < low - margin) | (X > high + margin)).any(1).mean()
    notes = []
    if outside > .5:
        raise FileProblem(f"{outside:.0%} of the grains have measurements that the tool has never seen. The camera or its settings probably differ, so it must be recalibrated first.")
    if outside > .02:
        notes.append(f"{outside:.0%} of the grains have at least one measurement outside the range the tool was built on.")
    if len(X) < ADVISED_GRAINS:
        notes.append(f"The sample has {len(X)} grains. With {ADVISED_GRAINS} the purity range would be narrower.")
    copies = len(X) - len(np.unique(X, axis=0))
    if copies > .05 * len(X):
        notes.append(f"{copies} rows are exact copies of another row. Check that grains were not measured twice.")
    return notes
