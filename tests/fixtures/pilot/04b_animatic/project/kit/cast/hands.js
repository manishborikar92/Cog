// hands.js: the hand set (relaxed, open, fist with a thumb, point, grip) and the props a hand can hold.
// Shapes are keyed in time per hand (pure, loggable); drawings are Canvas 2D in metres, fingers pointing down
// from the wrist (the anchor), the thumb toward screen right (the caller mirrors for the other side).
// A grip is two cards: the palm behind the prop and the curled fingers in front of it, so the handle passes
// through the fist. Props hang from the hand anchor: "hang" props (a lantern) stay upright with a small lag,
// "fixed" props (a hammer, a cane, a paper) turn with the hand.
import { shade } from "./face.js";
import { PI, smooth, clamp } from "./util.js";

export const HAND_SHAPES = ["relaxed", "open", "fist", "point", "grip"];

// track: [[t, shape]] per hand; a shape change is instant (a cut-out swap), placed by the preset on its accent
export function handAt(track, t) {
  const out = {};
  for (const s of ["R", "L"]) {
    const ks = (track && track[s]) || [];
    let cur = "relaxed"; for (const [kt, shape] of ks) { if (t < kt) break; cur = shape; }
    out[s] = cur;
  }
  return out;
}

function canvas(w, h) { const cv = document.createElement("canvas"); cv.width = Math.ceil(w); cv.height = Math.ceil(h); return cv; }
function metric(cv, ppm, ax, ay) { const g = cv.getContext("2d"); g.translate(ax, ay); g.scale(ppm, -ppm); g.lineJoin = "round"; g.lineCap = "round"; g.lineWidth = 0.009; return g; }

// layer: "main" (every shape) or "front" (only the grip's curled fingers)
export function drawHand(shape, look, P, ppm, layer = "main") {
  const k = P.body * (look.child ? 0.9 : 1), skin = look.skin, ink = look.ink || "#3a2418", sh = shade(skin, 0.82);
  const W = 0.2 * k * ppm, H = 0.24 * k * ppm, ax = W / 2, ay = 0.04 * k * ppm;
  const cv = canvas(W, H), g = metric(cv, ppm, ax, ay);
  g.scale(k, k); g.fillStyle = skin; g.strokeStyle = ink;
  const palm = () => { g.beginPath(); g.ellipse(0, -0.05, 0.043, 0.05, 0, 0, 2 * PI); g.fill(); g.stroke(); };
  const finger = (x, len, ang, w = 0.019) => { g.save(); g.translate(x, -0.07); g.rotate(ang); g.beginPath(); g.roundRect(-w / 2, -len, w, len + 0.01, w / 2); g.fill(); g.stroke(); g.restore(); };
  const thumb = (ang, len = 0.045) => { g.save(); g.translate(0.03, -0.035); g.rotate(ang); g.beginPath(); g.roundRect(-0.011, -len, 0.022, len + 0.008, 0.011); g.fill(); g.stroke(); g.restore(); };
  if (layer === "front") {                              // the grip's fingers, curled over the handle
    g.beginPath(); g.roundRect(-0.042, -0.085, 0.08, 0.045, 0.02); g.fill(); g.stroke();
    g.strokeStyle = sh; g.lineWidth = 0.006; for (const x of [-0.02, 0, 0.02]) { g.beginPath(); g.moveTo(x, -0.082); g.lineTo(x, -0.06); g.stroke(); }
    return { cv, ax, ay, grip: [ax, ay + 0.062 * k * ppm] };
  }
  if (shape === "open") {
    thumb(-0.9, 0.05); palm();
    for (const [x, l, a] of [[-0.03, 0.05, 0.28], [-0.011, 0.058, 0.09], [0.009, 0.056, -0.06], [0.027, 0.046, -0.22]]) finger(x, l, a);
    g.fillStyle = skin; g.beginPath(); g.ellipse(0, -0.05, 0.038, 0.035, 0, 0, 2 * PI); g.fill();
  } else if (shape === "relaxed") {
    palm();
    for (const [x, l, a] of [[-0.026, 0.04, 0.12], [-0.009, 0.046, 0.04], [0.009, 0.045, -0.02], [0.025, 0.038, -0.1]]) finger(x, l, a, 0.018);
    g.fillStyle = skin; g.beginPath(); g.ellipse(0, -0.05, 0.039, 0.036, 0, 0, 2 * PI); g.fill();
    thumb(-0.35, 0.04);
  } else if (shape === "point") {
    palm(); finger(-0.012, 0.075, 0.0, 0.02);
    g.fillStyle = skin; g.beginPath(); g.ellipse(0.004, -0.075, 0.04, 0.028, 0, 0, 2 * PI); g.fill(); g.stroke();
    g.fillStyle = skin; g.beginPath(); g.ellipse(0, -0.05, 0.038, 0.035, 0, 0, 2 * PI); g.fill();
    thumb(0.5, 0.04);
  } else if (shape === "fist" || shape === "grip") {
    g.beginPath(); g.roundRect(-0.045, -0.095, 0.09, 0.09, 0.03); g.fill(); g.stroke();             // the fist, square-ish
    g.strokeStyle = sh; g.lineWidth = 0.006;
    if (shape === "fist") for (const y of [-0.06, -0.075]) { g.beginPath(); g.moveTo(-0.035, y); g.lineTo(0.02, y); g.stroke(); }
    g.strokeStyle = ink; g.lineWidth = 0.009;
    g.fillStyle = skin; g.beginPath(); g.roundRect(0.005, -0.075, 0.045, 0.022, 0.011); g.fill(); g.stroke();   // the thumb across the knuckles
  }
  return { cv, ax, ay, grip: [ax, ay + 0.062 * k * ppm] };
}

