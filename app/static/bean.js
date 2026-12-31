// Bean drawing shared by all pages. One shaded sprite per colour, stretched to each grain's length and width.
const cache = new Map();
export const outline = c => {
  c.beginPath(); c.moveTo(-.49, .02);
  c.bezierCurveTo(-.5, -.3, -.3, -.5, 0, -.5); c.bezierCurveTo(.32, -.5, .5, -.28, .49, .04);
  c.bezierCurveTo(.48, .34, .32, .5, .18, .47); c.bezierCurveTo(.08, .44, .06, .36, 0, .36);
  c.bezierCurveTo(-.06, .36, -.09, .45, -.2, .48); c.bezierCurveTo(-.36, .5, -.48, .32, -.49, .02); c.closePath();
};
export function sprite(colour) {
  if (cache.has(colour)) return cache.get(colour);
  const s = 160, k = document.createElement("canvas"); k.width = k.height = s;
  const c = k.getContext("2d"); c.translate(s / 2, s / 2); c.scale(s * .96, s * .96);
  outline(c); c.fillStyle = colour; c.fill(); c.save(); c.clip();
  let g = c.createRadialGradient(-.05, -.14, .04, 0, 0, .56);
  g.addColorStop(0, "rgba(255,255,255,.42)"); g.addColorStop(.45, "rgba(255,255,255,0)"); g.addColorStop(1, "rgba(20,30,10,.38)");
  c.fillStyle = g; c.fillRect(-.5, -.5, 1, 1);
  c.fillStyle = "rgba(40,30,20,.4)"; c.beginPath(); c.ellipse(0, .335, .06, .028, 0, 0, 7); c.fill();
  c.restore(); cache.set(colour, k); return k;
}
let dark;
const shade = () => { if (!dark) { dark = document.createElement("canvas"); dark.width = dark.height = 80; const c = dark.getContext("2d"); c.translate(40, 40); c.scale(77, 77); outline(c); c.fillStyle = "#000"; c.fill(); } return dark; };
export function draw(c, x, y, len, wid, ang, colour, alpha = 1, shadow = .28) {
  const cos = Math.cos(ang), sin = Math.sin(ang), t = c.getTransform();
  const at = (px, py) => c.setTransform(t.a * cos, t.a * sin, -t.a * sin, t.a * cos, t.a * px + t.e, t.a * py + t.f);
  if (shadow) { at(x + wid * .06, y + wid * .16); c.globalAlpha = shadow * alpha; c.drawImage(shade(), -len / 2, -wid / 2, len, wid); }
  at(x, y); c.globalAlpha = alpha; c.drawImage(sprite(colour), -len / 2, -wid / 2, len, wid);
  c.globalAlpha = 1; c.setTransform(t);
}
export function fit(canvas) {
  const r = canvas.getBoundingClientRect(), d = Math.min(devicePixelRatio || 1, 2);
  canvas.width = Math.round(r.width * d); canvas.height = Math.round(r.height * d);
  const c = canvas.getContext("2d"); c.setTransform(d, 0, 0, d, 0, 0); return [c, r.width, r.height];
}
export function random(seed) { return () => { seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
// Loose, non-overlapping heap inside a box. beans: [length, width]. Returns {x, y, ang} and the scale used.
export function scatter(beans, [x0, y0, x1, y1], seed = 1, fill = .62) {
  const rnd = random(seed), area = beans.reduce((s, b) => s + b[0] * b[1] * .785, 0);
  const scale = Math.sqrt(fill * (x1 - x0) * (y1 - y0) / area), P = beans.map(b => ({ x: x0 + rnd() * (x1 - x0), y: y0 + rnd() * (y1 - y0), ang: rnd() * 6.283, r: (b[0] + b[1]) / 4 * scale * 1.02 }));
  for (let it = 0; it < 90; it++) {
    for (let i = 0; i < P.length; i++) for (let j = i + 1; j < P.length; j++) {
      const a = P[i], b = P[j], dx = b.x - a.x, m = a.r + b.r; if (dx > m || dx < -m) continue;
      const dy = b.y - a.y, d = Math.hypot(dx, dy) || .01; if (d >= m) continue;
      const p = (m - d) / d * .45; a.x -= dx * p; a.y -= dy * p; b.x += dx * p; b.y += dy * p;
    }
    for (const p of P) { p.x = Math.min(x1 - p.r, Math.max(x0 + p.r, p.x)); p.y = Math.min(y1 - p.r, Math.max(y0 + p.r, p.y)); }
  }
  return [P, scale];
}
