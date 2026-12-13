// parts/body.js: body cards for any period cast: torsos with clothes (shirt, waistcoat, coat, frock coat,
// overalls, apron, dress bodice), skirts, sleeves, trousers or stockings, boots, the neck. Drawn per view in
// metres onto canvases at `ppm` pixels a metre; every card is drawn facing screen right (the caller mirrors).
// Each draw returns { cv, ax, ay } with the anchor (the pivot joint) in canvas pixels.
import { shade } from "../face.js";
import { silhouetteW } from "../rig.js";
import { PI } from "../util.js";

function canvas(w, h) {
  const cv = document.createElement("canvas"); cv.width = Math.max(4, Math.ceil(w)); cv.height = Math.max(4, Math.ceil(h)); return cv;
}
const INKW = 0.011;                                  // the ink line, metres

// a context in metres: origin at the anchor, y up
function metric(cv, ppm, ax, ay) {
  const g = cv.getContext("2d"); g.translate(ax, ay); g.scale(ppm, -ppm);
  g.lineJoin = "round"; g.lineCap = "round"; g.lineWidth = INKW; return g;
}

// ------------------------------------------------------------------ the torso
// frontW: half-width at the shoulders; the outline narrows to the waist and flares to the hem
function torsoShape(P, look, view) {
  const c = look.clothes || {}, fem = look.sex === "f";
  const top = P.torso + 0.02, hem = -(c.hem ?? (c.coat === "frock" ? 0.36 : c.coat ? 0.2 : 0.11));
  const shW = P.shW + 0.035, wW = P.waistW, hW = P.waistW * (fem ? 1.12 : 1.02) + 0.015;
  const th = view === "front" || view === "back" ? 0 : view === "tq" ? PI / 4 : PI / 2;
  const k = (w) => silhouetteW(w, P.chestD / 2, th) / (w || 1);
  return { top, hem, shW: shW * k(shW), wW: wW * k(wW), hW: hW * k(hW), neckW: 0.068 * P.body, th, fem };
}
function torsoPath(g, T, view, P) {
  const { top, hem, shW, wW, hW, neckW } = T, belly = P.build > 0.3 ? P.build * 0.05 : 0;
  g.beginPath();
  if (view === "profile") {                         // facing right: back on the left, chest and belly on the right
    const d = P.chestD / 2;
    g.moveTo(-0.02, top); g.quadraticCurveTo(-d * 0.9, top - 0.01, -d, top - 0.12);
    g.quadraticCurveTo(-d * 0.85, 0.18, -d * 0.8, 0.05); g.lineTo(-d * 0.9, hem);
    g.lineTo(d * 0.95 + belly, hem); g.quadraticCurveTo(d * 1.05 + belly * 1.4, 0.15, d * 0.95, top * 0.6);
    g.quadraticCurveTo(d * 1.1, top - 0.08, d * 0.5, top); g.closePath(); return;
  }
  const off = view === "tq" ? 0.02 : 0;
  const ya = top - 0.24, y1 = ya - (ya - hem) * 0.3, y2 = ya - (ya - hem) * 0.68, x1 = (shW - 0.015) * 0.55 + wW * 0.45;
  g.moveTo(-neckW, top);
  g.quadraticCurveTo(-shW * 0.85, top + 0.005, -shW, top - 0.07);           // the shoulder slope
  g.quadraticCurveTo(-shW * 1.02, top - 0.2, -(shW - 0.015), top - 0.24);    // the arm hole
  g.bezierCurveTo(-x1 - belly * 0.6, y1, -wW - belly, y2, -hW, hem);     // down the side to the hem
  g.lineTo(hW + off, hem);
  g.bezierCurveTo(wW + belly + off, y2, x1 + belly * 0.6 + off, y1, shW - 0.015 + off, ya);
  g.quadraticCurveTo(shW * 1.02 + off, top - 0.2, shW + off, top - 0.07);
  g.quadraticCurveTo(shW * 0.85 + off, top + 0.005, neckW + off * 0.5, top);
  g.closePath();
}
export function drawTorso(look, P, view, ppm) {
  const c = look.clothes || {}, ink = look.ink || "#3a2418", T = torsoShape(P, look, view);
  const halfW = Math.max(T.shW, T.hW, P.chestD * 0.6 + 0.05) + 0.05;
  const W = 2 * halfW * ppm, H = (T.top - T.hem + 0.06) * ppm;
  const ax = W / 2, ay = (T.top + 0.03) * ppm;
  const cv = canvas(W, H), g = metric(cv, ppm, ax, ay);
  g.strokeStyle = ink;
  const shirt = c.shirt || "#f4efe6", front = view === "front" || view === "tq", pr = view === "profile";
  const cx = view === "tq" ? 0.055 : pr ? P.chestD * 0.42 : 0;              // the centre-front line
  // the base: shirt (or the dress bodice, or the coat colour when buttoned up)
  torsoPath(g, T, view, P); g.fillStyle = c.dress || (c.coat === "buttoned" ? c.coatColor : shirt); g.fill();
  g.save(); torsoPath(g, T, view, P); g.clip();
  // a long coat hangs below the waist: there the trousers show between its fronts, not the shirt
  if (T.hem < -0.15 && !c.dress && !c.overalls) { g.fillStyle = c.trousers || "#3a4f7a"; g.fillRect(-1, T.hem - 0.05, 2, -0.075 - T.hem + 0.05); }
  const lineH = (y) => { g.beginPath(); g.moveTo(-1, y); g.lineTo(1, y); g.stroke(); };
  if (c.overalls) {                                   // overalls: the bib and straps over the shirt
    g.fillStyle = c.overalls; g.fillRect(-1, T.hem - 0.1, 2, 0.12 - T.hem + 0.1);
    if (front) { g.fillRect(cx - 0.11, 0, 0.22, T.top * 0.62); g.lineWidth = INKW * 0.7; g.strokeRect(cx - 0.11, 0, 0.22, T.top * 0.62);
      g.fillStyle = c.overalls; for (const sd of [-1, 1]) { g.beginPath(); g.moveTo(cx + sd * 0.1, T.top * 0.6); g.lineTo(cx + sd * 0.14, T.top + 0.02); g.lineTo(cx + sd * 0.19, T.top + 0.02); g.lineTo(cx + sd * 0.14, T.top * 0.6); g.fill(); }
      g.fillStyle = c.buttons || "#c9a646"; for (const sd of [-1, 1]) { g.beginPath(); g.arc(cx + sd * 0.085, T.top * 0.58, 0.014, 0, 2 * PI); g.fill(); } }
    else if (view === "back") { g.fillStyle = c.overalls; g.beginPath(); g.moveTo(-0.15, T.top + 0.02); g.lineTo(0.15, 0.1); g.lineTo(0.2, 0.1); g.lineTo(-0.1, T.top + 0.02); g.fill();
      g.beginPath(); g.moveTo(0.15, T.top + 0.02); g.lineTo(-0.15, 0.1); g.lineTo(-0.2, 0.1); g.lineTo(0.1, T.top + 0.02); g.fill(); }
    else { g.fillRect(cx - 0.06, 0, 0.12, T.top * 0.62); g.fillRect(-0.03, T.top * 0.5, 0.06, T.top * 0.5); }
  }
  if (c.vest && !c.dress) {                           // the waistcoat
    g.fillStyle = c.vest;
    if (front) { g.beginPath(); g.moveTo(-1, T.top - 0.08); g.lineTo(cx - 0.12, T.top + 0.01); g.lineTo(cx, T.top * 0.55); g.lineTo(cx + 0.12, T.top + 0.01); g.lineTo(1, T.top - 0.08);
      g.lineTo(1, -0.07); g.lineTo(-1, -0.07); g.closePath(); g.fill(); g.lineWidth = INKW * 0.7; g.stroke();
      g.fillStyle = c.buttons || "#f2c64a"; for (let i = 0; i < 3; i++) { g.beginPath(); g.arc(cx, T.top * (0.45 - 0.13 * i), 0.012, 0, 2 * PI); g.fill(); }
      if (c.chain) { g.strokeStyle = c.chain; g.lineWidth = 0.005; g.beginPath(); g.moveTo(cx, T.top * 0.32); g.quadraticCurveTo(cx + 0.06, T.top * 0.22, cx + 0.12, T.top * 0.3); g.stroke(); g.strokeStyle = ink; } }
    else if (view === "back") { g.fillStyle = shade(c.vest, 0.85); g.fillRect(-1, -0.07, 2, T.top - 0.06); }
    else { g.fillRect(-1, -0.07, 2, T.top - 0.02); g.fillStyle = c.buttons || "#f2c64a"; g.beginPath(); g.arc(cx - 0.015, T.top * 0.35, 0.012, 0, 2 * PI); g.fill(); }
  }
  if (c.apron) {                                      // a work apron from the chest to below the hem
    g.fillStyle = c.apron;
    if (front) { g.fillRect(cx - 0.15, T.hem - 0.2, 0.3, T.top * 0.55 - T.hem + 0.2); g.lineWidth = INKW * 0.7; g.strokeRect(cx - 0.15, T.hem - 0.2, 0.3, T.top * 0.55 - T.hem + 0.2);
      g.strokeStyle = shade(c.apron, 0.7); g.beginPath(); g.moveTo(cx - 0.12, 0.02); g.lineTo(cx + 0.12, 0.02); g.stroke(); g.strokeStyle = ink; }
    else if (pr) g.fillRect(cx - 0.02, T.hem - 0.2, 0.05, T.top * 0.55 - T.hem + 0.2);
  }
  if (c.coat && c.coat !== "buttoned") {              // an open coat with lapels (frock or jacket)
    const col = c.coatColor || "#2a2a33";
    g.fillStyle = col;
    if (view === "back") torsoPath(g, T, view, P), g.fill();
    else if (pr) { g.fillRect(-1, T.hem - 0.02, 1 + cx - 0.03, T.top + 0.05 - T.hem); }
    else {
      for (const sd of [-1, 1]) {
        const ex = cx + sd * (view === "tq" && sd > 0 ? 0.06 : 0.09);
        g.beginPath(); g.moveTo(cx + sd * 0.07, T.top + 0.02); g.lineTo(sd * 1, T.top); g.lineTo(sd * 1, T.hem - 0.02); g.lineTo(ex + sd * 0.02, T.hem - 0.02);
        g.lineTo(ex, 0.12); g.lineTo(cx + sd * 0.035, T.top * 0.4); g.closePath(); g.fill(); g.lineWidth = INKW * 0.7; g.stroke();
        g.fillStyle = shade(col, 0.78); g.beginPath(); g.moveTo(cx + sd * 0.07, T.top + 0.02); g.lineTo(cx + sd * 0.16, T.top - 0.03); g.lineTo(cx + sd * 0.1, T.top * 0.62); g.lineTo(cx + sd * 0.035, T.top * 0.42); g.closePath(); g.fill(); g.stroke();
        g.fillStyle = col;
      }
    }
  }
  if (c.dress && front) {                             // the bodice: buttons down the front and a waist seam
    g.fillStyle = c.buttons || "#f4efe6"; for (let i = 0; i < 4; i++) { g.beginPath(); g.arc(cx, T.top * (0.75 - 0.15 * i), 0.01, 0, 2 * PI); g.fill(); }
    g.lineWidth = INKW * 0.6; lineH(0.06);
  }
  if (c.belt && !c.overalls && !c.dress) { g.fillStyle = c.belt; g.fillRect(-1, -0.075, 2, 0.05); if (front) { g.fillStyle = "#c9a646"; g.fillRect(cx - 0.025, -0.07, 0.05, 0.04); } }
  if (c.suspenders && front) { g.strokeStyle = c.suspenders; g.lineWidth = 0.025; for (const sd of [-1, 1]) { g.beginPath(); g.moveTo(cx + sd * 0.1, -0.05); g.lineTo(cx + sd * 0.12, T.top + 0.02); g.stroke(); } g.strokeStyle = ink; }
  g.restore();
  // the collar, and a tie
  if (view !== "back") {
    g.fillStyle = c.collar || shirt; g.lineWidth = INKW * 0.8;
    for (const sd of pr ? [-1] : [-1, 1]) { const k = pr ? 0.6 : 1; g.beginPath(); g.moveTo(cx, T.top - 0.01); g.lineTo(cx + sd * 0.075 * k, T.top + 0.03); g.lineTo(cx + sd * 0.06 * k, T.top - 0.07); g.closePath(); g.fill(); g.stroke(); }
    if (c.tie && !pr) { g.fillStyle = c.tie; g.beginPath(); g.moveTo(cx - 0.02, T.top - 0.02); g.lineTo(cx + 0.02, T.top - 0.02); g.lineTo(cx + 0.03, T.top - 0.2); g.lineTo(cx, T.top - 0.24); g.lineTo(cx - 0.03, T.top - 0.2); g.closePath(); g.fill(); g.stroke(); }
    if (c.bowtie && !pr) { g.fillStyle = c.bowtie; g.beginPath(); g.moveTo(cx, T.top - 0.03); g.lineTo(cx - 0.05, T.top - 0.005); g.lineTo(cx - 0.05, T.top - 0.06); g.closePath(); g.moveTo(cx, T.top - 0.03); g.lineTo(cx + 0.05, T.top - 0.005); g.lineTo(cx + 0.05, T.top - 0.06); g.closePath(); g.fill(); g.stroke(); }
  } else { g.fillStyle = c.collar || shirt; g.fillRect(-0.07, T.top - 0.035, 0.14, 0.045); }
  torsoPath(g, T, view, P); g.strokeStyle = ink; g.lineWidth = INKW * 1.1; g.stroke();
  return { cv, ax, ay, top: T.top, hem: T.hem };
}

