// reel.js: what the sheet project shows, as pure data. No DOM and no THREE, so Node can import it and write the
// acting log (tools/acting_log.mjs) from exactly the performances the page renders.
//
// The timeline is a list of segments. A segment is either "flat" (a 2D page drawn with the parts code) or "3d"
// (one or more panels, each a camera on a small stage of the world). Every stage has its own origin far from the
// others, so a panel only ever sees its own actors. Times inside a segment are local (0 = the segment's start);
// cameras are pure functions of local time.
import { CAST } from "./kit/cast_data.js";
import { makeActor } from "./kit/cast/acting/perform.js";
import { B05 } from "./data/b05_line.js";

export const FPS = 30, W = 1080, H = 1920;
const PI = Math.PI;
const lerp = (a, b, u) => a + (b - a) * u;
const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
const smooth = (t, a, b) => { const u = clamp((t - a) / ((b - a) || 1e-9), 0, 1); return u * u * (3 - 2 * u); };
const add = (o, p) => [o[0] + p[0], o[1] + p[1], o[2] + p[2]];

let stageCount = 0;
const newStage = () => [60 * stageCount++, 0, 0];
// the yaw that shows a character at x, z the drawing `view` (0 front, PI/4 three-quarter, ...) to a camera at cx, cz
const facing = (x, z, cx, cz, view) => Math.atan2(cx - x, cz - z) + view;
const cam = (pos, look, fov) => ({ pos, look, fov });
const SHORT = { randall: "Randall", rival: "Rival", carpenter: "Carpenter", surveyor: "Surveyor", townswoman: "Townswoman", elder: "Elder", child: "Child" };

// ------------------------------------------------------------------ the sheet pages (3D)
const VIEWS6 = [["front", 0], ["3/4", PI / 4], ["profile", PI / 2], ["back", PI], ["profile L", -PI / 2], ["3/4 L", -PI / 4]];
function rowPanel(rect, castIds, { views = null, spacing = 0.72, height = 2.2, eye = 1.0 } = {}) {
  const O = newStage(), actors = [];
  const n = views ? views.length : castIds.length, width = spacing * n;
  const aspect = rect[2] / rect[3], d = 9, viewH = Math.max(height, width / aspect * 1.04);
  const fov = 2 * Math.atan(viewH / 2 / d) * 180 / PI;
  const C = add(O, [0, 0, d]);
  for (let i = 0; i < n; i++) {
    const x = O[0] + (i - (n - 1) / 2) * spacing, z = O[2];
    const id = views ? castIds[0] : castIds[i], v = views ? views[i][1] : 0;
    actors.push({ key: `${id}@${O[0]}#${i}`, cast: id, label: views ? views[i][0] : SHORT[id] || id,
      perf: { place: { pos: [x, 0, z], yaw: facing(x, z, C[0], C[2], v) }, noAutoBlink: true, energy: 0.6 } });
  }
  return { rect, origin: O, actors, cam: () => cam([O[0], eye, O[2] + d], [O[0], eye - 0.08, O[2]], fov), labels: actors.map((a) => a.label) };
}
function headPanel(rect, castId, view) {
  const O = newStage(), P0 = CAST[castId].body || {}, Hh = P0.height || 1.8, d = 3.2, viewH = 1.45;
  const fov = 2 * Math.atan(viewH / 2 / d) * 180 / PI, C = add(O, [0, 0, d]);
  return { rect, origin: O, cam: () => cam([O[0], Hh - 0.42, O[2] + d], [O[0], Hh - 0.48, O[2]], fov),
    actors: [{ key: `${castId}@${O[0]}h`, cast: castId, label: view[0], perf: { place: { pos: O, yaw: facing(O[0], O[2], C[0], C[2], view[1]) }, noAutoBlink: true, energy: 0.5 } }] };
}
const TOP = [0, 0, 1080, 960], BOT = [0, 960, 1080, 960];

