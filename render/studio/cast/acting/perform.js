// acting/perform.js: a character's performance at time t. Pure: no DOM, no THREE (Node writes the acting log).
//
// A performance is data: where the character stands, walks and turns, the acting clips (presets from
// presets.js, each with anticipation, accent and settle), the face track (expressions, gaze, lines) and props.
// Every channel is evaluated fresh from the rest pose each frame (nothing accumulates), in this order:
//   rest -> clips in start order (each channel eases from the incoming value to the clip's keys) ->
//   oscillators -> the walk (legs, bob, lean, arm swing on free arms) -> the living hold (breath, weight
//   shift, head drift, so a held pose keeps moving).
import { REST, proportions, solve, project, armReach, armPoint, boneCheck } from "../rig.js";
import { faceAt } from "../face.js";
import { handAt, hangAngle } from "../hands.js";
import { planWalk, wrap } from "../walk.js";
import { chooseView, faceTurn } from "../views.js";
import { PRESETS } from "./presets.js";
import { EASE, clamp, lerp, smooth, wobble, hashStr, rotY, v3, PI } from "../util.js";

const PAIRS = new Set(["aR", "fR", "aL", "fL", "footR", "footL"]);
const ARM = { R: ["aR", "fR", "wR"], L: ["aL", "fL", "wL"] };

// turn the arm specs of a key ({ R: { at | dir | a, f }, L: ... }) into channels
function resolveKey(ch, P) {
  const o = {};
  for (const k in ch) {
    const v = ch[k];
    if (k === "R" || k === "L") {
      const sd = k === "L" ? 1 : -1;
      if (v === "rest") { o["a" + k] = [...REST["a" + k]]; o["f" + k] = [...REST["f" + k]]; continue; }
      let r = v;
      if (v.at || v.abs) r = armReach(P, k, v);
      else if (v.dir) r = armPoint(v.dir, sd, v.bend ?? 0.08);
      o["a" + k] = [...r.a]; o["f" + k] = [...r.f];
      if (v.w != null) o["w" + k] = v.w;
    } else o[k] = Array.isArray(v) ? [...v] : v;
  }
  return o;
}

function instantiate(c, P, idx) {
  const make = PRESETS[c.preset];
  if (!make) throw new Error("no acting preset " + c.preset);
  const sp = make(c.opts || {}, P);
  const t0 = c.t, scale = c.opts && c.opts.speed ? 1 / c.opts.speed : 1;
  // per-channel tracks: [[t, value, ease]]
  const tracks = {};
  for (const [kt, ch, ease] of sp.keys) {
    const r = resolveKey(ch, P);
    for (const k in r) (tracks[k] = tracks[k] || []).push([t0 + kt * scale, r[k], ease || "inOut"]);
  }
  const dur = sp.dur * scale, end = t0 + dur;
  const hands = {};
  for (const s of ["R", "L"]) if (sp.hands && sp.hands[s]) hands[s] = sp.hands[s].map(([kt, sh]) => [t0 + kt * scale, sh]);
  const expr = (sp.expr || []).map(([kt, n, b, o]) => [t0 + kt * scale, n, b ?? 0.2, o || {}]);
  const gaze = (sp.gaze || []).map(([kt, ...r]) => [t0 + kt * scale, ...r]);
  const osc = (sp.osc || []).map((o) => ({ ...o, t0: t0 + o.t0 * scale, t1: t0 + o.t1 * scale }));
  const phases = {}; for (const k in sp.phases || {}) phases[k] = sp.phases[k].map((x) => t0 + x * scale);
  const hold = c.opts && c.opts.hold != null ? c.opts.hold : !!sp.hold;
  const until = c.opts && c.opts.until != null ? c.opts.until : Infinity;
  return { name: c.preset, idx, t0, end, tracks, hands, expr, gaze, osc, phases, hold, until, release: sp.release ?? 0.35,
    root: sp.root, opts: c.opts || {} };
}

// the value of one channel track at t, easing in from the incoming value before its first key
function trackAt(tr, t, incoming, clipT0) {
  const lerpV = (a, b, u) => (Array.isArray(a) ? a.map((x, i) => lerp(x, b[i], u)) : lerp(a, b, u));
  if (t < tr[0][0]) {
    const u = EASE[tr[0][2]]((t - clipT0) / ((tr[0][0] - clipT0) || 1e-6));
    return lerpV(incoming, tr[0][1], clamp(u, -0.5, 1.5));
  }
  for (let i = 0; i < tr.length - 1; i++) {
    if (t < tr[i + 1][0]) { const u = EASE[tr[i + 1][2]]((t - tr[i][0]) / ((tr[i + 1][0] - tr[i][0]) || 1e-6)); return lerpV(tr[i][1], tr[i + 1][1], u); }
  }
  return tr[tr.length - 1][1];
}

