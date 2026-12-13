// vfx.js: in-world effects with causes, as pure functions of t. Browser only.
//   sky        a band of seeded clouds that drift, race forward in a lapse or relight and run backwards in a rewind
//   dust_motes specks floating in the light (a sunbeam, a lantern), in a box, between t0 and t1
//   dust_burst construction dust: puffs that rise and spread from a footprint while work goes on (t0..t1)
//   rain       seeded streaks falling through a box
// Screen-space effects stay in stage.js (grain, vignette, depth of field) and nowhere else.
import * as THREE from "three";
import { rng } from "../cast/util.js";
import { smooth, clamp, lerp } from "./timeline.js";

const PI = Math.PI;
const hex = (c, d = 0xffffff) => (c == null ? d : typeof c === "string" ? Number(c.replace("#", "0x")) : c);
let PUFF = null;
function puffTexture() {
  if (PUFF) return PUFF;
  const cv = document.createElement("canvas"); cv.width = cv.height = 128; const g = cv.getContext("2d");
  const gr = g.createRadialGradient(64, 64, 0, 64, 64, 64); gr.addColorStop(0, "rgba(255,255,255,0.9)"); gr.addColorStop(0.5, "rgba(255,255,255,0.35)"); gr.addColorStop(1, "rgba(255,255,255,0)");
  g.fillStyle = gr; g.fillRect(0, 0, 128, 128);
  PUFF = new THREE.CanvasTexture(cv); PUFF.colorSpace = THREE.SRGBColorSpace; return PUFF;
}

// the sky's clouds. races: [{ t0, t1, type }] from the scenes' time changes
export function makeSky(scene, { centre = [0, 0], races = [], seed = 77 } = {}) {
  const w = 2048, h = 256, cv = document.createElement("canvas"); cv.width = w; cv.height = h;
  const g = cv.getContext("2d"), r = rng(seed);
  for (let i = 0; i < 70; i++) {                              // puffy clusters, wrapped horizontally so the band repeats
    const cx = r() * w, cy = h * (0.35 + r() * 0.4), sc = 0.6 + r() * 1.2;
    for (let j = 0; j < 9; j++) {
      const x = cx + (r() - 0.5) * 160 * sc, y = cy + (r() - 0.5) * 40 * sc, rad = (22 + r() * 40) * sc, a = 0.5 + r() * 0.4;
      for (const dx of [0, w, -w]) {
        const gr = g.createRadialGradient(x + dx, y, 0, x + dx, y, rad);
        gr.addColorStop(0, `rgba(255,255,255,${a})`); gr.addColorStop(1, "rgba(255,255,255,0)");
        g.fillStyle = gr; g.fillRect(x + dx - rad, y - rad, 2 * rad, 2 * rad);
      }
    }
  }
  g.globalCompositeOperation = "source-atop";                  // shade the undersides so clouds read against a pale sky
  const sh = g.createLinearGradient(0, h * 0.3, 0, h); sh.addColorStop(0, "rgba(120,130,150,0)"); sh.addColorStop(1, "rgba(120,130,150,0.75)");
  g.fillStyle = sh; g.fillRect(0, 0, w, h);
  const tex = new THREE.CanvasTexture(cv); tex.wrapS = THREE.RepeatWrapping; tex.repeat.set(3, 1); tex.colorSpace = THREE.SRGBColorSpace;
  const m = new THREE.MeshBasicMaterial({ map: tex, transparent: true, depthWrite: false, fog: false, side: THREE.BackSide });
  const band = new THREE.Mesh(new THREE.CylinderGeometry(380, 380, 190, 64, 1, true), m);
  band.position.set(centre[0], 130, centre[1]); band.renderOrder = -1; scene.add(band);
  return { update(t, light) {
    let a = 0.0035 * t;                                        // a slow drift
    for (const tc of races) a += (tc.type === "rewind" ? -0.3 : 0.7) * smooth(t, tc.t0, tc.t1);
    band.rotation.y = a; m.color.copy(light.cloud);
  } };
}

