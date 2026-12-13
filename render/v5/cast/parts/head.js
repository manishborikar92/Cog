// parts/head.js: the head card. Head shapes, ears, hair, beards and hats for any period cast, drawn per view
// (front, three-quarter, profile, back) in our own house style: warm ink outlines, flat fills, round joins.
// The card is drawn facing screen right; character.js mirrors it for a character facing left.
// Canvas: S wide, 1.2 S tall; the crown sits at 0.28 S, the chin at 0.92 S (the head is 0.64 S tall), so a
// hat fits above and long hair or a beard below.
import { drawFeatures, shade } from "../face.js";
import { PI, clamp } from "../util.js";

export const HEAD_CANVAS = { w: 1, h: 1.2, crown: 0.28, chin: 0.92 };   // in units of S

export function headGeom(S, look = {}) {
  const kid = look.child ? 1 : 0;
  return {
    S, cx: 0.5 * S, top: 0.28 * S, chin: 0.92 * S, hw: 0.25 * S * (look.headW ?? 1),
    eyeY: (0.52 + 0.04 * kid) * S, noseY: (0.645 + 0.03 * kid) * S, mouthY: (0.775 + 0.02 * kid) * S,
    eyeK: (look.eyeK ?? 1) * (1 + 0.25 * kid), noseK: look.nose === "long" ? 1.35 : look.nose === "button" ? 0.75 : 1,
    profileEyeX: 0.64 * S, profileMouthX: 0.735 * S, earX: 0.45 * S,
  };
}

// ------------------------------------------------------------------ the head outline per view
function headPath(g, G, view, jaw = 0) {
  const { S, cx, top, chin, hw } = G, j = jaw * 0.045 * S, sq = hw / (0.25 * S);
  g.beginPath();
  if (view === "profile") {                          // facing right: the face line is on the right
    const nk = G.noseK;
    g.moveTo(0.64 * S, chin + j * 0.8);
    g.bezierCurveTo(0.56 * S, chin + 0.005 * S, 0.47 * S, 0.88 * S, 0.43 * S, 0.83 * S);     // the jaw line, back under the ear
    g.bezierCurveTo(0.3 * S, 0.8 * S, 0.24 * S, 0.68 * S, 0.245 * S, 0.55 * S);             // the back of the skull
    g.bezierCurveTo(0.25 * S, 0.36 * S, 0.37 * S, top, 0.5 * S, top);
    g.bezierCurveTo(0.63 * S, top, 0.71 * S, 0.33 * S, 0.725 * S, 0.42 * S);                // the forehead
    g.quadraticCurveTo(0.745 * S, 0.49 * S, 0.735 * S, 0.53 * S);                           // the brow
    g.quadraticCurveTo(0.775 * S * (1 + 0.02 * (nk - 1)), 0.6 * S, (0.735 + 0.07 * nk) * S, 0.64 * S);   // down the nose to its tip
    g.quadraticCurveTo(0.77 * S, 0.675 * S, 0.74 * S, 0.68 * S);                             // under the nose
    g.quadraticCurveTo(0.755 * S, 0.72 * S, 0.75 * S, 0.755 * S);                            // the upper lip
    g.lineTo(0.735 * S, 0.775 * S + j * 0.4);
    g.quadraticCurveTo(0.752 * S, 0.8 * S + j, 0.74 * S, 0.83 * S + j);                     // the lower lip, with the jaw
    g.quadraticCurveTo(0.745 * S, 0.885 * S + j, 0.7 * S, chin - 0.005 * S + j);            // the chin
    g.quadraticCurveTo(0.67 * S, chin + j, 0.64 * S, chin + j * 0.8);
    g.closePath();
    return;
  }
  const off = view === "tq" ? 0.02 * S : 0;           // three-quarter: the jaw and chin swing toward the facing side
  g.moveTo(cx - hw, top + 0.12 * S);
  g.bezierCurveTo(cx - hw * 1.02, top - 0.04 * S, cx + hw * 1.02, top - 0.04 * S, cx + hw, top + 0.12 * S);
  g.bezierCurveTo(cx + hw * 1.06 + off, 0.65 * S, cx + 0.19 * S * sq + off * 1.6, chin - 0.03 * S + j, cx + off * 1.4, chin + j);
  g.bezierCurveTo(cx - 0.19 * S * sq + off, chin - 0.03 * S + j, cx - hw * 1.06, 0.65 * S, cx - hw, top + 0.12 * S);
  g.closePath();
}

