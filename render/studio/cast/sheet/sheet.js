// sheet.js: draws reel.js. One WebGL renderer; each 3D segment is one or more panels (a viewport, a camera, a
// stage); flat segments are drawn once with the parts code into a 2D canvas. Pure function of the seek time.
import * as THREE from "three";
import { SEGMENTS, segmentAt, W, H, CAST } from "./reel.js";
import { buildCharacter } from "./kit/cast/character.js";
import { gradientMap } from "./kit/cast/shade.js";
import { drawHeadCard, HEAD_CANVAS } from "./kit/cast/parts/head.js";
import { resolveLook } from "./kit/cast/parts/index.js";
import { FACE0, EXPR, EXPRESSIONS, VISEME, VISEMES } from "./kit/cast/face.js";
import { drawHand, drawProp, HAND_SHAPES } from "./kit/cast/hands.js";
import { proportions } from "./kit/cast/rig.js";
import { rng } from "./kit/cast/util.js";

const glCv = document.getElementById("gl"), flatCv = document.getElementById("flat");
const elTitle = document.getElementById("title"), elLabels = document.getElementById("labels");

// ------------------------------------------------------------------ renderer, scene, lights
const renderer = new THREE.WebGLRenderer({ canvas: glCv, antialias: true, preserveDrawingBuffer: true, powerPreference: "high-performance" });
renderer.setPixelRatio(1); renderer.setSize(W, H, false);
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.autoClear = false;
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(40, W / H, 0.05, 400);
const hemi = new THREE.HemisphereLight(0xffffff, 0x806a55, 1); scene.add(hemi);
const sun = new THREE.DirectionalLight(0xffffff, 2); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048);
{ const c = sun.shadow.camera; c.left = -6; c.right = 6; c.top = 6; c.bottom = -6; c.near = 1; c.far = 60; }
sun.shadow.bias = -0.0005; sun.shadow.normalBias = 0.02; sun.shadow.radius = 3;
scene.add(sun, sun.target);
const lamp = new THREE.PointLight(0xffb060, 0, 10, 1.2); scene.add(lamp);
// the lantern's glow: an additive halo on the glass (a drawn radial gradient, no image file)
const glow = (() => {
  const cv = document.createElement("canvas"); cv.width = cv.height = 256; const g = cv.getContext("2d");
  const gr = g.createRadialGradient(128, 128, 0, 128, 128, 128);
  gr.addColorStop(0, "rgba(255,236,190,0.95)"); gr.addColorStop(0.18, "rgba(255,200,120,0.55)"); gr.addColorStop(0.5, "rgba(255,150,60,0.14)"); gr.addColorStop(1, "rgba(255,120,40,0)");
  g.fillStyle = gr; g.fillRect(0, 0, 256, 256);
  const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace;
  const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, fog: false }));
  sp.scale.set(0.9, 0.9, 1); sp.visible = false; scene.add(sp); return sp;
})();
const LIGHT = {
  studio: { bg: 0xe9dfcc, fog: null, hemi: [0xfff6ea, 0x8a7560, 1.25], sun: [0xfff4e0, 1.7], dir: [0.45, 0.75, 0.6], exp: 1.0 },
  day:    { bg: 0x9ec4e4, fog: [0xc6d6e0, 0.035], hemi: [0xcfe0ff, 0x5a4a35, 1.0], sun: [0xfff1da, 2.3], dir: [0.5, 0.8, 0.35], exp: 0.95 },
  dusk:   { bg: 0x2d3157, fog: [0x2d3157, 0.05], hemi: [0x6f78b0, 0x2a2018, 0.62], sun: [0xff9a5a, 0.8], dir: [-0.7, 0.35, -0.5], exp: 1.2 },
};
const _bg = new THREE.Color();
function applyLight(name) {
  const L = LIGHT[name]; _bg.set(L.bg); scene.background = _bg;
  scene.fog = L.fog ? new THREE.FogExp2(L.fog[0], L.fog[1]) : null;
  hemi.color.set(L.hemi[0]); hemi.groundColor.set(L.hemi[1]); hemi.intensity = L.hemi[2];
  sun.color.set(L.sun[0]); sun.intensity = L.sun[1]; renderer.toneMappingExposure = L.exp;
  return L;
}
const fogs = {}; for (const k in LIGHT) if (LIGHT[k].fog) fogs[k] = new THREE.FogExp2(LIGHT[k].fog[0], LIGHT[k].fog[1]);