export function makeActor(cast, perf = {}) {
  const P = proportions(cast.body || {});
  const seed = hashStr(cast.id || "x") % 1000;
  const walks = (perf.walks || []).map((w) => planWalk(w, P)).sort((a, b) => a.t0 - b.t0);
  const clips = (perf.clips || []).map((c, i) => instantiate(c, P, i)).sort((a, b) => a.t0 - b.t0 || a.idx - b.idx);
  // a held pose lasts until the next clip begins, unless it is asked to keep (a lantern held up through a look-around)
  clips.forEach((c, i) => { if (c.hold && c.until === Infinity && !c.opts.keep && clips[i + 1]) c.until = Math.max(c.end, clips[i + 1].t0); });
  const turns = (perf.turns || []).slice().sort((a, b) => a.t - b.t);
  const expr = [...(perf.expr || []).map(([t, n, b, o]) => [t, n, b ?? 0.25, o || {}]), ...clips.flatMap((c) => (c.opts.face === false ? [] : c.expr))].sort((a, b) => a[0] - b[0]);
  const gaze = [...(perf.gaze || []), ...clips.flatMap((c) => c.gaze)].sort((a, b) => a[0] - b[0]);
  const faceTrack = { expr, gaze, blinks: perf.blinks || [], lines: perf.lines || [], seed: seed + 11, noAutoBlink: perf.noAutoBlink };
  const home = perf.place || { pos: [0, 0, 0], yaw: 0 };
  const places = (perf.places || []).slice().sort((a, b) => a.t - b.t);
  const energy = perf.energy ?? 1;

  // ---------------------------------------------------------------- where the root and the feet are
  function placeAt(t) {
    let pos = home.pos, yaw = home.yaw ?? 0, feet = null, contact = { R: true, L: true }, pitch = { R: 0, L: 0 }, wk = null, phase = { R: "flat", L: "flat" };
    let contactPt = null;
    let active = [...walks].reverse().find((w) => t >= w.t0) || null;
    // a later placement (an entrance standing, after an exit) supersedes an earlier walk
    const placed = [...places].reverse().find((p) => t >= p.t) || null;
    if (placed && (!active || placed.t >= active.t0)) { active = null; pos = placed.pos; yaw = placed.yaw ?? 0; }
    const anchorT = Math.max(active ? active.t0 : -Infinity, placed && !active ? placed.t : -Infinity);
    if (active) {
      wk = active.at(t); pos = wk.pos; yaw = wk.yaw; feet = { R: wk.feet.R, L: wk.feet.L }; contact = { ...wk.contact }; pitch = { ...wk.pitch };
      phase = { ...wk.phase }; contactPt = { ...wk.contactPt };
    } else if (walks.length && !perf.place && !placed) { const w0 = walks[0].at(walks[0].t0); pos = w0.pos; yaw = w0.yaw; }
    const stance = (y, s) => { const sd = s === "L" ? 1 : -1, o = rotY([sd * P.hipW, 0, 0.0], y); return [pos[0] + o[0], P.ankle, pos[2] + o[2]]; };
    if (!feet) feet = { R: stance(yaw, "R"), L: stance(yaw, "L") };
    // turns on the spot: the root turns; the right foot steps in the first half, the left in the second.
    // A walk that starts after a turn supersedes it (the walk sets its own facing).
    for (const tn of turns) {
      if (t < tn.t) break;
      if (anchorT > tn.t) continue;
      const d = tn.dur ?? 0.5, y0 = yaw, y1 = tn.yaw, u = smooth(t, tn.t, tn.t + d);
      yaw = y0 + wrap(y1 - y0) * u;
      for (const [s, a, b] of [["R", tn.t, tn.t + d * 0.55], ["L", tn.t + d * 0.45, tn.t + d]]) {
        const from = feet[s], to = stance(y1, s), k = smooth(t, a, b);
        feet[s] = [lerp(from[0], to[0], k), P.ankle + 0.05 * P.body * Math.sin(PI * clamp((t - a) / (b - a), 0, 1)), lerp(from[2], to[2], k)];
        if (t > a && t < b) { contact[s] = false; phase[s] = "step"; }
      }
      contactPt = null;
    }
    // standing on raised ground (a porch, a step): the root, the feet and the contact points rise together
    const ey = elevAt(t);
    if (ey) {
      pos = [pos[0], pos[1] + ey, pos[2]];
      feet = { R: [feet.R[0], feet.R[1] + ey, feet.R[2]], L: [feet.L[0], feet.L[1] + ey, feet.L[2]] };
      if (contactPt) contactPt = { R: contactPt.R && [contactPt.R[0], contactPt.R[1] + ey, contactPt.R[2]], L: contactPt.L && [contactPt.L[0], contactPt.L[1] + ey, contactPt.L[2]] };
    }
    return { pos, yaw, feet, contact, pitch, wk, phase, contactPt };
  }
  // elevation keys: [[t0, t1, y0, y1], ...] (the ground height under the character; eased between t0 and t1)
  function elevAt(t) {
    let y = 0;
    for (const [a, b, y0, y1] of perf.elevation || []) { if (t < a) break; y = b > a ? lerp(y0, y1, smooth(t, a, b)) : y1; }
    return y;
  }

  // ---------------------------------------------------------------- the pose
  function poseAt(t, pl) {
    const pose = JSON.parse(JSON.stringify(REST));
    const active = [];
    const busy = { R: 0, L: 0 };
    let hop = 0;
    for (const c of clips) {
      if (t < c.t0) continue;
      const releaseAt = c.hold ? c.until : c.end;
      const out = t > releaseAt ? smooth(t, releaseAt, releaseAt + c.release) : 0;
      if (out >= 1) continue;
      for (const k in c.tracks) {
        const inc = pose[k] !== undefined ? pose[k] : REST[k];
        const v = trackAt(c.tracks[k], t, inc, c.t0);
        pose[k] = Array.isArray(v) ? v.map((x, i) => lerp(x, inc[i], out)) : lerp(v, inc, out);
      }
      for (const o of c.osc) {
        if (t < o.t0 || t > o.t1 + 0.2) continue;
        const env = smooth(t, o.t0, o.t0 + (o.fade ?? 0.12)) * (1 - smooth(t, o.t1 - (o.fade ?? 0.12), o.t1)) * (1 - out);
        const val = o.amp * env * Math.sin(2 * PI * o.hz * (t - o.t0) + (o.phase || 0));
        if (PAIRS.has(o.ch)) pose[o.ch] = pose[o.ch].map((x, i) => (i === (o.i ?? 0) ? x + val : x)); else pose[o.ch] = (pose[o.ch] ?? 0) + val;
      }
      for (const s of ["R", "L"]) if (c.tracks["a" + s]) busy[s] = Math.max(busy[s], (1 - out) * smooth(t, c.t0, c.t0 + 0.15));
      const ph = Object.entries(c.phases).find(([, [a, b]]) => t >= a && t < b);
      active.push({ name: c.name, phase: ph ? ph[0] : t < c.end ? "move" : "hold", w: +(1 - out).toFixed(2) });
      if (c.tracks.rootY) hop = Math.max(hop, pose.rootY);
    }
    // the walk: legs come from walk.js through place.feet; here the bob, the lean and the arm swing
    const wk = pl.wk;
    if (wk && wk.walking) {
      pose.drop += wk.drop; pose.lean += wk.lean;
      for (const s of ["R", "L"]) {
        const k = 1 - busy[s], sw = wk.swing[s];
        pose["a" + s] = [pose["a" + s][0], pose["a" + s][1] + k * 0.38 * sw];
        pose["f" + s] = [pose["f" + s][0], pose["f" + s][1] + k * (0.5 * sw + 0.22)];
      }
      pose.twist += 0.06 * (wk.swing.L - wk.swing.R) * 0.5;
    } else if (wk) pose.drop += wk.drop;
    // the living hold: breath, a slow weight shift, head drift; quieter while walking
    const q = energy * (wk && wk.walking ? 0.4 : 1);
    pose.breath += 0.5 + 0.5 * Math.sin(2 * PI * 0.26 * t + seed);
    pose.sway += q * 0.012 * wobble(t * 0.35, seed);
    pose.tilt += q * 0.012 * wobble(t * 0.4, seed + 2);
    pose.nod += q * 0.02 * wobble(t * 0.5, seed + 4);
    pose.htilt += q * 0.025 * wobble(t * 0.45, seed + 6);
    for (const s of ["R", "L"]) { const k = q * (1 - 0.7 * busy[s]); pose["f" + s] = [pose["f" + s][0] + k * 0.025 * wobble(t * 0.6, seed + (s === "R" ? 8 : 9)), pose["f" + s][1]]; }
    // the head leads a turn by about 3 frames
    const yNow = pl.yaw, yAhead = placeAt(t + 0.1).yaw;
    pose.hturn += clamp(wrap(yAhead - yNow) * 1.4, -0.6, 0.6);
    return { pose, active, busy, hop };
  }

  // ---------------------------------------------------------------- hands and props
  function handsAt(t) {
    const out = handAt({}, t);
    for (const s of ["R", "L"]) {
      let shape = "relaxed";
      for (const c of clips) {
        if (t < c.t0 || !c.hands[s]) continue;
        const releaseAt = c.hold ? c.until : c.end;
        if (t > releaseAt + c.release * 0.5) continue;
        for (const [kt, sh] of c.hands[s]) if (t >= kt) shape = sh;
      }
      out[s] = shape;
    }
    for (const pr of perf.props || []) { const st = propState(pr, t); if (st.hand) out[st.hand] = "grip"; }
    return out;
  }
  function propState(pr, t) {
    let hand = pr.hand || null, ev = null;
    for (const e of pr.events || []) { if (t < e.t) break; ev = e; hand = e.hold || null; }
    return { hand, ev };
  }

  const actor = {
    cast, P, perf, walks, clips, faceTrack, seed,
    // the full evaluation: pose, placement, skeleton (world), projection, views, face, hands, props, log
    at(t, cam) {
      const pl = placeAt(t);
      const { pose, active, hop } = poseAt(t, pl);
      const feet = {}; const contact = { ...pl.contact };
      for (const s of ["R", "L"]) {
        const off = pose["foot" + s], o = rotY(off, pl.yaw);
        feet[s] = [pl.feet[s][0] + o[0], pl.feet[s][1] + o[1] + Math.max(0, pose.rootY) * pose.sq, pl.feet[s][2] + o[2]];
        if (off[1] > 0.005 || pose.rootY > 0.005) contact[s] = false;
      }
      const sol = solve(P, pose, { pos: pl.pos, yaw: pl.yaw, feet });
      const pr = cam ? project(sol, cam) : null;
      const view = pr ? chooseView(pr.theta) : { view: "front", dir: 1, angle: 0 };
      const hview = pr ? chooseView(pr.headTheta) : view;
      const face = faceAt(faceTrack, t);
      const hands = handsAt(t);
      const faults = [...sol.faults, ...boneCheck(sol)];
      return { t, pose, place: pl, feet, contact, pitch: pl.pitch, sol, proj: pr, view, hview,
        turn: pr ? faceTurn(pr.headTheta, hview) : 0, face, hands, active, faults };
    },
    // where a hand's grip is in the world at t (for props)
    handWorld(t, s) {
      const e = actor.at(t, null), W = e.sol.W, d = v3.norm(v3.sub(W["tip" + s], W["wr" + s]));
      return v3.add(W["wr" + s], v3.mul(d, 0.062 * P.body));
    },
    // a prop's world position and mode at t: in a hand (with the grab and drop blended over a few frames) or resting
    propAt(pr, t) {
      const st = propState(pr, t), evs = pr.events || [];
      const rest = (e) => (e && e.at ? e.at : pr.rest);
      if (st.hand) {
        const g = actor.handWorld(t, st.hand), prevG = actor.handWorld(t - 1 / 30, st.hand);
        if (!st.ev) return { held: st.hand, pos: g, swing: hangAngle((g[0] - prevG[0]) * 30, t, -1) };   // in the hand from the start
        const k = smooth(t, st.ev.t - 0.02, st.ev.t + 0.1);
        const prevRest = rest(evs.slice(0, evs.indexOf(st.ev)).reverse().find((e) => !e.hold)) || pr.rest || g;
        return { held: st.hand, pos: v3.lerp(prevRest, g, k), swing: hangAngle((g[0] - prevG[0]) * 30, t, st.ev.t) };
      }
      return { held: null, pos: rest(st.ev) || pr.rest, swing: 0 };
    },
  };
  return actor;
}

// ---------------------------------------------------------------- the acting log line for one frame
export function logLine(id, e, extra = {}) {
  const r = (x) => Math.round(x * 1000) / 1000;
  const W = e.sol.W, F = e.face.log;
  return {
    t: r(e.t), id, view: e.view.view, dir: e.view.dir, head: e.hview.view,
    presets: e.active, expr: F.expr, mouth: F.mouth, landed: F.landed, closed: F.closed, open: F.open, word: F.word, blink: F.blink, gaze: F.gaze,
    hands: e.hands, walking: !!(e.place.wk && e.place.wk.walking),
    feet: { R: { contact: e.contact.R, phase: e.place.phase.R, at: e.place.contactPt && e.place.contactPt.R ? e.place.contactPt.R.map(r) : W.anR.map(r) },
            L: { contact: e.contact.L, phase: e.place.phase.L, at: e.place.contactPt && e.place.contactPt.L ? e.place.contactPt.L.map(r) : W.anL.map(r) } },
    root: e.place.pos.map(r), yaw: r(e.place.yaw), faults: e.faults, ...extra,
  };
}