// ------------------------------------------------------------------ props
// returns { cv, ax, ay (the grip point, px), mode: "hang" | "fixed", light: [x, y] metres from the grip (a flame) }
export function drawProp(kind, ppm, opt = {}) {
  const ink = opt.ink || "#2e1f16";
  if (kind === "lantern") {
    const W = 0.26 * ppm, H = 0.46 * ppm, ax = W / 2, ay = 0.03 * ppm;
    const cv = canvas(W, H), g = metric(cv, ppm, ax, ay); g.strokeStyle = ink;
    g.lineWidth = 0.008; g.beginPath(); g.moveTo(-0.07, -0.1); g.quadraticCurveTo(0, 0.06, 0.07, -0.1); g.stroke();           // the bail handle
    g.fillStyle = "#3d3a36"; g.beginPath(); g.moveTo(-0.06, -0.1); g.lineTo(0.06, -0.1); g.lineTo(0.085, -0.15); g.lineTo(-0.085, -0.15); g.closePath(); g.fill(); g.stroke();
    g.fillStyle = opt.lit === false ? "#9fb1b8" : "#ffd98a"; g.beginPath(); g.roundRect(-0.07, -0.33, 0.14, 0.18, 0.03); g.fill(); g.stroke();   // the glass
    if (opt.lit !== false) { g.fillStyle = "#fff4cf"; g.beginPath(); g.ellipse(0, -0.25, 0.022, 0.04, 0, 0, 2 * PI); g.fill(); g.fillStyle = "#ff9a2a"; g.beginPath(); g.ellipse(0, -0.235, 0.012, 0.022, 0, 0, 2 * PI); g.fill(); }
    g.strokeStyle = "#3d3a36"; g.lineWidth = 0.01; for (const x of [-0.07, 0, 0.07]) { g.beginPath(); g.moveTo(x, -0.15); g.lineTo(x, -0.33); g.stroke(); }
    g.strokeStyle = ink; g.lineWidth = 0.008;
    g.fillStyle = "#3d3a36"; g.beginPath(); g.roundRect(-0.09, -0.37, 0.18, 0.045, 0.01); g.fill(); g.stroke();
    return { cv, ax, ay, mode: "hang", light: [0, -0.25] };
  }
  if (kind === "hammer") {
    const W = 0.2 * ppm, H = 0.42 * ppm, ax = W / 2, ay = 0.1 * ppm;          // gripped near the handle's end; the head beyond
    const cv = canvas(W, H), g = metric(cv, ppm, ax, ay); g.strokeStyle = ink;
    g.fillStyle = "#b5804a"; g.beginPath(); g.roundRect(-0.014, -0.29, 0.028, 0.37, 0.012); g.fill(); g.stroke();
    g.fillStyle = "#5c5f66"; g.beginPath(); g.roundRect(-0.075, -0.32, 0.15, 0.05, 0.01); g.fill(); g.stroke();
    g.fillStyle = "#7a7e86"; g.fillRect(0.045, -0.315, 0.025, 0.04);
    return { cv, ax, ay, mode: "fixed", head: [0, -0.3] };
  }
  if (kind === "cane") {
    const W = 0.2 * ppm, H = 1.0 * ppm, ax = 0.12 * ppm, ay = 0.06 * ppm;
    const cv = canvas(W, H), g = metric(cv, ppm, ax, ay); g.strokeStyle = ink;
    g.lineWidth = 0.026; g.strokeStyle = ink; g.beginPath(); g.moveTo(0, -0.92); g.lineTo(0, 0); g.arc(-0.045, 0, 0.045, 0, PI); g.stroke();
    g.lineWidth = 0.016; g.strokeStyle = "#4a2c1a"; g.beginPath(); g.moveTo(0, -0.92); g.lineTo(0, 0); g.arc(-0.045, 0, 0.045, 0, PI); g.stroke();
    g.fillStyle = "#d9c27a"; g.beginPath(); g.arc(0, -0.92, 0.014, 0, 2 * PI); g.fill();
    return { cv, ax, ay, mode: "fixed", tip: [0, -0.92] };
  }
  if (kind === "paper") {
    const W = 0.26 * ppm, H = 0.32 * ppm, ax = 0.04 * ppm, ay = 0.04 * ppm;
    const cv = canvas(W, H), g = metric(cv, ppm, ax, ay); g.strokeStyle = ink;
    g.fillStyle = "#efe6cf"; g.beginPath(); g.moveTo(-0.02, 0.01); g.lineTo(0.2, 0.0); g.lineTo(0.21, -0.27); g.lineTo(-0.01, -0.26); g.closePath(); g.fill(); g.stroke();
    g.strokeStyle = "#8a7a60"; g.lineWidth = 0.005; for (let i = 1; i < 7; i++) { g.beginPath(); g.moveTo(0.02, -0.035 * i); g.lineTo(0.17, -0.035 * i); g.stroke(); }
    return { cv, ax, ay, mode: "fixed" };
  }
  if (kind === "stake") {
    const W = 0.08 * ppm, H = 0.6 * ppm, ax = W / 2, ay = 0.05 * ppm;
    const cv = canvas(W, H), g = metric(cv, ppm, ax, ay); g.strokeStyle = ink;
    g.fillStyle = "#c9a26b"; g.beginPath(); g.moveTo(-0.02, 0.03); g.lineTo(0.02, 0.03); g.lineTo(0.02, -0.45); g.lineTo(0, -0.52); g.lineTo(-0.02, -0.45); g.closePath(); g.fill(); g.stroke();
    g.fillStyle = "#d8463a"; g.fillRect(-0.02, -0.02, 0.04, 0.05);
    return { cv, ax, ay, mode: "fixed" };
  }
  throw new Error("unknown prop " + kind);
}

// a hanging prop's swing: lags the hand's sideways speed (pure: the caller passes the hand x at t and t - 1/30)
export const hangAngle = (vx, t, t0 = 0) => clamp(-vx * 0.25, -0.5, 0.5) * (0.6 + 0.4 * smooth(t, t0, t0 + 0.3));
