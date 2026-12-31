"""Fill the paper, cooperative page, decision log and handoff from results/, then compile the PDFs."""
import math
import os
import shutil
import subprocess
import sys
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
for src, dst in (("docs/decision_log.template.md", "docs/decision_log.md"), ("handoff/handoff.template.md", "handoff/README.md")):
    (ROOT / dst).write_text(env.from_string((ROOT / src).read_text(encoding="utf-8")).render(ctx), encoding="utf-8", newline="\n")

if not (ROOT / "paper").exists():
    print("No paper/ folder (it is kept out of Git): the decision log and handoff are written, the PDFs are skipped.")
    sys.exit()

# LaTeX documents use \VAR{...} and \BLOCK{...}, and percentages must be escaped.
tex = env.overlay(variable_start_string=r"\VAR{", variable_end_string="}", block_start_string=r"\BLOCK{", block_end_string="}",
                  comment_start_string="<#", comment_end_string="#>")
tex.filters = {**env.filters, "zip": zip, **{f"p{n}": (lambda x, n=n: f"{100 * x:.{n}f}\\%") for n in range(4)}}
kept_counts = kept[0]
lof = F["novelty_mean"]["BARBUNYA"]["Local outlier factor"]
ctx.update(counts={v: sum(r[v] for r in S["tables"]["kmeans"].values()) for v in S["variety_means"]}, bgmin=min(kept_counts), bgmax=max(kept_counts),
           derm=sorted((r["DERMASON"] for r in S["tables"]["gmm"].values()), reverse=True),
           alert=.01 * lof["recall"] / (.01 * lof["recall"] + .99 * lof["false_alarm"]))
engine = os.environ.get("TECTONIC") or shutil.which("tectonic")
for name in ("paper", "cooperative"):
    src = ROOT / "paper" / f"{name}.template.tex"
    out = ROOT / "paper" / f"{name}.tex"
    out.write_text(tex.from_string(src.read_text(encoding="utf-8")).render(ctx), encoding="utf-8", newline="\n")
    if engine:
        r = subprocess.run([engine, "--keep-logs", out.name], cwd=out.parent, capture_output=True, text=True, encoding="utf-8", errors="replace")
        print("\n".join(l for l in r.stderr.splitlines() if "error" in l or "warning" in l))
        r.check_returncode()
        print(f"wrote paper/{name}.pdf")
if not engine:
    print("Tectonic not found: the .tex files are written; compile them with Tectonic, pdfLaTeX or Overleaf.")
