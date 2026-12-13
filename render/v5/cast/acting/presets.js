// acting/presets.js: the acting-preset library (about 48 named actions). Pure data builders: no DOM, no THREE.
//
// Each preset is (opts, P) -> { dur, keys, hands, expr, gaze, osc, phases, hold, release }:
//   keys:   [[t, channels, ease]], t in seconds from the clip start; a channel first keyed at t eases there
//           from whatever pose the character was in (so presets chain without pops). Arms: R / L as
//           { a: [abd, fwd], f: [abd, fwd] }, { at: landmark, off, pole }, { abs: chest-frame point } or { dir }.
//   phases: anticipation, accent, settle, hold (the acting log reports the phase of every active preset).
//   hold:   keep the last pose until a later clip changes it (or opts.until); otherwise release over `release`.
// Timing follows the animation numbers: anticipation 0.1-0.25 s, the accent fast (2-4 frames, "snap" or
// "outBack" overshoot), a settle of 0.15-0.3 s, and holds that keep breathing (perform.js adds the living hold).
// Common opts: side ("R" | "L"), dur, hold, until, speed (time scale), face (false: no expression change), dir.
import { REST } from "../rig.js";
import { rotX } from "../util.js";

const A = (a0, a1, f0 = a0, f1 = a1) => ({ a: [a0, a1], f: [f0, f1] });
const other = (s) => (s === "L" ? "R" : "L");
const sdOf = (s) => (s === "L" ? 1 : -1);
const both = (spec) => ({ R: spec, L: spec });
const ph = (a, b, c, d) => ({ anticipation: [0, a], accent: [a, b], settle: [b, c], hold: [c, d] });
// a character-space point (outward x, height y from the ground, forward z) as a chest-frame target for a pose
// whose pelvis is lowered by `drop` and whose spine leans by `lean`
const charPoint = (P, [x, y, z], drop = 0, lean = 0) => { const v = rotX([x, y - (P.pelvisY - drop), z], -lean); return { abs: [x, v[1], v[2]] }; };

