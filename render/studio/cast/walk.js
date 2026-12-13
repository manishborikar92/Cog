// walk.js: walks with planted feet along a blocking path. Pure: no DOM, no THREE.
//
// The feet are placed first, the body follows. Plants sit at fixed distances along the path; a planted foot is a
// fixed world point (rig.js projects it exactly onto the card, so it cannot slide on screen). The body's distance
// along the path is a monotone curve through the double-support moments (hips midway between the feet), flat at
// both ends, so a walk starts and stops with ease. Heel-off pivots on the toe, so the contact point never moves.
import { clamp, lerp, smooth, monotone, EASE, PI } from "./util.js";

// ------------------------------------------------------------------ a smooth path with arc length
function buildPath(pts) {
  // Catmull-Rom through the points, sampled densely
  const P = pts.map((p) => [p[0], p[1]]), S = [];
  const at = (i) => P[clamp(i, 0, P.length - 1)];
  for (let i = 0; i < P.length - 1; i++) {
    const p0 = at(i - 1), p1 = at(i), p2 = at(i + 1), p3 = at(i + 2);
    for (let k = 0; k < 24; k++) {
      const u = k / 24, u2 = u * u, u3 = u2 * u;
      const f = (a, b, c, d) => 0.5 * (2 * b + (-a + c) * u + (2 * a - 5 * b + 4 * c - d) * u2 + (-a + 3 * b - 3 * c + d) * u3);
      S.push([f(p0[0], p1[0], p2[0], p3[0]), f(p0[1], p1[1], p2[1], p3[1])]);
    }
  }
  S.push(P[P.length - 1]);
  const L = [0]; for (let i = 1; i < S.length; i++) L.push(L[i - 1] + Math.hypot(S[i][0] - S[i - 1][0], S[i][1] - S[i - 1][1]));
  const total = L[L.length - 1];
  const point = (s) => {
    s = clamp(s, 0, total); let i = 1; while (i < L.length - 1 && L[i] < s) i++;
    const u = (s - L[i - 1]) / ((L[i] - L[i - 1]) || 1e-9);
    return [lerp(S[i - 1][0], S[i][0], u), lerp(S[i - 1][1], S[i][1], u)];
  };
  const tangent = (s) => { const a = point(s - 0.05), b = point(s + 0.05); const l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; return [(b[0] - a[0]) / l, (b[1] - a[1]) / l]; };
  return { total, point, tangent };
}

