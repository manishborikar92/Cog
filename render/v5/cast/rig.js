// rig.js: the cut-out skeleton (pipeline v5, phase 1a). Pure math: no DOM, no THREE, so Node can log it.
//
// A character is posed as a small 3D skeleton in its own space (+z forward, +y up, +x the character's LEFT),
// placed in the world (root on the ground, facing yaw), then every joint is projected onto the character's
// card: the vertical plane through the root that faces the camera. The projection is a true perspective one
// (ray from the camera through the joint, met with the card plane), so a planted foot or a held prop lands on
// the card exactly where the world point is on screen: no foot slide, no prop drift, whatever the camera does.
// The drawn view (front, three-quarter, profile, back) only changes the drawings, never the joint positions.
//
// Proportions follow the approved spec (characters doc, section 10): an adult is about 1.8 m to the crown and
// about 4.6 heads, with about 8 cm of neck, elbows, knees, the hand reaching mid-thigh, arms in front of the head.
// Every solve starts from the rest pose: nothing accumulates between frames (no +=), so a seek is exact.
import { v3, rotX, rotY, rotZ, clamp, PI } from "./util.js";

// ------------------------------------------------------------------ proportions
// spec: { height (m, to the crown, no hat), heads, build (-1 thin .. 0 average .. 1 heavy), legs (leg length
//         as a share of height), shoulders (half-width, m, at 1.8 m), hips, waist, stoop (0..1, the elderly), child }
export function proportions(spec = {}) {
  const H = spec.height ?? 1.8, heads = spec.heads ?? 4.6, build = spec.build ?? 0;
  const head = H / heads;
  const body = (H - head) / (1.8 - 1.8 / 4.6);          // scale of everything below the chin, against the adult spec
  const legs = spec.legs ?? 0.467;
  const hipJ = H * legs;                                  // the hip joints (top of the thighs)
  const neck = spec.neck ?? 0.2 * head;                   // about 8 cm on the adult
  const chin = H - head;
  const neckBase = chin - neck * 0.95;                    // the collar
  const ankle = 0.07 * body;
  const knee = ankle + (hipJ - ankle) * 0.49;
  const P = {
    H, heads, head, body, build,
    headW: head * (spec.headW ?? 0.8),
    hipJ, pelvisY: hipJ + 0.02 * body,                    // the spine starts at the pelvis, just above the hip joints
    neckBase, chin, neck,
    torso: neckBase - (hipJ + 0.02 * body),
    shoulderY: neckBase - 0.035 * body,                   // the shoulder joints, a little under the collar
    shW: (spec.shoulders ?? 0.2) * body * (1 + 0.12 * build),
    waistW: (spec.waist ?? 0.16) * body * (1 + 0.45 * build),
    hipW: (spec.hips ?? 0.09) * body * (1 + 0.25 * build),
    chestD: 0.24 * body * (1 + 0.35 * build),             // chest depth, the profile width
    upper: (spec.upper ?? 0.3) * body, fore: (spec.fore ?? 0.26) * body, hand: 0.11 * body,
    thigh: hipJ - knee, shin: knee - ankle, ankle, foot: 0.24 * body,
    limbW: 0.13 * body * (1 + 0.3 * build), legW: 0.16 * body * (1 + 0.35 * build),
    stoop: spec.stoop ?? 0,
  };
  P.reach = P.thigh + P.shin;
  return P;
}

// ------------------------------------------------------------------ the rest pose and the channels
// All channels are numbers or [a, b] pairs, so poses blend by plain interpolation (acting/perform.js).
export const REST = {
  rootY: 0, sq: 1,                       // hop height (m); squash (<1) and stretch (>1), volume kept
  drop: 0, sway: 0, push: 0,             // pelvis lowered (crouch, sit), shifted sideways (+left), forward
  lean: 0, tilt: 0, twist: 0, breath: 0, // spine: forward lean, sideways tilt (+ toward the left), twist; chest breath 0..1
  shrug: 0,                              // shoulders raised 0..1 (the head sinks a little)
  nod: 0, htilt: 0, hturn: 0,            // head: chin down (+), roll (+ toward the left), turn (+ toward the left)
  aR: [0.1, 0.02], fR: [0.06, 0.12],     // arms: [abduction (+ outward), flexion (+ forward)] of the upper arm and
  aL: [0.1, 0.02], fL: [0.06, 0.12],     //   the forearm, absolute in the chest frame (radians)
  wR: 0, wL: 0,                          // wrist bend (radians, in the card plane)
  footR: [0, 0, 0], footL: [0, 0, 0],    // foot offsets from the stance spot (m): sideways (+left), lift, forward
  stance: 1,                             // stance width multiplier
};

