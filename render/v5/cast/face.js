// face.js: the face system (pipeline v5, phase 1a). Expressions, gaze, blinks, mouth shapes and lip sync are
// pure functions of t (Node can log them); drawFeatures() paints eyes, brows, nose and mouth onto a head canvas.
import { clamp, lerp, smooth, rng, hashStr, EASE, PI } from "./util.js";

// ------------------------------------------------------------------ expressions (18)
// browY: brow height (-1 low .. 1 high); tilt: inner brow ends (-1 down, angry .. 1 up, sad); browAsym: one brow up;
// eye: lid opening (0 shut .. 1.45 wide); cheek: lower lid lifted (a smile squint); px, py: gaze (screen right, up);
// curve: mouth corners (-1 frown .. 1 smile); mAsym: a one-sided smirk; open, round, wide: the mouth shape;
// teeth: teeth showing; press: lips pressed; sweat: drops on the brow.
export const FACE0 = { browY: 0, tilt: 0, browAsym: 0, eye: 1, cheek: 0, px: 0, py: 0, curve: 0.1, mAsym: 0,
  open: 0, round: 0, wide: 0, teeth: 0, press: 0, sweat: 0, blink: 0, fv: 0 };
export const EXPR = {
  neutral:    {},
  happy:      { browY: 0.3, tilt: 0.1, eye: 0.9, cheek: 0.45, curve: 0.8 },
  joy:        { browY: 0.6, tilt: 0.3, eye: 0.85, cheek: 0.9, curve: 1, open: 0.45, wide: 0.4, teeth: 0.6 },
  laugh:      { browY: 0.5, tilt: 0.45, eye: 0.22, cheek: 1, curve: 1, open: 0.85, wide: 0.5, teeth: 1 },
  sad:        { browY: 0.15, tilt: 1, eye: 0.7, py: -0.6, curve: -0.8 },
  angry:      { browY: -0.8, tilt: -1, eye: 0.8, curve: -0.6, teeth: 0.7, wide: 0.6, open: 0.12 },
  frustrated: { browY: -0.35, tilt: 0.2, eye: 0.85, py: -0.2, curve: -0.55, mAsym: 0.3 },
  surprised:  { browY: 1, tilt: 0.3, eye: 1.3, curve: 0, open: 0.5, round: 1 },
  shocked:    { browY: 1.15, tilt: 0.45, eye: 1.45, curve: -0.1, open: 0.9, round: 0.6 },
  scared:     { browY: 0.8, tilt: 1, eye: 1.25, curve: -0.5, open: 0.35, wide: 1, teeth: 0.8, sweat: 0.7 },
  disgusted:  { browY: -0.4, tilt: -0.3, browAsym: 0.4, eye: 0.7, curve: -0.5, mAsym: -0.6, wide: 0.4 },
  thinking:   { browY: 0.15, browAsym: 0.6, eye: 0.85, px: 0.5, py: 0.6, curve: -0.1, mAsym: 0.4 },
  sly:        { browY: -0.2, browAsym: 0.5, eye: 0.6, cheek: 0.3, px: 0.4, curve: 0.6, mAsym: 0.7 },
  determined: { browY: -0.4, tilt: -0.5, eye: 0.9, curve: -0.1, press: 0.7 },
  worried:    { browY: 0.3, tilt: 0.9, eye: 0.95, curve: -0.3, mAsym: 0.2, wide: 0.3 },
  confused:   { browY: 0.2, browAsym: 0.9, eye: 1, px: -0.2, curve: -0.2, mAsym: -0.5 },
  tired:      { browY: -0.1, tilt: 0.4, eye: 0.45, py: -0.2, curve: -0.15 },
  proud:      { browY: 0.25, eye: 0.7, cheek: 0.4, curve: 0.6, py: 0.2 },
};
export const EXPRESSIONS = Object.keys(EXPR);
const exprOf = (name) => ({ ...FACE0, ...(EXPR[name] || {}) });

