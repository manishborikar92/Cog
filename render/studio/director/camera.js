// camera.js: one smooth camera path per scene, and the transitions between scenes. Pure (Node imports it too).
//
// A scene's camera is a list of keys (scene_plan.json): a key with "hold" lands at t and holds with a slow creep;
// a "pass" key is flown through. Every segment is a quintic Hermite whose end velocities match the creep or the
// flow, so position, velocity and acceleration are continuous inside a scene (no cut inside a scene).
// The creep: the key's own drift (or a dolly in of 3% of the distance a second) and its own pan (look_end),
// topped up to a sideways pan of at least 6% of the frame width a second, because the motion gate measures about
// half the nominal pan on flat-shaded sets. "exact": true turns the top-up off (the loop seam).
import { clamp, lerp, smooth } from "../cast/util.js";

const PI = Math.PI;
const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const mul = (a, k) => [a[0] * k, a[1] * k, a[2] * k];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const len = (a) => Math.hypot(a[0], a[1], a[2]);
const norm = (a) => mul(a, 1 / (len(a) || 1e-9));
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
export const V3 = { add, sub, mul, dot, len, norm, cross };

// depth of field aperture by framing size (close framings blur the background more)
const apFor = (size) => ({ ECU: 0.003, CU: 0.003, MCU: 0.003, MS: 0.002 }[size] ?? 0.0012);
export const ASPECT = 9 / 16;
export const CREEP = 0.06;          // nominal sideways creep, frame widths a second

function buildPath(sc) {
  const nodes = [];
  sc.camera.forEach((k, i) => {
    const pos = [...k.pos], ap = apFor(k.size);
    let look = [...k.look];
    if (k.pass || !k.hold) { nodes.push({ t: k.t, pos, look, fov: k.fov, ap, key: k }); return; }
    const fwd0 = sub(look, pos), dist = len(fwd0), fwd = norm(fwd0);
    const right = norm(cross(fwd, [0, 1, 0]));
    const fw = 2 * dist * Math.tan((k.fov * PI) / 360) * ASPECT;           // frame width at the subject
    const side = k.creep_side ?? (i % 2 ? 1 : -1);
    let pan = k.look_end ? sub(k.look_end, look) : [0, 0, 0];
    if (!k.exact) {
      const need = CREEP * fw * k.hold, have = Math.abs(dot(pan, right));
      if (have < need) {
        const extra = mul(right, (Math.sign(dot(pan, right)) || side) * (need - have));
        look = sub(look, mul(extra, 0.5)); pan = add(pan, extra);              // centred on the composed framing
      }
    }
    const drift = k.drift ? [...k.drift] : mul(fwd, 0.03 * dist * k.hold);
    const v = { pos: mul(drift, 1 / k.hold), look: mul(pan, 1 / k.hold), fov: 0 };
    nodes.push({ t: k.t, pos, look, fov: k.fov, ap, v, key: k });
    nodes.push({ t: k.t + k.hold, pos: add(pos, drift), look: add(look, pan), fov: k.fov, ap, v, holdEnd: true, key: k });
  });
  // velocities at pass nodes: centred differences; at the scene's ends, one-sided
  nodes.forEach((n, i) => {
    if (n.v) return;
    const a = nodes[Math.max(0, i - 1)], b = nodes[Math.min(nodes.length - 1, i + 1)], dt = Math.max(1e-3, b.t - a.t);
    n.v = { pos: mul(sub(b.pos, a.pos), 1 / dt), look: mul(sub(b.look, a.look), 1 / dt), fov: (b.fov - a.fov) / dt };
  });
  return nodes;
}

// quintic Hermite with zero end accelerations: C2 at every join
function herm(p0, m0, p1, m1, dt, s) {
  const s3 = s * s * s, s4 = s3 * s, s5 = s4 * s;
  return p0 * (1 - 10 * s3 + 15 * s4 - 6 * s5) + m0 * dt * (s - 6 * s3 + 8 * s4 - 3 * s5)
       + m1 * dt * (-4 * s3 + 7 * s4 - 3 * s5) + p1 * (10 * s3 - 15 * s4 + 6 * s5);
}
const hermV = (a, ma, b, mb, dt, s) => [0, 1, 2].map((j) => herm(a[j], ma[j], b[j], mb[j], dt, s));

