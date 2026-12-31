"""Compare results/ with the versions in the last commit, number by number."""
import json
import math
import subprocess
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]


def walk(a, b, path):
    if "seconds" in path or (isinstance(a, dict) and "Seconds" in str(a.get("measure"))): return  # run time differs between runs
    if isinstance(a, dict) and isinstance(b, dict) and a.keys() == b.keys():
        for k in a: yield from walk(a[k], b[k], f"{path}.{k}")
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)): yield from walk(x, y, f"{path}[{i}]")
    elif isinstance(a, (int, float)) and isinstance(b, (int, float)):
        same = math.isclose(a, b, rel_tol=1e-6, abs_tol=1e-9) or (math.isnan(a) and math.isnan(b))
        yield path, a, b, same
    else:
        yield path, a, b, a == b


count, bad = 0, []
for f in sorted((ROOT / "results").glob("*.json")):
    old = subprocess.run(["git", "show", f"HEAD:results/{f.name}"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    if old.returncode:
        bad.append((f.name, "not in HEAD", "", False)); continue
    for row in walk(json.loads(old.stdout), json.loads(f.read_text(encoding="utf-8")), f.stem):
        count += 1
        if not row[3]: bad.append(row)
for r in bad[:20]: print("differs:", *r[:3])
print(f"{count - len(bad)} of {count} values match the last commit")
sys.exit(bool(bad))