// ------------------------------------------------------------------ the ground: packed dirt with seeded marks (4 m a tile)
function groundTexture() {
  const N = 1024, cv = document.createElement("canvas"); cv.width = cv.height = N;
  const g = cv.getContext("2d"), r = rng(1906);
  g.fillStyle = "#b89a72"; g.fillRect(0, 0, N, N);
  for (let i = 0; i < 2600; i++) {                     // mottling
    const x = r() * N, y = r() * N, rad = 4 + r() * 26, a = 0.05 + r() * 0.08;
    g.fillStyle = r() < 0.5 ? `rgba(120,94,64,${a})` : `rgba(214,190,150,${a})`;
    g.beginPath(); g.ellipse(x, y, rad, rad * (0.4 + r() * 0.6), r() * 3, 0, 7); g.fill();
  }
  for (let i = 0; i < 900; i++) {                      // pebbles: fixed marks to judge planted feet against
    const x = r() * N, y = r() * N, rad = 1.5 + r() * 3.5;
    g.fillStyle = r() < 0.5 ? "#7d6448" : "#e2d2b0"; g.beginPath(); g.ellipse(x, y, rad * 1.3, rad, r() * 3, 0, 7); g.fill();
  }
  g.strokeStyle = "rgba(90,70,48,0.35)"; g.lineWidth = 2;
  for (let i = 0; i < 70; i++) { const x = r() * N, y = r() * N; g.beginPath(); g.moveTo(x, y); g.lineTo(x + (r() - 0.5) * 60, y + (r() - 0.5) * 20); g.stroke(); }
  const tex = new THREE.CanvasTexture(cv); tex.wrapS = tex.wrapT = THREE.RepeatWrapping; tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = renderer.capabilities.getMaxAnisotropy(); return tex;
}
const GW = 3200, GD = 400;
{
  const tex = groundTexture(); tex.repeat.set(GW / 4, GD / 4);
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(GW, GD), new THREE.MeshLambertMaterial({ map: tex }));
  ground.rotation.x = -Math.PI / 2; ground.position.set(GW / 2 - 100, 0, 0); ground.receiveShadow = true; scene.add(ground);
}
// a field set for the reel stages: a rail fence behind, posts, a few tufts
const woodM = new THREE.MeshLambertMaterial({ color: 0x7a5a3c }), tuftM = new THREE.MeshLambertMaterial({ color: 0x6f7d3a });
function buildField(O) {
  const grp = new THREE.Group(), r = rng(Math.round(O[0]) + 7);
  for (let x = -9; x <= 9; x += 2.4) {
    const post = new THREE.Mesh(new THREE.BoxGeometry(0.12, 1.2, 0.12), woodM); post.position.set(O[0] + x, 0.6, O[2] - 5); post.castShadow = true; grp.add(post);
  }
  for (const y of [0.45, 0.95]) { const rail = new THREE.Mesh(new THREE.BoxGeometry(19, 0.08, 0.05), woodM); rail.position.set(O[0], y, O[2] - 5.05); rail.castShadow = true; grp.add(rail); }
  for (let i = 0; i < 40; i++) {
    const x = O[0] + (r() - 0.5) * 16, z = O[2] - 4.6 + r() * 2.4 - (r() < 0.5 ? 0 : 3);
    const tuft = new THREE.Mesh(new THREE.ConeGeometry(0.06 + r() * 0.06, 0.12 + r() * 0.16, 5), tuftM); tuft.position.set(x, 0.06, z); tuft.castShadow = true; grp.add(tuft);
  }
  scene.add(grp); return grp;
}

