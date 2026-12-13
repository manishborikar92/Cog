// performances.js: the plan's blocking and acting compiled into cast performances. Pure (Node writes the acting log
// from exactly what the page renders).
//
// blocking[role]: segments { t0, t1, at | from + to, y?, face, style?, enter?, exit? } (one position timeline per role;
//   plan_check checks it for jumps, speed, entrances and exits). Joined moving segments become one walk with planted
//   feet, timed to end on the plan's t1. "face" is a world point [x, z], "camera" (the camera at the segment's start)
//   or "path". Standing segments that change facing become turns on the spot; "y" raises the ground (a porch).
// acting[role]: { expr, clips, gaze, props, energy } in film seconds (the compiler has already resolved word times).
import { makeActor } from "../cast/acting/perform.js";
import { planWalk } from "../cast/walk.js";
import { proportions } from "../cast/rig.js";
import { clamp } from "../cast/util.js";

const yawTo = (from, to) => Math.atan2(to[0] - from[0], to[1] - from[1]);
const moving = (s) => !!(s.from && s.to);
const endOf = (s) => (moving(s) ? s.to : s.at);
const startOf = (s) => (moving(s) ? s.from : s.at);

// the walk speed (m/s) that makes a walk along `path` starting at t0 finish its last plant at `tEnd`
function solveSpeed(path, t0, tEnd, P, style) {
  let lo = 0.25, hi = 3.2;
  for (let i = 0; i < 40; i++) {
    const mid = (lo + hi) / 2, w = planWalk({ t0, path, speed: mid, style }, P);
    if (w.t1 > tEnd) lo = mid; else hi = mid;
  }
  return hi;
}

function facingYaw(seg, pos, camAt) {
  const f = seg.face;
  if (Array.isArray(f)) return yawTo(pos, f);
  if (f === "camera") { const c = camAt(seg.t0 + 0.05); return yawTo(pos, [c.pos[0], c.pos[2]]); }
  return null;
}