// ------------------------------------------------------------------ plan a walk
// spec: { t0, path: [[x, z], ...], speed (m/s, 1.0-1.5), startFoot: "R" | "L", endYaw (radians, optional),
//         style: "walk" | "stroll" | "march" | "hurry" }; P: rig proportions
export function planWalk(spec, P) {
  const path = buildPath(spec.path), Lt = path.total;
  const style = { walk: [1, 1, 1], stroll: [0.85, 0.9, 0.8], march: [1.1, 1.1, 1.3], hurry: [1.3, 1.05, 1.15] }[spec.style || "walk"];
  const speed = (spec.speed ?? 1.15) * style[0];
  const dNom = P.body * (0.36 + 0.14 * speed) * style[1];
  const m = Math.max(1, Math.round(Lt / dNom)), d = Lt / m, T = d / speed;
  const first = spec.startFoot || "R", other = first === "R" ? "L" : "R";
  // plants: [{ foot, s, t }]; step k (1..m) lands at distance k*d; then the closing step brings the other foot alongside
  const plants = [], t0 = spec.t0;
  let t = t0 + 0.12 * T;                                // a weight shift before the first lift
  const land = [];
  for (let k = 1; k <= m + 1; k++) {
    const dur = k === 1 ? 1.15 * T : k === m ? 1.1 * T : k === m + 1 ? 0.8 * T : T;
    t += dur; land.push(t);
    plants.push({ k, foot: k % 2 === 1 ? first : other, s: k <= m ? k * d : Lt, t });
  }
  if (m === 1) plants[1].foot = other;
  // the body: distance along the path at each double support
  const keys = [[t0, 0], [t0 + 0.12 * T, 0.01 * d]];
  plants.forEach((p, i) => {
    const prevOther = i === 0 ? 0 : plants[i - 1].s;
    keys.push([p.t, i === plants.length - 1 ? Lt : (p.s + prevOther) / 2]);
  });
  const sAt = monotone(keys);
  const t1 = plants[plants.length - 1].t;
  // per foot: its plant timeline [{ s, tLand, tLift }]
  const feet = { R: [{ s: 0, tLand: -1e9 }], L: [{ s: 0, tLand: -1e9 }] };
  plants.forEach((p, i) => {
    const prevLand = i === 0 ? t0 + 0.12 * T : plants[i - 1].t;
    const list = feet[p.foot]; list[list.length - 1].tLift = prevLand + (i === 0 ? 0.08 * T : 0.16 * T);
    list.push({ s: p.s, tLand: p.t });
  });
  for (const f of ["R", "L"]) feet[f][feet[f].length - 1].tLift = 1e9;
  const lift = P.body * 0.075 * (spec.style === "march" ? 1.5 : 1);
  const halfW = P.hipW, toeL = P.foot * 0.72;
  const endYaw = spec.endYaw;
  const yawAt = (s) => { const tg = path.tangent(s); return Math.atan2(tg[0], tg[1]); };
  const sideVec = (s) => { const tg = path.tangent(s); return [tg[1], -tg[0]]; };   // the character's left, on the ground

  function footAt(f, tt) {
    const list = feet[f], sd = f === "L" ? 1 : -1;
    let i = 0; while (i < list.length - 1 && tt >= list[i + 1].tLand) i++;
    const cur = list[i], nxt = list[i + 1];
    const place = (s) => { const p = path.point(s), n = sideVec(s); return [p[0] + n[0] * sd * halfW, p[1] + n[1] * sd * halfW]; };
    const tg0 = path.tangent(cur.s);
    let pos, y = P.ankle, pitch = 0, contact = true, phase = "flat", contactPt;
    if (!nxt || tt < cur.tLift - 0.2 * T) {                     // flat on the ground
      pos = place(cur.s); contactPt = [pos[0], 0, pos[1]];
      // the heel settles after landing (toe down from a small toe-up)
      if (cur.tLand > -1e8 && tt < cur.tLand + 0.08 * T) pitch = -0.22 * (1 - smooth(tt, cur.tLand, cur.tLand + 0.08 * T));
    } else if (tt < cur.tLift) {                                   // heel off: pivot on the toe
      const u = smooth(tt, cur.tLift - 0.2 * T, cur.tLift); pitch = 0.5 * u; phase = "heel_off";
      const p0 = place(cur.s), toe = [p0[0] + tg0[0] * toeL, p0[1] + tg0[1] * toeL];
      pos = [toe[0] - tg0[0] * toeL * Math.cos(pitch), toe[1] - tg0[1] * toeL * Math.cos(pitch)];
      y = P.ankle + toeL * Math.sin(pitch); contactPt = [toe[0], 0, toe[1]];
    } else {                                                       // swing
      contact = false; phase = "swing";
      const u = clamp((tt - cur.tLift) / ((nxt.tLand - cur.tLift) || 1e-6), 0, 1), e = EASE.inOut(u);
      const s = lerp(cur.s, nxt.s, e); pos = place(s);
      const p0 = place(cur.s), tg = path.tangent(s);
      const toe0 = [p0[0] + tg0[0] * toeL, p0[1] + tg0[1] * toeL];
      // leaving the toe-off point smoothly, then a lifted arc
      const k = 1 - smooth(u, 0, 0.25);
      const offPos = [toe0[0] - tg0[0] * toeL * Math.cos(0.5), toe0[1] - tg0[1] * toeL * Math.cos(0.5)];
      pos = [lerp(pos[0], offPos[0], k * (1 - e)), lerp(pos[1], offPos[1], k * (1 - e))];
      const short = nxt.s - cur.s < 0.6 * d ? 0.55 : 1;
      y = P.ankle + lift * short * Math.sin(PI * u) + toeL * Math.sin(0.5) * (1 - smooth(u, 0, 0.3));
      pitch = lerp(0.5, -0.22, smooth(u, 0, 0.85));
      void tg;
    }
    return { pos: [pos[0], y, pos[1]], pitch, contact, phase, contactPt };
  }

  function at(tt) {
    const s = sAt(tt), p = path.point(s);
    let yaw = yawAt(Math.min(s, Lt - 0.02));
    if (endYaw != null) { const u = smooth(tt, t1 - 0.1, t1 + 0.35); yaw = yaw + wrap(endYaw - yaw) * u; }
    const R = footAt("R", tt), L = footAt("L", tt);
    // hip bob: lowest at double support; never higher than the legs can reach
    const prev = [...plants].reverse().find((q) => q.t <= tt), next = plants.find((q) => q.t > tt);
    const a = prev ? prev.t : t0, b = next ? next.t : a + T, u = clamp((tt - a) / ((b - a) || 1e-6), 0, 1);
    const walking = tt > t0 && tt < t1 + 0.05;
    let drop = walking ? 0.018 + 0.028 * Math.cos(PI * u) ** 2 : 0;
    for (const F of [R, L]) {                                  // reach: the hip joint must reach each ankle
      const dx = Math.hypot(F.pos[0] - p[0], F.pos[2] - p[1]) , dy = Math.sqrt(Math.max(0, (P.reach * 0.985) ** 2 - dx * dx));
      const need = P.hipJ - 0.02 * P.body - (F.pos[1] + dy);
      if (need + 0.004 > drop) drop = need + 0.004;
    }
    drop *= smooth(tt, t0, t0 + 0.2 * T) * (1 - smooth(tt, t1, t1 + 0.25)) + (walking ? 0 : 0);
    // arm swing: each arm opposes its own leg (the leg's distance ahead of the hips, in steps)
    const fw = sideVec(s), fwd = [-fw[1], fw[0]];                // forward on the ground
    const ahead = (F) => ((F.pos[0] - p[0]) * fwd[0] + (F.pos[2] - p[1]) * fwd[1]) / d;
    const amp = walking ? 1 : 0;
    return {
      pos: [p[0], 0, p[1]], yaw, s, drop,
      feet: { R: R.pos, L: L.pos }, pitch: { R: R.pitch, L: L.pitch },
      contact: { R: R.contact, L: L.contact }, phase: { R: R.phase, L: L.phase }, contactPt: { R: R.contactPt, L: L.contactPt },
      swing: { R: -clamp(ahead(R), -1, 1) * amp, L: -clamp(ahead(L), -1, 1) * amp },
      lean: walking ? 0.05 * speed * (0.5 + 0.5 * smooth(tt, t0, t0 + T)) * (1 - smooth(tt, t1 - 0.2 * T, t1 + 0.1)) : 0,
      walking, t0, t1,
    };
  }
  return { at, t0, t1, plants, length: Lt, steps: m, stepLen: d, period: T, path };
}
const wrap = (a) => { while (a > PI) a -= 2 * PI; while (a < -PI) a += 2 * PI; return a; };
export { wrap };