const SHEET = [
  { id: "S1", title: "The cast", panels: [rowPanel(TOP, ["randall", "rival", "carpenter", "surveyor"], { spacing: 0.9 }), rowPanel(BOT, ["townswoman", "elder", "child"], { spacing: 0.95 })] },
  { id: "S2", title: "Views: Randall, the rival", panels: [rowPanel(TOP, ["randall"], { views: VIEWS6 }), rowPanel(BOT, ["rival"], { views: VIEWS6 })] },
  { id: "S3", title: "Views: the townswoman, the carpenter", panels: [rowPanel(TOP, ["townswoman"], { views: VIEWS6 }), rowPanel(BOT, ["carpenter"], { views: VIEWS6, spacing: 0.8 })] },
  { id: "S4", title: "Views: the surveyor, the elder", panels: [rowPanel(TOP, ["surveyor"], { views: VIEWS6 }), rowPanel(BOT, ["elder"], { views: VIEWS6 })] },
  { id: "S5", title: "Views: the child; Randall's head", panels: [rowPanel(TOP, ["child"], { views: VIEWS6, spacing: 0.6, height: 1.6, eye: 0.8 }),
    headPanel([0, 960, 360, 960], "randall", VIEWS6[0]), headPanel([360, 960, 360, 960], "randall", VIEWS6[1]), headPanel([720, 960, 360, 960], "randall", VIEWS6[2])] },
];
const FLAT = [
  { id: "S6", title: "Expressions (Randall)", flat: "expressions" },
  { id: "S7", title: "Mouth shapes (Randall, the townswoman)", flat: "mouths" },
  { id: "S8", title: "Hands", flat: "hands" },
  { id: "S9", title: "Parts: hair, beards, hats, noses, props", flat: "parts" },
];
const PAGE = 1.0;      // seconds a sheet page holds

// ------------------------------------------------------------------ the reel (3D)
const FULL = [0, 0, 1080, 1920];
function seg(id, title, dur, light, panels, extra = {}) { return { id, title, dur, light, panels, ...extra }; }
// a walking actor's root at local time t (for cameras that follow)
const rootAt = (actor, t) => actor.at(t, null).place.pos;