export function performanceFromPlan(role, segs, acting, castData, camAt, duration) {
  const P = proportions(castData.body || {});
  const walks = [], turns = [], elevation = [], places = [];
  let place = null, yaw = null;
  for (let i = 0; i < segs.length; i++) {
    const s = segs[i];
    elevation.push(Array.isArray(s.y) ? [s.t0, s.t1, s.y[0], s.y[1]] : [s.t0, s.t0, s.y || 0, s.y || 0]);
    if (moving(s)) {
      // gather the run of joined moving segments into one walk
      let j = i; const path = [s.from, s.to];
      while (j + 1 < segs.length && moving(segs[j + 1]) && Math.abs(segs[j + 1].t0 - segs[j].t1) < 1e-6) {
        j++; path.push(segs[j].to);
        // a joined segment keeps its own ground height (a walk up a step onto a porch); it was skipped before
        const y = segs[j].y; elevation.push(Array.isArray(y) ? [segs[j].t0, segs[j].t1, y[0], y[1]] : [segs[j].t0, segs[j].t0, y || 0, y || 0]);
      }
      const last = segs[j], next = segs[j + 1];
      const joinedNext = next && Math.abs(next.t0 - last.t1) < 1e-6 && !moving(next);
      const tEnd = last.t1 - (joinedNext ? 0.04 : 0.0);
      const style = s.style || "walk";
      const clean = path.filter((p, k) => k === 0 || Math.hypot(p[0] - path[k - 1][0], p[1] - path[k - 1][1]) > 1e-3);
      const speed = solveSpeed(clean, s.t0, tEnd, P, style);
      // stepping off from a stand that faces elsewhere: turn on the spot into the walk first (it ends as the walk starts),
      // so the planted feet never snap round on the first frame of the walk
      const prev = segs[i - 1], travel = yawTo(clean[0], clean[1]);
      if (prev && !moving(prev) && Math.abs(prev.t1 - s.t0) < 1e-6 && yaw != null) {
        const dy = Math.abs(Math.atan2(Math.sin(travel - yaw), Math.cos(travel - yaw)));
        const lastTurn = turns.length ? turns[turns.length - 1] : null, free = s.t0 - Math.max(prev.t0, lastTurn ? lastTurn.t + lastTurn.dur : -Infinity);
        if (dy > 0.35 && free > 0.2) turns.push({ t: s.t0 - Math.min(0.5, free), yaw: travel, dur: Math.min(0.5, free) });
      }
      // the walk ends facing along its path; a stand that faces elsewhere turns on the spot after it (walk.js's endYaw
      // turns the body without the feet, which twists the stance, so it is not used)
      walks.push({ t0: s.t0, path: clean, speed, style, startFoot: s.start_foot || (walks.length % 2 ? "L" : "R") });
      yaw = yawTo(clean[clean.length - 2], clean[clean.length - 1]);
      i = j;
      continue;
    }
    // standing
    const y = facingYaw(s, s.at, camAt) ?? yaw ?? 0;
    const prev = segs[i - 1], joined = prev && Math.abs(prev.t1 - s.t0) < 1e-6;
    if (!walks.length && !place && !places.length) place = { pos: [s.at[0], 0, s.at[1]], yaw: y };
    else if (!joined) places.push({ t: s.t0, pos: [s.at[0], 0, s.at[1]], yaw: y });          // an entrance standing
    else if (yaw != null && Math.abs(Math.atan2(Math.sin(y - yaw), Math.cos(y - yaw))) > 0.05) turns.push({ t: s.t0, yaw: y, dur: s.turn ?? 0.5 });
    yaw = y;
  }
  const visible = segs.map((s) => [s.t0, s.t1 >= duration - 1e-6 ? Infinity : s.t1]);
  const perf = {
    ...(place ? { place } : {}), places, walks, turns, elevation,
    clips: (acting.clips || []).map((c) => ({ t: c.t, preset: c.preset, opts: c.opts || {} })),
    expr: acting.expr || [], gaze: acting.gaze || [], lines: acting.lines || [],
    props: (acting.props || []).map((p) => ({ ...p })), energy: acting.energy ?? 1,
  };
  const actor = makeActor(castData, perf);
  // props that rest where the hand will grab them ("rest": "at_grab"), and drops to the ground under the hand
  const REST_Y = { lantern: 0.43, stake: 0.46, hammer: 0.05, cane: 0.92, paper: 0.02 };
  for (const pr of perf.props) {
    const ry = pr.rest_y ?? REST_Y[pr.kind] ?? 0.1;
    const grab = (pr.events || []).find((e) => e.hold);
    if (pr.rest === "at_grab" && grab) { const g = actor.handWorld(grab.t, grab.hold); pr.rest = [g[0], ry, g[2]]; }
    for (const e of pr.events || []) if (e.at === "ground") { const prevHold = [...pr.events].reverse().find((x) => x.t < e.t && x.hold); const g = actor.handWorld(e.t, prevHold ? prevHold.hold : "R"); e.at = [g[0], ry, g[2]]; }
    if (!pr.rest) pr.rest = [0, -10, 0];
  }
  return { role, cast: castData, actor, segs, visible, P, perf };
}

export function buildPerformances(PLAN, CASTDATA, camAt) {
  const roles = [];
  for (const [role, segs] of Object.entries(PLAN.blocking)) {
    const cd = CASTDATA[role];
    if (!cd) throw new Error(`blocking role ${role} has no cast entry`);
    roles.push(performanceFromPlan(role, segs, (PLAN.acting || {})[role] || {}, cd, camAt, PLAN.duration_s));
  }
  return roles;
}
export const isVisible = (r, t) => r.visible.some(([a, b]) => t >= a && t < b);
export const propShown = (pr, t) => !pr.show || (t >= pr.show[0] && t < pr.show[1] + 0.3);
export { clamp, startOf, endOf };