// ------------------------------------------------------------------ the cast instances
const grad = gradientMap();
const INST = new Map();       // actor key -> { ch, seg, panel }
const SETS = new Map();       // segment id -> set group
function buildAll() {
  for (const s of SEGMENTS) {
    if (s.kind !== "3d") continue;
    if (s.set === "field") SETS.set(s.id, s.panels.map((p) => buildField(p.origin)));
    for (const p of s.panels) for (const ac of p.actors) {
      const ch = buildCharacter(scene, CAST[ac.cast], ac.actorObj, { gradient: grad });
      INST.set(ac.key, { ch, seg: s, panel: p, ac });
    }
  }
}
function showOnly(seg) {
  for (const [, it] of INST) {
    const on = it.seg === seg; it.ch.group.visible = on;
    for (const id in it.ch.props) it.ch.props[id].pivot.visible = on;
  }
  for (const [id, gs] of SETS) for (const g of gs) g.visible = id === seg.id;
}

// ------------------------------------------------------------------ labels (sheet names, preset tags)
const labelPool = [];
function label(i) {
  while (labelPool.length <= i) { const d = document.createElement("div"); d.className = "lab"; elLabels.appendChild(d); labelPool.push(d); }
  return labelPool[i];
}
const _v = new THREE.Vector3();
function placeLabel(i, text, world, rect, dark = false) {
  const el = label(i); el.textContent = text; el.className = dark ? "lab dark" : "lab"; el.style.visibility = "visible";
  _v.set(...world).project(camera);
  const x = rect[0] + (_v.x * 0.5 + 0.5) * rect[2], y = rect[1] + (-_v.y * 0.5 + 0.5) * rect[3];
  el.style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px) translate(-50%, 0)`;
}

// ------------------------------------------------------------------ flat pages: the drawings themselves
const PAPER = "#efe6d6", INK = "#3a2418";
function headImage(look, params, S, hv = { view: "front", dir: 1 }) {
  const cv = document.createElement("canvas"); cv.width = S; cv.height = Math.round(S * HEAD_CANVAS.h);
  drawHeadCard(cv.getContext("2d"), S, look, { ...FACE0, ...params }, hv, 0); return cv;
}
function pageFrame(g, title) {
  g.fillStyle = PAPER; g.fillRect(0, 0, W, H);
  g.fillStyle = INK; g.font = "700 40px 'Segoe UI', Arial, sans-serif"; g.textAlign = "left"; g.fillText(title, 40, 96);
}
function cellText(g, text, x, y) { g.fillStyle = INK; g.font = "600 24px 'Segoe UI', Arial, sans-serif"; g.textAlign = "center"; g.fillText(text, x, y); }
function trim(cv) {
  const d = cv.getContext("2d").getImageData(0, 0, cv.width, cv.height).data; let x0 = cv.width, y0 = cv.height, x1 = 0, y1 = 0;
  for (let y = 0; y < cv.height; y++) for (let x = 0; x < cv.width; x++) if (d[(y * cv.width + x) * 4 + 3] > 8) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
  if (x1 <= x0) return cv;
  const o = document.createElement("canvas"); o.width = x1 - x0 + 9; o.height = y1 - y0 + 9; o.getContext("2d").drawImage(cv, -x0 + 4, -y0 + 4); return o;
}
function fitDraw(g, cv, cx, cy, maxW, maxH) {
  const k = Math.min(maxW / cv.width, maxH / cv.height, 3), w = cv.width * k, h = cv.height * k;
  g.drawImage(cv, cx - w / 2, cy - h / 2, w, h);
}
const FLAT = {
  expressions(g) {
    pageFrame(g, "Expressions: Randall");
    const look = resolveLook(CAST.randall), cols = 3, cw = W / cols, ch = 292, y0 = 128;
    EXPRESSIONS.forEach((n, i) => {
      const cx = cw * (i % cols) + cw / 2, cy = y0 + Math.floor(i / cols) * ch;
      fitDraw(g, headImage(look, EXPR[n], 340), cx, cy + 120, cw - 20, 250); cellText(g, n, cx, cy + 270);
    });
  },
  mouths(g) {
    pageFrame(g, "Mouth shapes: Randall, the townswoman");
    const rows = [["randall", 140], ["townswoman", 1010]], cols = 4, cw = W / cols, ch = 290;
    for (const [id, y0] of rows) {
      const look = resolveLook(CAST[id]);
      VISEMES.forEach((v, i) => {
        const cx = cw * (i % cols) + cw / 2, cy = y0 + Math.floor(i / cols) * ch;
        const S = 420, img = headImage(look, VISEME[v], S), crop = document.createElement("canvas");
        crop.width = Math.round(S * 0.56); crop.height = Math.round(S * 0.34);
        crop.getContext("2d").drawImage(img, -S * 0.22, -S * 0.6);
        fitDraw(g, crop, cx, cy + 118, cw - 16, 230); cellText(g, v === "etc" ? "other consonants" : v, cx, cy + 262);
      });
    }
  },
  hands(g) {
    pageFrame(g, "Hands (and the grip's front layer)");
    const ids = ["randall", "townswoman", "carpenter", "child"], shapes = [...HAND_SHAPES, "grip, front"], cols = shapes.length, cw = W / cols, rh = 420, y0 = 150;
    shapes.forEach((s, j) => cellText(g, s, cw * j + cw / 2, y0 + 10));
    ids.forEach((id, i) => {
      const look = resolveLook(CAST[id]), P = proportions(CAST[id].body || {}), cy = y0 + 40 + i * rh;
      g.fillStyle = INK; g.font = "700 26px 'Segoe UI', Arial, sans-serif"; g.textAlign = "left"; g.fillText(CAST[id].name, 24, cy + 24);
      shapes.forEach((s, j) => {
        const d = s === "grip, front" ? drawHand("grip", look, P, 3200, "front") : drawHand(s, look, P, 3200);
        fitDraw(g, trim(d.cv), cw * j + cw / 2, cy + 210, cw - 30, 300);
      });
    });
  },
  parts(g) {
    pageFrame(g, "Parts: hair, beards, hats, noses; props");
    const base = { ...CAST.randall, hat: { style: "none" }, beard: { style: "none" } };
    const items = [];
    for (const h of ["short", "parted", "curly", "bun", "long", "balding", "bald"]) items.push(["hair: " + h, { ...base, hair: { ...CAST.randall.hair, style: h } }]);
    for (const b of ["full", "moustache", "goatee", "mutton", "stubble"]) items.push(["beard: " + b, { ...base, beard: { ...CAST.randall.beard, style: b } }]);
    for (const h of ["bowler", "top", "flatcap", "boater", "bonnet"]) items.push(["hat: " + h, { ...base, hat: { ...(CAST.randall.hat || {}), style: h } }]);
    for (const n of ["round", "long", "button"]) items.push(["nose: " + n, { ...base, face: { ...(CAST.randall.face || {}), nose: n } }]);
    const cols = 5, cw = W / cols, ch = 290, y0 = 130;
    items.forEach(([name, c], i) => {
      const cx = cw * (i % cols) + cw / 2, cy = y0 + Math.floor(i / cols) * ch;
      fitDraw(g, headImage(resolveLook(c), EXPR.neutral, 260), cx, cy + 122, cw - 14, 240); cellText(g, name, cx, cy + 266);
    });
    const props = ["lantern", "hammer", "cane", "paper", "stake"], py = y0 + Math.ceil(items.length / cols) * ch + 20;
    props.forEach((k, i) => { const cx = cw * i + cw / 2; fitDraw(g, drawProp(k, 700).cv, cx, py + 150, cw - 20, 280); cellText(g, k, cx, py + 320); });
  },
};
const flatDrawn = {};
function drawFlat(seg) {
  if (flatDrawn.current === seg.id) return;
  const g = flatCv.getContext("2d"); g.clearRect(0, 0, W, H); FLAT[seg.flat](g); flatDrawn.current = seg.id;
}

// ------------------------------------------------------------------ the frame
function renderAt(T) {
  const seg = segmentAt(T), t = T - seg.t0;
  elTitle.textContent = `${seg.id} · ${seg.title}`;
  for (const l of labelPool) l.style.visibility = "hidden";
  if (seg.kind === "flat") { flatCv.style.visibility = "visible"; drawFlat(seg); return; }
  flatCv.style.visibility = "hidden";
  showOnly(seg);
  const L = applyLight(seg.light); scene.fog = fogs[seg.light] || null;
  renderer.setScissorTest(false); renderer.setClearColor(L.bg, 1); renderer.clear();
  renderer.setScissorTest(true);
  let li = 0;
  for (const p of seg.panels) {
    const c = p.cam(t), [x, y, w, h] = p.rect;
    camera.position.set(...c.pos); camera.fov = c.fov; camera.aspect = w / h; camera.near = 0.05; camera.updateProjectionMatrix();
    camera.lookAt(...c.look); camera.updateMatrixWorld();
    // the sun follows the panel: its shadow box is centred on what the camera looks at
    sun.target.position.set(c.look[0], 0, c.look[2]); sun.position.set(c.look[0] + L.dir[0] * 20, L.dir[1] * 20, c.look[2] + L.dir[2] * 20);
    sun.target.updateMatrixWorld();
    lamp.intensity = 0; glow.visible = false;
    for (const ac of p.actors) {
      const it = INST.get(ac.key), out = it.ch.update(t, c.pos);
      if (seg.lanternOf === ac.key && out.props.lantern) {
        const q = out.props.lantern.pos; lamp.position.set(q[0], q[1] - 0.22, q[2] + 0.15); lamp.intensity = out.props.lantern.held ? 4.6 : 4.0;
        glow.position.set(q[0], q[1] - 0.24, q[2] + 0.2); glow.visible = true; glow.scale.setScalar(out.props.lantern.held ? 0.6 : 0.45);
      }
      if (seg.sheet && ac.label && p.actors.length > 1) placeLabel(li++, ac.label, [ac.actorObj.perf.place.pos[0], -0.02, ac.actorObj.perf.place.pos[2]], p.rect);
      if (seg.sheet && p.actors.length === 1) placeLabel(li++, ac.label, [c.look[0], c.look[1] - 0.44, c.look[2]], p.rect);
      if (p.tag === ac.key) {
        const e = out.e, act = e ? e.active.filter((a) => a.name !== "stand" && a.w > 0.5) : [];
        const name = act.length ? act[act.length - 1].name.replace(/_/g, " ") : "";
        if (name) { const el = label(li++); el.textContent = name; el.className = "lab dark"; el.style.visibility = "visible";
          el.style.transform = `translate(${(x + w / 2).toFixed(0)}px, ${(y + h - 70).toFixed(0)}px) translate(-50%, 0)`; }
      }
    }
    renderer.setViewport(x, H - y - h, w, h); renderer.setScissor(x, H - y - h, w, h);
    renderer.render(scene, camera);
  }
}

(async () => {
  try {
    buildAll();
    renderAt(0);
    await renderer.compileAsync(scene, camera);
    window.__renderAt = renderAt;
    window.addEventListener("hf-seek", (e) => renderAt(e.detail.time));
    window.__sceneDone(true);
  } catch (err) { console.error("sheet build failed", err); document.body.dataset.error = String(err && err.stack || err); window.__sceneDone(false); }
})();