// R1: Randall walks across in profile, stops, turns to camera, hands on hips
function R1() {
  const O = newStage();
  const perf = { place: { pos: add(O, [-2.4, 0, 0]), yaw: PI / 2 },
    walks: [{ t0: 0.5, path: [[O[0] - 2.4, 0], [O[0] + 1.8, 0]], speed: 1.1, startFoot: "R" }], expr: [[0, "neutral", 0.2], [5.4, "proud", 0.3]] };
  const probe = makeActor(CAST.randall, perf), t1 = probe.walks[0].t1;
  perf.turns = [{ t: t1 + 0.25, yaw: 0, dur: 0.55 }];
  perf.clips = [{ t: t1 - 0.3, preset: "stop" }, { t: t1 + 0.2, preset: "turn" }, { t: t1 + 0.9, preset: "hands_on_hips", opts: { hold: true } }];
  const a = makeActor(CAST.randall, perf);
  const camF = (t) => { const x = clamp(rootAt(a, t)[0], O[0] - 1.6, O[0] + 1.6); return cam([x, 1.05, O[2] + 5.2], [x, 0.95, O[2]], 42); };
  return seg("R1", "Walk: profile, stop, turn", 7.0, "day", [{ rect: FULL, origin: O, cam: camF, actors: [{ key: "R1.randall", cast: "randall", actorObj: a }] }], { set: "field" });
}
// R2: the townswoman walks a curve from the back toward the camera, turns and waves
function R2() {
  const O = newStage();
  const perf = { walks: [{ t0: 0.4, path: [[O[0] - 1.7, -3.0], [O[0] + 0.2, -2.2], [O[0] + 0.8, -0.9], [O[0] + 0.2, 0.5]], speed: 1.15, startFoot: "L" }],
    expr: [[0, "neutral", 0.2], [4.6, "happy", 0.3]] };
  const probe = makeActor(CAST.townswoman, perf), t1 = probe.walks[0].t1;
  perf.turns = [{ t: t1 + 0.15, yaw: 0, dur: 0.45 }];
  perf.clips = [{ t: t1 - 0.3, preset: "stop" }, { t: t1 + 0.7, preset: "wave", opts: { side: "R", dur: 1.6 } }];
  const a = makeActor(CAST.townswoman, perf);
  return seg("R2", "Walk: a curve toward camera, wave", Math.max(6.5, t1 + 2.6), "day",
    [{ rect: FULL, origin: O, cam: () => cam([O[0] + 0.2, 1.4, O[2] + 6.6], [O[0] - 0.1, 0.95, O[2] - 1.2], 34), actors: [{ key: "R2.townswoman", cast: "townswoman", actorObj: a }] }], { set: "field" });
}
// R3: the rival strolls in, stops, faces front, glances at Randall, looks away, takes; shocked hold; fist shake
function R3() {
  const O = newStage();
  const rp = { place: { pos: add(O, [0.75, 0, -1.3]), yaw: -0.45 }, clips: [{ t: 0, preset: "hands_on_hips", opts: { hold: true } }], expr: [[0, "sly", 0]] };
  const perf = { walks: [{ t0: 0.3, path: [[O[0] - 2.6, 0.4], [O[0] - 0.85, 0.4]], speed: 1.0, style: "stroll", startFoot: "R" }], expr: [[0, "neutral", 0]] };
  const probe = makeActor(CAST.rival, perf), t1 = probe.walks[0].t1;
  const tTake = t1 + 0.35;
  perf.turns = [{ t: t1 - 0.05, yaw: 0, dur: 0.5 }];
  perf.clips = [{ t: t1 - 0.25, preset: "stop" }, { t: tTake, preset: "double_take", opts: { look: 1, beat: 0.55, hold: true } },
    { t: tTake + 3.2, preset: "fist_shake", opts: { side: "L", dur: 1.3, wind: 0.3 } }];
  const a = makeActor(CAST.rival, perf), b = makeActor(CAST.randall, rp);
  const dur = Math.max(6.6, tTake + 4.9);
  const camF = (t) => { const u = smooth(t, 0.6, dur - 1.2); return cam([lerp(O[0] - 0.05, O[0] - 0.15, u), lerp(1.3, 1.45, u), lerp(O[2] + 6.8, O[2] + 5.5, u)], [lerp(O[0] - 0.05, O[0] - 0.15, u), lerp(1.0, 1.2, u), O[2] - 0.4], lerp(42, 40, u)); };
  return seg("R3", "Double take, one shot", dur, "day", [{ rect: FULL, origin: O, cam: camF,
    actors: [{ key: "R3.rival", cast: "rival", actorObj: a }, { key: "R3.randall", cast: "randall", actorObj: b }] }], { set: "field", take: tTake });
}
// R4: dusk; Randall picks a lantern up off the ground and raises it; the carpenter hammers a stake behind him
function R4() {
  const O = newStage();
  const tPick = 0.8, tGrab = tPick + 0.62;
  const lantern = { id: "lantern", kind: "lantern", rest: [0, 0.43, 0], events: [{ t: tGrab, hold: "R" }], opts: { lit: true } };
  const perf = { place: { pos: add(O, [0.2, 0, 0]), yaw: 0.55 }, props: [lantern],
    clips: [{ t: tPick, preset: "pick_up", opts: { side: "R", reach: 0.43, hold: true } }, { t: 3.0, preset: "lantern_up", opts: { side: "R", hold: true, keep: true } },
      { t: 4.6, preset: "look_around", opts: { dur: 2.1 } }],
    expr: [[0, "neutral", 0.2], [0.5, "determined", 0.3], [4.5, "worried", 0.3]] };
  const a = makeActor(CAST.randall, perf);
  const g = a.handWorld(tGrab, "R"); lantern.rest = [g[0], 0.43, g[2]];
  const stakeAt = (y) => add(O, [-1.1, y, -1.9]);
  const stake = { id: "stake", kind: "stake", rest: stakeAt(0.46), events: [{ t: 2.2, at: stakeAt(0.44) }, { t: 4.7, at: stakeAt(0.42) }, { t: 6.8, at: stakeAt(0.41) }] };
  const hammer = { id: "hammer", kind: "hammer", rest: add(O, [-1.6, 0.05, -2.0]), events: [{ t: 0, hold: "R" }] };
  const c = makeActor(CAST.carpenter, { place: { pos: add(O, [-1.75, 0, -2.3]), yaw: PI / 2 }, props: [hammer, stake],
    clips: [{ t: 0.3, preset: "hammer", opts: { drop: 0.22, lean: 0.5 } }, { t: 2.9, preset: "hammer", opts: { drop: 0.22, lean: 0.5 } }, { t: 5.3, preset: "hammer", opts: { hits: [0.6, 1.2], drop: 0.22, lean: 0.5 } }] });
  return seg("R4", "Grip: a lantern at dusk; a hammer", 7.5, "dusk", [{ rect: FULL, origin: O,
    cam: (t) => cam([O[0] + 0.25 - 0.1 * smooth(t, 0, 7.5), 1.25, O[2] + 4.4], [O[0] - 0.35, 0.85, O[2] - 0.6], 46),
    actors: [{ key: "R4.randall", cast: "randall", actorObj: a }, { key: "R4.carpenter", cast: "carpenter", actorObj: c }] }], { set: "field", lanternOf: "R4.randall" });
}
// R5: Randall says the pilot's B05 line in a medium close-up (the local stand-in voice)
function R5() {
  const O = newStage(), off = 0.6;
  const line = { offset: off, text: B05.text, words: B05.words, chars: B05.chars };
  const w = (name) => B05.words.find((x) => x.w.toLowerCase().startsWith(name)).s + off;
  const a = makeActor(CAST.randall, { place: { pos: O, yaw: 0.85 }, lines: [line],
    clips: [{ t: w("straight") - 0.26, preset: "point", opts: { side: "R", dir: [0.2, 0.22, 0.95], dur: 0.95 } }, { t: w("worthless") - 0.3, preset: "fist_shake", opts: { side: "R", dur: 1.2 } }],
    expr: [[0, "frustrated", 0.2], [w("worthless") - 0.15, "angry", 0.15]] });
  return seg("R5", "Lip sync: one line", 4.0, "day", [{ rect: FULL, origin: O,
    cam: () => cam([O[0] - 0.04, 1.48, O[2] + 2.75], [O[0] - 0.04, 1.38, O[2]], 38),
    actors: [{ key: "R5.randall", cast: "randall", actorObj: a }] }], { set: "field", audio: { id: "b05", src: "assets/b05_standin.wav", at: off, dur: 2.6 }, line });
}
// R6: four characters run a parade of presets, one panel each, with the preset's name under each panel
function R6() {
  const runs = [
    ["surveyor", [[0.4, "think"], [2.6, "idea"], [4.3, "explain", { dur: 2.0 }], [6.8, "present", { hold: false }], [8.4, "nod_yes"]]],
    ["townswoman", [[0.4, "laugh"], [2.6, "clap"], [4.5, "celebrate"], [6.3, "bow"], [8.2, "beckon"]]],
    ["elder", [[0.4, "sigh"], [2.4, "shake_no"], [4.0, "scratch_head"], [6.0, "facepalm"], [8.0, "shrug"]]],
    ["child", [[0.4, "hop"], [1.7, "cheer"], [3.4, "wave", { side: "L" }], [5.4, "panic"], [7.4, "cower"]]],
  ];
  const rects = [[0, 0, 540, 960], [540, 0, 540, 960], [0, 960, 540, 960], [540, 960, 540, 960]];
  const panels = runs.map(([id, list], i) => {
    const O = newStage(), Hh = (CAST[id].body || {}).height || 1.8, d = 4.6, fov = 2 * Math.atan((Hh + 0.55) / 2 / d) * 180 / PI;
    const a = makeActor(CAST[id], { place: { pos: O, yaw: 0.3 * (i % 2 ? -1 : 1) }, clips: list.map(([t, p, o]) => ({ t, preset: p, opts: o || {} })) });
    return { rect: rects[i], origin: O, cam: () => cam([O[0], Hh * 0.55, O[2] + d], [O[0], Hh * 0.5 + 0.05, O[2]], fov),
      actors: [{ key: "R6." + id, cast: id, actorObj: a }], tag: "R6." + id };
  });
  return seg("R6", "Preset parade", 10.0, "day", panels, { set: "field" });
}

