import { draw, fit, scatter } from "./bean.js";
const $ = s => document.querySelector(s), title = s => s[0] + s.slice(1).toLowerCase(), pct = (x, n = 1) => (100 * x).toFixed(n) + "%";
const SAMPLES = { pure: ["pure_seker", "Seker"], mixed: ["mixed_dermason", "Dermason"], unfamiliar: ["unfamiliar_horoz", "Horoz"] };
const NAMES = ["Barbunya", "Bombay", "Cali", "Dermason", "Horoz", "Seker", "Sira"];
const HEAD = { accept: "Accept this lot", inspect: "Inspect this lot", reject: "Reject this lot" };
const NEXT = { accept: "A quick look at the flagged grains is still worthwhile. You make the final decision.", inspect: "Start with the flagged grains below. If they are what the tool says, check the rest of the sample by hand. You make the final decision.", reject: "Check the flagged grains before you refuse the delivery, and offer the grower a second inspection. You make the final decision." };
let chosen = null, current = null, busy = 0;
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; };
const fail = m => { $("#problem").textContent = m; $("#problem").hidden = !m; };

function take(file) { chosen = file; $("#fileName").textContent = file.name; $("#drop").classList.add("has"); fail(""); }
$("#file").onchange = e => e.target.files[0] && take(e.target.files[0]);
for (const t of ["dragover", "dragleave", "drop"]) $("#drop").addEventListener(t, e => { e.preventDefault(); $("#drop").classList.toggle("over", t === "dragover"); if (t === "drop" && e.dataTransfer.files[0]) take(e.dataTransfer.files[0]); });
$("#target").oninput = e => $("#targetOut").textContent = +e.target.value + "%";
$("#target").onchange = () => { if (current) run(); };
$("#form").onsubmit = e => { e.preventDefault(); run(); };
document.querySelectorAll("[data-sample]").forEach(b => b.onclick = () => sample(b.dataset.sample));
async function sample(key) {
  const [name, variety] = SAMPLES[key]; $("#variety").value = variety;
  try { const r = await fetch(`/samples/${name}.csv`); if (!r.ok) throw 0; take(new File([await r.blob()], name + ".csv")); } catch { return fail("The sample could not be loaded. Check your connection and try again."); }
  run();
}
async function run() {
  if (!$("#variety").value) return fail("Choose the declared variety first.");
  if (!chosen) return fail("Choose a CSV file, or use a sample lot.");
  if (chosen.size > 4e6) return fail("The file is larger than 4 MB. Upload one sample at a time.");
  const me = ++busy; fail(""); $("#go").disabled = true; $("#go").textContent = "Checking…"; $("#report").classList.add("wait");
  try {
    const r = await fetch(`/api/check?variety=${encodeURIComponent($("#variety").value)}&target=${$("#target").value}`, { method: "POST", headers: { "Content-Type": "text/csv" }, body: chosen });
    const d = await r.json().catch(() => ({})); if (me !== busy) return;
    if (r.ok) show(current = d); else { current = null; $("#report").replaceChildren(el("div", "empty", "No report yet. See the message beside the form.")); fail(d.problem || "The server could not finish the check. Try again in a moment."); }
  } catch { if (me === busy) fail("The server could not be reached. Check your connection and try again. If you changed the file after choosing it, choose it again."); }
  finally { if (me === busy) { $("#go").disabled = false; $("#go").textContent = "Check this lot"; $("#report").classList.remove("wait"); } }
}