const side = (s) => (s === "L" ? 1 : -1);
// a unit direction from [abduction, flexion] for one arm side, in the chest frame
export function armDir(ang, sd) {
  const [abd, fwd] = ang, c = Math.cos(fwd);
  return [sd * Math.sin(abd) * c, -Math.cos(abd) * c, Math.sin(fwd)];
}
export function dirAngles(d, sd) {                     // the inverse of armDir
  const n = v3.norm(d), fwd = Math.asin(clamp(n[2], -1, 1));
  return [Math.atan2(sd * n[0], -n[1]), fwd];
}

// two-bone IK in 3D: from joint A to target T with bone lengths l1, l2, bending toward pole (a direction)
export function twoBone(A, T, l1, l2, pole) {
  let d = v3.sub(T, A), dist = v3.len(d);
  const maxR = (l1 + l2) * 0.9995, minR = Math.abs(l1 - l2) + 1e-4;
  const short = Math.max(0, dist - maxR);                  // > 0: the target is out of reach (logged as a rig fault)
  const r = clamp(dist, minR, maxR);
  const u = dist > 1e-6 ? v3.mul(d, 1 / dist) : [0, -1, 0];
  const a = (l1 * l1 - l2 * l2 + r * r) / (2 * r), h = Math.sqrt(Math.max(0, l1 * l1 - a * a));
  let p = v3.sub(pole, v3.mul(u, v3.dot(pole, u)));          // the pole, made perpendicular to the bone line
  if (v3.len(p) < 1e-6) p = Math.abs(u[2]) < 0.9 ? v3.cross(u, [0, 0, 1]) : v3.cross(u, [1, 0, 0]);
  p = v3.norm(p);
  const B = v3.add(A, v3.add(v3.mul(u, a), v3.mul(p, h)));
  const C = v3.add(A, v3.mul(u, r));
  return { B, C, short };
}

// ------------------------------------------------------------------ landmarks (chest frame, origin at the pelvis)
// Presets name hand targets by landmark so one preset fits a child, a heavy man and a tall woman.
export function landmark(P, name, sd = 1) {
  const up = (y) => y - P.pelvisY, s = P.body;
  const L = {
    hip: [sd * (P.waistW + 0.02 * s), up(P.hipJ + 0.05 * s), 0.02 * s],
    belly: [sd * 0.05 * s, up(P.hipJ + 0.16 * s), 0.16 * s],
    chest: [sd * 0.06 * s, up(P.shoulderY - 0.12 * s), 0.15 * s],
    heart: [-0.04 * s, up(P.shoulderY - 0.1 * s), 0.13 * s],
    chin: [sd * 0.02 * s, up(P.chin + 0.03 * P.head), 0.12 * s],
    mouth: [sd * 0.01 * s, up(P.chin + 0.25 * P.head), 0.13 * s],
    temple: [sd * 0.5 * P.headW, up(P.chin + 0.7 * P.head), 0.05 * s],
    forehead: [sd * 0.03 * s, up(P.chin + 0.8 * P.head), 0.12 * s],
    crown: [sd * 0.05 * s, up(P.H + 0.02), 0.03 * s],
    nape: [sd * 0.08 * s, up(P.chin + 0.45 * P.head), -0.07 * s],
    above: [sd * 0.22 * s, up(P.H + 0.32 * s), 0.08 * s],
    side: [sd * 0.62 * s, up(P.shoulderY - 0.05 * s), 0.08 * s],
    front: [sd * 0.1 * s, up(P.shoulderY - 0.15 * s), 0.55 * s],
    low: [sd * 0.2 * s, up(P.hipJ - 0.1 * s), 0.3 * s],
    ground: [sd * 0.18 * s, up(0.14 * s), 0.34 * s],
    pocket: [sd * (P.waistW + 0.01 * s), up(P.hipJ - 0.02 * s), 0.0],
    back: [sd * 0.06 * s, up(P.hipJ + 0.12 * s), -0.15 * s],
  };
  return L[name] || L.hip;
}
export const shoulderPos = (P, sd) => [sd * P.shW, P.shoulderY - P.pelvisY, 0];

