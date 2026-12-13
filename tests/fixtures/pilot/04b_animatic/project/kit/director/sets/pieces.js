// sets/pieces.js: the set grammar. A set is a list of pieces (scene_plan.json set.pieces), each a type from this
// file with fixed coordinates and its own events (timeline.js: enter / exit, and how). Browser only.
//
// Types: ground, flat, lawn, road, kenney, house_victorian, rail_fence, stake_line, dash_line, band, lantern_post.
// Units are metres, +x east, +z south; angles in the data are degrees. Each builder returns { update(t, world) }
// where world carries the light state (world.lamp: how much practical lights show, 0 by day .. 1 at night).
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { rng } from "../../cast/util.js";
import { stateAt, mergeEvents, amount, popScale, heightOffset, clamp, lerp, smooth, EASE, span } from "../timeline.js";

const PI = Math.PI, DEG = PI / 180;
const hex = (c, d = 0xffffff) => (c == null ? d : typeof c === "string" ? Number(c.replace("#", "0x")) : c);
const mat = (color, o = {}) => new THREE.MeshStandardMaterial({ color: hex(color), roughness: 0.9, ...o });
function box(sx, sy, sz, x, y, z, m, parent) {
  const b = new THREE.Mesh(new THREE.BoxGeometry(sx, sy, sz), m); b.position.set(x, y, z);
  b.castShadow = true; b.receiveShadow = true; parent.add(b); return b;
}

// ------------------------------------------------------------------ seeded ground textures (luminance, tinted by the material)
const TEX = {};
function groundTexture(renderer, kind) {
  if (TEX[kind]) return TEX[kind];
  const [seed, strokes] = { grass: [11, 5000], dirt: [23, 1800], gravel: [37, 3200] }[kind] || [5, 2000];
  const n = 512, cv = document.createElement("canvas"); cv.width = cv.height = n;
  const g = cv.getContext("2d"), r = rng(seed);
  g.fillStyle = "#d8d8d8"; g.fillRect(0, 0, n, n);
  for (let i = 0; i < 260; i++) {                         // soft patches, wrapped so the tile repeats cleanly
    const x = r() * n, y = r() * n, rad = 14 + r() * 60, v = Math.floor(170 + r() * 85);
    for (const [dx, dy] of [[0, 0], [n, 0], [-n, 0], [0, n], [0, -n]]) {
      const gr = g.createRadialGradient(x + dx, y + dy, 0, x + dx, y + dy, rad);
      gr.addColorStop(0, `rgba(${v},${v},${v},0.55)`); gr.addColorStop(1, `rgba(${v},${v},${v},0)`);
      g.fillStyle = gr; g.fillRect(x + dx - rad, y + dy - rad, 2 * rad, 2 * rad);
    }
  }
  g.lineWidth = 1.4;
  for (let i = 0; i < strokes; i++) {                      // short blades or grit, so camera moves read
    const x = r() * n, y = r() * n, v = Math.floor(120 + r() * 135), a = -PI / 2 + (r() - 0.5) * 0.9, l = 3 + r() * 7;
    g.strokeStyle = `rgba(${v},${v},${v},0.7)`; g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(a) * l, y + Math.sin(a) * l); g.stroke();
  }
  const tex = new THREE.CanvasTexture(cv); tex.wrapS = tex.wrapT = THREE.RepeatWrapping; tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = renderer.capabilities.getMaxAnisotropy();
  return (TEX[kind] = tex);
}
function texMat(renderer, color, kind, sx, sy, o = {}) {
  const t = groundTexture(renderer, kind).clone(); t.needsUpdate = true; t.repeat.set(sx, sy);
  return mat(color, { roughness: 1, map: t, ...o });
}
const TILE = 5;                                              // metres per texture tile on roads and flats