// ------------------------------------------------------------------ mouth shapes (visemes) and lip sync
export const VISEME = {
  rest: { open: 0, round: 0, wide: 0, press: 0, teeth: 0, fv: 0 },
  MBP:  { open: 0, round: 0, wide: 0.1, press: 1, teeth: 0, fv: 0 },
  AI:   { open: 0.8, round: 0, wide: 0.35, press: 0, teeth: 0.4, fv: 0 },
  E:    { open: 0.42, round: 0, wide: 0.95, press: 0, teeth: 0.8, fv: 0 },
  O:    { open: 0.62, round: 1, wide: 0, press: 0, teeth: 0, fv: 0 },
  U:    { open: 0.26, round: 1, wide: 0, press: 0, teeth: 0, fv: 0 },
  FV:   { open: 0.12, round: 0, wide: 0.4, press: 0, teeth: 1, fv: 1 },
  L:    { open: 0.4, round: 0, wide: 0.3, press: 0, teeth: 0.6, fv: 0 },
  TH:   { open: 0.24, round: 0, wide: 0.3, press: 0, teeth: 0.9, fv: 0 },
  CH:   { open: 0.3, round: 0.55, wide: 0.2, press: 0, teeth: 1, fv: 0 },
  etc:  { open: 0.26, round: 0, wide: 0.5, press: 0, teeth: 0.7, fv: 0 },
};
export const VISEMES = Object.keys(VISEME);
export const LIP = { lead: 1 / 30, minClose: 0.075, blend: 0.06, gapRest: 0.16 };   // a 1-frame lead; m/b/p closed >= 2 frames

// letters -> visemes (simple English grapheme rules; phoneme times from whisperx replace this later)
const RULES = [
  [/^(igh)/, "AI"], [/^(ough)/, "O"], [/^(augh)/, "O"], [/^(th)/, "TH"], [/^(sh|ch|tch|dge|j)/, "CH"], [/^(ph)/, "FV"],
  [/^(wh|qu|w)/, "U"], [/^(ee|ea|ie|ey|ei|ay|ai)/, "E"], [/^(oo|ew|ue)/, "U"], [/^(ou|ow|oa|or|ar|aw|au)/, "O"],
  [/^(gh)/, null], [/^[mbp]/, "MBP"], [/^[fv]/, "FV"], [/^[l]/, "L"], [/^[r]/, "U"], [/^[a]/, "AI"], [/^[e]/, "E"],
  [/^[iy]/, "E"], [/^[o]/, "O"], [/^[u]/, "U"], [/^[h]/, null], [/^[cdgknstxz]/, "etc"],
];
export function graphemes(word) {
  const w = word.toLowerCase().replace(/[^a-z]/g, ""), out = [];
  let i = 0;
  while (i < w.length) {
    const rest = w.slice(i);
    // a final silent e after a consonant joins the sound before it
    if (rest === "e" && i > 1 && !/[aeiou]/.test(w[i - 1])) { if (out.length) out[out.length - 1].n += 1; else out.push({ v: "E", i, n: 1 }); i += 1; continue; }
    let hit = null;
    for (const [re, v] of RULES) { const m = rest.match(re); if (m) { hit = [m[0].length, v]; break; } }
    if (!hit) hit = [1, "etc"];
    if (hit[1] === null && out.length) out[out.length - 1].n += hit[0];
    else out.push({ v: hit[1] || "etc", i, n: hit[0] });
    i += hit[0];
  }
  return out;
}

