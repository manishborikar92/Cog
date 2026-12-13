// util.js: small pure helpers shared by the cast library. No DOM, no THREE, no clocks: Node can import it.
export const PI = Math.PI, TAU = 2 * Math.PI;
export const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
export const lerp = (a, b, u) => a + (b - a) * u;
export const smooth = (t, a, b) => { const u = clamp((t - a) / ((b - a) || 1e-9), 0, 1); return u * u * (3 - 2 * u); };
export const bump = (t, a, b) => (t <= a || t >= b ? 0 : Math.sin(PI * (t - a) / (b - a)));

export const EASE = {
  linear: (u) => u,
  inOut: (u) => u * u * (3 - 2 * u),
  in: (u) => u * u * u,
  out: (u) => 1 - Math.pow(1 - u, 3),
  outBack: (u) => { const c = 1.6; return 1 + (c + 1) * Math.pow(u - 1, 3) + c * Math.pow(u - 1, 2); },
  snap: (u) => 1 - Math.pow(1 - u, 5),          // an accent: almost all of the move in the first frames
  hold: () => 0,                                 // stay on the previous key until the next one
};

// seeded random (mulberry32); the same seed gives the same numbers in the browser and in Node
export function rng(seed) {
  let a = seed >>> 0;
  const f = () => { a = (a + 0x6d2b79f5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  f.range = (lo, hi) => lo + (hi - lo) * f();
  return f;
}
export const hashStr = (s) => { let h = 2166136261; for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return h >>> 0; };

// smooth deterministic noise in [-1, 1] (sum of incommensurate sines), for living holds
export const wobble = (t, seed = 0, f = 1) =>
  0.55 * Math.sin(t * 1.13 * f + seed * 1.7) + 0.3 * Math.sin(t * 2.31 * f + seed * 3.1) + 0.15 * Math.sin(t * 3.97 * f + seed * 0.37);

// mix two flat objects of numbers; keys missing in b keep a
export function mixObj(a, b, u) {
  const o = { ...a };
  for (const k in b) {
    const va = a[k], vb = b[k];
    if (typeof vb === "number") o[k] = typeof va === "number" ? lerp(va, vb, u) : vb;
    else if (Array.isArray(vb) && Array.isArray(va)) o[k] = va.map((v, i) => lerp(v, vb[i], u));
    else if (u >= 0.5 || va === undefined) o[k] = vb;
  }
  return o;
}

// keyed track: keys = [[t, value(object), ease?], ...], sorted; returns the eased mix at t (pure)
export function sampleKeys(keys, t) {
  if (!keys.length) return {};
  if (t <= keys[0][0]) return { ...keys[0][1] };
  for (let i = 0; i < keys.length - 1; i++) {
    const [ta, va] = keys[i], [tb, vb, e] = keys[i + 1];
    if (t < tb) return mixObj(va, vb, (EASE[e || "inOut"])(clamp((t - ta) / ((tb - ta) || 1e-9), 0, 1)));
  }
  return { ...keys[keys.length - 1][1] };
}

// monotone cubic (Fritsch-Carlson) through [x, y] points; flat ends; used for distance along a walk
export function monotone(pts) {
  const n = pts.length, xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]);
  if (n === 1) return () => ys[0];
  const d = [], m = new Array(n).fill(0);
  for (let i = 0; i < n - 1; i++) d.push((ys[i + 1] - ys[i]) / ((xs[i + 1] - xs[i]) || 1e-9));
  for (let i = 1; i < n - 1; i++) m[i] = d[i - 1] * d[i] <= 0 ? 0 : (d[i - 1] + d[i]) / 2;
  for (let i = 0; i < n - 1; i++) {
    if (d[i] === 0) { m[i] = m[i + 1] = 0; continue; }
    const a = m[i] / d[i], b = m[i + 1] / d[i], s = a * a + b * b;
    if (s > 9) { const k = 3 / Math.sqrt(s); m[i] = k * a * d[i]; m[i + 1] = k * b * d[i]; }
  }
  return (x) => {
    if (x <= xs[0]) return ys[0];
    if (x >= xs[n - 1]) return ys[n - 1];
    let i = 0; while (x > xs[i + 1]) i++;
    const h = xs[i + 1] - xs[i], u = (x - xs[i]) / h, u2 = u * u, u3 = u2 * u;
    return (2 * u3 - 3 * u2 + 1) * ys[i] + (u3 - 2 * u2 + u) * h * m[i] + (-2 * u3 + 3 * u2) * ys[i + 1] + (u3 - u2) * h * m[i + 1];
  };
}

// tiny 3-vector helpers on plain arrays
export const v3 = {
  add: (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]],
  sub: (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]],
  mul: (a, k) => [a[0] * k, a[1] * k, a[2] * k],
  dot: (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2],
  cross: (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]],
  len: (a) => Math.hypot(a[0], a[1], a[2]),
  norm: (a) => { const l = Math.hypot(a[0], a[1], a[2]) || 1; return [a[0] / l, a[1] / l, a[2] / l]; },
  lerp: (a, b, u) => [lerp(a[0], b[0], u), lerp(a[1], b[1], u), lerp(a[2], b[2], u)],
};
// rotate a vector about the x, y or z axis
export const rotX = (p, a) => { const c = Math.cos(a), s = Math.sin(a); return [p[0], p[1] * c - p[2] * s, p[1] * s + p[2] * c]; };
export const rotY = (p, a) => { const c = Math.cos(a), s = Math.sin(a); return [p[0] * c + p[2] * s, p[1], -p[0] * s + p[2] * c]; };
export const rotZ = (p, a) => { const c = Math.cos(a), s = Math.sin(a); return [p[0] * c - p[1] * s, p[0] * s + p[1] * c, p[2]]; };
export const round = (x, n = 3) => Math.round(x * 10 ** n) / 10 ** n;
