#!/usr/bin/env node
// direct.mjs: the director engine's one command. Compiles episodes/<id>/04_script/scene_plan.json into a
// HyperFrames project (no scene code per episode), and runs the steps around it.
//
//   node render/studio/director/direct.mjs build  <episode> [--out DIR] [--res 540x960] [--slate TEXT] [--no-sound] [--force]
//   node render/studio/director/direct.mjs probe  <episode> [--at t1,t2,...]          where every landing puts the cast
//   node render/studio/director/direct.mjs snap   <episode> --at t1,t2,... [--dir DIR]   stills from the built project, plus a contact sheet
//   node render/studio/director/direct.mjs render <episode> --name animatic_r3 [--quality draft]   render, motion gate, acting log
//   node render/studio/director/direct.mjs log    <episode> [--name NAME]               the per-frame acting log and its summary
//
// <episode> is episodes/<id> (or just <id>). The project goes to episodes/<id>/04b_animatic/project/ (generated,
// gitignored). Renders go to episodes/<id>/04b_animatic/<name>.mp4 and are never overwritten.
import { readFileSync, writeFileSync, existsSync, mkdirSync, rmSync, cpSync, copyFileSync, readdirSync, statSync } from "node:fs";
import { dirname, join, resolve, relative } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { homedir } from "node:os";

const HERE = dirname(fileURLToPath(import.meta.url));
const LIB = resolve(HERE, "..");                      // render/studio
const REPO = resolve(LIB, "..", "..");
const CASTLIB = join(LIB, "cast");
const PY = join(REPO, ".venv", "Scripts", "python.exe");
const HF_CLI = process.env.HYPERFRAMES_CLI || join(homedir(), ".claude", "skills", "hyperframes", "scripts", "plugin-cli.mjs");
const HF = (args, opts = {}) => run(process.execPath, [HF_CLI, "--cli-version", "0.10.23", ...args], opts);
const ENGINE = "director/1";

