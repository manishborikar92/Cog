// timeline.js: the world-state timeline, as pure functions of time. No DOM, no THREE (Node imports it too).
//
// Every visible thing in a set is "present" or not, and changes only through an event that says how:
//   { "t0", "t1", "do": "enter" | "exit", "how": "drop" | "rise" | "sink" | "scale" | "grow" | "retract" | "fade"
//     | "build" | "unbuild", ...extra }
// so nothing pops in without a cause (continuity 5.6). A piece starts present unless it says "present": false.
import { clamp, lerp, smooth, EASE } from "../cast/util.js";

export { clamp, lerp, smooth, EASE };
export const span = (t, [a, b]) => clamp((t - a) / ((b - a) || 1e-9), 0, 1);

// the state of a piece (or one item of it) at t: { on, how, u, dir, ev }
//   on: it is (at least partly) there; u: progress of the transition in force (1 = settled); dir: +1 enter, -1 exit
export function stateAt(events, present0, t) {
  let on = present0 !== false, cur = null;
  for (const e of events || []) {
    if (t < e.t0) break;
    if (t < e.t1) { cur = e; break; }
    on = e.do === "enter"; cur = null;
  }
  if (cur) return { on: true, how: cur.how, u: span(t, [cur.t0, cur.t1]), dir: cur.do === "enter" ? 1 : -1, ev: cur };
  return { on, how: null, u: 1, dir: 0, ev: null };
}
// the events that apply to one item: the piece's own plus the item's, in time order
export function mergeEvents(...lists) {
  return lists.flat().filter(Boolean).map((e) => ({ ...e, t1: e.t1 ?? e.t0 + 0.3 })).sort((a, b) => a.t0 - b.t0);
}
// the amount (0..1) of a piece that is there: 1 settled present, 0 absent, in between during a transition
export function amount(st) {
  if (!st.how) return st.on ? 1 : 0;
  return st.dir > 0 ? st.u : 1 - st.u;
}
// a scale with anticipation: 0 -> 115% -> 100% in, and 100% -> 115% -> 0 out (props never pop)
export function popScale(st) {
  if (!st.how) return st.on ? 1 : 0;
  const u = st.u;
  if (st.dir > 0) return u < 0.65 ? EASE.out(u / 0.65) * 1.15 : lerp(1.15, 1, (u - 0.65) / 0.35);
  return u < 0.35 ? lerp(1, 1.15, u / 0.35) : 1.15 * (1 - EASE.in((u - 0.35) / 0.65));
}
// a dropped-in item: falls 1.2 m and bounces 6 cm; sinking and rising go 1.05 m into the ground
export function heightOffset(st, depth = 1.05) {
  const a = amount(st);
  if (!st.how) return st.on ? 0 : -depth;
  if (st.how === "drop" && st.dir > 0) {
    const u = clamp(st.u / 0.55, 0, 1);
    return 1.2 * (1 - EASE.out(u)) - 0.06 * Math.sin(clamp((st.u - 0.55) / 0.45, 0, 1) * Math.PI);
  }
  return -depth * (1 - smooth(a, 0, 1));
}

// keyed values: [[t, v], ...] (numbers or arrays), smoothstep between keys, held at the ends
export function keysAt(keys, t) {
  if (!keys || !keys.length) return 0;
  if (t <= keys[0][0]) return keys[0][1];
  for (let i = 0; i < keys.length - 1; i++) {
    const [a, va] = keys[i], [b, vb] = keys[i + 1];
    if (t < b) { const u = smooth(t, a, b); return Array.isArray(va) ? va.map((x, j) => lerp(x, vb[j], u)) : lerp(va, vb, u); }
  }
  return keys[keys.length - 1][1];
}
// the time-of-day blend at t, from world.tod ([{ t, state }]): { a, b, u } (a and b are state names)
export function todBlend(tod, t) {
  for (let i = 0; i < tod.length - 1; i++) if (t < tod[i + 1].t) return { a: tod[i].state, b: tod[i + 1].state, u: smooth(t, tod[i].t, tod[i + 1].t) };
  const z = tod[tod.length - 1].state; return { a: z, b: z, u: 0 };
}