// line: { words: [{ w, s, e }], chars?: [{ c, s, e }] } (times relative to the line start) + offset (film seconds)
// -> sorted viseme keys [{ t0, t1, v }] in film seconds; memoised per line object
const cache = new WeakMap();
export function visemeKeys(line) {
  if (cache.has(line)) return cache.get(line);
  const off = line.offset || 0, keys = [];
  let ci = 0;
  for (const wd of line.words) {
    const gs = graphemes(wd.w), letters = wd.w.toLowerCase().replace(/[^a-z]/g, "");
    // per-letter times from the char alignment when present, else spread over the word (vowels a bit longer)
    let lt = null;
    if (line.chars) {
      const chars = [];
      while (ci < line.chars.length && chars.length < letters.length) {
        const c = line.chars[ci++]; if (/[a-z]/i.test(c.c || c.char || "")) chars.push(c);
      }
      if (chars.length === letters.length && chars.every((c) => c.s != null || c.start != null))
        lt = chars.map((c) => [c.s ?? c.start, c.e ?? c.end]);
    }
    if (!lt) {
      const wt = [...letters].map((ch) => (/[aeiouy]/.test(ch) ? 1.6 : 1)), tot = wt.reduce((a, b) => a + b, 0) || 1;
      let acc = wd.s; lt = wt.map((x) => { const a = acc; acc += (wd.e - wd.s) * x / tot; return [a, acc]; });
    }
    for (const g of gs) {
      const a = lt[Math.min(g.i, lt.length - 1)][0], b = lt[Math.min(g.i + g.n - 1, lt.length - 1)][1];
      keys.push({ t0: off + a, t1: off + b, v: g.v, word: wd.w });
    }
  }
  // m/b/p: hold the lips shut for at least LIP.minClose
  for (const k of keys) if (k.v === "MBP" && k.t1 - k.t0 < LIP.minClose) { const c = (k.t0 + k.t1) / 2; k.t0 = c - LIP.minClose / 2; k.t1 = c + LIP.minClose / 2; }
  keys.sort((a, b) => a.t0 - b.t0);
  cache.set(line, keys);
  return keys;
}

// the mouth at t: the viseme in force (shown LIP.lead early), blended over LIP.blend from the previous one
// a shape's blend-in is at most half its own length, so even a 1-frame shape lands (no mush between shapes)
const blendOf = (k) => Math.min(LIP.blend, Math.max(0.012, 0.5 * (k.t1 - k.t0)));
export function mouthAt(lines, t) {
  let best = null;
  for (const line of lines || []) {
    const ks = visemeKeys(line), tt = t + LIP.lead;
    for (let i = 0; i < ks.length; i++) {
      const k = ks[i];
      if (tt < k.t0 - blendOf(k) || tt > k.t1 + LIP.gapRest) continue;
      const next = ks[i + 1];
      if (next && tt >= next.t0 - blendOf(next) && next.v !== "MBP" && k.v !== "MBP") continue;   // the next one has taken over
      best = { k, prev: ks[i - 1], next, tt };
    }
  }
  if (!best) return { shape: { ...VISEME.rest }, name: "rest", closed: false, talking: false };
  // m/b/p win while they are shut: the widened closure (LIP.minClose) overlaps the next sound, which must not cut it short
  for (const line of lines || []) {
    const tt = t + LIP.lead;
    const mbp = visemeKeys(line).find((q) => q.v === "MBP" && tt >= q.t0 && tt <= q.t1);
    if (mbp) return { shape: { ...VISEME.MBP }, name: "MBP", closed: true, talking: true, landed: true, word: mbp.word };
  }
  const { k, prev, next, tt } = best;
  const cur = VISEME[k.v];
  if (k.v === "MBP" && tt >= k.t0 && tt <= k.t1) return { shape: { ...cur }, name: "MBP", closed: true, talking: true, landed: true, word: k.word };
  // blend in from the previous shape (or rest)
  const from = prev && k.t0 - prev.t1 < LIP.gapRest ? VISEME[prev.v] : VISEME.rest;
  const bl = blendOf(k); let u = clamp((tt - (k.t0 - bl)) / bl, 0, 1); const landed = u >= 0.999; u = EASE.inOut(u);
  let shape = {}; for (const f in cur) shape[f] = lerp(from[f], cur[f], u);
  // after the word: relax to rest if nothing follows soon
  if (tt > k.t1 && (!next || next.t0 - k.t1 >= LIP.gapRest)) {
    const r = EASE.inOut(clamp((tt - k.t1) / LIP.blend, 0, 1)); for (const f in shape) shape[f] = lerp(shape[f], VISEME.rest[f], r);
  }
  return { shape, name: k.v, closed: false, talking: true, word: k.word, landed };
}