function ear(g, x, y, S, look, ink, lw) {
  g.fillStyle = look.skin; g.strokeStyle = ink; g.lineWidth = lw;
  g.beginPath(); g.ellipse(x, y, S * 0.043, S * 0.068, 0, 0, 2 * PI); g.fill(); g.stroke();
  g.strokeStyle = shade(look.skin, 0.75); g.lineWidth = lw * 0.6; g.beginPath(); g.arc(x, y, S * 0.022, -1.2, 1.4); g.stroke();
}

// ------------------------------------------------------------------ hair
function hairRegion(g, G, view, style) {             // where hair may be, by view (the cap is clipped to this)
  const { S, cx, top } = G;
  g.beginPath();
  if (view === "front") {
    g.moveTo(cx - 0.4 * S, 0); g.lineTo(cx + 0.4 * S, 0); g.lineTo(cx + 0.4 * S, 0.57 * S); g.lineTo(cx + 0.235 * S, 0.57 * S);
    g.quadraticCurveTo(cx + 0.21 * S, top + 0.12 * S, cx, top + (style === "bun" ? 0.1 : 0.12) * S);
    g.quadraticCurveTo(cx - 0.21 * S, top + 0.12 * S, cx - 0.235 * S, 0.57 * S); g.lineTo(cx - 0.4 * S, 0.57 * S);
  } else if (view === "tq") {
    g.moveTo(0, 0); g.lineTo(S, 0); g.lineTo(S, 0.38 * S); g.lineTo(cx + 0.2 * S, 0.42 * S);
    g.quadraticCurveTo(cx + 0.05 * S, top + 0.1 * S, cx - 0.1 * S, top + 0.16 * S);
    g.quadraticCurveTo(cx - 0.16 * S, 0.5 * S, cx - 0.17 * S, 0.62 * S); g.lineTo(0, 0.64 * S);
  } else if (view === "profile") {
    g.moveTo(0, 0); g.lineTo(S, 0); g.lineTo(S, 0.36 * S); g.lineTo(0.7 * S, 0.37 * S);
    g.quadraticCurveTo(0.6 * S, 0.4 * S, 0.53 * S, 0.47 * S); g.quadraticCurveTo(0.5 * S, 0.56 * S, 0.5 * S, 0.62 * S);
    g.lineTo(0.42 * S, 0.66 * S); g.quadraticCurveTo(0.36 * S, 0.8 * S, 0.34 * S, 0.84 * S); g.lineTo(0, 0.86 * S);
  } else {
    g.rect(0, 0, S, 0.84 * S);
  }
}
function drawHairBack(g, G, look, view, ink, lw) {   // long hair and buns hang behind the head
  const h = look.hair || {}, S = G.S, c = h.color || "#3a2a20";
  if (h.style === "long") {
    g.fillStyle = c; g.strokeStyle = ink; g.lineWidth = lw;
    g.beginPath();
    if (view === "profile") { g.moveTo(0.3 * S, 0.45 * S); g.quadraticCurveTo(0.18 * S, 0.85 * S, 0.3 * S, 1.12 * S); g.lineTo(0.52 * S, 1.1 * S); g.quadraticCurveTo(0.5 * S, 0.8 * S, 0.5 * S, 0.55 * S); }
    else { const w = view === "back" ? 0.3 : 0.29; g.moveTo(G.cx - w * S, 0.45 * S); g.quadraticCurveTo(G.cx - (w + 0.04) * S, 0.85 * S, G.cx - 0.24 * S, 1.12 * S);
      g.lineTo(G.cx + 0.24 * S, 1.12 * S); g.quadraticCurveTo(G.cx + (w + 0.04) * S, 0.85 * S, G.cx + w * S, 0.45 * S); }
    g.closePath(); g.fill(); g.stroke();
  }
}
function drawHairCap(g, G, look, view, ink, lw) {
  const h = look.hair || {}, S = G.S, st = h.style || "short", c = h.color || "#3a2a20";
  if (st === "bald" || st === "none") return;
  g.save();
  if (st === "balding") {                               // a fringe around the back and sides only
    g.beginPath();
    if (view === "back") g.rect(0, 0.5 * S, S, 0.34 * S);
    else if (view === "profile") g.rect(0, 0.5 * S, 0.52 * S, 0.36 * S);
    else g.rect(0, 0.48 * S, S, 0.12 * S);
    g.clip();
  }
  hairRegion(g, G, view, st); g.clip();
  // the cap: the head outline grown a little, so hair has volume above the skull
  g.translate(G.cx, G.top + 0.32 * S); const k = st === "curly" ? 1.1 : st === "bun" ? 1.04 : 1.06; g.scale(k, k * 1.02); g.translate(-G.cx, -(G.top + 0.32 * S));
  headPath(g, G, view); g.fillStyle = c; g.fill(); g.strokeStyle = ink; g.lineWidth = lw / k; g.stroke();
  g.restore();
  g.strokeStyle = shade(c, 0.72); g.lineWidth = lw * 0.7;
  if (st === "parted" && view !== "back") {           // a side part and a swoop
    const x = view === "profile" ? 0.56 * S : G.cx - 0.08 * S;
    g.beginPath(); g.moveTo(x, G.top + 0.005 * S); g.quadraticCurveTo(x + 0.06 * S, G.top + 0.07 * S, x + 0.16 * S, G.top + 0.1 * S); g.stroke();
  }
  if (st === "curly") {                                // curls: a scalloped crown
    g.fillStyle = c; g.strokeStyle = ink; g.lineWidth = lw * 0.8;
    const n = view === "profile" ? 6 : 9, a0 = view === "profile" ? 1.0 : 1.14, a1 = view === "profile" ? 1.62 : 1.86;
    for (let i = 0; i < n; i++) { const a = PI * (a0 + (a1 - a0) * i / (n - 1)); const x = G.cx + Math.cos(a) * 0.26 * S + (view === "profile" ? -0.05 * S : 0), y = G.top + 0.3 * S + Math.sin(a) * 0.29 * S;
      g.beginPath(); g.arc(x, y, 0.05 * S, 0, 2 * PI); g.fill(); g.stroke(); }
  }
  if (st === "bun") {                                  // a bun on top (front), at the back (profile), centred (back)
    const p = view === "profile" ? [0.33 * S, G.top + 0.06 * S] : view === "tq" ? [G.cx - 0.08 * S, G.top - 0.03 * S] : [G.cx, G.top - 0.04 * S];
    g.fillStyle = c; g.strokeStyle = ink; g.lineWidth = lw;
    g.beginPath(); g.arc(p[0], p[1], 0.085 * S, 0, 2 * PI); g.fill(); g.stroke();
    g.strokeStyle = shade(c, 0.7); g.lineWidth = lw * 0.6; g.beginPath(); g.arc(p[0], p[1], 0.045 * S, 0.3, 2.6); g.stroke();
  }
  if (st === "short" || st === "parted" || st === "curly") {   // a few strand lines
    g.strokeStyle = shade(c, 0.72); g.lineWidth = lw * 0.5;
    for (const dx of view === "back" ? [-0.08, 0, 0.08] : [-0.05, 0.06]) { const x = G.cx + dx * S + (view === "profile" ? -0.08 * S : 0);
      g.beginPath(); g.moveTo(x, G.top + 0.03 * S); g.quadraticCurveTo(x + 0.03 * S, G.top + 0.07 * S, x + 0.02 * S, G.top + 0.11 * S); g.stroke(); }
  }
}