// ------------------------------------------------------------------ practical lights (lanterns, windows): they light their surroundings and glow
let GLOW_TEX = null;
function glowTexture() {
  if (GLOW_TEX) return GLOW_TEX;
  const cv = document.createElement("canvas"); cv.width = cv.height = 256; const g = cv.getContext("2d");
  const gr = g.createRadialGradient(128, 128, 0, 128, 128, 128);
  gr.addColorStop(0, "rgba(255,236,190,0.95)"); gr.addColorStop(0.18, "rgba(255,200,120,0.55)"); gr.addColorStop(0.5, "rgba(255,150,60,0.14)"); gr.addColorStop(1, "rgba(255,120,40,0)");
  g.fillStyle = gr; g.fillRect(0, 0, 256, 256);
  GLOW_TEX = new THREE.CanvasTexture(cv); GLOW_TEX.colorSpace = THREE.SRGBColorSpace; return GLOW_TEX;
}
// a practical: a point light, an additive halo and a self-lit body; set(k, lamp) with k = 0..1 how lit it is
export function practical(parent, { intensity = 3, range = 11, color = 0xffb45a, glow = 0.6, body = null } = {}) {
  const light = new THREE.PointLight(hex(color), 0, range, 2); parent.add(light);
  const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTexture(), blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, fog: false }));
  sp.scale.setScalar(glow); parent.add(sp);
  const lit = new THREE.Color(1, 0.72, 0.35);
  return { light, sp, set(k, lamp) {
    const on = k * Math.max(lamp, 0.12);                      // by day a lit lantern still glows a little
    light.intensity = intensity * k * Math.max(lamp, 0.05); light.visible = light.intensity > 0.01;
    sp.visible = on > 0.02; sp.material.opacity = Math.min(1, on * 1.2); sp.scale.setScalar(glow * (0.7 + 0.3 * on));
    if (body) body.color.copy(lit).multiplyScalar(0.35 + 1.4 * on);
  } };
}

