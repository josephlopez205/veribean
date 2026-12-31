"""Fill the report, decision log and handoff from results/, then print the report to PDF."""
import math
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from jinja2 import Environment, StrictUndefined
from beans.common import ROOT, load_decision, load_result

A, B, C, D = (load_result(n) for n in ("part_a", "part_b_select", "part_c", "part_d_select"))
E, S, F, G, H = (load_result(n) for n in ("part_e_select", "part_bde_scores", "part_f", "part_g", "part_h_handoff"))
data, EX = load_result("data"), load_result("part_e_extended")
km, db, hd, gm = S["scores"]
mb = S["matched_best"]
total = data["n_dev"]
purity = {n: sum(max(r.values()) for r in S["tables"][n].values()) / total for n in ("kmeans", "gmm")}
acc = {s: r["accuracy"]["mean"] for s, r in G["summary"].items()}
r2 = A["r2_from_other_features"]
ctx = dict(
    data=data, A=A, B=B, C=C, D=D, EX=EX, S=S, F=F, H=H, km=km, db=db, hd=hd, gm=gm, G=G["summary"], GP=G["paired_vs_random"], gfull=G["all_labels"],
    vs=sorted(S["variety_means"]), vm=S["variety_means"], nv=F["novelty_mean"], bt={r["k"]: r for r in B["table"]},
    gapmax=max(abs(r["gap_pct"]) for r in B["table"]), r2min=min(v for k, v in r2.items() if k != "Extent"),
    dbc=next(r for r in D["dbscan"] if r["eps"] == 1.4 and r["min_samples"] == 10),
    lnn=math.log(total), bicpen=36 * math.log(total), bg=", ".join(str(b["kept"]) for b in E["bayesian"][:5]),
    gw=sum(mb["gmm"][k]["ari"] > mb["kmeans"][k]["ari"] for k in mb["gmm"]),
    gb=max(r["ari"] for r in mb["gmm"].values()), kb=max(r["ari"] for r in mb["kmeans"].values()),
    sd_share=G["sira_dermason_share_of_propagation_errors"], ax=S["variety_axis_ratio_1_to_3"].values(), purity=purity["gmm"], kpurity=purity["kmeans"], pg=100 * (acc["Propagated to all"] - acc["Representative 50"]),
    dec={p: load_decision(p) for p in "abdef"})
kept = [[b["kept"] for b in E["bayesian"][i:i + 5]] for i in (0, 5, 10)]
assert kept[0] == kept[1] == kept[2], "report text says the kept count does not depend on the prior"

env = Environment(undefined=StrictUndefined, trim_blocks=True)
env.filters["c"] = lambda x: f"{x:,.0f}"
for n in range(4):
    env.filters[f"f{n}"] = lambda x, n=n: f"{x:.{n}f}"
    env.filters[f"p{n}"] = lambda x, n=n: f"{100 * x:.{n}f}%"


def first_commit(path):
    r = subprocess.run(["git", "log", "--diff-filter=A", "--format=%h (%ad)", "--date=format:%Y-%m-%d %H:%M", "--", path], cwd=ROOT, capture_output=True, text=True)
    return (r.stdout.strip().splitlines() or ["not committed"])[-1]


ctx["commits"] = {p: first_commit(f"decisions/part_{p}.json") for p in "abdef"}
ctx["score_commit"], ctx["f_commit"] = first_commit("results/part_bde_scores.json"), first_commit("results/part_f.json")
for src, dst in (("report/template.html", "report/report.html"), ("docs/decision_log.template.md", "docs/decision_log.md"), ("handoff/handoff.template.md", "handoff/README.md")):
    (ROOT / dst).write_text(env.from_string((ROOT / src).read_text(encoding="utf-8")).render(ctx), encoding="utf-8", newline="\n")

names = ["msedge", "chrome", "google-chrome", "chromium", "chromium-browser"]
paths = [shutil.which(n) for n in names] + [os.path.join(os.environ.get(v, ""), p) for v in ("ProgramFiles", "ProgramFiles(x86)")
         for p in (r"Google\Chrome\Application\chrome.exe", r"Microsoft\Edge\Application\msedge.exe")]
browser = next((p for p in paths if p and Path(p).is_file()), None)
if browser is None:
    print("No Chrome or Edge found: open report/report.html and print it to PDF by hand.")
else:
    pdf = ROOT / "report" / "report.pdf"
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        subprocess.run([browser, "--headless", "--disable-gpu", f"--user-data-dir={tmp}", "--no-pdf-header-footer",
                        f"--print-to-pdf={pdf}", (ROOT / "report" / "report.html").as_uri()], check=True, capture_output=True, timeout=120)
    print("wrote", pdf.relative_to(ROOT))
