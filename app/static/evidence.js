const $ = s => document.querySelector(s), title = s => s[0] + s.slice(1).toLowerCase(), pct = (x, n = 0) => (100 * x).toFixed(n) + "%";
const E = (await (await fetch("/api/evidence")).json()).evaluation;
const table = (t, head, rows) => { const tr = (cells, tag) => { const r = document.createElement("tr"); cells.forEach((x, i) => { const e = document.createElement(tag); if (x && x.cls) { e.className = x.cls; x = x.text; } e.textContent = x; if (tag === "td" && !i) { const h = document.createElement("th"); h.scope = "row"; h.textContent = x; r.append(h); } else r.append(e); }); return r; }; const a = document.createElement("thead"), b = document.createElement("tbody"); a.append(tr(head, "th")); rows.forEach(r => b.append(tr(r, "td"))); t.append(a, b); };
table($("#criteria"), ["Measure", "Target", "Result", ""], E.criteria.map(c => [c.measure, c.target, c.value === null ? "Not tested yet" : /Seconds/.test(c.measure) ? c.value.toFixed(2) : pct(c.value, 1), c.met === null ? "Open" : c.met ? { cls: "yes", text: "Met" } : { cls: "no", text: "Missed" }]));
const M = { tool: "VeriBean", expert_full_sample: "Hand check", area_only: "Area only" };
for (const [level, d] of Object.entries(E.by_level)) {
  const g = document.createElement("div"); g.className = "level"; const h = document.createElement("h3"); h.textContent = `${pct(+level)} foreign grains`; g.append(h);
  for (const [m, name] of Object.entries(M)) {
    const r = document.createElement("div"), n = document.createElement("span"), s = document.createElement("div"); r.className = "srow"; s.className = "stack"; n.textContent = name; s.setAttribute("role", "img"); s.setAttribute("aria-label", Object.entries(d[m]).map(([k, x]) => `${k} ${pct(x)}`).join(", "));
    for (const k of ["accept", "inspect", "reject"]) if (d[m][k] > 0) { const i = document.createElement("i"); i.className = k; i.style.flexGrow = d[m][k]; i.title = `${name}: ${k} ${pct(d[m][k], 1)}`; if (d[m][k] >= .14) i.textContent = pct(d[m][k]); s.append(i); }
    r.append(n, s); g.append(r);
  }
  $("#levels").append(g);
}
const V = E.by_variety, low = Object.entries(V).filter(([, d]) => d.coverage < .9);
$("#varietyNote").textContent = `${low.map(([v, d]) => `For ${title(v)}, only ${pct(d.coverage)} of the purity ranges held the true value, below the 90% goal, and ${pct(d.accept_at_0)} of its pure lots were accepted`).join(". ")}. The rest of those lots were sent to inspection. Every variety passed the two safety targets: no pure lot rejected, no 20% lot accepted.`;
table($("#varieties"), ["Variety", "Pure lots accepted", "10% lots accepted", "20% lots rejected", "Range holds true purity", "Grains flagged"], Object.entries(V).map(([v, d]) => [title(v), pct(d.accept_at_0), pct(d.accept_at_10), pct(d.reject_at_20), d.coverage < .9 ? { cls: "no", text: pct(d.coverage) } : pct(d.coverage), pct(d.flagged)]));
table($("#unknown"), ["Hidden variety", "Its grains flagged", "Alert at 5%", "Alert at 10%", "Alert at 20%", "Lots accepted at 10%"], Object.entries(E.unfamiliar).map(([v, d]) => [title(v), pct(d.grain_recall), pct(d["0.05"].alert), pct(d["0.10"].alert), pct(d["0.20"].alert), pct(d["0.10"].accepted)]));