function dustMotes(scene, p) {
  const n = p.count ?? 160, r = rng(p.seed ?? 5), [bx, by, bz] = p.box;
  const geo = new THREE.BufferGeometry(), pos = new Float32Array(n * 3);
  const seeds = Array.from({ length: n }, () => [r(), r(), r(), r() * 2 * PI, 0.4 + r() * 0.8]);
  geo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
  const mt = new THREE.PointsMaterial({ color: hex(p.color ?? "#fff1d0"), size: p.size ?? 0.05, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, map: puffTexture() });
  const pts = new THREE.Points(geo, mt); scene.add(pts);
  return { update(t) {
    const k = smooth(t, p.t0, p.t0 + 0.6) * (1 - smooth(t, p.t1 - 0.6, p.t1));
    pts.visible = k > 0.01; mt.opacity = (p.opacity ?? 0.7) * k; if (!pts.visible) return;
    seeds.forEach(([a, b, c, ph, sp], i) => {
      pos[3 * i] = lerp(bx[0], bx[1], (a + 0.02 * Math.sin(t * 0.3 * sp + ph)) % 1);
      pos[3 * i + 1] = lerp(by[0], by[1], ((b + 0.015 * t * sp) % 1 + 1) % 1);
      pos[3 * i + 2] = lerp(bz[0], bz[1], (c + 0.02 * Math.cos(t * 0.25 * sp + ph)) % 1);
    });
    geo.attributes.position.needsUpdate = true;
  } };
}

function dustBurst(scene, p) {
  const n = p.count ?? 90, r = rng(p.seed ?? 9), life = p.life ?? 1.4, [cx, cy, cz] = p.at, R = p.radius ?? 6;
  const span = p.t1 - p.t0;
  const puffs = Array.from({ length: n }, (_, i) => ({ born: p.t0 + (i / n) * span + r() * 0.1, x: cx + (r() - 0.5) * 2 * R, z: cz + (r() - 0.5) * 2 * R * (p.depth ?? 0.9),
    y: cy + r() * (p.height ?? 5), dx: (r() - 0.5) * 0.6, s: 0.6 + r() * 1.2 }));
  const mat = new THREE.SpriteMaterial({ map: puffTexture(), color: hex(p.color ?? "#d8c8a8"), transparent: true, depthWrite: false, opacity: 0 });
  const sprites = puffs.map(() => { const s = new THREE.Sprite(mat.clone()); s.visible = false; scene.add(s); return s; });
  return { update(t) {
    puffs.forEach((q, i) => {
      const a = (t - q.born) / life, s = sprites[i];
      s.visible = a > 0 && a < 1; if (!s.visible) return;
      s.position.set(q.x + q.dx * a, q.y + 0.8 * a, q.z); s.scale.setScalar(q.s * (0.5 + a));
      s.material.opacity = (p.opacity ?? 0.45) * Math.sin(PI * clamp(a, 0, 1));
    });
  } };
}

function rain(scene, p) {
  const count = p.count ?? 1400, box = p.box ?? [[-14, 14], [0, 14], [-10, 10]], speed = p.speed ?? 16, r = rng(p.seed ?? 7);
  const inst = new THREE.InstancedMesh(new THREE.BoxGeometry(0.012, 0.42, 0.012), new THREE.MeshBasicMaterial({ color: hex(p.color ?? "#aec4ff"), transparent: true, opacity: p.opacity ?? 0.35, depthWrite: false }), count);
  const seeds = Array.from({ length: count }, () => [lerp(...box[0], r()), lerp(...box[1], r()), lerp(...box[2], r()), 0.8 + 0.4 * r()]);
  const m = new THREE.Matrix4(), q = new THREE.Quaternion().setFromEuler(new THREE.Euler(0, 0, 0.08)), s = new THREE.Vector3(1, 1, 1), v = new THREE.Vector3();
  const spanY = box[1][1] - box[1][0];
  scene.add(inst);
  return { update(t) {
    const k = smooth(t, p.t0 ?? 0, (p.t0 ?? 0) + 0.8) * (1 - smooth(t, (p.t1 ?? 1e9) - 0.8, p.t1 ?? 1e9));
    inst.visible = k > 0.01; inst.material.opacity = (p.opacity ?? 0.35) * k; if (!inst.visible) return;
    seeds.forEach(([x, y, z, kk], i) => {
      const yy = box[1][0] + ((((y - box[1][0]) - speed * kk * t) % spanY) + spanY) % spanY;
      v.set(x + yy * 0.08, yy, z); m.compose(v, q, s); inst.setMatrixAt(i, m);
    });
    inst.instanceMatrix.needsUpdate = true;
  } };
}

const PRESETS = { dust_motes: dustMotes, dust_burst: dustBurst, rain };
export const VFX_TYPES = ["sky", ...Object.keys(PRESETS)];
export function buildVfx(scene, list = []) {
  const fx = list.map((p) => { const mk = PRESETS[p.type]; if (!mk) throw new Error("unknown vfx " + p.type); return mk(scene, p); });
  return { update(t) { for (const f of fx) f.update(t); } };
}
