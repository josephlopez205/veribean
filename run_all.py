"""Reproduce every result, figure and document: python run_all.py"""
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SLOTS = max(1, min(4, os.cpu_count() or 1))


def run(cmd, jobs=1):
    t = time.perf_counter()
    r = subprocess.run([sys.executable, *cmd], cwd=ROOT, env={**os.environ, "BEANS_JOBS": str(jobs)}, capture_output=True, text=True)
    print(f"{'ok    ' if r.returncode == 0 else 'FAILED'} {time.perf_counter() - t:6.0f}s  {' '.join(cmd)}", flush=True)
    if r.returncode:
        print(r.stdout[-2000:], r.stderr[-4000:])
    return r.returncode == 0


def together(names, workers, jobs):
    with ThreadPoolExecutor(workers) as pool:
        return all(list(pool.map(lambda n: run([f"scripts/{n}.py"], jobs), names)))


start = time.perf_counter()
ok = run(["scripts/00_data.py"]) and run(["-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"]) and run(["scripts/a_explore.py"])
# The scripts below read only the split and the committed decisions, so their order is free.
ok = ok and together(["f_novelty", "e_select"], min(2, SLOTS), max(1, SLOTS // 2))
ok = ok and together(["e_extended", "b_select", "d_select", "bde_score", "h_handoff", "g_fifty", "c_segment", "product_evaluate", "product_samples"], SLOTS, 1)
ok = ok and run(["scripts/paper_figures.py"]) and run(["scripts/report.py"])
print(f"{'Finished' if ok else 'Stopped'} after {(time.perf_counter() - start) / 60:.1f} minutes")
sys.exit(not ok)