// ------------------------------------------------------------------ the timeline
export const SEGMENTS = [];
{
  let t = 0;
  for (const s of SHEET) { SEGMENTS.push({ ...s, kind: "3d", light: "studio", dur: PAGE, t0: t, sheet: true }); t += PAGE; }
  for (const s of FLAT) { SEGMENTS.push({ ...s, kind: "flat", dur: PAGE, t0: t, sheet: true }); t += PAGE; }
  for (const mk of [R1, R2, R3, R4, R5, R6]) { const s = mk(); s.dur = Math.ceil(s.dur * FPS) / FPS; SEGMENTS.push({ ...s, kind: "3d", t0: +t.toFixed(4) }); t += s.dur; }
}
export const DURATION = +SEGMENTS.reduce((a, s) => a + s.dur, 0).toFixed(3);
// every actor gets an object: sheet actors are made here from their perf
for (const s of SEGMENTS) for (const p of s.panels || []) for (const ac of p.actors) if (!ac.actorObj) ac.actorObj = makeActor(CAST[ac.cast], ac.perf);
export const segmentAt = (t) => SEGMENTS.find((s) => t >= s.t0 && t < s.t0 + s.dur) || SEGMENTS[SEGMENTS.length - 1];
export const camArr = (c) => c.pos;
export { CAST };