// ------------------------------------------------------------------ the skirt (dresses): from the waist down
export function drawSkirt(look, P, view, ppm) {
  const c = look.clothes || {}, ink = look.ink || "#3a2418";
  if (!c.skirt) return null;
  const len = P.hipJ * (c.skirtLen ?? 0.82), top = 0.06, wW = P.waistW * (view === "profile" ? 0.75 : 1) + 0.01, bW = wW + len * 0.42;
  const W = (2 * bW + 0.1) * ppm, H = (len + top + 0.05) * ppm, ax = W / 2, ay = (top + 0.02) * ppm;
  const cv = canvas(W, H), g = metric(cv, ppm, ax, ay);
  g.fillStyle = c.skirt; g.strokeStyle = ink;
  g.beginPath(); g.moveTo(-wW, top); g.quadraticCurveTo(-bW * 0.9, -len * 0.5, -bW, -len); g.quadraticCurveTo(0, -len - 0.04, bW, -len);
  g.quadraticCurveTo(bW * 0.9, -len * 0.5, wW, top); g.closePath(); g.fill(); g.stroke();
  g.strokeStyle = shade(c.skirt, 0.75); g.lineWidth = INKW * 0.6;
  for (const x of [-0.45, 0, 0.45]) { g.beginPath(); g.moveTo(x * wW, 0); g.lineTo(x * bW * 1.05, -len + 0.03); g.stroke(); }
  if (c.apron && view !== "back") { g.fillStyle = c.apron; g.fillRect(-wW * 0.7 + (view === "tq" ? 0.04 : 0), -len * 0.8, wW * 1.4, len * 0.8 + top); g.strokeStyle = ink; g.lineWidth = INKW * 0.7; g.strokeRect(-wW * 0.7 + (view === "tq" ? 0.04 : 0), -len * 0.8, wW * 1.4, len * 0.8 + top); }
  return { cv, ax, ay, len };
}