// ------------------------------------------------------------------ blinks and gaze
// automatic blinks every 2.2-4.8 s from the character's seed, plus any explicit ones; 2 frames down, 1 shut, 3 up
const blinkCache = new Map();
export function blinkTimes(seed, extra = []) {
  const key = seed + "|" + extra.join(",");
  if (blinkCache.has(key)) return blinkCache.get(key);
  const r = rng(typeof seed === "number" ? seed : hashStr(String(seed))), out = [...extra];
  for (let t = r.range(0.3, 1.8); t < 900; t += r.range(2.2, 4.8)) out.push(t);
  out.sort((a, b) => a - b); blinkCache.set(key, out); return out;
}
export function blinkAt(times, t) {
  let b = 0;
  for (const bt of times) { if (bt > t + 0.01) break; if (t - bt > 0.25) continue;
    b = Math.max(b, smooth(t, bt, bt + 0.066) * (1 - smooth(t, bt + 0.1, bt + 0.2))); }
  return b;
}

// ------------------------------------------------------------------ the face at time t
// track: { expr: [[t, name, blend, { take }]], gaze: [[t, px, py, dur] | [t, null]], blinks: [t], noAutoBlink,
//          lines: [line], seed }
export function faceAt(track, t) {
  const ex = track.expr && track.expr.length ? track.expr : [[0, "neutral", 0]];
  let p = exprOf(ex[0][1]), name = ex[0][1], from = name, k = 1;
  for (const [kt, nm, dur = 0.25, opt = {}] of ex) {
    if (t < kt - (opt.take ? 0.12 : 0)) break;
    // a take: brows dip and the eyes squeeze shut for a few frames, then the new face lands with an overshoot
    if (opt.take && t < kt) { const d = smooth(t, kt - 0.12, kt - 0.02); p = { ...p, browY: p.browY - 0.5 * d, eye: p.eye * (1 - 0.75 * d), curve: p.curve - 0.2 * d }; continue; }
    const e = exprOf(nm); k = dur ? smooth(t, kt, kt + dur) : 1;
    from = name; name = nm;
    for (const f in p) p[f] = lerp(p[f], e[f], k);
    if (opt.take) { const o = Math.sin(PI * clamp((t - kt) / (dur + 0.25), 0, 1)) * 0.15; p.eye += o; p.browY += o; }
  }
  // gaze keys override the expression's gaze; a saccade takes about 3 frames
  if (track.gaze) {
    for (const [gt, gx, gy, gd = 0.1] of track.gaze) {
      if (t < gt) break;
      const u = smooth(t, gt, gt + gd);
      if (gx === null) { const e = exprOf(name); p.px = lerp(p.px, e.px, u); p.py = lerp(p.py, e.py, u); }
      else { p.px = lerp(p.px, gx, u); p.py = lerp(p.py, gy, u); }
    }
  }
  const bt = blinkTimes(track.noAutoBlink ? -1 : (track.seed ?? 1), track.blinks || []);
  p.blink = track.noAutoBlink ? blinkAt(track.blinks || [], t) : blinkAt(bt, t);
  const m = mouthAt(track.lines, t);
  if (m.talking) {
    const s = m.shape;
    p.open = s.open + (m.closed ? 0 : p.open * 0.2); p.round = s.round; p.wide = Math.max(s.wide, p.wide * 0.4);
    p.press = s.press; p.teeth = Math.max(s.teeth, p.teeth * 0.3); p.fv = s.fv;
  }
  return { params: p, log: { expr: name, from, blend: +k.toFixed(2), mouth: m.talking ? m.name : "rest", closed: m.closed,
    open: +p.open.toFixed(2), blink: +p.blink.toFixed(2), gaze: [+p.px.toFixed(2), +p.py.toFixed(2)], word: m.word || null, landed: !!m.landed } };
}