function show(d) {
  const R = $("#report"), mix = Object.entries(d.mix).filter(([, s]) => s >= .0005).sort((a, b) => b[1] - a[1]);
  const v = el("section", "verdict " + d.verdict); v.append(el("h2", "", HEAD[d.verdict]), el("p", "", d.reason), el("p", "small", NEXT[d.verdict]));
  const p = el("section"); p.append(el("h3", "", "Estimated purity"));
  const line = el("p", "big", `${pct(d.low)} to ${pct(d.high)}`); p.append(line, gauge(d), el("p", "small", `Best single estimate: ${pct(d.purity)}. Before correcting for known model errors, ${pct(d.raw)} of the grains looked like ${title(d.declared)}.`));
  d.notes.forEach(n => p.append(el("p", "note", n)));
  const t = el("section"); t.append(el("h3", "", "The sample"));
  const legend = el("div", "key beans"); [["k0", "Fits"], ["k1", "Looks like another variety"], ["k2", "Resembles no known variety"]].forEach(([k, s]) => legend.append(el("span", k, s)));
  const tray = el("canvas", "tray"), tip = el("p", "tip", "Point at a bean, or tap it, to see what it looks like."); tray.setAttribute("role", "img"); tray.setAttribute("aria-label", `${d.n} grains, ${d.flagged.length} of them flagged. The table below lists the flagged grains.`); t.append(legend, tray, tip);
  const m = el("section"); m.append(el("h3", "", "Likely mix of varieties"));
  const bars = el("div", "bars"); mix.forEach(([k, s]) => { const row = el("div", "bar"), track = el("div", "fill"), i = el("i", k === d.declared ? "own" : ""); i.style.width = 100 * s + "%"; track.append(i); row.append(el("span", "", title(k)), track, el("b", "", pct(s))); bars.append(row); });
  m.append(bars, el("p", "small", "Corrected for known model errors, so the shares differ a little from the grain list."));
  const f = el("section"); f.append(el("h3", "", d.flagged.length ? `${d.flagged.length} grains for the expert` : "No grains were flagged"));
  if (d.flagged.length) {
    f.append(el("p", "small", `Unfamiliar grains come first, then those that differ most from ${title(d.declared)}. Expect some good grains among them, because the model makes mistakes.`));
    const wrap = el("div", "scroll"), table = el("table"), body = el("tbody"), head = el("tr"); ["Grain", "Looks like", "Length", "Width", "Area"].forEach(h => head.append(el("th", "", h))); const th = el("thead"); th.append(head); table.append(th, body); wrap.append(table);
    const fill = n => body.replaceChildren(...d.flagged.slice(0, n).map(g => { const r = el("tr"); [g.id, g.unfamiliar ? "No known variety" : title(g.looks_like), g.length.toFixed(0), g.width.toFixed(0), Math.round(g.area).toLocaleString("en")].forEach(x => r.append(el("td", "", x))); return r; })); fill(12);
    const acts = el("p", "acts"), dl = el("button", "btn", "Download the list (CSV)"); dl.type = "button"; dl.onclick = () => save(d); acts.append(dl);
    if (d.flagged.length > 12) { const more = el("button", "plainbtn", `Show all ${d.flagged.length}`); more.type = "button"; more.onclick = () => { fill(1e9); more.remove(); }; acts.append(more); }
    f.append(wrap, acts, el("p", "small", "Length, width and area are in pixels."));
  }
  R.replaceChildren(v, p, t, m, f, el("p", "small", `Pipeline ${d.version}. ${d.n} grains, declared ${title(d.declared)}, target ${pct(d.target, d.target * 1000 % 10 ? 1 : 0)}. Prototype tested on simulated lots only.`));
  paint(tray, tip, d); if (innerWidth < 900) v.scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
}
function gauge(d) {
  const lo = Math.max(0, Math.floor(Math.min(d.low, d.target) * 10 - .3) / 10), at = x => 100 * (x - lo) / (1 - lo) + "%", g = el("div", "gauge " + d.verdict), track = el("div", "track"), range = el("i", "range"), goal = el("i", "goal"), lab = el("div", "goalname", `Target ${+(100 * d.target).toFixed(1)}%`), ticks = el("div", "ticks");
  range.style.left = at(d.low); range.style.width = `max(4px, ${100 * (d.high - d.low) / (1 - lo)}%)`; goal.style.left = lab.style.left = at(d.target);
  track.append(range, goal); const step = 1 - lo > .55 ? .2 : .1; for (let x = lo; x < 1.001; x += step) { const s = el("span", "", Math.round(100 * x) + "%"); s.style.left = at(Math.min(1, x)); ticks.append(s); }
  ticks.classList.add("at"); g.append(lab, track, ticks); return g;
}
function paint(canvas, tip, d) {
  const flagged = new Set(d.flagged.map(g => g.i)), cols = g => g.n ? "#5a48c8" : flagged.has(g.i) ? "#e2493a" : "#ece8d3"; d.grains.forEach((g, i) => g.i = i);
  let P, s, c, w, h; const go = on => { c.clearRect(0, 0, w, h); d.grains.forEach((g, i) => { draw(c, P[i].x, P[i].y, g.a * s, g.b * s, P[i].ang, cols(g)); if (i === on) { c.strokeStyle = "#fff"; c.lineWidth = 2.5; c.beginPath(); c.arc(P[i].x, P[i].y, g.a * s * .62, 0, 7); c.stroke(); } }); };
  const lay = () => { if (!canvas.isConnected) return removeEventListener("resize", lay); [c, w, h] = fit(canvas); [P, s] = scatter(d.grains.map(g => [g.a, g.b]), [8, 8, w - 8, h - 8], 5); go(); }; lay(); addEventListener("resize", lay);
  let was = -1; canvas.onpointermove = canvas.onpointerdown = e => { let on = -1, q = 24; P.forEach((p, i) => { const r = Math.hypot(p.x - e.offsetX, p.y - e.offsetY); if (r < q) { q = r; on = i; } }); if (on === was || on < 0) return; was = on; go(on); const g = d.grains[on]; tip.textContent = `Grain ${g.id}: ${g.n ? "resembles no known variety" : "looks like " + NAMES[g.v]}, ${g.a.toFixed(0)} by ${g.b.toFixed(0)} pixels.`; };
}
function save(d) {
  const safe = s => { s = String(s); if (/^[=+\-@\t\r]/.test(s)) s = "'" + s; return /[",\n]/.test(s) ? `"${s.replaceAll('"', '""')}"` : s; };
  const rows = [["grain_id", "looks_like", "resembles_no_known_variety", "length_px", "width_px", "area_px"], ...d.flagged.map(g => [g.id, title(g.looks_like), g.unfamiliar ? "yes" : "no", g.length, g.width, g.area])];
  const a = el("a"); a.href = URL.createObjectURL(new Blob([rows.map(r => r.map(safe).join(",")).join("\r\n") + "\r\n"], { type: "text/csv" })); a.download = `flagged_${d.declared.toLowerCase()}.csv`; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
{ const [c, w, h] = fit($("#emptyTray")), B = Array.from({ length: 60 }, (_, i) => [60 + i % 7 * 4, 38 + i % 5 * 3]), [P, s] = scatter(B, [8, 8, w - 8, h - 8], 2, .45); P.forEach((p, i) => draw(c, p.x, p.y, B[i][0] * s, B[i][1] * s, p.ang, "#dfe6d6", 1, .1)); }
const q = new URLSearchParams(location.search).get("sample"); if (Object.hasOwn(SAMPLES, q ?? "")) sample(q);