// ------------------------------------------------------------------ beards (drawn over the jaw, under the mouth line)
function drawBeard(g, G, look, view, p, ink, lw) {
  const b = look.beard || {}, st = b.style || "none", S = G.S;
  if (st === "none") return;
  const c = b.color || "#5a3a24", dk = b.dark || shade(c, 0.72), j = (p.open || 0) * 0.045 * S;
  g.lineWidth = lw * 0.8; g.strokeStyle = ink;
  const front = view !== "profile";
  const cx = view === "tq" ? G.cx + 0.035 * S : G.cx;
  if (st === "full" || st === "mutton" || st === "stubble") {
    g.save(); headPath(g, G, view, p.open); g.clip();
    g.fillStyle = st === "stubble" ? hexA(c, 0.35) : c;
    g.beginPath();
    if (front) {
      const bw = (st === "mutton" ? 0.26 : 0.24) * S, top = st === "mutton" ? 0.5 * S : 0.6 * S;
      g.moveTo(cx - bw - 0.03 * S, top); g.lineTo(cx - bw, top + 0.18 * S);
      if (st === "mutton") {                                  // two chops down the cheeks to the jaw; skin between them
        g.closePath();
        for (const sd of [-1, 1]) { g.moveTo(cx + sd * (bw + 0.04 * S), 0.5 * S); g.lineTo(cx + sd * (bw + 0.01 * S), 0.74 * S); g.quadraticCurveTo(cx + sd * 0.2 * S, 0.87 * S, cx + sd * 0.11 * S, 0.84 * S);
          g.lineTo(cx + sd * 0.13 * S, 0.77 * S); g.quadraticCurveTo(cx + sd * 0.18 * S, 0.7 * S, cx + sd * (bw - 0.07 * S), 0.5 * S); g.closePath(); }
      } else {
        g.quadraticCurveTo(cx, 0.99 * S + j, cx + bw, top + 0.18 * S);
        g.lineTo(cx + bw + 0.03 * S, top);
        g.lineTo(cx + 0.09 * S, 0.74 * S); g.quadraticCurveTo(cx, 0.76 * S, cx - 0.09 * S, 0.74 * S);
        g.closePath();
      }
    } else {
      g.moveTo(0.43 * S, 0.6 * S); g.lineTo(0.42 * S, 0.84 * S); g.quadraticCurveTo(0.62 * S, 0.99 * S + j, 0.76 * S, 0.86 * S + j);
      g.lineTo(0.72 * S, 0.8 * S); g.lineTo(0.6 * S, 0.78 * S); g.lineTo(0.5 * S, 0.62 * S); g.closePath();
    }
    g.fill(); g.restore();
    if (st === "full") {                            // the beard's own edge below the chin, so it reads against the neck
      g.fillStyle = c; g.beginPath();
      if (front) { g.moveTo(cx - 0.2 * S, 0.84 * S); g.quadraticCurveTo(cx, (st === "mutton" ? 0.9 : 1.0) * S + j, cx + 0.2 * S, 0.84 * S); }
      else { g.moveTo(0.48 * S, 0.86 * S); g.quadraticCurveTo(0.62 * S, 0.99 * S + j, 0.74 * S, 0.88 * S + j); }
      g.closePath(); g.fill();
      if (st === "full") { g.strokeStyle = ink; g.lineWidth = lw * 0.8; g.beginPath();
        if (front) { g.moveTo(cx - 0.2 * S, 0.84 * S); g.quadraticCurveTo(cx, 1.0 * S + j, cx + 0.2 * S, 0.84 * S); }      // along the fill's edge, never outside it
        else { g.moveTo(0.44 * S, 0.84 * S); g.quadraticCurveTo(0.62 * S, 0.99 * S + j, 0.745 * S, 0.87 * S + j); }
        g.stroke(); }
    }
  }
  if (st === "goatee") {
    g.fillStyle = c; g.beginPath();
    const x = front ? cx : 0.72 * S;
    g.ellipse(x, 0.875 * S + j, front ? 0.06 * S : 0.035 * S, 0.06 * S, 0, 0, 2 * PI); g.fill();
  }
  if (st === "full" || st === "moustache" || st === "mutton" || st === "goatee") {      // the moustache
    g.fillStyle = dk;
    const k = st === "moustache" ? 1.15 : 1, curve = p.curve || 0;
    if (front) for (const sd of [-1, 1]) { g.beginPath(); g.ellipse(cx + sd * S * 0.07 * (view === "tq" ? (sd > 0 ? 0.75 : 1) : 1), 0.706 * S, S * 0.078 * k, S * 0.025 * k, sd * (0.25 - 0.2 * curve), 0, 2 * PI); g.fill(); }
    else { g.beginPath(); g.ellipse(0.705 * S, 0.712 * S, S * 0.06 * k, S * 0.028 * k, 0.2, 0, 2 * PI); g.fill(); }
  }
}
const hexA = (hex, a) => { const n = parseInt(hex.slice(1), 16); return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${a})`; };

// ------------------------------------------------------------------ hats
function drawHat(g, G, look, view, ink, lw) {
  const h = look.hat || {}, st = h.style || "none", S = G.S;
  if (st === "none") return;
  const c = h.color || "#221c18", band = h.band || shade(c, 1.6), cx = view === "profile" ? 0.49 * S : view === "tq" ? G.cx + 0.015 * S : G.cx;
  g.fillStyle = c; g.strokeStyle = ink; g.lineWidth = lw;
  const brimY = G.top + 0.025 * S;          // high enough that raised brows stay readable under the brim
  const brim = (w, hh, dx = 0) => { g.beginPath(); g.ellipse(cx + dx, brimY, w, hh, 0, 0, 2 * PI); g.fill(); g.stroke(); };
  if (st === "bowler") {
    brim(0.34 * S, 0.045 * S);
    g.beginPath(); g.moveTo(cx - 0.235 * S, brimY); g.bezierCurveTo(cx - 0.235 * S, G.top - 0.27 * S, cx + 0.235 * S, G.top - 0.27 * S, cx + 0.235 * S, brimY); g.closePath(); g.fill(); g.stroke();
    g.fillStyle = band; g.fillRect(cx - 0.228 * S, brimY - 0.065 * S, 0.456 * S, 0.04 * S);
  } else if (st === "top") {
    brim(0.33 * S, 0.04 * S);
    g.beginPath(); g.moveTo(cx - 0.22 * S, brimY); g.lineTo(cx - 0.2 * S, G.top - 0.3 * S); g.quadraticCurveTo(cx, G.top - 0.33 * S, cx + 0.2 * S, G.top - 0.3 * S);
    g.lineTo(cx + 0.22 * S, brimY); g.closePath(); g.fill(); g.stroke();
    g.fillStyle = band; g.fillRect(cx - 0.215 * S, brimY - 0.08 * S, 0.43 * S, 0.05 * S);
  } else if (st === "boater") {
    g.fillStyle = h.color || "#e2c27a"; brim(0.37 * S, 0.05 * S);
    g.beginPath(); g.rect(cx - 0.22 * S, G.top - 0.11 * S, 0.44 * S, 0.17 * S); g.fill(); g.stroke();
    g.beginPath(); g.ellipse(cx, G.top - 0.11 * S, 0.22 * S, 0.035 * S, 0, 0, 2 * PI); g.fill(); g.stroke();
    g.fillStyle = band; g.fillRect(cx - 0.218 * S, G.top - 0.02 * S, 0.436 * S, 0.045 * S);
  } else if (st === "flatcap") {
    g.beginPath();
    if (view === "profile") { g.moveTo(0.26 * S, G.top + 0.09 * S); g.bezierCurveTo(0.26 * S, G.top - 0.1 * S, 0.62 * S, G.top - 0.12 * S, 0.74 * S, G.top + 0.04 * S);
      g.quadraticCurveTo(0.86 * S, G.top + 0.07 * S, 0.84 * S, G.top + 0.11 * S); g.lineTo(0.62 * S, G.top + 0.1 * S); g.closePath(); }
    else { const k = view === "back" ? 1 : 1.05, dx = view === "tq" ? 0.04 * S : 0;
      g.moveTo(cx - 0.27 * S, G.top + 0.1 * S); g.bezierCurveTo(cx - 0.29 * S, G.top - 0.12 * S, cx + 0.29 * S * k, G.top - 0.12 * S, cx + 0.27 * S, G.top + 0.1 * S);
      g.quadraticCurveTo(cx + dx, G.top + 0.06 * S, cx - 0.27 * S, G.top + 0.1 * S); }
    g.fill(); g.stroke();
    if (view !== "back") { g.fillStyle = shade(c, 0.8); g.beginPath();
      if (view === "profile") g.ellipse(0.79 * S, G.top + 0.1 * S, 0.07 * S, 0.018 * S, 0.1, 0, 2 * PI);
      else g.ellipse(cx + (view === "tq" ? 0.06 * S : 0), G.top + 0.1 * S, 0.2 * S, 0.035 * S, 0, 0, 2 * PI);
      g.fill(); g.stroke(); }
  } else if (st === "bonnet") {
    g.fillStyle = h.color || "#6a4a7a";
    g.beginPath();
    if (view === "profile") { g.moveTo(0.78 * S, G.top + 0.2 * S); g.bezierCurveTo(0.8 * S, G.top - 0.12 * S, 0.24 * S, G.top - 0.12 * S, 0.24 * S, G.top + 0.3 * S); g.lineTo(0.4 * S, G.top + 0.32 * S); g.quadraticCurveTo(0.5 * S, G.top + 0.05 * S, 0.78 * S, G.top + 0.2 * S); }
    else { g.moveTo(cx - 0.33 * S, G.top + 0.32 * S); g.bezierCurveTo(cx - 0.36 * S, G.top - 0.16 * S, cx + 0.36 * S, G.top - 0.16 * S, cx + 0.33 * S, G.top + 0.32 * S);
      if (view !== "back") { g.lineTo(cx + 0.26 * S, G.top + 0.3 * S); g.quadraticCurveTo(cx, G.top - 0.02 * S, cx - 0.26 * S, G.top + 0.3 * S); } }
    g.closePath(); g.fill(); g.stroke();
    g.strokeStyle = band; g.lineWidth = lw * 1.4;
    if (view !== "back") { g.beginPath(); g.moveTo(cx - 0.25 * S, G.top + 0.34 * S); g.quadraticCurveTo(cx - 0.24 * S, 0.9 * S, cx, 0.985 * S); g.quadraticCurveTo(cx + 0.24 * S, 0.9 * S, cx + 0.25 * S, G.top + 0.34 * S); g.stroke(); }
  }
}

// ------------------------------------------------------------------ the whole head card
// g: a 2D context of a canvas S x 1.2 S; p: face params (face.js); hv: { view, dir }; turn: -1..1
export function drawHeadCard(g, S, look, p, hv, turn = 0) {
  const G = headGeom(S, look), ink = look.ink || "#3a2418", lw = S * 0.018, view = hv.view;
  g.save();
  g.clearRect(0, 0, S, S * 1.2);
  if (hv.dir < 0 && view !== "front") { g.translate(S, 0); g.scale(-1, 1); }       // mirror for a character facing left
  const pp = hv.dir < 0 && view !== "front" ? { ...p, px: -p.px } : p;
  g.lineJoin = "round"; g.lineCap = "round";
  drawHairBack(g, G, look, view, ink, lw);
  // ears behind the head outline
  if (view === "front" || view === "back") for (const sd of [-1, 1]) ear(g, G.cx + sd * G.hw * 1.02, G.eyeY + 0.03 * S, S, look, ink, lw);
  // the head
  if (view === "tq") ear(g, G.cx - 0.215 * S, G.eyeY + 0.04 * S, S, look, ink, lw);    // behind the head, so only its rim shows
  headPath(g, G, view, pp.open); g.fillStyle = look.skin; g.fill(); g.strokeStyle = ink; g.lineWidth = lw; g.stroke();
  if (view === "profile") ear(g, G.earX, G.eyeY + 0.04 * S, S, look, ink, lw);
  if (look.lines) {                                      // age: crow's feet and forehead lines
    g.strokeStyle = shade(look.skin, 0.7); g.lineWidth = lw * 0.5;
    for (let i = 0; i < 2; i++) { const y = G.top + (0.12 + 0.035 * i) * S, x = view === "profile" ? 0.6 * S : view === "tq" ? G.cx + 0.05 * S : G.cx;
      g.beginPath(); g.moveTo(x - 0.08 * S, y); g.quadraticCurveTo(x, y - 0.012 * S, x + 0.08 * S, y); g.stroke(); }
  }
  if (view !== "back") {
    drawBeard(g, G, look, view, pp, ink, lw);
    drawFeatures(g, G, pp, look, view, turn);
    if (look.rosy) { g.fillStyle = "rgba(230,110,100,0.28)"; for (const x of view === "profile" ? [0.62] : [0.36, 0.64]) { g.beginPath(); g.ellipse((x + (view === "tq" ? 0.05 : 0)) * S, 0.67 * S, 0.045 * S, 0.025 * S, 0, 0, 2 * PI); g.fill(); } }
  } else {
    const b = look.beard || {};
    void b;                                               // the back view shows no beard
  }
  drawHairCap(g, G, look, view, ink, lw);
  drawHat(g, G, look, view, ink, lw);
  g.restore();
  return G;
}
export { clamp };