// ------------------------------------------------------------------ small helpers
function run(cmd, args, { cwd = REPO, quiet = false, allowFail = false } = {}) {
  const r = spawnSync(cmd, args, { cwd, encoding: "utf8", maxBuffer: 1 << 28, stdio: quiet ? "pipe" : "inherit", shell: false });
  if (r.status !== 0 && !allowFail) { if (quiet) process.stderr.write((r.stdout || "") + (r.stderr || "")); throw new Error(`${cmd} ${args.join(" ")} exited ${r.status}`); }
  return r;
}
function parseArgs(argv) {
  const o = { _: [] };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a.startsWith("--")) { const k = a.slice(2); const n = argv[i + 1]; if (n === undefined || n.startsWith("--")) o[k] = true; else { o[k] = n; i++; } }
    else o._.push(a);
  }
  return o;
}
const readJSON = (p) => JSON.parse(readFileSync(p, "utf8").replace(/^﻿/, ""));
const normWord = (w) => w.toLowerCase().replace(/[^a-z0-9'\-]/g, "");
function episodeDir(arg) {
  const p = existsSync(arg) ? resolve(arg) : join(REPO, "episodes", arg);
  if (!existsSync(join(p, "04_script", "scene_plan.json"))) throw new Error(`no 04_script/scene_plan.json in ${p}`);
  return p;
}

// ------------------------------------------------------------------ the cast library, presets and expressions (Node imports the same modules)
async function library() {
  const { PRESETS } = await import(pathToFileURL(join(CASTLIB, "acting", "presets.js")).href);
  const { EXPRESSIONS } = await import(pathToFileURL(join(CASTLIB, "face.js")).href);
  const cast = {};
  for (const f of readdirSync(join(CASTLIB, "cast")).filter((x) => x.endsWith(".json"))) { const c = readJSON(join(CASTLIB, "cast", f)); cast[c.id] = c; }
  return { PRESETS, EXPRESSIONS: new Set(EXPRESSIONS), cast };
}
const PIECES = new Set(["ground", "flat", "lawn", "road", "kenney", "house_victorian", "rail_fence", "stake_line", "dash_line", "band", "lantern_post"]);
const VFX = new Set(["dust_motes", "dust_burst", "rain"]);
const TRANSITIONS = new Set(["start", "continuous", "cut_on_action", "relight", "lapse", "push_through", "wipe", "match_cut", "dissolve", "rewind"]);
const HOWS = new Set(["drop", "rise", "sink", "scale", "grow", "retract", "fade", "build", "unbuild"]);

function deepMerge(a, b) {
  if (b === undefined) return a;
  if (b === null) return undefined;                    // a null in a variation removes the part (an apron, a hat)
  if (typeof a !== "object" || typeof b !== "object" || Array.isArray(a) || Array.isArray(b)) return b;
  const o = { ...a }; for (const k in b) o[k] = deepMerge(a[k], b[k]); return o;
}

// ------------------------------------------------------------------ compile: the plan, resolved into plain data
export async function compile(epDir) {
  const plan = readJSON(join(epDir, "04_script", "scene_plan.json"));
  const words = readJSON(join(epDir, plan.words));
  const lib = await library();
  const errs = [];
  if (plan.engine !== ENGINE) errs.push(`plan.engine is ${JSON.stringify(plan.engine)}, the engine is ${ENGINE}`);
  // the word clock: "B05:worthless" (exact, then normalised; "#2" for the second time the word is said in the beat)
  const wordIdx = new Map();
  for (const w of words) for (const k of [`${w.beat}:${w.w}`, `${w.beat}:${normWord(w.w)}`]) { const list = wordIdx.get(k) || []; if (!list.includes(w)) list.push(w); wordIdx.set(k, list); }
  const word = (ref) => {
    const [k, n] = ref.split("#"), [b, w] = k.split(":");
    const list = wordIdx.get(`${b}:${w}`) || wordIdx.get(`${b}:${normWord(w || "")}`);
    const hit = list && list[(+n || 1) - 1];
    if (!hit) { errs.push(`word ${ref} is not in ${plan.words}`); return { s: 0, e: 0 }; }
    return hit;
  };
  const timeOf = (t, lead) => (typeof t === "string" ? word(t).s - (lead ?? 0) : t);

  // the cast: roles -> cast members (with optional variations)
  const CASTDATA = {};
  for (const [role, spec] of Object.entries(plan.cast || {})) {
    const s = typeof spec === "string" ? { cast: spec } : spec, base = lib.cast[s.cast];
    if (!base) { errs.push(`cast ${role}: no cast member ${s.cast} in render/studio/cast/cast/`); continue; }
    CASTDATA[role] = { ...deepMerge(base, s.vary || {}), id: role === s.cast ? s.cast : `${s.cast}~${role}` };
  }
  for (const role of Object.keys(plan.blocking || {})) if (!CASTDATA[role]) errs.push(`blocking role ${role} has no cast entry`);

  // acting: word references resolved to film seconds; presets and expressions checked against the library
  const acting = {};
  for (const [role, a] of Object.entries(plan.acting || {})) {
    if (!plan.blocking[role]) errs.push(`acting for ${role}, who has no blocking`);
    const clips = (a.clips || []).map((c) => {
      if (!lib.PRESETS[c.preset]) errs.push(`${role}: no acting preset ${c.preset}`);
      return { t: +timeOf(c.t ?? c.word, c.lead ?? 0.25).toFixed(3), preset: c.preset, opts: c.opts || {} };
    });
    const expr = (a.expr || []).map(([t, n, b]) => {
      if (!lib.EXPRESSIONS.has(n)) errs.push(`${role}: no expression ${n}`);
      return [+timeOf(t, 0.15).toFixed(3), n, b ?? 0.25];
    });
    const props = (a.props || []).map((p) => ({ ...p, events: (p.events || []).map((e) => ({ ...e, t: +timeOf(e.t, e.lead ?? 0).toFixed(3) })) }));
    acting[role] = { ...a, clips, expr, props, gaze: a.gaze || [] };
  }
  // lines: a role speaks a beat's words (lip sync from the word clock)
  for (const ln of plan.lines || []) {
    const ws = words.filter((w) => w.beat === ln.beat).map((w) => ({ w: w.w, s: w.s, e: w.e }));
    if (!ws.length) { errs.push(`line ${ln.who} ${ln.beat}: no words`); continue; }
    acting[ln.who] = acting[ln.who] || { clips: [], expr: [], props: [], gaze: [] };
    (acting[ln.who].lines = acting[ln.who].lines || []).push({ offset: 0, beat: ln.beat, text: ws.map((w) => w.w).join(" "), words: ws });
  }
  // the set, VFX and transitions
  for (const p of plan.set?.pieces || []) {
    if (!PIECES.has(p.type)) errs.push(`set piece ${p.id}: unknown type ${p.type}`);
    for (const e of p.events || []) if (!HOWS.has(e.how) || !["enter", "exit"].includes(e.do)) errs.push(`set piece ${p.id}: event ${JSON.stringify(e)} needs do enter|exit and a known how`);
  }
  for (const v of plan.vfx || []) if (!VFX.has(v.type)) errs.push(`vfx: unknown type ${v.type}`);
  for (const sc of plan.scenes) if (!TRANSITIONS.has(sc.transition_in.type)) errs.push(`${sc.id}: transition ${sc.transition_in.type} is not on the allowed list`);
  // camera keys may land on a word given as "word" (plan_check checks the landing lead)
  return { plan: { ...plan, acting }, CASTDATA, words, errs };
}

// temp captions: the stand-in lines split at sentence ends, timed from the word clock
function captions(epDir, plan, words) {
  const sd = join(epDir, "04b_animatic", "standin"), out = [];
  const beats = existsSync(join(sd, "beats.json")) ? readJSON(join(sd, "beats.json")) : [];
  for (const b of beats) {
    const bw = words.filter((w) => w.beat === b.id), f = join(sd, `${b.id}.txt`);
    if (!existsSync(f)) continue;
    const text = readFileSync(f, "utf8").replace(/^﻿/, "").split(/\r?\n/).filter((l) => l.trim()).join(" ");
    let i = 0;
    for (const s of text.split(/(?<=[.!?])\s+/).map((x) => x.trim()).filter(Boolean)) {
      const n = s.split(/\s+/).length, ws = bw.slice(i, i + n); i += n;
      if (ws.length) out.push({ text: s, t0: ws[0].s, t1: ws[ws.length - 1].e });
    }
  }
  return out;
}

// ------------------------------------------------------------------ the kit: everything the page loads, copied into the project
function importsOf(file) {
  const src = readFileSync(file, "utf8"), out = [];
  for (const m of src.matchAll(/(?:import|export)\s[^"']*?from\s*["'](\.[^"']+)["']/g)) out.push(m[1]);
  return out;
}
function syncKit(project, plan) {
  const kit = join(project, "kit");
  rmSync(kit, { recursive: true, force: true }); mkdirSync(kit, { recursive: true });
  // the cast library (without the sheet project and the cast data, which goes into plan_data.js)
  for (const f of readdirSync(CASTLIB, { withFileTypes: true })) {
    if (["sheet", "cast"].includes(f.name)) continue;
    if (f.isDirectory()) cpSync(join(CASTLIB, f.name), join(kit, "cast", f.name), { recursive: true });
    else if (f.name.endsWith(".js")) cpSync(join(CASTLIB, f.name), join(kit, "cast", f.name));
  }
  // the director's page modules
  for (const f of readdirSync(HERE, { withFileTypes: true })) {
    if (f.isFile() && f.name.endsWith(".js")) cpSync(join(HERE, f.name), join(kit, "director", f.name));
  }
  cpSync(join(HERE, "sets"), join(kit, "director", "sets"), { recursive: true });
  // Three.js, its add-ons (only the files the page imports, followed recursively) and GSAP
  mkdirSync(join(kit, "vendor", "three"), { recursive: true });
  for (const f of ["three.module.js", "three.core.js", "LICENSE"]) copyFileSync(join(REPO, "render", "vendor", "three", f), join(kit, "vendor", "three", f));
  copyFileSync(join(REPO, "render", "vendor", "gsap.min.js"), join(kit, "vendor", "gsap.min.js"));
  const jsm = join(REPO, "node_modules", "three", "examples", "jsm");
  const todo = ["loaders/GLTFLoader.js", "postprocessing/EffectComposer.js", "postprocessing/RenderPass.js", "postprocessing/UnrealBloomPass.js",
    "postprocessing/BokehPass.js", "postprocessing/OutputPass.js", "postprocessing/ShaderPass.js"], seen = new Set();
  while (todo.length) {
    const rel = todo.pop(); if (seen.has(rel)) continue; seen.add(rel);
    const src = join(jsm, rel); if (!existsSync(src)) throw new Error(`three add-on missing: ${rel} (run npm ci)`);
    mkdirSync(dirname(join(kit, "vendor", "three-addons", rel)), { recursive: true }); copyFileSync(src, join(kit, "vendor", "three-addons", rel));
    for (const imp of importsOf(src)) todo.push(relative(jsm, resolve(dirname(src), imp)).replace(/\\/g, "/"));
  }
  // set kits: only the models the plan places, with the kit's licence and textures
  for (const p of plan.set?.pieces || []) {
    if (p.type !== "kenney") continue;
    const k = p.kit ?? "city-kit-suburban", from = join(HERE, "kits", "kenney", k), to = join(kit, "sets", "kenney", k);
    mkdirSync(to, { recursive: true });
    for (const it of p.items) copyFileSync(join(from, `${it.model}.glb`), join(to, `${it.model}.glb`));
    cpSync(join(from, "Textures"), join(to, "Textures"), { recursive: true });
    copyFileSync(join(from, "License.txt"), join(to, "License.txt"));
  }
  const h = createHash("sha256");
  for (const f of readdirSync(kit, { recursive: true })) { const p = join(kit, f); if (statSync(p).isFile()) h.update(f).update(readFileSync(p)); }
  return h.digest("hex").slice(0, 16);
}

function indexHtml({ W, H, dur, tags, slate, sound, epId }) {
  const k = W / 540, px = (x) => `${Math.round(x * k)}px`;
  const tagDivs = (tags || []).map((g) => `      <div id="${g.id}" class="tag">${g.text}</div>`).join("\n");
  return `<!doctype html>
<!-- Generated by render/studio/director/direct.mjs from episodes/${epId}/04_script/scene_plan.json: do not edit.
     Fix the plan or the library (render/studio/director, render/studio/cast) and rebuild. Everything visible is a pure
     function of the seek time (hf-seek); the set, the cast and the textures are built once in buildReady. -->
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=${W}, height=${H}" />
    <script src="kit/vendor/gsap.min.js"></script>
    <script type="importmap">
      { "imports": { "three": "./kit/vendor/three/three.module.js", "three/addons/": "./kit/vendor/three-addons/" } }
    </script>
    <style>
      * { margin: 0; padding: 0; box-sizing: border-box; }
      html, body { width: ${W}px; height: ${H}px; overflow: hidden; background: #06080d; }
      #root { position: relative; width: 100%; height: 100%; }
      #gl { position: absolute; inset: 0; width: ${W}px; height: ${H}px; }
      .txt { position: absolute; left: ${px(54)}; right: ${px(54)}; text-align: center; color: #fff; font-family: Inter, "Segoe UI", Arial, sans-serif;
             font-weight: 800; letter-spacing: 0.01em; text-shadow: 0 ${px(2)} 0 #000, 0 0 ${px(10)} rgba(0,0,0,0.75); }
      #ost { top: ${Math.round(0.133 * H)}px; font-size: ${px(30)}; color: #F2A33A; background: rgba(8,10,18,0.72); border-radius: ${px(10)}; padding: ${px(6)} ${px(12)}; }
      #ost:empty { visibility: hidden; }
      .tag { position: absolute; left: 0; top: 0; font-family: Inter, "Segoe UI", Arial, sans-serif; font-weight: 800; font-size: ${px(22)}; color: #F2A33A;
             background: rgba(8,10,18,0.78); border-radius: ${px(8)}; padding: ${px(4)} ${px(10)}; white-space: nowrap; opacity: 0; }
      #cap { top: ${Math.round(0.665 * H)}px; font-size: ${px(26)}; line-height: 1.25; }
      #slate { top: ${px(22)}; left: ${px(16)}; right: auto; font-size: ${px(14)}; font-weight: 600; opacity: 0.7; text-align: left; }
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="${dur}" data-width="${W}" data-height="${H}">
      <canvas id="gl" width="${W}" height="${H}" data-layout-allow-overflow></canvas>
      <div id="ost" class="txt"></div>
      <div id="cap" class="txt"></div>
      <div id="slate" class="txt" data-layout-ignore></div>
${tagDivs}
${sound ? `      <audio id="temp-mix" class="clip" src="assets/temp_mix.wav" data-start="0" data-duration="${dur}" data-track-index="1"></audio>` : ""}
    </div>
    <script>
      window.__timelines = window.__timelines || {};
      window.__timelines["main"] = gsap.timeline({ paused: true });
      window.__hf = window.__hf || {};
      window.__hf.buildReady = window.__hf.buildReady || {};
      let __resolveBuild;
      window.__hf.buildReady.scene = new Promise((r) => (__resolveBuild = r));
      window.__sceneDone = (v) => __resolveBuild(v);
    </script>
    <script type="module" src="kit/director/main.js"></script>
  </body>
</html>
`;
}

// ------------------------------------------------------------------ build
async function build(epDir, o) {
  const epId = epDir.split(/[\\/]/).pop();
  const { plan, CASTDATA, words, errs } = await compile(epDir);
  if (errs.length) { console.error("plan does not compile:\n  " + errs.join("\n  ")); process.exit(1); }
  const pc = run(PY, ["-m", "cogandcode.qa.plan_check", join(epDir, "04_script", "scene_plan.json")], { quiet: true, allowFail: true });
  process.stdout.write(pc.stdout);
  if (pc.status !== 0 && !o.force) { console.error("plan_check FAIL: fix the plan first (or --force for a look)"); process.exit(1); }
  const [W, H] = String(o.res || "540x960").split("x").map(Number);
  const project = o.out ? resolve(o.out) : join(epDir, "04b_animatic", "project");
  mkdirSync(join(project, "assets"), { recursive: true });
  const digest = syncKit(project, plan);
  const caps = captions(epDir, plan, words);
  const META = { width: W, height: H, slate: o.slate || `ANIMATIC · STAND-IN VOICE`, episode: epId, engine: ENGINE, kit: digest };
  writeFileSync(join(project, "kit", "plan_data.js"), "// generated by render/studio/director/direct.mjs from 04_script/scene_plan.json; do not edit\n"
    + `export const PLAN = ${JSON.stringify(plan)};\nexport const CASTDATA = ${JSON.stringify(CASTDATA)};\nexport const CAPTIONS = ${JSON.stringify(caps)};\nexport const META = ${JSON.stringify(META)};\n`);
  writeFileSync(join(project, "hyperframes.json"), JSON.stringify({ $schema: "https://hyperframes.heygen.com/schema/hyperframes.json", paths: { blocks: "compositions", components: "compositions/components", assets: "assets" }, media: { autoProxy: true }, authoringSkill: "hyperframes" }, null, 2) + "\n");
  const sound = !o["no-sound"];
  writeFileSync(join(project, "index.html"), indexHtml({ W, H, dur: plan.duration_s, tags: plan.world.tags, slate: META.slate, sound, epId }));
  writeFileSync(join(project, "KIT.json"), JSON.stringify({ engine: ENGINE, source: "render/studio/director + render/studio/cast", digest, built_from: relative(REPO, join(epDir, "04_script", "scene_plan.json")).replace(/\\/g, "/") }, null, 1) + "\n");
  if (sound) run(PY, [join(HERE, "tools", "temp_sound.py"), epDir, project]);
  console.log(`built ${relative(REPO, project)} (${W}x${H}, ${plan.duration_s} s, ${Object.keys(CASTDATA).length} roles, kit ${digest})`);
  return project;
}

// ------------------------------------------------------------------ the pure scene in Node: camera and performances, as the page builds them
async function pureScene(epDir) {
  const { plan, CASTDATA, errs } = await compile(epDir);
  if (errs.length) { console.error("plan does not compile:\n  " + errs.join("\n  ")); process.exit(1); }
  const { makeCamera, projectPoint } = await import(pathToFileURL(join(HERE, "camera.js")).href);
  const { buildPerformances, isVisible } = await import(pathToFileURL(join(HERE, "performances.js")).href);
  const cam = makeCamera(plan);
  const roles = buildPerformances(plan, CASTDATA, cam.camAt);
  return { plan, cam, roles, isVisible, projectPoint };
}

const HAT_CROWN = { none: 0, bowler: 0.22, top: 0.36, boater: 0.15, flatcap: 0.1 };
// ------------------------------------------------------------------ probe: where each landing puts the cast (frame fractions; caption band y 0.64-0.78)
async function probe(epDir, o) {
  const { plan, cam, roles, isVisible, projectPoint } = await pureScene(epDir);
  const times = o.at ? String(o.at).split(",").map(Number).map((t) => ({ t, label: `@${t}` }))
    : plan.scenes.flatMap((sc) => sc.camera.filter((k) => !k.pass).flatMap((k) => [{ t: k.t + 0.01, label: `${sc.id} ${k.t} land`, k }, { t: k.t + k.hold - 0.01, label: `${sc.id} ${k.t} end`, k }]));
  const f2 = (x) => x.toFixed(2);
  for (const { t, label, k } of times) {
    const c = cam.camAt(t), row = [];
    const ost = (plan.world.ost || []).find((x) => t >= x.t0 - 0.2 && t < x.t1 + 0.2);            // the text chip: top 0.133 H, ~0.045 H a line
    const ostBottom = ost ? 0.133 + 0.012 + 0.045 * Math.ceil(ost.text.length / 22) : 0;
    for (const r of roles) {
      if (!isVisible(r, t)) continue;
      const e = r.actor.at(t, c.pos), W = e.sol.W;
      // the head's top includes the hat's crown (parts/head.js: crown height over the skull, in head lengths)
      const crown = HAT_CROWN[(r.cast.hat && r.cast.hat.style) || "none"] || 0;
      const hatTop = W.headTop.map((v, i) => v + (W.headTop[i] - W.headBase[i]) * crown);
      const top = projectPoint(c, hatTop), chin = projectPoint(c, W.headBase), feet = projectPoint(c, [(W.anR[0] + W.anL[0]) / 2, W.anR[1] - 0.07, (W.anR[2] + W.anL[2]) / 2]);
      if (!top || !feet) continue;
      const skull = projectPoint(c, W.headTop) || top, face = (skull[1] + chin[1]) / 2, fh = chin[1] - skull[1];
      const inX = top[0] > -0.02 && top[0] < 1.02, inY = feet[1] > -0.02 && top[1] < 1.02;
      if (!inX || !inY) continue;
      const flags = [];
      if (face > 0.64 && face < 0.78) flags.push("FACE-IN-CAPTION-BAND");
      if (top[0] < 0.03 || top[0] > 0.97) flags.push("EDGE");
      if (top[1] < 0.02) flags.push("HEAD-CUT");
      if (ost && top[1] < ostBottom && chin[1] > 0.11) flags.push("HEAD-UNDER-TEXT");
      row.push(`${r.role}: x ${f2(top[0])} head ${f2(top[1])}-${f2(chin[1])} feet ${f2(feet[1])} face ${(fh * 100).toFixed(1)}%${flags.length ? " !" + flags.join(",") : ""}`);
    }
    const sub = k && k.subject ? `  [${k.size || ""}] ${k.subject.slice(0, 70)}` : "";
    console.log(`${label.padEnd(16)} ${row.length ? row.join(" | ") : "(no cast in frame)"}${sub}`);
  }
}

// ------------------------------------------------------------------ snapshots and a contact sheet
function snap(epDir, o) {
  const project = join(epDir, "04b_animatic", "project");
  if (!existsSync(join(project, "index.html"))) throw new Error("build the project first");
  const dir = resolve(o.dir || join(project, "..", "..", "..", "..", ".build", "director", epDir.split(/[\\/]/).pop(), "snap"));
  rmSync(dir, { recursive: true, force: true }); mkdirSync(dir, { recursive: true });
  HF(["snapshot", project, "--at", String(o.at), "--no-end", "-o", dir, "--timeout", "200000"]);
  const frames = readdirSync(dir).filter((f) => /^frame-.*\.png$/.test(f)).sort();
  const cols = Math.min(6, frames.length), rows = Math.ceil(frames.length / cols);
  if (frames.length > 1) {
    const list = join(dir, "frames.txt"); writeFileSync(list, frames.map((f) => `file '${join(dir, f).replace(/\\/g, "/")}'`).join("\n"));
    run("ffmpeg", ["-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", list, "-vf", `scale=270:-1,tile=${cols}x${rows}:padding=4`, "-frames:v", "1", join(dir, "sheet.png")], { quiet: true });
  }
  console.log(`${frames.length} stills in ${dir}${frames.length > 1 ? " (sheet.png)" : ""}`);
}

// ------------------------------------------------------------------ render, then the motion gate and the acting log
async function render(epDir, o) {
  if (!o.name) throw new Error("--name is required (a new name for every render, e.g. animatic_r3)");
  const out = join(epDir, "04b_animatic", `${o.name}.mp4`);
  if (existsSync(out)) throw new Error(`${relative(REPO, out)} exists: renders are never overwritten; pick a new --name`);
  const project = join(epDir, "04b_animatic", "project");
  if (!existsSync(join(project, "index.html"))) throw new Error("build the project first");
  HF(["render", project, "-o", out, "--fps", "30", "--quality", o.quality || "draft"]);
  // animatic -> motion.json (what cog stage finish 4 reads); animatic_r3 -> motion_r3.json
  const motion = join(epDir, "04b_animatic", o.name === "animatic" ? "motion.json" : `motion_${o.name.replace(/^animatic_?/, "") || o.name}.json`);
  const r = run(join(REPO, ".venv", "Scripts", "cog-motion.exe"), [out, "--out", motion], { allowFail: true });
  await actingLog(epDir, { name: o.name });
  console.log(`render ${relative(REPO, out)}; motion gate ${r.status === 0 ? "PASS" : "FAIL"} -> ${relative(REPO, motion)}`);
  if (r.status !== 0) process.exitCode = 1;
}

// ------------------------------------------------------------------ the per-frame acting log (what the step 6 acting check reads)
async function actingLog(epDir, o) {
  const { plan, cam, roles, isVisible } = await pureScene(epDir);
  const { logLine } = await import(pathToFileURL(join(CASTLIB, "acting", "perform.js")).href);
  const { visemeKeys } = await import(pathToFileURL(join(CASTLIB, "face.js")).href);
  const FPS = 30, n = Math.round(plan.duration_s * FPS), r3 = (x) => Math.round(x * 1000) / 1000;
  const outDir = join(epDir, "04b_animatic"), name = o.name || "animatic";
  const lines = [], summary = { name, fps: FPS, roles: {} };
  for (const r of roles) {
    const A = (summary.roles[r.role] = { cast: r.cast.id, frames: 0, faults: 0, faultKinds: {}, maxPlantedSlide_m: 0, steps: 0, blinks: 0, views: {}, accents: [], presets: {} });
    let prev = null, prevBlink = 0, prevMouth = null, run = 0; const runs = [];
    for (let f = 0; f < n; f++) {
      const t = f / FPS;
      if (!isVisible(r, t)) { prev = null; continue; }
      const c = cam.camAt(t), e = r.actor.at(t, c.pos), L = logLine(r.role, e, { f, scene: c.scene });
      lines.push(JSON.stringify(L));
      A.frames++; A.views[L.view] = (A.views[L.view] || 0) + 1;
      if (L.faults.length) { A.faults++; for (const x of L.faults) { const k = x.kind || String(x); A.faultKinds[k] = (A.faultKinds[k] || 0) + 1; } }
      for (const sd of ["R", "L"]) {
        const a = L.feet[sd];
        if (prev && a.contact && prev.feet[sd].contact && (a.phase === "flat" || a.phase === "heel_off") && a.phase === prev.feet[sd].phase) {
          const b = prev.feet[sd].at, d = Math.hypot(a.at[0] - b[0], a.at[2] - b[2]);
          if (d > A.maxPlantedSlide_m) { A.maxPlantedSlide_m = r3(d); A.worstSlideAt = L.t; }
        }
        if (prev && a.contact && !prev.feet[sd].contact) A.steps++;
      }
      if (L.blink > 0.9 && prevBlink <= 0.9) A.blinks++;
      prevBlink = L.blink;
      for (const pr of L.presets) {
        A.presets[pr.name] = A.presets[pr.name] || { from: L.t }; A.presets[pr.name].to = L.t;
        if (pr.phase === "accent" && !(prev && prev.presets.some((q) => q.name === pr.name && q.phase === "accent"))) A.accents.push({ t: L.t, preset: pr.name, expr: L.expr, hands: L.hands });
      }
      const mk = L.mouth + (L.closed ? "*" : "");
      if (mk === prevMouth) run++; else { if (prevMouth) runs.push({ mouth: prevMouth, frames: run, from: r3(t - run / FPS), word: prev && prev.word }); run = 1; prevMouth = mk; }
      prev = L;
    }
    if (prevMouth) runs.push({ mouth: prevMouth, frames: run });
    const talking = runs.filter((x) => x.mouth !== "rest");
    if (talking.length) A.lipSync = { visemeRuns: talking.length, mbpClosed: runs.filter((x) => x.mouth === "MBP*").map((x) => ({ at: x.from, frames: x.frames, word: x.word })), shortest: Math.min(...talking.map((x) => x.frames)) };
    for (const line of r.perf.lines || []) {
      const keys = visemeKeys(line), mine = lines.map((x) => JSON.parse(x)).filter((x) => x.id === r.role && x.mouth !== "rest");
      const rows = keys.map((k) => { const fr = mine.find((x) => x.mouth === k.v && x.landed && x.t >= k.t0 - 0.15 && x.t <= k.t0 + 0.1); return { v: k.v, word: k.word, voice: r3(k.t0), landedAt: fr ? fr.t : null, leadFrames: fr ? Math.round((k.t0 - fr.t) * FPS * 10) / 10 : null }; });
      const landed = rows.filter((k) => k.leadFrames != null);
      (A.lines = A.lines || []).push({ beat: line.beat, text: line.text, keys: rows.length, landed: landed.length, leadFramesMin: Math.min(...landed.map((k) => k.leadFrames)), leadFramesMax: Math.max(...landed.map((k) => k.leadFrames)) });
    }
  }
  let worst = 0, faults = 0;
  for (const a of Object.values(summary.roles)) { worst = Math.max(worst, a.maxPlantedSlide_m); faults += a.faults; }
  summary.totals = { maxPlantedSlide_m: worst, faultFrames: faults, lines: lines.length };
  writeFileSync(join(outDir, `acting_log_${name}.jsonl`), lines.join("\n") + "\n");
  writeFileSync(join(outDir, `acting_log_${name}_summary.json`), JSON.stringify(summary, null, 1) + "\n");
  console.log("acting log:", JSON.stringify(summary.totals), "->", relative(REPO, join(outDir, `acting_log_${name}.jsonl`)));
}

// ------------------------------------------------------------------ main
const isMain = process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url);
if (isMain) {
  const o = parseArgs(process.argv.slice(2)), [cmd, ep] = o._;
  const usage = readFileSync(fileURLToPath(import.meta.url), "utf8").split("\n").slice(1, 13).join("\n");
  try {
    if (!cmd || !ep) { console.log(usage); process.exit(2); }
    const epDir = episodeDir(ep);
    if (cmd === "build") await build(epDir, o);
    else if (cmd === "probe") await probe(epDir, o);
    else if (cmd === "snap") snap(epDir, o);
    else if (cmd === "render") await render(epDir, o);
    else if (cmd === "log") await actingLog(epDir, o);
    else { console.log(usage); process.exit(2); }
  } catch (err) { console.error(String(err && err.message || err)); process.exit(1); }
}