// ------------------------------------------------------------------ drawing the features (Canvas 2D)
// G: head geometry in canvas units (parts/head.js headGeom); p: params; look: the cast's face colours;
// view: "front" | "tq" | "profile" (drawn facing right; the caller mirrors the canvas for dir -1); turn: -1..1
export function drawFeatures(g, G, p, look, view, turn = 0) {
  const S = G.S, ink = look.ink || "#3a2418", skin = look.skin;
  const lw = S * 0.018;
  g.lineJoin = "round"; g.lineCap = "round";
  const lay = layout(G, view, turn, p);
  // ---- eyes
  for (const e of lay.eyes) drawEye(g, e, p, look, S, ink, skin);
  // ---- nose (front and three-quarter; the profile nose is part of the head outline)
  if (view !== "profile") {
    g.fillStyle = look.skinShade || shade(skin, 0.85);
    if (view === "front") { g.beginPath(); g.ellipse(lay.nose[0], lay.nose[1], S * 0.045 * G.noseK, S * 0.04 * G.noseK, 0, 0, 2 * PI); g.fill();
      g.strokeStyle = ink; g.lineWidth = S * 0.01; g.beginPath(); g.arc(lay.nose[0], lay.nose[1] - S * 0.01, S * 0.038 * G.noseK, PI * 0.2, PI * 0.8); g.stroke(); }
    else {
      g.beginPath(); g.moveTo(lay.nose[0] - S * 0.02, lay.nose[1] - S * 0.09);
      g.quadraticCurveTo(lay.nose[0] + S * 0.07 * G.noseK, lay.nose[1] + S * 0.005, lay.nose[0] + S * 0.01, lay.nose[1] + S * 0.035);
      g.quadraticCurveTo(lay.nose[0] - S * 0.04, lay.nose[1] + S * 0.04, lay.nose[0] - S * 0.03, lay.nose[1] + S * 0.01); g.fill();
      g.strokeStyle = ink; g.lineWidth = lw * 0.6; g.beginPath();
      g.moveTo(lay.nose[0] + S * 0.04 * G.noseK, lay.nose[1] - S * 0.01); g.quadraticCurveTo(lay.nose[0] + S * 0.05 * G.noseK, lay.nose[1] + S * 0.03, lay.nose[0] + S * 0.005, lay.nose[1] + S * 0.032); g.stroke();
    }
  }
  // ---- mouth
  drawMouth(g, lay.mouth, p, look, S, ink, view);
  // ---- brows
  for (const e of lay.eyes) drawBrow(g, e, p, look, S, view);
  // ---- sweat
  if (p.sweat > 0.05) {
    g.fillStyle = "#cfe8ff"; g.strokeStyle = ink; g.lineWidth = lw * 0.4;
    const sx = lay.eyes[lay.eyes.length - 1].x + S * 0.09, sy = lay.eyes[0].y - S * 0.13;
    g.globalAlpha = clamp(p.sweat, 0, 1);
    g.beginPath(); g.moveTo(sx, sy - S * 0.035); g.quadraticCurveTo(sx + S * 0.025, sy + S * 0.01, sx, sy + S * 0.018);
    g.quadraticCurveTo(sx - S * 0.025, sy + S * 0.01, sx, sy - S * 0.035); g.fill(); g.stroke(); g.globalAlpha = 1;
  }
  return lay;
}

