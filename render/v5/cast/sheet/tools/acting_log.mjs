// tools/acting_log.mjs: the per-frame acting log of the test reel, from the same performances the page renders.
//   node render/v5/cast/sheet/tools/acting_log.mjs [name]      (name defaults to r1; run sync.mjs first)
// Writes out/acting_log_<name>.jsonl (one line per actor per frame, perform.js logLine plus the segment and
// global time) and out/acting_log_<name>_summary.json with the numbers the step 6 acting check reads:
//   planted-foot slide, rig faults, m/b/p closures in frames, the mouth's lead on the voice, the expression at
//   each gesture's accent, blinks, and the double take's phases.
import { mkdirSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { SEGMENTS, FPS } from "../reel.js";
import { logLine } from "../kit/cast/acting/perform.js";
import { visemeKeys } from "../kit/cast/face.js";

const here = dirname(fileURLToPath(import.meta.url)), out = join(here, "..", "out");
const name = process.argv[2] || "r1";
mkdirSync(out, { recursive: true });
const lines = [], summary = { name, fps: FPS, segments: {} };
const r3 = (x) => Math.round(x * 1000) / 1000;

for (const s of SEGMENTS) {
  if (s.sheet) continue;
  const S = (summary.segments[s.id] = { title: s.title, t0: s.t0, dur: s.dur, actors: {} });
  for (const p of s.panels) for (const ac of p.actors) {
    const A = (S.actors[ac.key] = { cast: ac.cast, frames: 0, faults: 0, faultKinds: {}, maxPlantedSlide_m: 0, plantedFrames: 0, steps: 0, blinks: 0, views: {}, accents: [], presets: {} });
    let prev = null, prevBlink = 0, prevMouth = null, run = 0;
    const runs = [];
    const n = Math.round(s.dur * FPS);
    for (let f = 0; f < n; f++) {
      const t = f / FPS, e = ac.actorObj.at(t, p.cam(t).pos), L = logLine(ac.key, e, { seg: s.id, T: r3(s.t0 + t), f });
      lines.push(JSON.stringify(L));
      A.frames++; A.views[L.view] = (A.views[L.view] || 0) + 1;
      if (L.faults.length) { A.faults++; for (const x of L.faults) { const k = x.type || x.kind || String(x); A.faultKinds[k] = (A.faultKinds[k] || 0) + 1; } }
      // a planted foot: in contact on this frame and the last; its contact point must not move
      for (const sd of ["R", "L"]) {
        const a = L.feet[sd];
        if (prev && a.contact && prev.feet[sd].contact && (a.phase === "flat" || a.phase === "heel_off") && a.phase === prev.feet[sd].phase) {
          const b = prev.feet[sd].at, d = Math.hypot(a.at[0] - b[0], a.at[2] - b[2]);
          A.plantedFrames++; if (d > A.maxPlantedSlide_m) { A.maxPlantedSlide_m = r3(d); A.worstSlideAt = L.T; }
        }
        if (prev && a.contact && !prev.feet[sd].contact) A.steps++;
      }
      if (L.blink > 0.9 && prevBlink <= 0.9) A.blinks++;
      prevBlink = L.blink;
      for (const pr of L.presets) {
        A.presets[pr.name] = A.presets[pr.name] || { from: L.T };
        A.presets[pr.name].to = L.T;
        if (pr.phase === "accent" && !(prev && prev.presets.some((q) => q.name === pr.name && q.phase === "accent"))) A.accents.push({ T: L.T, preset: pr.name, expr: L.expr, mouth: L.mouth, hands: L.hands });
      }
      // mouth runs (for m/b/p closures)
      const mk = L.mouth + (L.closed ? "*" : "");      // runs of the same shape; "MBP*" = the lips really shut
      if (mk === prevMouth) run++; else { if (prevMouth) runs.push({ mouth: prevMouth, frames: run, from: r3(s.t0 + (f - run) / FPS), word: prev && prev.word }); run = 1; prevMouth = mk; }
      prev = L;
    }
    if (prevMouth) runs.push({ mouth: prevMouth, frames: run });
    const talking = runs.filter((r) => r.mouth !== "rest");
    if (talking.length) {
      A.lipSync = { visemeRuns: talking.length, mbpClosed: runs.filter((r) => r.mouth === "MBP*").map((r) => ({ at: r.from, frames: r.frames, word: r.word })), shortest: Math.min(...talking.map((r) => r.frames)) };
    }
  }
  // the line: the mouth's lead on each word (the first non-rest frame against the word's start in the voice)
  if (s.line) {
    const keys = visemeKeys(s.line), lead = [];
    for (const w of s.line.words) {
      const k = keys.find((x) => x.word === w.w);
      lead.push({ word: w.w, voice: r3(s.t0 + s.line.offset + w.s), mouthKey: k ? r3(s.t0 + k.t0) : null });
    }
    // where the mouth shape has fully landed for each word, in frames ahead of the voice (the target is 1)
    const mine = lines.map((x) => JSON.parse(x)).filter((x) => x.seg === s.id && x.mouth !== "rest");
    // per viseme key: a key shorter than the blend is passed through (the next shape takes over before it lands)
    const keyRows = keys.map((k) => {
      const at = s.t0 + k.t0, f = mine.find((x) => x.mouth === k.v && x.landed && x.T >= at - 0.15 && x.T <= at + 0.1);
      return { v: k.v, word: k.word, voice: r3(at), dur: r3(k.t1 - k.t0), landedAt: f ? f.T : null, leadFrames: f ? Math.round((at - f.T) * FPS * 10) / 10 : null };
    });
    const landed = keyRows.filter((k) => k.leadFrames != null);
    S.lipKeys = keyRows;
    S.lipLead = { keys: keyRows.length, landed: landed.length, passedThrough: keyRows.length - landed.length,
      leadFramesMin: Math.min(...landed.map((k) => k.leadFrames)), leadFramesMax: Math.max(...landed.map((k) => k.leadFrames)) };
    S.line = { text: s.line.text, audioAt: r3(s.t0 + s.audio.at), words: lead, targetLeadFrames: 1 };
  }
  if (s.take != null) S.doubleTake = { clipAt: r3(s.t0 + s.take), note: "phases are in the actor's presets and accents" };
}
// totals
let worst = 0, faults = 0;
for (const s of Object.values(summary.segments)) for (const a of Object.values(s.actors)) { worst = Math.max(worst, a.maxPlantedSlide_m); faults += a.faults; }
summary.totals = { maxPlantedSlide_m: worst, faultFrames: faults, lines: lines.length };
writeFileSync(join(out, `acting_log_${name}.jsonl`), lines.join("\n") + "\n");
writeFileSync(join(out, `acting_log_${name}_summary.json`), JSON.stringify(summary, null, 1) + "\n");
console.log(JSON.stringify(summary.totals), "->", `out/acting_log_${name}.jsonl`);