// an arm reaching a hand target (chest frame) -> the [abduction, flexion] pairs for the channels
// spec: { at: landmark, off: [x, y, z], pole: [x, y, z] } (pole in the chest frame; default: out, back and down)
export function armReach(P, s, spec) {
  const sd = side(s), base = landmark(P, spec.at || "hip", sd), o = spec.off || [0, 0, 0];
  const T = spec.abs ? [sd * spec.abs[0], spec.abs[1], spec.abs[2]] : [base[0] + sd * o[0] * P.body, base[1] + o[1] * P.body, base[2] + o[2] * P.body];
  const pole = spec.pole ? [sd * spec.pole[0], spec.pole[1], spec.pole[2]] : [sd * 1, -0.35, -0.55];
  const Sh = shoulderPos(P, sd), { B, C } = twoBone(Sh, T, P.upper, P.fore, pole);
  return { a: dirAngles(v3.sub(B, Sh), sd), f: dirAngles(v3.sub(C, B), sd) };
}
// an arm pointing along a direction (chest frame), slightly bent
export function armPoint(dir, sd, bend = 0.08) {
  const a = dirAngles(dir, sd); return { a: [a[0] - bend * 0.5, a[1]], f: [a[0] + bend * 0.5, a[1]] };
}

// ------------------------------------------------------------------ solve: pose -> joints in world space
// place: { pos: [x, y, z] (root on the ground), yaw (facing (sin yaw, 0, cos yaw)),
//          feet: { R: [x, y, z], L: [x, y, z] } optional world ankle targets (walks), contact flags pass through }
export function solve(P, pose, place) {
  const q = { ...REST, ...pose };
  const sq = q.sq, sx = 1 / Math.sqrt(sq);
  const yaw = place.yaw || 0, pos = place.pos || [0, 0, 0];
  // character space -> world
  const toWorld = (p) => { const r = rotY([p[0] * sx, p[1] * sq, p[2] * sx], yaw); return [r[0] + pos[0], r[1] + pos[1], r[2] + pos[2]]; };
  const toChar = (w) => { const r = rotY([w[0] - pos[0], w[1] - pos[1], w[2] - pos[2]], -yaw); return [r[0] / sx, r[1] / sq, r[2] / sx]; };

  const J = {}, faults = [];
  const pelvis = [q.sway, P.pelvisY + q.rootY - q.drop, q.push];
  const lean = q.lean + 0.18 * P.stoop;
  const Rc = (v) => rotY(rotZ(rotX(v, lean), -q.tilt), q.twist);                 // chest frame -> character space
  const C = (v) => v3.add(pelvis, Rc(v));
  J.pelvis = pelvis;
  J.neckBase = C([0, P.torso * (1 + 0.012 * q.breath), 0]);
  // neck and head: the neck bends half the nod, the head the rest; the stoop pushes the head forward
  const Rn = (v) => Rc(rotY(rotZ(rotX(v, q.nod * 0.45 + 0.25 * P.stoop), -q.htilt * 0.4), q.hturn * 0.3));
  const Rh = (v) => Rc(rotY(rotZ(rotX(v, q.nod), -q.htilt), q.hturn * 0.3));
  J.headBase = v3.add(J.neckBase, Rn([0, P.neck * (1 - 0.45 * q.shrug), 0]));
  J.headTop = v3.add(J.headBase, Rh([0, P.head, 0]));
  J.headFwd = Rh([0, 0, 1]);
  // arms
  for (const s of ["R", "L"]) {
    const sd = side(s), Sh = C([sd * P.shW, P.shoulderY - P.pelvisY + 0.012 * q.breath + 0.05 * P.body * q.shrug, 0]);
    const ua = Rc(armDir(q["a" + s], sd)), fa = Rc(armDir(q["f" + s], sd));
    J["sh" + s] = Sh; J["el" + s] = v3.add(Sh, v3.mul(ua, P.upper));
    J["wr" + s] = v3.add(J["el" + s], v3.mul(fa, P.fore));
    J["tip" + s] = v3.add(J["wr" + s], v3.mul(fa, P.hand));
  }
  // legs: two-bone IK from each hip to its ankle target, knees bending forward and a little out
  for (const s of ["R", "L"]) {
    const sd = side(s), hip = v3.add(pelvis, [sd * P.hipW * (1 + 0.15 * P.build), -0.02 * P.body, 0]);
    let T;
    if (place.feet && place.feet[s]) T = toChar(place.feet[s]);
    else { const f = q["foot" + s]; T = [sd * P.hipW * q.stance + f[0], P.ankle + f[1], f[2]]; }
    const { B, C: A, short } = twoBone(hip, T, P.thigh, P.shin, [sd * 0.18, 0, 1]);
    if (short > 0.01) faults.push({ kind: "foot_unreached", side: s, by: +short.toFixed(3) });
    J["hip" + s] = hip; J["kn" + s] = B; J["an" + s] = A;
    J["toe" + s] = v3.add(A, [0, -P.ankle * 0.6, P.foot * 0.75]);
  }
  const W = {};
  for (const k in J) W[k] = k === "headFwd" ? rotY(J[k], yaw) : toWorld(J[k]);
  W.root = [...pos]; W.yaw = yaw;
  return { P, pose: q, J, W, faults };
}