// feature positions per view; px/py arrive in screen terms and the caller has already mirrored px for dir -1
function layout(G, view, turn, p) {
  const S = G.S, cy = G.eyeY, er = S * 0.072 * G.eyeK;
  const shift = view === "front" ? turn * 0.07 * S : view === "tq" ? (0.075 + 0.04 * turn) * S : 0;
  const cx = G.cx + shift;
  let eyes;
  if (view === "front") eyes = [{ x: cx - S * 0.135, y: cy, r: er, k: 1, sd: -1 }, { x: cx + S * 0.135, y: cy, r: er, k: 1, sd: 1 }];
  else if (view === "tq") eyes = [{ x: cx - S * 0.12, y: cy, r: er, k: 1, sd: -1 }, { x: cx + S * 0.1, y: cy, r: er * 0.95, k: 0.72, sd: 1 }];
  else eyes = [{ x: G.profileEyeX, y: cy, r: er * 0.95, k: 0.62, sd: 1, profile: true }];
  const nose = [view === "front" ? cx : cx + S * 0.035, G.noseY];
  const mouth = view === "profile" ? { x: G.profileMouthX, y: G.mouthY, w: 0.55, profile: true }
    : { x: view === "front" ? cx : cx + S * 0.02, y: G.mouthY, w: view === "front" ? 1 : 0.82 };
  return { eyes, nose, mouth };
}

// p.small (0..1): how small the face is on screen (the caller sets it from the face's height in frame pixels).
// A small face gets simpler, bolder eyes that survive minification: a bigger eye of clean white, a bigger
// near-black pupil kept nearer the centre, no catchlight, a heavier lid line and no smile crease.
function drawEye(g, e, p, look, S, ink, skin) {
  const k = clamp(p.small || 0, 0, 1);
  e = { ...e, r: e.r * (1 + 0.2 * k) };
  const eo = clamp(p.eye * (1 - p.blink), 0, 1.45), rx = e.r * e.k, ry = e.r * 1.15 * Math.max(1, eo);
  g.save(); g.beginPath(); g.ellipse(e.x, e.y, rx, ry, 0, 0, 2 * PI); g.clip();
  g.fillStyle = "#fff"; g.fillRect(e.x - rx, e.y - ry, 2 * rx, 2 * ry);
  const gx = (e.profile ? Math.max(0.35, p.px) : p.px) * (1 - 0.4 * k);
  const qx = e.x + gx * rx * 0.5, qy = e.y - p.py * ry * 0.45 * (1 - 0.4 * k), pr = e.r * (0.5 + 0.14 * k);
  g.fillStyle = k > 0.5 ? "#140c08" : look.iris || "#2b1d16"; g.beginPath(); g.ellipse(qx, qy, pr * Math.max(0.65, e.k), pr, 0, 0, 2 * PI); g.fill();
  if (k < 0.5) { g.fillStyle = "#fff"; g.beginPath(); g.arc(qx - e.r * 0.15, qy - e.r * 0.18, e.r * 0.13, 0, 2 * PI); g.fill(); }
  // the upper lid closes with the blink and the mood; the lower lid rises with a smile
  g.fillStyle = skin;
  const lid = e.y - ry + 2 * ry * (1 - Math.min(1, eo));
  g.fillRect(e.x - rx * 1.3, e.y - ry - 2, rx * 2.6, lid - (e.y - ry) + 2);
  g.fillRect(e.x - rx * 1.3, e.y + ry * (1 - 0.8 * p.cheek), rx * 2.6, ry);
  g.restore();
  g.strokeStyle = ink; g.lineWidth = S * (0.013 + 0.014 * k);
  g.beginPath(); g.moveTo(e.x - rx * 1.05, lid); g.lineTo(e.x + rx * 1.05, lid); g.stroke();
  if (p.cheek > 0.3 && k < 0.5) { g.lineWidth = S * 0.008; g.beginPath(); g.arc(e.x, e.y + ry * (1.35 - 0.8 * p.cheek), rx * 0.9, PI * 1.15, PI * 1.85); g.stroke(); }
}

