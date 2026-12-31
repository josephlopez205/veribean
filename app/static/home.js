import { draw, fit, random, scatter } from "./bean.js";
const $ = s => document.querySelector(s), calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
const PLAIN = "#f1eedd", STRAY = "#ff7a66";
const HUES = ["#f1eedd", "#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b", "#9887ef"]; // validated order; every lane also has a text label
const pct = x => (100 * x).toFixed(1) + "%", title = s => s[0] + s.slice(1).toLowerCase();
const data = await (await fetch("/static/home.json")).json();
const order = data.varieties.map((_, i) => i).sort((a, b) => data.counts[data.varieties[b]] - data.counts[data.varieties[a]]).filter(i => data.counts[data.varieties[i]]);
const beans = data.grains.map(([a, b, v, f, foreign]) => ({ a, b, v, f, foreign, hue: HUES[order.indexOf(v)] }));
const N = beans.length, canvas = $("#beans"), story = $("#story"), rnd = random(4);
let c, W, H, box, scenes, scene = 0, progress = 0, running = false, last = 0, pointer = null, pouring = !calm;

const facts = { own: data.counts[data.declared], flagged: data.flagged, caught: data.foreign_flagged, foreign: data.foreign, extra: data.flagged - data.foreign_flagged };
document.querySelectorAll("[data-f]").forEach(e => e.textContent = facts[e.dataset.f]);
$("#verdict").textContent = { reject: "Reject: this lot is too mixed", accept: "Accept this lot", inspect: "Inspect this lot by hand" }[data.verdict];
$("#why").textContent = `Purity is probably between ${pct(data.low)} and ${pct(data.high)}. The target is ${Math.round(data.target * 100)}%, so even the best case falls short.`;
{
  const lo = .7, at = x => (100 * (x - lo) / (1 - lo)) + "%", g = $("#gauge");
  g.innerHTML = `<div class="track"><i class="range"></i><i class="goal"></i></div><div class="ticks"><span>70%</span><span>80%</span><span>90%</span><span>100%</span></div>`;
  g.querySelector(".range").style.left = at(data.low); g.querySelector(".range").style.width = (100 * (data.high - data.low) / (1 - lo)) + "%"; g.querySelector(".goal").style.left = at(data.target);
}