// ------------------------------------------------------------------ projection onto the card
// cam: [x, y, z]. Returns the card frame and every joint in card coordinates (x right, y up, metres from the root),
// with its depth toward the camera (for drawing order) and the camera's angle to the character's facing.
export function cardFrame(root, cam) {
  let n = [cam[0] - root[0], 0, cam[2] - root[2]]; const l = Math.hypot(n[0], n[2]) || 1; n = [n[0] / l, 0, n[2] / l];
  const ex = [n[2], 0, -n[0]];
  return { n, ex, yaw: Math.atan2(n[0], n[2]) };
}
export function project(sol, cam) {
  const R = sol.W.root, F = cardFrame(R, cam), out = {};
  const den0 = v3.dot(v3.sub(R, cam), F.n);
  for (const k in sol.W) {
    if (k === "root" || k === "yaw" || k === "headFwd") continue;
    const Jw = sol.W[k], d = v3.sub(Jw, cam), den = v3.dot(d, F.n);
    const t = Math.abs(den) > 1e-6 ? den0 / den : 1;
    const Q = v3.add(cam, v3.mul(d, t));
    out[k] = { x: v3.dot(v3.sub(Q, R), F.ex), y: Q[1] - R[1], depth: v3.dot(v3.sub(Jw, R), F.n) };
  }
  // the camera's angle to the facing direction: 0 front, +90 the character faces screen right, 180 back
  const f = [Math.sin(sol.W.yaw), 0, Math.cos(sol.W.yaw)];
  const theta = Math.atan2(v3.dot(f, F.ex), v3.dot(f, F.n));
  const hf = sol.W.headFwd, hTheta = Math.atan2(v3.dot(hf, F.ex), v3.dot(hf, F.n));
  return { frame: F, joints: out, theta, headTheta: hTheta };
}

// silhouette width of an elliptical body part seen at angle theta (front width w, depth d)
export const silhouetteW = (w, d, theta) => Math.sqrt((w * Math.cos(theta)) ** 2 + (d * Math.sin(theta)) ** 2);

// ------------------------------------------------------------------ the rig's own checks (part of the acting log)
// bone lengths in 3D never change (cards are rigid); a change means a broken rig
export function boneCheck(sol) {
  const { P, J } = sol, bad = [];
  const L = (a, b) => v3.len(v3.sub(J[a], J[b]));
  const want = [["shR", "elR", P.upper], ["elR", "wrR", P.fore], ["shL", "elL", P.upper], ["elL", "wrL", P.fore],
    ["hipR", "knR", P.thigh], ["knR", "anR", P.shin], ["hipL", "knL", P.thigh], ["knL", "anL", P.shin]];
  for (const [a, b, l] of want) { const e = Math.abs(L(a, b) - l); if (e > 0.005) bad.push({ kind: "bone_length", bone: a + "-" + b, err: +e.toFixed(4) }); }
  return bad;
}
export { PI };