function drawBrow(g, e, p, look, S, view) {
  // (the brows keep their place for a small face: a frown overlapping the bigger eye still reads; moved up, they hid under hats)
  const ry = e.r * 1.15 * Math.max(1, clamp(p.eye, 0, 1.45));
  const asym = e.sd > 0 ? p.browAsym : -p.browAsym * 0.3;
  const by = e.y - ry - e.r * (0.36 + 0.45 * (p.browY + asym));
  const inner = e.profile ? e.x + e.r * 0.7 : e.x - e.sd * e.r * 0.95, outer = e.profile ? e.x - e.r * 0.9 : e.x + e.sd * e.r * 1.05 * e.k;
  // thick, darker than the hair and inked, so they read against hair, beard and hat at phone size
  const path = () => { g.beginPath(); g.moveTo(outer, by + p.tilt * e.r * 0.2); g.quadraticCurveTo((outer + inner) / 2, by - e.r * 0.14, inner, by - p.tilt * e.r * 0.85); };
  const w = S * 0.05 * (look.browK || 1);
  g.lineCap = "round"; g.strokeStyle = look.ink || "#3a2418"; g.lineWidth = w + S * 0.016; path(); g.stroke();
  g.strokeStyle = shade(look.brows || "#5a3a24", 0.62); g.lineWidth = w; path(); g.stroke();
}

function drawMouth(g, m, p, look, S, ink, view) {
  const w = S * (0.12 + 0.05 * p.wide - 0.05 * p.round + 0.025 * Math.max(0, p.curve)) * m.w * (1 - 0.25 * p.fv);
  const mo = S * (0.01 + 0.105 * p.open) * (1 - 0.6 * p.press);
  const cc = -p.curve * S * 0.04, as = p.mAsym * S * 0.025;
  const L = m.profile ? m.x - w * 1.1 : m.x - w, R = m.profile ? m.x + w * 0.25 : m.x + w;
  const yL = m.y + cc - as, yR = m.y + cc + as;
  g.lineWidth = S * 0.014; g.strokeStyle = ink;
  if (p.open < 0.04 || p.press > 0.5) {                       // closed: one line, pressed lips a little fuller
    g.beginPath(); g.moveTo(L, yL); g.quadraticCurveTo((L + R) / 2, m.y - cc * 0.4 + S * 0.004 * p.press, R, yR); g.stroke();
    if (p.press > 0.5) { g.lineWidth = S * 0.006; g.beginPath(); g.moveTo((L + R) / 2 - w * 0.4, m.y + S * 0.02); g.quadraticCurveTo((L + R) / 2, m.y + S * 0.028, (L + R) / 2 + w * 0.4, m.y + S * 0.02); g.stroke(); }
    return;
  }
  g.fillStyle = look.mouth || "#5a1a14";
  g.beginPath(); g.moveTo(L, yL);
  g.quadraticCurveTo((L + R) / 2, m.y - mo * 0.5 - cc * 0.3, R, yR);
  g.quadraticCurveTo((L + R) / 2, m.y + mo + Math.max(0, p.curve) * S * 0.045 - cc * 0.4, L, yL); g.closePath(); g.fill(); g.stroke();
  g.save(); g.clip();
  if (p.teeth > 0.3) { g.fillStyle = "#fbf6ea"; g.fillRect(L, m.y - mo * 0.5 - S * 0.01, R - L, Math.max(S * 0.012, mo * 0.32)); }
  if (p.fv > 0.5) { g.fillStyle = "#fbf6ea"; g.fillRect(L, m.y - S * 0.01, R - L, S * 0.02); }
  if (p.open > 0.45) { g.fillStyle = "#c0504a"; g.beginPath(); g.ellipse((L + R) / 2, m.y + mo * 0.75, w * 0.5, mo * 0.32, 0, 0, 2 * PI); g.fill(); }
  g.restore();
}

// a darker tone of a #rrggbb colour
export function shade(hex, k) {
  const n = parseInt(hex.slice(1), 16), r = (n >> 16) & 255, gg = (n >> 8) & 255, b = n & 255;
  const f = (x) => Math.max(0, Math.min(255, Math.round(x * k)));
  return "#" + ((1 << 24) + (f(r) << 16) + (f(gg) << 8) + f(b)).toString(16).slice(1);
}