// ------------------------------------------------------------------ limbs: a rounded sleeve or leg from its joint down
// len: joint-to-joint length; ext: the overlap past each joint; returns the anchor at the upper joint
function limb(len, wTop, wBot, ext, ppm, fill, ink, extra) {
  const W = (Math.max(wTop, wBot) + 0.04) * ppm, H = (len + 2 * ext + 0.02) * ppm, ax = W / 2, ay = (ext + 0.01) * ppm;
  const cv = canvas(W, H), g = metric(cv, ppm, ax, ay);
  g.fillStyle = fill; g.strokeStyle = ink;
  g.beginPath(); g.moveTo(-wTop / 2, ext * 0.6); g.quadraticCurveTo(0, ext + 0.01, wTop / 2, ext * 0.6); g.lineTo(wBot / 2, -len - ext * 0.5);
  g.quadraticCurveTo(0, -len - ext - 0.01, -wBot / 2, -len - ext * 0.5); g.closePath(); g.fill(); g.stroke();
  if (extra) extra(g);
  return { cv, ax, ay };
}
export function drawUpper(look, P, view, ppm) {
  const c = look.clothes || {}, col = c.coat && c.coat !== "none" ? c.coatColor : c.dress || c.shirt || "#f4efe6";
  return limb(P.upper, P.limbW * 1.08, P.limbW * 0.95, 0.05 * P.body, ppm, col, look.ink || "#3a2418");
}
export function drawFore(look, P, view, ppm) {
  const c = look.clothes || {}, col = c.coat && c.coat !== "none" ? c.coatColor : c.dress || c.shirt || "#f4efe6", ink = look.ink || "#3a2418";
  const rolled = c.rolled;                                     // rolled sleeves: skin below the elbow
  return limb(P.fore, P.limbW * 0.95, P.limbW * 0.82, 0.04 * P.body, ppm, rolled ? look.skin : col, ink, (g) => {
    if (rolled) { g.fillStyle = col; g.fillRect(-P.limbW * 0.52, -0.06, P.limbW * 1.04, 0.09); g.strokeRect(-P.limbW * 0.52, -0.06, P.limbW * 1.04, 0.09); }
    else { g.fillStyle = c.cuff || shade(col, 0.88); g.fillRect(-P.limbW * 0.42, -P.fore + 0.005, P.limbW * 0.84, 0.035); }
  });
}
export function drawThigh(look, P, view, ppm) {
  const c = look.clothes || {}, col = c.skirt ? (c.stockings || "#3a3030") : c.overalls || c.trousers || "#3a4f7a";
  const w = c.skirt ? P.legW * 0.75 : P.legW;
  return limb(P.thigh, w * 1.05, w * 0.88, 0.06 * P.body, ppm, col, look.ink || "#3a2418");
}
export function drawShin(look, P, view, ppm) {
  const c = look.clothes || {}, ink = look.ink || "#3a2418";
  const col = c.skirt || c.shorts ? (c.stockings || "#3a3030") : c.overalls || c.trousers || "#3a4f7a";
  const w = c.skirt ? P.legW * 0.7 : P.legW * 0.86;
  return limb(P.shin, w, w * (c.skirt ? 0.8 : 0.95), 0.04 * P.body, ppm, col, ink, (g) => {
    if (c.trousers && !c.skirt && !c.shorts) { g.strokeStyle = shade(col, 0.8); g.lineWidth = INKW * 0.6; g.beginPath(); g.moveTo(-w * 0.45, -P.shin + 0.04); g.lineTo(w * 0.45, -P.shin + 0.04); g.stroke(); }
  });
}
// the boot: anchored at the ankle; side views point the toe to screen right
export function drawFoot(look, P, cls, ppm) {
  const c = look.clothes || {}, ink = look.ink || "#3a2418", col = c.shoes || "#3b2a20";
  const L = P.foot, h = P.ankle + 0.035, W = (L + 0.12) * ppm, H = (h + 0.06) * ppm, ax = (cls === "side" ? 0.06 : W / ppm / 2) * ppm, ay = 0.03 * ppm;
  const cv = canvas(W, H), g = metric(cv, ppm, ax, ay);
  g.fillStyle = col; g.strokeStyle = ink;
  g.beginPath();
  if (cls === "side") { g.moveTo(-0.05, 0.02); g.lineTo(-0.055, -h + 0.012); g.quadraticCurveTo(-0.05, -h - 0.004, 0, -h); g.lineTo(L * 0.82, -h);
    g.quadraticCurveTo(L * 0.97, -h + 0.005, L * 0.92, -h + 0.06); g.quadraticCurveTo(L * 0.6, -h + 0.075, 0.05, 0.0); g.closePath(); }
  else { g.ellipse(0, -h * 0.55, 0.068 * P.body, h * 0.6, 0, 0, 2 * PI); }
  g.fill(); g.stroke();
  g.fillStyle = shade(col, 0.6); if (cls === "side") g.fillRect(-0.055, -h - 0.002, L * 0.95, 0.016); else g.fillRect(-0.06, -h * 1.12, 0.12, 0.016);
  return { cv, ax, ay };
}
export function drawNeck(look, P, ppm) {
  const ink = look.ink || "#3a2418", w = 0.085 * P.body * (1 + 0.3 * P.build), len = P.neck + 0.08;
  const W = (w + 0.03) * ppm, H = (len + 0.02) * ppm, ax = W / 2, ay = (len - 0.035) * ppm;    // anchor at the collar, extends up under the jaw
  const cv = canvas(W, H), g = metric(cv, ppm, ax, ay);
  g.fillStyle = look.skin; g.fillRect(-w / 2, -0.035, w, len);
  g.fillStyle = shade(look.skin, 0.82); g.fillRect(-w / 2, len - 0.035 - 0.05, w, 0.05);
  g.strokeStyle = ink; g.lineWidth = INKW; g.beginPath(); g.moveTo(-w / 2, -0.03); g.lineTo(-w / 2, len - 0.04); g.moveTo(w / 2, -0.03); g.lineTo(w / 2, len - 0.04); g.stroke();
  return { cv, ax, ay };
}