export const PRESETS = {
  // ---------------------------------------------------------------- base and locomotion helpers
  stand: () => ({ dur: 0.5, hold: true, phases: { settle: [0, 0.5] },
    keys: [[0.5, { R: "rest", L: "rest", lean: 0, tilt: 0, twist: 0, nod: 0, htilt: 0, hturn: 0, drop: 0, sway: 0, push: 0, sq: 1, rootY: 0, shrug: 0, wR: 0, wL: 0, footR: [0, 0, 0], footL: [0, 0, 0] }]] }),
  stop: () => ({ dur: 0.6, phases: ph(0.0, 0.15, 0.4, 0.6),
    keys: [[0.15, { lean: 0.07, R: A(0.15, 0.25, 0.1, 0.4), L: A(0.15, 0.25, 0.1, 0.4) }, "out"], [0.38, { lean: -0.025, R: A(0.1, -0.02, 0.06, 0.08), L: A(0.1, -0.02, 0.06, 0.08) }], [0.6, { lean: 0, R: "rest", L: "rest" }]] }),
  turn: () => ({ dur: 0.5, phases: ph(0.12, 0.3, 0.5, 0.5),
    keys: [[0.12, { drop: 0.025, sq: 0.97 }], [0.3, { drop: 0, sq: 1.02 }, "out"], [0.5, { sq: 1 }]] }),
  look_at: (o) => ({ dur: 0.45, hold: o.hold ?? true, phases: ph(0.08, 0.25, 0.45, 0.45),
    keys: [[0.08, { nod: 0.03 }], [0.25, { hturn: o.turn ?? 0.5, htilt: 0.04 * Math.sign(o.turn ?? 0.5), nod: o.nod ?? 0 }, "snap"], [0.45, { htilt: 0.02 * Math.sign(o.turn ?? 0.5) }]] }),
  hop: () => ({ dur: 0.7, phases: ph(0.12, 0.42, 0.6, 0.7),
    keys: [[0.12, { drop: 0.06, sq: 0.9 }], [0.24, { rootY: 0.18, sq: 1.1, drop: 0 }, "out"], [0.42, { rootY: 0, sq: 0.92, drop: 0.04 }, "in"], [0.6, { sq: 1, drop: 0 }]] }),

  // ---------------------------------------------------------------- gestures
  point: (o) => { const s = o.side || "R", sd = sdOf(s), dir = o.dir || [sd * 1, 0.18, 0.3], d = o.dur ?? 1.2;
    return { dur: d, hold: o.hold, phases: ph(0.16, 0.26, 0.42, d), hands: { [s]: [[0.2, "point"]] },
      keys: [[0.16, { [s]: A(0.35, -0.35, 0.95, -0.1), lean: -0.025, twist: -sd * 0.08 }],
        [0.26, { [s]: { dir, bend: 0.0 }, lean: 0.05, twist: sd * 0.12, nod: -0.04, htilt: sd * 0.05 }, "snap"],
        [0.42, { [s]: { dir, bend: 0.1 }, lean: 0.03, twist: sd * 0.07, nod: 0 }], [d, { [s]: { dir, bend: 0.12 } }]],
      expr: o.expr ? [[0.12, o.expr, 0.12]] : [] }; },
  present: (o) => { const s = o.side || "R", sd = sdOf(s), d = o.dur ?? 1.2;
    return { dur: d, hold: o.hold ?? true, phases: ph(0.18, 0.42, 0.6, d), hands: { [s]: [[0.3, "open"]] },
      keys: [[0.18, { [s]: A(0.2, 0.1, 0.5, 0.3), twist: -sd * 0.08 }], [0.42, { [s]: A(1.0, 0.35, 1.25, 0.55), twist: sd * 0.12, lean: 0.03, htilt: sd * 0.06 }, "outBack"], [0.6, { twist: sd * 0.1 }]],
      expr: [[0.2, "happy", 0.2]] }; },
  shrug: (o) => { const d = o.dur ?? 1.4;
    return { dur: d, phases: ph(0.12, 0.3, 0.55, d), hands: { R: [[0.22, "open"]], L: [[0.22, "open"]] },
      keys: [[0.12, { ...both(A(0.12, 0.05, 0.1, 0.18)), drop: 0.015, nod: 0.04 }],
        [0.3, { ...both(A(0.5, 0.18, 1.45, 0.6)), drop: 0, shrug: 1, sq: 1.03, htilt: 0.12, nod: -0.03, lean: -0.02 }, "outBack"],
        [0.55, { shrug: 0.8, sq: 1, htilt: 0.1 }], [d, { shrug: 0.7, htilt: 0.08 }]],
      expr: [[0.18, "confused", 0.2]] }; },
  explain: (o) => { const d = o.dur ?? 2.0;
    return { dur: d, hold: o.hold, phases: ph(0.15, 0.3, 0.5, d), hands: { R: [[0.22, "open"]], L: [[0.22, "open"]] },
      keys: [[0.15, { ...both(A(0.25, 0.3, 0.5, 0.8)), nod: 0.02 }], [0.3, { R: A(0.45, 0.35, 1.1, 0.9), L: A(0.4, 0.3, 1.0, 0.85), lean: 0.04 }, "out"], [d, { lean: 0.03 }]],
      osc: [{ ch: "fR", i: 0, amp: 0.2, hz: 2.2, t0: 0.35, t1: d }, { ch: "fL", i: 0, amp: 0.18, hz: 2.2, t0: 0.35, t1: d, phase: 1.2 }, { ch: "nod", amp: 0.03, hz: 2.2, t0: 0.35, t1: d }] }; },
  wave: (o) => { const s = o.side || "R", d = o.dur ?? 1.6;
    return { dur: d, phases: ph(0.15, 0.3, 0.45, d), hands: { [s]: [[0.2, "open"]] },
      keys: [[0.15, { [s]: A(1.0, 0.1, 1.5, 0.1) }], [0.3, { [s]: A(1.75, 0.15, 2.9, 0.2), htilt: sdOf(s) * 0.06 }, "outBack"], [d, { [s]: A(1.7, 0.15, 2.8, 0.2) }]],
      osc: [{ ch: "f" + s, i: 0, amp: 0.38, hz: 3, t0: 0.35, t1: d - 0.1 }], expr: [[0.1, "happy", 0.2]] }; },
  beckon: (o) => { const s = o.side || "R", d = o.dur ?? 1.6;      // forearm up, palm toward the body, the hand curls in 3 times
    return { dur: d, phases: ph(0.2, 0.35, 0.5, d), hands: { [s]: [[0.25, "open"], [0.5, "point"]] },
      keys: [[0.2, { [s]: A(0.25, 0.3, 0.4, 0.6) }], [0.35, { [s]: A(0.3, 0.45, 0.35, 1.75), lean: -0.03, htilt: sdOf(s) * 0.06 }, "out"], [d, {}]],
      osc: [{ ch: "f" + s, i: 1, amp: 0.35, hz: 2.2, t0: 0.45, t1: d - 0.1 }, { ch: "w" + s, amp: 0.4, hz: 2.2, t0: 0.45, t1: d - 0.1 }], expr: [[0.1, "sly", 0.2]] }; },
  tip_hat: (o) => { const s = o.side || "R", d = o.dur ?? 1.2;
    return { dur: d, phases: ph(0.15, 0.4, 0.7, d), hands: { [s]: [[0.35, "fist"], [0.85, "relaxed"]] },
      keys: [[0.15, { [s]: A(0.5, 0.3, 1.2, 0.5) }], [0.4, { [s]: { at: "crown", off: [0.06, -0.06, 0.12], pole: [1, 0, 0.3] }, nod: 0.12 }, "out"], [0.7, { nod: 0.05 }], [d, { [s]: "rest", nod: 0 }]],
      expr: [[0.2, "happy", 0.2]] }; },
  nod_yes: (o) => { const d = o.dur ?? 0.9;
    return { dur: d, phases: ph(0.1, 0.3, 0.8, d), keys: [[0.1, { nod: 0.03 }], [d, { nod: 0 }]], osc: [{ ch: "nod", amp: 0.28, hz: 2.4, t0: 0.05, t1: d - 0.05 }] }; },
  shake_no: (o) => { const d = o.dur ?? 1.0;
    return { dur: d, phases: ph(0.08, 0.3, 0.9, d), keys: [[0.1, { nod: 0.04 }], [d, { nod: 0 }]], osc: [{ ch: "hturn", amp: 1.2, hz: 2.4, t0: 0.05, t1: d - 0.05 }] }; },
  look_around: (o) => { const d = o.dur ?? 2.1;
    return { dur: d, phases: ph(0.25, 0.9, 1.8, d),
      keys: [[0.25, { hturn: -2.3, htilt: -0.04 }, "snap"], [0.9, { hturn: -2.2 }], [1.15, { hturn: 2.3, htilt: 0.04 }, "snap"], [1.8, { hturn: 2.2 }], [d, { hturn: 0, htilt: 0 }]],      // the head turns, not just the eyes
      gaze: [[0.2, -0.7, 0, 0.08], [1.1, 0.7, 0, 0.08], [d - 0.2, null]] }; },
  clap: (o) => { const d = o.dur ?? 1.4;      // both open hands meet at the midline in front of the chest, 4 contacts
    const meet = { at: "chest", off: [-0.055, 0.1, 0.04], pole: [1, -1, 0] }, apart = { at: "chest", off: [0.15, 0.1, 0.03], pole: [1, -1, 0] };      // at collar height, forearms up, so the palms are seen to meet
    const keys = [[0.15, { ...both(A(0.5, 0.4, 0.9, 0.7)), lean: -0.02 }], [0.3, { ...both(apart), lean: 0.02 }, "out"]];
    for (let i = 0; i < 4; i++) { const t = 0.42 + i * 0.22; keys.push([t, { ...both(meet), nod: 0.04 }, "in"], [t + 0.11, { ...both(apart), nod: 0 }, "out"]); }
    keys.push([d, {}]);
    return { dur: d, phases: { anticipation: [0, 0.3], accent: [0.3, 1.3], settle: [1.3, d], hold: [d, d] }, hands: { R: [[0.2, "open"]], L: [[0.2, "open"]] }, keys, expr: [[0.2, "joy", 0.2]] }; },
  laugh: (o) => { const d = o.dur ?? 1.7;
    return { dur: d, phases: ph(0.12, 0.28, 0.5, d), hands: { R: [[0.25, "open"]], L: [[0.25, "open"]] },
      keys: [[0.12, { lean: 0.04, nod: 0.06, sq: 0.97 }], [0.28, { lean: -0.12, nod: -0.14, sq: 1.03, ...both({ at: "belly", off: [0, 0, 0.02], pole: [1, -0.5, 0] }) }, "out"], [d, { lean: -0.03, nod: -0.02, sq: 1 }]],
      osc: [{ ch: "sq", amp: 0.025, hz: 5, t0: 0.3, t1: d - 0.2 }, { ch: "nod", amp: 0.04, hz: 5, t0: 0.3, t1: d - 0.2 }], expr: [[0.15, "laugh", 0.12]] }; },
  panic: (o) => { const d = o.dur ?? 1.6;      // hands to the cheeks, elbows out, head shaking
    return { dur: d, phases: ph(0.1, 0.22, 0.4, d), hands: { R: [[0.18, "open"]], L: [[0.18, "open"]] },
      keys: [[0.1, { drop: 0.03, sq: 0.95, ...both(A(0.4, 0.3, 0.8, 0.6)) }], [0.22, { ...both({ at: "chin", off: [0.17, 0.09, 0.0], pole: [1, -0.3, 0.2] }), sq: 1.06, drop: 0, rootY: 0.03, lean: -0.06, shrug: 0.6 }, "snap"], [0.4, { rootY: 0, sq: 1.02 }], [d, {}]],
      osc: [{ ch: "hturn", amp: 0.5, hz: 3, t0: 0.3, t1: d }, { ch: "sway", amp: 0.02, hz: 3, t0: 0.3, t1: d }],
      expr: [[0.1, "scared", 0.08]] }; },
  think: (o) => { const s = o.side || "R", sd = sdOf(s), d = o.dur ?? 1.8;
    return { dur: d, hold: o.hold ?? true, phases: ph(0.2, 0.45, 0.7, d), hands: { [s]: [[0.42, "fist"]] },
      keys: [[0.2, { [s]: A(0.2, 0.3, 0.4, 0.6), lean: 0.02, nod: 0.03 }],
        [0.45, { [s]: { at: "chin", off: [0, -0.03, 0.04], pole: [0.4, -1, 0.3] }, [other(s)]: { at: "belly", off: [-0.06, 0, 0.03], pole: [1, -0.4, 0] }, htilt: sd * 0.12, nod: -0.06 }, "out"],
        [0.7, { htilt: sd * 0.1 }]],
      expr: [[0.3, "thinking", 0.25]], gaze: [[0.35, 0.4 * sd, 0.6, 0.12]] }; },
  sigh: (o) => { const d = o.dur ?? 1.6;
    return { dur: d, phases: ph(0.45, 0.9, 1.2, d),
      keys: [[0.45, { breath: 2.5, lean: -0.03, nod: -0.05, sq: 1.02, shrug: 0.3 }], [0.9, { breath: 0, shrug: 0, lean: 0.08, nod: 0.12, drop: 0.02, sq: 1, ...both(A(0.04, 0.0, 0.03, 0.05)) }, "inOut"], [d, { lean: 0.06 }]],
      expr: [[0.5, "tired", 0.3]] }; },
  facepalm: (o) => { const s = o.side || "R", d = o.dur ?? 1.6;      // the palm lands over the eyes and the head drops into it
    return { dur: d, phases: ph(0.2, 0.42, 0.6, d), hands: { [s]: [[0.3, "open"]] },
      keys: [[0.2, { [s]: A(0.4, 0.5, 0.9, 0.9), nod: -0.06 }], [0.42, { [s]: { at: "forehead", off: [-0.03, -0.09, 0.12], pole: [1, -1, 0.1] }, nod: 0.32, lean: 0.12, drop: 0.02 }, "snap"],
        [0.6, { nod: 0.28, lean: 0.1 }], [d, { nod: 0.26 }]],
      osc: [{ ch: "hturn", amp: 0.12, hz: 1.4, t0: 0.7, t1: d }], expr: [[0.3, "frustrated", 0.15]] }; },
  hands_on_hips: (o) => { const d = o.dur ?? 0.7;
    return { dur: d, hold: o.hold ?? true, phases: ph(0.15, 0.4, 0.6, d), hands: { R: [[0.36, "fist"]], L: [[0.36, "fist"]] },
      keys: [[0.15, { ...both(A(0.3, 0.1, 0.2, 0.2)), sq: 0.98 }], [0.4, { ...both({ at: "hip", pole: [1, 0.1, -0.5] }), sq: 1.02, lean: -0.03 }, "out"], [0.6, { sq: 1 }]] }; },
  cross_arms: (o) => { const d = o.dur ?? 0.8;
    return { dur: d, hold: o.hold ?? true, phases: ph(0.15, 0.45, 0.65, d), hands: { R: [[0.4, "fist"]], L: [[0.4, "fist"]] },
      keys: [[0.15, { ...both(A(0.3, 0.3, 0.5, 0.6)), lean: 0.02 }], [0.45, { R: { at: "chest", off: [-0.26, -0.03, 0.06], pole: [1, -0.6, 0.3] }, L: { at: "chest", off: [-0.24, -0.07, 0.1], pole: [1, -0.6, 0.3] }, lean: -0.04, nod: -0.03 }, "out"], [0.65, { lean: -0.03 }]],
      expr: [[0.3, "determined", 0.25]] }; },
  scratch_head: (o) => { const s = o.side || "R", sd = sdOf(s), d = o.dur ?? 1.6;
    return { dur: d, phases: ph(0.2, 0.42, 0.6, d),
      keys: [[0.2, { [s]: A(0.8, 0.2, 1.4, 0.3), htilt: -sd * 0.05 }], [0.42, { [s]: { at: "temple", off: [0, 0.04, -0.02], pole: [1, 0.2, -0.2] }, htilt: -sd * 0.12 }, "out"], [d, {}]],
      osc: [{ ch: "f" + s, i: 0, amp: 0.12, hz: 4, t0: 0.5, t1: d - 0.2 }], expr: [[0.25, "confused", 0.2]] }; },
  gasp: (o) => { const d = o.dur ?? 1.0;
    return { dur: d, hold: o.hold, phases: ph(0.08, 0.2, 0.45, d), hands: { R: [[0.16, "open"]], L: [[0.16, "open"]] },
      keys: [[0.08, { nod: 0.04, sq: 0.97 }], [0.2, { lean: -0.1, sq: 1.05, nod: -0.1, R: { at: "chest", off: [-0.03, 0.02, 0.03] }, L: { at: "heart", off: [0.02, 0.0, 0.03] } }, "snap"], [0.45, { lean: -0.06, sq: 1 }], [d, {}]],
      expr: [[0.1, "surprised", 0.08, { take: true }]] }; },
  cower: (o) => { const d = o.dur ?? 1.0;
    return { dur: d, hold: o.hold ?? true, phases: ph(0.1, 0.35, 0.55, d), hands: { R: [[0.3, "open"]], L: [[0.3, "open"]] },
      keys: [[0.1, { sq: 1.03, lean: -0.04 }], [0.35, { drop: 0.2, lean: 0.28, nod: 0.25, ...both({ at: "crown", off: [0.04, 0.0, 0.08], pole: [1, 0.4, 0.3] }) }, "snap"], [0.55, { drop: 0.18 }]],
      osc: [{ ch: "sq", amp: 0.008, hz: 9, t0: 0.5, t1: 30 }], expr: [[0.15, "scared", 0.1]] }; },
  fist_shake: (o) => { const s = o.side || "R", d = o.dur ?? 1.4, w = o.wind ?? 0.15, a = w + 0.15;   // wind: the draw-back before the fist goes up
    return { dur: d + w - 0.15, phases: ph(w, a, a + 0.2, d + w - 0.15), hands: { [s]: [[w * 0.6, "fist"]] },
      keys: [[w, { [s]: A(0.35, -0.25, 0.9, -0.1), lean: -0.04, drop: 0.025, nod: -0.04 }, "inOut"], [a, { [s]: A(1.4, 0.25, 2.6, 0.3), lean: 0.06, nod: 0.06, sq: 1.03, drop: 0 }, "outBack"], [d + w - 0.15, { sq: 1 }]],
      osc: [{ ch: "a" + s, i: 0, amp: 0.12, hz: 5, t0: a + 0.05, t1: d + w - 0.35 }, { ch: "f" + s, i: 0, amp: 0.15, hz: 5, t0: a + 0.05, t1: d + w - 0.35, phase: 0.6 }],
      expr: [[Math.max(0, w - 0.1), "angry", 0.12]] }; },
  stomp: (o) => { const s = o.side || "R", d = o.dur ?? 1.0;
    return { dur: d, phases: ph(0.2, 0.3, 0.5, d), hands: { R: [[0.15, "fist"]], L: [[0.15, "fist"]] },
      keys: [[0.2, { ["foot" + s]: [0, 0.18, 0.05], ...both(A(0.35, 0.05, 0.1, 0.3)), sq: 1.03 }, "out"], [0.3, { ["foot" + s]: [0, 0, 0.05], sq: 0.94, drop: 0.03, nod: 0.08 }, "in"], [0.5, { sq: 1, drop: 0, nod: 0.03 }], [d, {}]],
      expr: [[0.1, "angry", 0.1]] }; },
  slump: (o) => { const d = o.dur ?? 1.2;
    return { dur: d, hold: o.hold ?? true, phases: ph(0.15, 0.6, 0.9, d),
      keys: [[0.15, { breath: 1.5 }], [0.6, { lean: 0.12, nod: 0.2, drop: 0.03, sq: 0.97, tilt: 0.04, breath: 0, ...both(A(0.02, 0.05, 0.0, 0.05)) }, "inOut"], [0.9, { nod: 0.18 }]],
      expr: [[0.2, "sad", 0.4]] }; },
  idea: (o) => { const s = o.side || "R", d = o.dur ?? 1.3;
    return { dur: d, phases: ph(0.12, 0.25, 0.45, d), hands: { [s]: [[0.2, "point"]] },
      keys: [[0.12, { nod: 0.06, sq: 0.96, drop: 0.02 }], [0.25, { [s]: A(1.0, 0.3, 2.9, 0.25), sq: 1.06, nod: -0.08, lean: -0.03, rootY: 0.03, drop: 0 }, "snap"], [0.45, { sq: 1, rootY: 0, nod: -0.04 }], [d, {}]],
      expr: [[0.12, "joy", 0.1, { take: true }]] }; },
  celebrate: (o) => { const s = o.side || "R", d = o.dur ?? 1.2;
    return { dur: d, phases: ph(0.12, 0.26, 0.62, d), hands: { [s]: [[0.15, "fist"]] },
      keys: [[0.12, { drop: 0.03, sq: 0.95, [s]: A(0.3, 0.1, 0.6, 0.3) }], [0.26, { [s]: A(2.5, 0.25, 3.05, 0.15), sq: 1.07, rootY: 0.1, lean: -0.05, drop: 0 }, "snap"],
        [0.45, { rootY: 0, sq: 0.94, drop: 0.02 }, "in"], [0.62, { sq: 1, drop: 0, [s]: A(2.2, 0.3, 2.9, 0.2) }], [d, {}]],
      osc: [{ ch: "a" + s, i: 0, amp: 0.15, hz: 3, t0: 0.6, t1: d - 0.1 }], expr: [[0.1, "joy", 0.1]] }; },
  cheer: (o) => { const d = o.dur ?? 1.2;
    return { dur: d, phases: ph(0.12, 0.26, 0.62, d), hands: { R: [[0.15, "open"]], L: [[0.15, "open"]] },
      keys: [[0.12, { drop: 0.04, sq: 0.94 }], [0.26, { ...both(A(2.6, 0.2, 2.95, 0.1)), sq: 1.08, rootY: 0.14, drop: 0 }, "snap"], [0.46, { rootY: 0, sq: 0.93, drop: 0.03 }, "in"], [0.62, { sq: 1, drop: 0 }], [d, {}]],
      expr: [[0.1, "joy", 0.1]] }; },
  bow: (o) => { const d = o.dur ?? 1.4;
    return { dur: d, phases: ph(0.15, 0.55, 0.8, d),
      keys: [[0.15, { lean: -0.03, sq: 1.02 }], [0.55, { lean: 0.3, nod: 0.38, drop: 0.09, sq: 0.97, ...both(A(0.45, 0.1, 0.35, 0.15)) }], [0.8, { lean: 0.28, nod: 0.36, drop: 0.085 }], [d, { lean: 0, nod: 0, drop: 0, sq: 1 }]],      // a bob down at the knees with the head dipped: reads from the front, where a waist bend foreshortens away
      expr: [[0.1, "happy", 0.3]] }; },
  lean_in: (o) => { const d = o.dur ?? 1.0;
    return { dur: d, hold: o.hold ?? true, phases: ph(0.12, 0.45, 0.7, d),
      keys: [[0.12, { lean: -0.02 }], [0.45, { lean: 0.2, push: 0.05, nod: -0.05, htilt: 0.08, ...both({ at: "back", pole: [1, -0.3, -1] }) }, "out"], [0.7, { lean: 0.18 }]],
      expr: [[0.2, "thinking", 0.3]] }; },

  // ---------------------------------------------------------------- the big ones
  // a double take: glance, look away, a beat, then the take (squash, eyes shut, snap back, stretch, arms out), the shocked hold
  double_take: (o) => {
    // glance (the head turns toward the thing and holds), look away with a smug settle, the beat, then a 5-frame squash
    // and the snap back: head, arms out, a small hop; the shocked face lands with the snap
    const sd = o.look ?? 1, beat = o.beat ?? 0.45, T = 1.3 + beat, d = T + (o.dur ?? 1.3);
    return { dur: d, hold: o.hold, phases: { glance: [0, 0.5], away: [0.5, 1.3], beat: [1.3, T - 0.17], anticipation: [T - 0.17, T], accent: [T, T + 0.12], settle: [T + 0.12, T + 0.5], hold: [T + 0.5, d] },
      hands: { R: [[T + 0.02, "open"]], L: [[T + 0.02, "open"]] },
      keys: [[0.16, { hturn: sd * 2.4, htilt: sd * 0.05, nod: 0.02 }, "out"], [0.48, { hturn: sd * 2.3 }],
        [0.8, { hturn: -sd * 0.15, nod: -0.04, htilt: -sd * 0.06 }, "inOut"], [1.3, { hturn: -sd * 0.1, nod: -0.05 }],
        [T - 0.17, { hturn: -sd * 0.12, sq: 1, drop: 0, nod: -0.04 }],
        [T, { sq: 0.88, drop: 0.06, nod: 0.12, hturn: sd * 0.2, ...both(A(0.08, 0.05, 0.1, 0.15)) }, "inOut"],                              // the squash, 5 frames
        [T + 0.12, { sq: 1.12, drop: 0, rootY: 0.09, nod: -0.12, hturn: sd * 2.5, lean: -0.1, ...both(A(1.0, 0.3, 1.45, 0.45)) }, "snap"],   // the take
        [T + 0.3, { sq: 0.96, rootY: 0, lean: -0.07 }, "in"],
        [T + 0.5, { sq: 1, hturn: sd * 2.3, lean: -0.05, ...both(A(0.7, 0.3, 1.1, 0.45)) }], [d, { hturn: sd * 2.2, ...both(A(0.6, 0.25, 0.95, 0.4)) }]],
      expr: [[0, "neutral", 0.2], [0.75, "sly", 0.25], [T - 0.02, "shocked", 0.08, { take: true }]],
      gaze: [[0.08, 0.5 * sd, 0.05, 0.08], [0.72, -0.3 * sd, 0, 0.1], [T + 0.02, 0.6 * sd, 0.1, 0.04]] }; },
  fall: (o) => { const d = o.dur ?? 1.4;
    return { dur: d, hold: o.hold ?? true, phases: ph(0.55, 0.62, 0.8, d), hands: { R: [[0.1, "open"]], L: [[0.1, "open"]] },
      keys: [[0.15, { ...both(A(1.2, 0.3, 1.6, 0.4)), lean: -0.1, rootY: 0.02 }], [0.55, { drop: 0, lean: -0.2, push: 0, footR: [0, 0, 0], footL: [0, 0, 0] }],
        [0.62, { drop: (P) => P, push: -0.25, lean: -0.35, footR: [0, 0, 0.3], footL: [0, 0, 0.25], sq: 0.92, rootY: 0, ...both(A(0.5, -0.3, 0.6, -0.1)) }, "in"],
        [0.8, { sq: 1, lean: -0.25 }]],
      osc: [{ ch: "aR", i: 0, amp: 0.6, hz: 3, t0: 0.1, t1: 0.6 }, { ch: "aL", i: 0, amp: 0.6, hz: 3, t0: 0.1, t1: 0.6, phase: Math.PI }],
      expr: [[0.1, "shocked", 0.08]] }; },
  sit: (o, P) => { const seat = o.seat ?? 0.46 * P.body, d = o.dur ?? 1.0;
    return { dur: d, hold: o.hold ?? true, phases: ph(0.25, 0.6, 0.85, d),
      keys: [[0.25, { lean: 0.25, drop: 0.06, ...both(A(0.3, 0.5, 0.4, 0.7)) }], [0.6, { drop: P.pelvisY - seat - 0.04, push: -0.9 * P.thigh, lean: 0.12, sq: 0.97 }, "inOut"],
        [0.85, { lean: 0.02, sq: 1, ...both({ at: "low", off: [-0.06, 0.08, 0.05], pole: [1, -0.5, 0] }) }]] }; },
  stand_up: (o, P) => { const d = o.dur ?? 1.0;
    return { dur: d, hold: o.hold ?? true, phases: ph(0.25, 0.7, 0.9, d),
      keys: [[0.25, { lean: 0.35, push: -0.7 * P.thigh, ...both(A(0.25, 0.6, 0.3, 0.8)) }], [0.7, { push: 0, drop: 0, lean: 0.02 }, "inOut"], [0.9, { sq: 1.02, lean: 0, R: "rest", L: "rest" }], [d, { sq: 1 }]] }; },
  pick_up: (o, P) => { const s = o.side || "R", reach = o.reach ?? 0.42, d = o.dur ?? 1.6, drop = o.drop ?? 0.28 * P.body, lean = o.lean ?? 0.55;
    const tgt = charPoint(P, [0.16 * P.body, reach, o.fwd ?? 0.32 * P.body], drop, lean);
    return { dur: d, hold: o.hold ?? true, phases: { anticipation: [0, 0.2], accent: [0.2, 0.62], settle: [0.62, 1.3], hold: [1.3, d], grab: [0.62, 0.62] },
      hands: { [s]: [[0.45, "open"], [0.62, "grip"]] },
      keys: [[0.2, { lean: 0.08, nod: 0.08 }], [0.55, { drop, lean, nod: 0.12, [s]: tgt, [other(s)]: A(0.25, 0.4, 0.2, 0.7) }, "inOut"], [0.68, { drop: drop * 0.98 }],
        [1.3, { drop: 0, lean: 0, nod: 0, [s]: o.end || A(0.15, 0.25, 0.2, 0.5), [other(s)]: "rest" }, "inOut"], [d, {}]],
      gaze: [[0.15, 0.2, -0.8, 0.12], [1.1, null]] }; },
  lift_heavy: (o, P) => { const d = o.dur ?? 2.0, drop = 0.3 * P.body, lean = 0.35;
    return { dur: d, hold: o.hold ?? true, phases: ph(0.35, 1.2, 1.5, d), hands: { R: [[0.32, "grip"]], L: [[0.32, "grip"]] },
      keys: [[0.35, { drop, lean, ...both(charPoint(P, [0.14 * P.body, 0.3, 0.3 * P.body], drop, lean)) }], [1.2, { drop: 0.02, lean: -0.08, ...both(A(0.3, 0.9, 0.4, 1.1)) }, "inOut"], [1.5, { lean: -0.04 }]],
      osc: [{ ch: "sq", amp: 0.01, hz: 8, t0: 0.4, t1: 1.2 }], expr: [[0.3, "determined", 0.2]] }; },
  give: (o) => { const s = o.side || "R", d = o.dur ?? 1.2;
    return { dur: d, hold: o.hold ?? true, phases: ph(0.15, 0.4, 0.6, d), hands: { [s]: [[0.35, o.holding ? "grip" : "open"]] },
      keys: [[0.15, { [s]: A(0.2, -0.2, 0.3, 0.1), lean: -0.02 }], [0.4, { [s]: A(0.35, 1.0, 0.4, 1.2), lean: 0.08 }, "out"], [0.6, { lean: 0.05 }]] }; },
  receive: (o) => { const d = o.dur ?? 1.2;
    return { dur: d, hold: o.hold ?? true, phases: ph(0.15, 0.4, 0.6, d), hands: { R: [[0.3, "open"]], L: [[0.3, "open"]] },
      keys: [[0.15, { ...both(A(0.15, 0.2, 0.2, 0.4)), lean: -0.02 }], [0.4, { ...both(A(0.35, 0.8, 0.6, 1.2)), lean: 0.07 }, "out"], [0.6, { lean: 0.05 }]] }; },
  push: (o) => { const d = o.dur ?? 1.6;
    return { dur: d, hold: o.hold ?? true, phases: ph(0.25, 0.55, 0.8, d), hands: { R: [[0.4, "open"]], L: [[0.4, "open"]] },
      keys: [[0.25, { ...both(A(0.2, 0.6, 0.3, 1.2)), drop: 0.03 }], [0.55, { ...both(A(0.25, 1.35, 0.25, 1.45)), lean: 0.25, push: 0.08, drop: 0.05 }, "out"], [0.8, { lean: 0.22 }]],
      osc: [{ ch: "lean", amp: 0.015, hz: 6, t0: 0.6, t1: d }], expr: [[0.2, "determined", 0.2]] }; },
  pull: (o) => { const d = o.dur ?? 1.6;
    return { dur: d, hold: o.hold ?? true, phases: ph(0.2, 0.5, 0.75, d), hands: { R: [[0.3, "grip"]], L: [[0.3, "grip"]] },
      keys: [[0.2, { ...both(A(0.2, 1.1, 0.2, 1.3)), lean: 0.06 }], [0.5, { ...both(A(0.2, 1.3, 0.2, 1.4)), lean: -0.25, push: -0.1, drop: 0.08 }, "out"], [0.75, { lean: -0.22 }]],
      osc: [{ ch: "lean", amp: 0.02, hz: 3, t0: 0.6, t1: d }], expr: [[0.2, "determined", 0.2]] }; },
  hammer: (o) => { const s = o.side || "R", hits = o.hits || [0.6, 1.2, 1.8], d = o.dur ?? (hits[hits.length - 1] + 0.4);
    const dp = o.drop ?? 0, ln = o.lean ?? 0.14;      // drop and lean: bend over a low target
    const keys = [[0.2, { [s]: A(0.4, 0.5, 0.8, 0.6), lean: 0.04 + ln * 0.3, drop: dp }]];
    for (const h of hits) keys.push([h - 0.3, { [s]: A(1.1, 0.6, 2.5, 0.6), lean: -0.03, nod: -0.02 }, "out"], [h, { [s]: A(0.45, 0.95, 0.55, 0.55), lean: ln, nod: 0.1, drop: dp }, "in"], [h + 0.09, { [s]: A(0.55, 1.0, 0.75, 0.65), lean: 0.11, nod: 0.08 }]);
    keys.push([d, { lean: 0.06, nod: 0.04 }]);
    return { dur: d, hold: o.hold, phases: { anticipation: [0, hits[0] - 0.3], accent: [hits[0] - 0.05, hits[hits.length - 1] + 0.05], settle: [hits[hits.length - 1] + 0.05, d], hold: [d, d] },
      hands: { [s]: [[0, "grip"]] }, keys, expr: [[0.2, "determined", 0.2]], gaze: [[0.1, 0.4, -0.6, 0.1]] }; },
  write: (o) => { const s = o.side || "R", d = o.dur ?? 2.0;
    return { dur: d, hold: o.hold, phases: ph(0.25, 0.45, 0.6, d), hands: { [s]: [[0.3, "fist"]], [other(s)]: [[0.3, "grip"]] },
      keys: [[0.25, { nod: 0.1, [other(s)]: { at: "belly", off: [-0.08, 0.04, 0.16], pole: [1, -0.6, 0] } }], [0.45, { [s]: { at: "belly", off: [-0.02, 0.08, 0.2], pole: [1, -0.6, 0] }, nod: 0.16 }, "out"], [d, {}]],
      osc: [{ ch: "f" + s, i: 0, amp: 0.06, hz: 3, t0: 0.5, t1: d - 0.1 }], gaze: [[0.2, 0, -0.8, 0.1]] }; },
  read: (o) => { const d = o.dur ?? 2.0;
    return { dur: d, hold: o.hold ?? true, phases: ph(0.25, 0.5, 0.7, d), hands: { R: [[0.4, "grip"]], L: [[0.4, "grip"]] },
      keys: [[0.25, { nod: 0.06 }], [0.5, { ...both({ at: "chest", off: [-0.05, -0.08, 0.2], pole: [1, -0.6, 0] }), nod: 0.18 }, "out"], [0.7, { nod: 0.17 }]],
      gaze: [[0.3, 0, -0.75, 0.1]] }; },
  lantern_up: (o) => { const s = o.side || "R", d = o.dur ?? 1.4;      // a dip, then a 14-frame lift out to the side at shoulder height
    return { dur: d, hold: o.hold ?? true, phases: ph(0.2, 0.67, 0.9, d), hands: { [s]: [[0, "grip"]] },
      keys: [[0.2, { [s]: A(0.2, 0.15, 0.25, 0.3), drop: 0.03, nod: 0.04 }], [0.67, { [s]: { at: "side", off: o.off || [-0.18, 0.12, 0.12], pole: [1, -1, -0.2] }, lean: -0.02, nod: -0.03, drop: 0 }, "out"], [0.9, { nod: -0.02 }]] }; },
};

// a preset can take numbers that depend on the body; "fall" lowers the pelvis to sit on the ground
PRESETS.fall = ((base) => (o, P) => { const sp = base(o); for (const k of sp.keys) if (typeof k[1].drop === "function") k[1].drop = P.pelvisY - 0.14 * P.body; return sp; })(PRESETS.fall);

export const PRESET_NAMES = Object.keys(PRESETS);
export { REST };