// Rows of beans under a label. The largest scale that fits the box is found by shrinking.
function lanes(groups, [x0, y0, x1, y1], start) {
  for (let s = start; ; s *= .96) {
    const P = [], labels = []; let y = y0;
    for (const g of groups) {
      labels.push({ text: g.text, x: x0, y: y + 13 }); y += 22;
      let x = x0, h = 0;
      for (const i of g.items) {
        const l = beans[i].a * s, w = beans[i].b * s;
        if (x + l > x1) { x = x0; y += h + 2; h = 0; }
        P[i] = { x: x + l / 2, y: y + w / 2, ang: 0, s }; x += l + 2; h = Math.max(h, w);
      }
      y += h + 12;
    }
    if (y <= y1 || s < .01) return { P, labels };
  }
}
function layout() {
  [c, W, H] = fit(canvas);
  const wide = W > 860;
  box = wide ? [W * .44, 84, W - 28, H - 28] : [14, H * .5, W - 14, H - 14];
  const [heap, s] = scatter(beans.map(b => [b.a, b.b]), box, 7);
  const tray = { P: heap.map(p => ({ ...p, s })), labels: [] }, all = beans.map((_, i) => i);
  const byKind = lanes(order.map(v => ({ text: `${title(data.varieties[v])}  ${data.counts[data.varieties[v]]}`, items: all.filter(i => beans[i].v === v).sort((p, q) => beans[p].a - beans[q].a) })), box, s);
  const split = lanes([{ text: `${data.flagged} for the expert to check`, items: all.filter(i => beans[i].f) }, { text: `${N - data.flagged} fit the declared variety`, items: all.filter(i => !beans[i].f) }], box, s);
  scenes = [tray, tray, byKind, split];
  beans.forEach((b, i) => { if (b.x === undefined) { const t = tray.P[i]; Object.assign(b, calm ? { x: t.x, y: t.y } : { x: t.x + (rnd() - .5) * 160, y: -60 - rnd() * H * .5 }, { vx: 0, vy: 0, ang: t.ang + (calm ? 0 : 3), s: t.s, wait: calm ? 0 : rnd() * 1.5 }); } });
  if (calm) beans.forEach((b, i) => place(b, scenes[scene].P[i]));
  wake();
}
const place = (b, t) => { b.x = t.x; b.y = t.y; b.ang = t.ang; b.s = t.s; b.vx = b.vy = 0; };
const scanX = () => box[0] - 20 + (box[2] - box[0] + 40) * Math.min(1, Math.max(0, progress - .15) / .6);
function colour(b) {
  if (scene === 0) return PLAIN;
  if (scene === 1) return b.x < scanX() ? b.hue : PLAIN;
  return scene === 2 ? b.hue : b.f ? STRAY : PLAIN;
}
function frame(now) {
  const dt = Math.min(.032, (now - last) / 1000 || .016); last = now;
  let moving = 0; const P = scenes[scene].P;
  beans.forEach((b, i) => {
    const t = P[i];
    if (calm) return place(b, t);
    if (b.wait > 0) { b.wait -= dt; moving++; return; }
    let fx = (t.x - b.x) * 70, fy = (t.y - b.y) * 70;
    if (pointer && scene < 2) { const dx = b.x - pointer.x, dy = b.y - pointer.y, d = Math.hypot(dx, dy); if (d < 70 && d > .5) { const p = (70 - d) * 42; fx += dx / d * p; fy += dy / d * p; } }
    b.vx += (fx - b.vx * 13) * dt; b.vy += (fy - b.vy * 13) * dt; b.x += b.vx * dt; b.y += b.vy * dt;
    let turn = (t.ang - b.ang) % 6.2832; if (turn > 3.1416) turn -= 6.2832; if (turn < -3.1416) turn += 6.2832;
    b.ang += turn * Math.min(1, dt * 7); b.s += (t.s - b.s) * Math.min(1, dt * 7);
    if (Math.abs(b.vx) + Math.abs(b.vy) > 1.5 || Math.abs(turn) > .01) moving++;
  });
  if (pouring && moving < 8) pouring = false;
  paint();
  if (moving && !calm) requestAnimationFrame(frame); else running = false;
}
function paint() {
  c.clearRect(0, 0, W, H);
  for (const b of beans) if (b.y > -50) {
    draw(c, b.x, b.y, b.a * b.s, b.b * b.s, b.ang, colour(b), scene === 3 && !b.f ? .55 : 1);
    if (b.pick && scene < 2) { c.lineWidth = 2.5; c.strokeStyle = STRAY; c.beginPath(); c.arc(b.x, b.y, b.a * b.s * .62, 0, 7); c.stroke(); }
    if (scene === 1 && b.foreign && b.x < scanX() && b.pick) { c.fillStyle = "#fff"; c.beginPath(); c.arc(b.x, b.y, 3.5, 0, 7); c.fill(); }
  }
  if (scene === 1 && scanX() < box[2] + 18) { const x = scanX(), g = c.createLinearGradient(x - 60, 0, x, 0); g.addColorStop(0, "rgba(255,255,255,0)"); g.addColorStop(1, "rgba(255,255,255,.22)"); c.fillStyle = g; c.fillRect(x - 60, box[1] - 10, 60, box[3] - box[1] + 20); c.fillStyle = "#fff"; c.fillRect(x, box[1] - 10, 2, box[3] - box[1] + 20); }
  c.font = "600 15px Atkinson, sans-serif"; c.fillStyle = "#fff";
  for (const l of scenes[scene].labels) c.fillText(l.text, l.x, l.y);
}
function wake() { if (!running) { running = true; last = performance.now(); requestAnimationFrame(frame); } }
function onScroll() {
  const span = story.offsetHeight - innerHeight, p = Math.min(3.999, Math.max(0, scrollY / span * 4)), next = Math.floor(p);
  progress = p - next;
  if (next !== scene) {
    scene = next; if (!pouring) beans.forEach(b => b.wait = calm ? 0 : rnd() * .35);
    document.querySelectorAll(".caption").forEach(e => { const on = +e.dataset.scene === scene; e.classList.toggle("on", on); e.inert = !on; });
    if (scene) $("#hint").classList.add("off");
    tell();
  }
  if (scrollY < story.offsetHeight) wake();
}
function tell() {
  const n = beans.filter(b => b.pick).length, hit = beans.filter(b => b.pick && b.foreign).length;
  $("#picks").textContent = n ? `${n} marked` : "";
  $("#score").textContent = n ? `You marked ${n}, and ${hit} ${hit === 1 ? "is a stray" : "are strays"}. The tool found ${data.foreign_flagged} of the ${data.foreign}.` : `By eye they are nearly the same. The tool found ${data.foreign_flagged} of the ${data.foreign} strays.`;
}
canvas.addEventListener("pointermove", e => { if (e.pointerType === "mouse") { pointer = { x: e.offsetX, y: e.offsetY }; if (scene < 2) wake(); } });
canvas.addEventListener("pointerleave", () => { pointer = null; wake(); });
canvas.addEventListener("click", e => {
  if (scene) return;
  let best, d = 26; for (const b of beans) { const q = Math.hypot(b.x - e.offsetX, b.y - e.offsetY); if (q < d) { d = q; best = b; } }
  if (best) { best.pick = !best.pick; tell(); wake(); }
});
document.querySelectorAll(".caption").forEach(e => e.inert = e.dataset.scene !== "0");
let size = ""; const resized = () => { const s = innerWidth + "x" + canvas.clientHeight; if (s !== size) { size = s; layout(); onScroll(); } };
addEventListener("resize", resized); addEventListener("scroll", onScroll, { passive: true });
await document.fonts.load("600 15px Atkinson").catch(() => {});
tell(); resized();

// Small trays on the sample cards, drawn from the sample files themselves.
const watch = new IntersectionObserver(es => es.forEach(async e => {
  if (!e.isIntersecting) return; watch.unobserve(e.target);
  const rows = (await (await fetch(`/samples/${e.target.dataset.lot}.csv`)).text()).trim().split("\n").slice(1).map(r => r.split(",")).slice(0, 110).map(r => [+r[3], +r[4]]);
  const [k, w, h] = fit(e.target), [P, s] = scatter(rows, [6, 6, w - 6, h - 6], 3, .6); P.forEach((p, i) => draw(k, p.x, p.y, rows[i][0] * s, rows[i][1] * s, p.ang, PLAIN));
}), { rootMargin: "200px" });
document.querySelectorAll("canvas[data-lot]").forEach(e => watch.observe(e));