function pathAt(nodes, t) {
  if (t <= nodes[0].t) return { pos: nodes[0].pos, look: nodes[0].look, fov: nodes[0].fov, ap: nodes[0].ap };
  for (let i = 0; i < nodes.length - 1; i++) {
    const a = nodes[i], b = nodes[i + 1];
    if (t > b.t) continue;
    const dt = Math.max(1e-3, b.t - a.t), s = (t - a.t) / dt;
    if (a.v === b.v) return { pos: lerp3(a.pos, b.pos, s), look: lerp3(a.look, b.look, s), fov: a.fov, ap: a.ap, hold: a.key };   // the creep
    return { pos: hermV(a.pos, a.v.pos, b.pos, b.v.pos, dt, s), look: hermV(a.look, a.v.look, b.look, b.v.look, dt, s),
      fov: herm(a.fov, a.v.fov, b.fov, b.v.fov, dt, s), ap: lerp(a.ap, b.ap, smooth(s, 0, 1)) };
  }
  // past the last node: keep creeping at the last velocity (a dissolve's outgoing shot keeps moving)
  const z = nodes[nodes.length - 1], d = t - z.t;
  return { pos: add(z.pos, mul(z.v.pos, d)), look: add(z.look, mul(z.v.look, d)), fov: z.fov, ap: z.ap };
}
const lerp3 = (a, b, u) => [lerp(a[0], b[0], u), lerp(a[1], b[1], u), lerp(a[2], b[2], u)];

// transition windows (seconds) around each scene's start, by type
export const TRANSITION = {
  dissolve: { before: 0.117, after: 0.117 },           // 7 frames at 30 fps, centred on the cut
  wipe: { before: 0.2, after: 0.2 },                   // a foreground object crosses the lens; the cut hides behind it
  push_through: { before: 0.034, after: 0.034 },       // 2 frames of the surface's texture
};

export function makeCamera(plan) {
  const paths = plan.scenes.map((sc) => ({ sc, nodes: buildPath(sc) }));
  if (plan.loop) {                                       // the loop seam: frame 0 leaves at the speed the last frame arrives
    const f = paths[0].nodes[0], L = paths[paths.length - 1].nodes, z = L[L.length - 1];
    if (f.key.pass && z.v) f.v = { pos: [...z.v.pos], look: [...z.v.look], fov: 0 };
  }
  const sceneIndex = (t) => { const i = paths.findIndex((p) => t >= p.sc.t0 && t < p.sc.t1); return i < 0 ? paths.length - 1 : i; };
  // plan.kicks: [{ t, amp }]: an impact shakes the camera (pos and look move together, vertically), a damped
  // 9 Hz wobble of amp metres that dies out in 0.4 s. Deterministic, so the probe and the page agree.
  const kicks = plan.kicks || [];
  const kickAt = (t) => kicks.reduce((y, k) => { const d = t - k.t; return d < 0 || d > 0.4 ? y : y + k.amp * Math.exp(-d / 0.1) * Math.cos(2 * Math.PI * 9 * d); }, 0);
  function shotAt(i, t) {
    const p = paths[i], s = pathAt(p.nodes, t), dy = kickAt(t);
    if (dy) { s.pos = [s.pos[0], s.pos[1] + dy, s.pos[2]]; s.look = [s.look[0], s.look[1] + dy, s.look[2]]; }
    return { ...s, scene: p.sc.id, sceneIdx: i };
  }
  // the camera at t, plus the transition in force (if any): { ...shot, tr: { type, u, other } }
  function camAt(t) {
    const i = sceneIndex(t), shot = shotAt(i, t);
    // a transition into scene i (just after its start) or into scene i + 1 (just before it)
    for (const j of [i, i + 1]) {
      if (j <= 0 || j >= paths.length) continue;
      const sc = paths[j].sc, type = sc.transition_in.type, w = TRANSITION[type];
      if (!w) continue;
      const a = sc.t0 - (sc.transition_in.before ?? w.before), b = sc.t0 + (sc.transition_in.after ?? w.after);
      if (t >= a && t < b) {
        const from = shotAt(j - 1, t), to = shotAt(j, Math.max(t, sc.t0));
        return { ...shot, tr: { type, u: clamp((t - a) / (b - a), 0, 1), from, to, spec: sc.transition_in, cut: sc.t0 } };
      }
    }
    return shot;
  }
  return { camAt, paths, sceneIndex };
}

// pinhole projection of a world point through a camera state: frame fractions (0,0 top left) or null when behind
export function projectPoint(cam, p, aspect = ASPECT) {
  const f = norm(sub(cam.look, cam.pos)), r = norm(cross(f, [0, 1, 0])), u = cross(r, f), d = sub(p, cam.pos), z = dot(d, f);
  if (z <= 1e-6) return null;
  const tn = Math.tan((cam.fov * PI) / 360);
  return [0.5 + dot(d, r) / z / (tn * aspect) / 2, 0.5 - dot(d, u) / z / tn / 2, z];
}