// ------------------------------------------------------------------ the piece types
const TYPES = {
  ground(p, ctx) {
    const size = p.size ?? 800;
    const g = new THREE.Mesh(new THREE.PlaneGeometry(size, size), texMat(ctx.renderer, p.color ?? "#86a85a", p.texture ?? "grass", size / 7, size / 7));
    g.rotation.x = -PI / 2; g.receiveShadow = true; g.position.set(p.centre?.[0] ?? 0, 0, p.centre?.[1] ?? 0); ctx.scene.add(g);
    return {};
  },
  flat(p, ctx) {                                             // a static flat rectangle: an old dirt road, a yard
    const [x0, x1, z0, z1] = p.rect, w = Math.abs(x1 - x0), d = Math.abs(z1 - z0);
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, d), texMat(ctx.renderer, p.color ?? "#b39572", p.texture ?? "dirt", w / TILE, d / TILE));
    m.rotation.x = -PI / 2; m.position.set((x0 + x1) / 2, p.y ?? 0.015, (z0 + z1) / 2); m.receiveShadow = true; ctx.scene.add(m);
    return eventsVisible(p, m);
  },
  lawn(p, ctx) {                                             // a polygon of lighter grass (a lot)
    const sh = new THREE.Shape(p.poly.map(([x, z]) => new THREE.Vector2(x, -z)));
    const pg = new THREE.ShapeGeometry(sh), uv = pg.attributes.uv, ps = pg.attributes.position;
    for (let i = 0; i < uv.count; i++) uv.setXY(i, ps.getX(i) / 7, ps.getY(i) / 7);
    const t = groundTexture(ctx.renderer, p.texture ?? "grass").clone(); t.needsUpdate = true;
    const m = new THREE.Mesh(pg, mat(p.color ?? "#a6c46c", { roughness: 1, map: t }));
    m.rotation.x = -PI / 2; m.position.y = p.y ?? 0.012; m.receiveShadow = true; ctx.scene.add(m);
    return eventsVisible(p, m);
  },
  road(p, ctx) {                                             // a paved ribbon along a path; enters by growing along its length
    const curve = new THREE.CatmullRomCurve3(p.path.map(([x, z]) => new THREE.Vector3(x, 0, z)), false, "centripetal");
    const N = 240, width = p.width ?? 7, pos = [], nrm = [], idx = [], uvs = [], L = curve.getLength();
    for (let i = 0; i <= N; i++) {
      const q = curve.getPointAt(i / N), tg = curve.getTangentAt(i / N), l = Math.hypot(tg.x, tg.z) || 1, nx = -tg.z / l, nz = tg.x / l;
      pos.push(q.x + nx * width / 2, p.y ?? 0.04, q.z + nz * width / 2, q.x - nx * width / 2, p.y ?? 0.04, q.z - nz * width / 2);
      nrm.push(0, 1, 0, 0, 1, 0); uvs.push((i / N) * L / TILE, 0, (i / N) * L / TILE, width / TILE);
    }
    for (let i = 0; i < N; i++) { const a = 2 * i; idx.push(a, a + 2, a + 1, a + 1, a + 2, a + 3); }
    const g = new THREE.BufferGeometry(); g.setIndex(idx);
    g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute("normal", new THREE.Float32BufferAttribute(nrm, 3));
    g.setAttribute("uv", new THREE.Float32BufferAttribute(uvs, 2));
    const t = groundTexture(ctx.renderer, p.texture ?? "dirt").clone(); t.needsUpdate = true;
    const m = new THREE.Mesh(g, mat(p.color ?? "#8a8c90", { roughness: 0.95, transparent: true, map: t })); m.receiveShadow = true; ctx.scene.add(m);
    const ev = mergeEvents(p.events);
    return { update(t) {
      const st = stateAt(ev, p.present, t);
      let grow = 1, op = 1;
      if (st.how === "grow" || st.how === "retract") grow = EASE.inOut(amount(st));
      else if (st.how) op = amount(st);
      else if (!st.on) grow = 0;
      m.visible = grow > 0 && op > 0.01; m.material.opacity = op; m.material.transparent = op < 0.999;
      g.setDrawRange(0, Math.floor(N * clamp(grow, 0, 1)) * 6);
    } };
  },
  async kenney(p, ctx) {                                     // models from a human-made CC0 kit (Kenney), at fixed places
    const kit = p.kit ?? "city-kit-suburban";
    const jobs = p.items.map(async (it) => {
      const g = await ctx.loadGLB(`kit/sets/kenney/${kit}/${it.model}.glb`);
      const o = g.scene.clone(true);
      o.traverse((m) => { if (m.isMesh) { m.castShadow = true; m.receiveShadow = true;
        const ms = Array.isArray(m.material) ? m.material : [m.material];
        ms.forEach((mt) => { if (mt.map) { mt.map.colorSpace = THREE.SRGBColorSpace; mt.map.anisotropy = 8; } }); } });
      const b = new THREE.Box3().setFromObject(o), s = (it.height ?? p.height ?? 8) / Math.max(0.01, b.max.y - b.min.y);
      o.scale.setScalar(s); o.position.set(it.at[0], 0, it.at[1]); o.rotation.y = (it.ry ?? 0) * DEG; ctx.scene.add(o);
      return o;
    });
    const objs = await Promise.all(jobs);
    const ev = mergeEvents(p.events);
    return { update(t) { const st = stateAt(ev, p.present, t), k = amount(st); for (const o of objs) o.visible = k > 0.001; } };
  },
  house_victorian(p, ctx) {                                  // a two-storey house with a porch; builds frame-first (lapse) and un-builds (rewind)
    const house = new THREE.Group(); house.position.set(p.at[0], 0, p.at[1]); house.rotation.y = (p.ry ?? 0) * DEG; ctx.scene.add(house);
    const clip = new THREE.Plane(new THREE.Vector3(0, -1, 0), 100);
    const c = p.colors || {};
    const cl = { clippingPlanes: [clip], clipShadows: true };
    const wall = mat(c.wall ?? "#e9dcc1", cl), trim = mat(c.trim ?? "#f3efe6", cl);
    const roofM = mat(c.roof ?? "#5d4e44", { ...cl, side: THREE.DoubleSide }), glass = mat(c.glass ?? "#2c3b55", { roughness: 0.3, ...cl });
    box(11, 6.6, 10, 0, 3.3, 0, wall, house);
    box(11.2, 0.25, 10.2, 0, 3.3, 0, trim, house);
    const sh = new THREE.Shape([new THREE.Vector2(-5.6, 0), new THREE.Vector2(5.6, 0), new THREE.Vector2(0, 3.6)]);
    const rg = new THREE.ExtrudeGeometry(sh, { depth: 11.8, bevelEnabled: false }); rg.translate(0, 0, -5.9); rg.rotateY(PI / 2);
    const roof = new THREE.Mesh(rg, roofM); roof.position.y = 6.6; roof.castShadow = true; house.add(roof);
    const win = (x, y, z, alongZ) => {
      if (alongZ) { box(0.08, 1.5, 1.2, x, y, z, trim, house); box(0.1, 1.25, 0.95, x + Math.sign(x) * 0.02, y, z, glass, house); }
      else { box(1.2, 1.5, 0.08, x, y, z, trim, house); box(0.95, 1.25, 0.1, x, y, z + Math.sign(z) * 0.02, glass, house); }
    };
    for (const [y, z] of [[1.8, -2.8], [4.8, -2.8], [1.8, 2.8]]) win(5.52, y, z, true);
    box(1.1, 2.4, 2.8, 6.05, 4.9, 2.8, wall, house); win(6.62, 4.9, 2.8, true);
    for (const s of [-1, 1]) for (const [x, y] of [[-3, 1.8], [0.8, 1.8], [-3, 4.8], [0.8, 4.8], [3.6, 4.8]]) win(x, y, s * 5.02, false);
    box(0.12, 0.9, 2.2, 5.62, 7.7, 0, glass, house); box(0.08, 1.1, 2.5, 5.58, 7.7, 0, trim, house);
    const porch = new THREE.Group(); house.add(porch);
    const porchM = mat(c.porch ?? "#d9d4c8"), porchRoof = mat(c.roof ?? "#5d4e44");
    box(2.8, 0.6, 10.4, 6.9, 0.3, 0, porchM, porch);
    for (const z of [-4.8, -2.4, 2.4, 4.8]) { const col = new THREE.Mesh(new THREE.CylinderGeometry(0.15, 0.17, 2.5, 10), porchM); col.position.set(8.05, 1.85, z); col.castShadow = true; porch.add(col); }
    box(3.1, 0.22, 10.8, 7.0, 3.2, 0, porchRoof, porch);
    box(1.0, 0.3, 1.9, 8.8, 0.15, 0, porchM, porch); box(0.5, 0.3, 1.9, 8.55, 0.45, 0, porchM, porch);
    const sh2 = new THREE.Shape([new THREE.Vector2(-1.8, 0), new THREE.Vector2(1.8, 0), new THREE.Vector2(0, 1.1)]);
    const pg = new THREE.ExtrudeGeometry(sh2, { depth: 0.3, bevelEnabled: false }); pg.rotateY(PI / 2);
    const ped = new THREE.Mesh(pg, mat(c.trim ?? "#f3efe6")); ped.position.set(8.3, 3.3, 0); ped.castShadow = true; porch.add(ped);
    const timber = mat(c.timber ?? "#c49a6c"), studs = [];
    const post = (x, z) => { const g = new THREE.BoxGeometry(0.16, 6.6, 0.16); g.translate(0, 3.3, 0); const m = new THREE.Mesh(g, timber); m.position.set(x, 0, z); m.castShadow = true; house.add(m); studs.push(m); };
    for (let x = -5.3; x <= 5.31; x += 1.766) for (const z of [-4.8, 4.8]) post(x, z);
    for (let z = -3.2; z <= 3.21; z += 1.6) for (const x of [-5.3, 5.3]) post(x, z);
    studs.forEach((s, i) => (s.userData.d = (i / studs.length) * 0.2));
    const ev = mergeEvents(p.events);
    return { update(t) {
      const st = stateAt(ev, p.present, t);
      const u = st.how === "build" || st.how === "unbuild" ? (st.dir > 0 ? st.u : 1 - st.u) : amount(st);   // 0 none .. 1 finished
      house.visible = u > 0;
      if (u <= 0) return;
      studs.forEach((s) => { const k = smooth(u, s.userData.d, s.userData.d + 0.12); s.scale.y = Math.max(0.001, k); s.visible = k > 0.001 && u < 0.97; });
      clip.constant = u >= 1 ? 100 : lerp(0, 10.4, clamp((u - 0.25) / 0.6, 0, 1));
      const pc = smooth(u, 0.8, 0.93); porch.visible = pc > 0.001; porch.scale.set(1, Math.max(0.001, pc), 1);
      // roof_drop [t0, t1]: the roof is lowered on last, lands at t1 and settles (a 5 cm bounce), so the build ends on a beat
      roof.position.y = 6.6; roof.visible = true;
      if (p.roof_drop) {
        const [a, b] = p.roof_drop;
        if (t < a) roof.visible = !(st.how === "build" && st.dir > 0);
        else if (t < b + 0.35) {
          clip.constant = 100;                                  // the walls are up by now; nothing may clip the falling roof
          const v = clamp((t - a) / (b - a), 0, 1), w = clamp((t - b) / 0.35, 0, 1);
          roof.position.y = 6.6 + 2.6 * (1 - EASE.in(v)) + (t >= b ? 0.05 * Math.sin(w * PI) * (1 - w) : 0);
        }
      }
    } };
  },
  rail_fence(p, ctx) {                                       // a low two-rail fence along edges; sinks into the ground and rises
    const g = new THREE.Group(); ctx.scene.add(g);
    const rail = mat(p.color ?? "#f1ece0"), H = p.height ?? 0.9;
    for (const [[ax, az], [bx, bz]] of p.edges) {
      const len = Math.hypot(bx - ax, bz - az), n = Math.ceil(len / (p.post_spacing ?? 2.2)), ry = -Math.atan2(bz - az, bx - ax);
      for (const y of [H * 0.83, H * 0.44]) { const r = box(len, 0.08, 0.06, (ax + bx) / 2, y, (az + bz) / 2, rail, g); r.rotation.y = ry; }
      for (let k = 0; k <= n; k++) { const u = k / n; box(0.1, H, 0.1, lerp(ax, bx, u), H / 2, lerp(az, bz, u), rail, g); }
    }
    const ev = mergeEvents(p.events);
    return { update(t) { const st = stateAt(ev, p.present, t), y = heightOffset(st, H + 0.1); g.position.y = y; g.visible = y > -H - 0.09; } };
  },
  stake_line(p, ctx) {                                       // survey stakes with flags; each drops in with a bounce, all sink or rise together
    const wood = mat(p.color ?? "#b08a5a"), tape = mat(p.flag ?? "#f2a33a", { emissive: 0xa0600c, roughness: 0.6, side: THREE.DoubleSide });
    const items = p.items.map((it) => {
      const g = new THREE.Group(); g.position.set(it.at[0], 0, it.at[1]); ctx.scene.add(g);
      box(0.09, 1.0, 0.09, 0, 0.5, 0, wood, g);
      const f = new THREE.Mesh(new THREE.PlaneGeometry(0.5, 0.3), tape); f.position.set(0, 0.82, 0.26); f.rotation.y = PI / 2; g.add(f);
      box(0.12, 0.12, 0.12, 0, 1.0, 0, tape, g);
      const own = it.drop != null ? [{ t0: it.drop, t1: it.drop + 0.4, do: "enter", how: "drop" }] : [];
      return { g, ev: mergeEvents(p.events, own, it.events), present: it.present ?? p.present };
    });
    return { update(t) { for (const it of items) { const st = stateAt(it.ev, it.present, t), y = heightOffset(st, 1.05); it.g.visible = y > -1.04; it.g.position.y = y; } } };
  },
  dash_line(p, ctx) {                                        // a painted dashed line on the ground: grows dash by dash, retracts, fades
    const n = p.count ?? 30, step = p.step ?? [-2.4, 0], from = p.from;
    const dashes = new THREE.InstancedMesh(new THREE.BoxGeometry(p.dash ?? 1.2, 0.03, p.width ?? 0.2), mat(p.color ?? "#f2a33a", { emissive: hex(p.emissive ?? "#8a5010"), transparent: true }), n);
    const m = new THREE.Matrix4(), ry = Math.atan2(-step[1], step[0]);
    for (let i = 0; i < n; i++) { m.makeRotationY(ry).setPosition(from[0] + i * step[0], 0.04, from[1] + i * step[1]); dashes.setMatrixAt(i, m); }
    ctx.scene.add(dashes);
    const ev = mergeEvents(p.events);
    return { update(t) {
      const st = stateAt(ev, p.present, t); let count = st.on || st.how ? n : 0, op = 1;
      if (st.how === "grow" || st.how === "retract") count = Math.round(n * amount(st));
      else if (st.how) op = amount(st);
      dashes.count = count; dashes.visible = count > 0 && op > 0.01; dashes.material.opacity = op;
    } };
  },
  band(p, ctx) {                                             // a translucent strip on the ground (a planned road): grows along its length, pulses, fades
    const g = new THREE.PlaneGeometry(1, p.width ?? 7); g.translate(0.5, 0, 0);
    const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ color: hex(p.color ?? "#d94a3a"), transparent: true, opacity: 0, depthWrite: false }));
    m.rotation.order = "YXZ"; m.rotation.y = Math.atan2(-(p.dir?.[1] ?? 0), p.dir?.[0] ?? -1); m.rotation.x = -PI / 2;
    m.position.set(p.from[0], p.y ?? 0.035, p.from[1]); ctx.scene.add(m);
    const L = p.length ?? 56, base = p.opacity ?? 0.38, ev = mergeEvents(p.events);
    return { update(t) {
      const st = stateAt(ev, p.present ?? false, t), e = st.ev || [...ev].reverse().find((x) => x.t1 <= t && x.do === "enter");
      const peak = e && e.opacity != null ? e.opacity : base;
      let len = 1, op = st.on ? peak : 0;
      if (st.how === "grow") { len = EASE.inOut(st.u); op = peak; }
      else if (st.how) op = peak * amount(st);
      for (const pt of p.pulses || []) op += 0.12 * Math.sin(Math.max(0, t - pt) * 6) * smooth(t, pt, pt + 0.4) * (1 - smooth(t, pt + 1.6, pt + 2.2)) * (op > 0 ? 1 : 0);
      m.visible = op > 0.005 && len > 0.001; m.material.opacity = op; m.scale.set(Math.max(0.001, L * len), 1, 1);
    } };
  },
  lantern_post(p, ctx) {                                     // lanterns on posts: they arrive and leave with anticipation, light the set and glow
    const items = p.items.map((it) => {
      const g = new THREE.Group(); g.position.set(it.at[0], p.height ?? 2.4, it.at[1]); ctx.scene.add(g);
      const body = new THREE.MeshBasicMaterial({ color: 0xffb45a });
      g.add(new THREE.Mesh(new THREE.BoxGeometry(0.18, 0.26, 0.18), body));
      box(0.1, (p.height ?? 2.4) - 0.1, 0.1, 0, -((p.height ?? 2.4) - 0.1) / 2 - 0.13, 0, mat(p.post ?? "#5a4632"), g);
      const pr = practical(g, { intensity: p.intensity ?? 36, range: p.range ?? 28, glow: p.glow ?? 1.1, body });
      pr.light.position.y = 0.35;
      return { g, pr, ev: mergeEvents(p.events, it.events), present: it.present ?? p.present };
    });
    return { update(t, world) { for (const it of items) { const s = popScale(stateAt(it.ev, it.present, t)); it.g.visible = s > 0.001; it.g.scale.setScalar(Math.max(s, 0.001)); it.pr.set(clamp(s, 0, 1), world.lamp); } } };
  },
};
// a piece that is simply there or not (with a fade if its material allows)
function eventsVisible(p, m) {
  if (!p.events) return {};
  const ev = mergeEvents(p.events);
  return { update(t) { const k = amount(stateAt(ev, p.present, t)); m.visible = k > 0.001; if (m.material.transparent !== undefined) { m.material.transparent = k < 0.999; m.material.opacity = k; } } };
}

export const PIECE_TYPES = Object.keys(TYPES);
export async function buildSet(set, ctx) {
  const loader = new GLTFLoader(), cache = new Map();
  ctx.loadGLB = (url) => { if (!cache.has(url)) cache.set(url, new Promise((res, rej) => loader.load(url, res, undefined, rej))); return cache.get(url); };
  const built = await Promise.all((set.pieces || []).map(async (p) => {
    const make = TYPES[p.type];
    if (!make) throw new Error("unknown set piece type " + p.type);
    const r = await make(p, ctx);
    return { id: p.id, update: r.update || (() => {}) };
  }));
  return { pieces: built, update(t, world) { for (const b of built) b.update(t, world); } };
}
export { span };
