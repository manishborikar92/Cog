/* render/lib/hero3d.mjs: a small 2.5D hero-shot helper for Three.js (an ES module; it is copied with the kit
   but not loaded by LIB_ORDER). It sets up a lit scene with real depth (key, rim and fill lights, soft shadows,
   distance fog) whose every frame is drawn only from the HyperFrames seek time. No colours of its own beyond
   neutral greys: pass the episode's palette. Same pattern as tests/fixtures/seek/index.html.

     import * as THREE from "./kit/vendor/three/three.module.js";
     import { heroStage, camPath, lerpKeys } from "./kit/lib/hero3d.mjs";
     const st = heroStage(THREE, canvas, {
       background: "#202020" | null (transparent), fov: 35,
       fog: { color: "#202020", near: 6, far: 22 },          depth haze
       key:  { color: "#ffffff", intensity: 2.4, position: [4, 6, 5], shadow: true },
       rim:  { color: "#ffffff", intensity: 1.4, position: [-5, 2, -4] },
       fill: { sky: "#ffffff", ground: "#404040", intensity: 0.5 },
       ground: { y: 0, size: 40, color: null (shadow catcher only) | "#333", shadowOpacity: 0.35 } | false,
     });
     st.add(mesh, { cast: true, receive: false });
     st.frame((t, st) => { mesh.rotation.y = t * 0.6; camPath(st.camera, t, keys); });
     st.bind();          renders t = 0 now and on every hf-seek (time minus opts.offset, default 0)

   camPath(camera, t, [{ t: 0, pos: [0, 2, 9], look: [0, 1, 0], fov: 35, ease: "inOut" }, ...]) eases the
   camera between keys (dolly, crane, dive, orbit by key placement). lerpKeys(t, keys, field) returns any
   keyed vector or number. Every value is a pure function of t, so frames can be drawn in any order. */

const EASE = {
  linear: (u) => u,
  in: (u) => u * u * u,
  out: (u) => 1 - Math.pow(1 - u, 3),
  inOut: (u) => (u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2),
  sine: (u) => 0.5 - 0.5 * Math.cos(Math.PI * u),
};

// A key without the field holds the nearest earlier key's value (or the first later one), so every t resolves.
function valueAt(keys, i, field) {
  for (let j = i; j >= 0; j--) if (keys[j][field] !== undefined) return keys[j][field];
  for (let j = i + 1; j < keys.length; j++) if (keys[j][field] !== undefined) return keys[j][field];
  return undefined;
}

export function lerpKeys(t, keys, field) {
  if (t <= keys[0].t) return valueAt(keys, 0, field);
  for (let i = 1; i < keys.length; i++) {
    const a = keys[i - 1], b = keys[i];
    if (t <= b.t) {
      const u = (EASE[b.ease || "inOut"] || EASE.inOut)((t - a.t) / (b.t - a.t || 1));
      const va = valueAt(keys, i - 1, field), vb = valueAt(keys, i, field);
      if (va === undefined) return undefined;
      return Array.isArray(va) ? va.map((v, k) => v + (vb[k] - v) * u) : va + (vb - va) * u;
    }
  }
  return valueAt(keys, keys.length - 1, field);
}

export function camPath(camera, t, keys, base = {}) {
  const p = lerpKeys(t, keys, "pos"), l = lerpKeys(t, keys, "look") || [0, 0, 0];
  camera.position.set(p[0], p[1], p[2]);
  const fov = lerpKeys(t, keys, "fov") ?? base.fov ?? 35;   // always set, so a frame never inherits the last one's fov
  if (fov !== camera.fov) { camera.fov = fov; camera.updateProjectionMatrix(); }
  camera.lookAt(l[0], l[1], l[2]);
}

export function heroStage(THREE, canvas, o = {}) {
  const W = o.width ?? 1080, H = o.height ?? 1920;
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: o.background === null, preserveDrawingBuffer: true });
  renderer.setPixelRatio(1);
  renderer.setSize(W, H, false);
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  if (THREE.SRGBColorSpace) renderer.outputColorSpace = THREE.SRGBColorSpace;
  const scene = new THREE.Scene();
  if (o.background !== null) scene.background = new THREE.Color(o.background ?? "#202020");
  if (o.fog) scene.fog = new THREE.Fog(new THREE.Color(o.fog.color ?? o.background ?? "#202020"), o.fog.near ?? 6, o.fog.far ?? 22);
  const camera = new THREE.PerspectiveCamera(o.fov ?? 35, W / H, 0.1, 200);
  camera.position.set(0, 2, 9);
  camera.lookAt(0, 1, 0);

  const f = o.fill || {};
  const fill = new THREE.HemisphereLight(new THREE.Color(f.sky ?? "#ffffff"), new THREE.Color(f.ground ?? "#404040"), f.intensity ?? 0.5);
  scene.add(fill);
  const k = o.key || {};
  const key = new THREE.DirectionalLight(new THREE.Color(k.color ?? "#ffffff"), k.intensity ?? 2.4);
  key.position.set(...(k.position || [4, 6, 5]));
  if (k.shadow !== false) {
    key.castShadow = true;
    key.shadow.mapSize.set(2048, 2048);
    const s = k.shadowSize ?? 8;
    Object.assign(key.shadow.camera, { left: -s, right: s, top: s, bottom: -s, near: 0.5, far: 50 });
    key.shadow.radius = k.softness ?? 6;
    key.shadow.bias = -0.0005;
  }
  scene.add(key);
  const rm = o.rim || {};
  const rim = new THREE.DirectionalLight(new THREE.Color(rm.color ?? "#ffffff"), rm.intensity ?? 1.4);
  rim.position.set(...(rm.position || [-5, 2, -4]));
  scene.add(rim);

  let ground = null;
  if (o.ground !== false) {
    const g = o.ground || {};
    const mat = g.color ? new THREE.MeshStandardMaterial({ color: new THREE.Color(g.color), roughness: g.roughness ?? 0.9 })
      : new THREE.ShadowMaterial({ opacity: g.shadowOpacity ?? 0.35 });
    ground = new THREE.Mesh(new THREE.PlaneGeometry(g.size ?? 40, g.size ?? 40), mat);
    ground.rotation.x = -Math.PI / 2;
    ground.position.y = g.y ?? 0;
    ground.receiveShadow = true;
    scene.add(ground);
  }

  const frames = [];
  const st = {
    THREE, scene, camera, renderer, key, rim, fill, ground,
    add(obj, opts = {}) {
      obj.traverse((m) => { if (m.isMesh) { m.castShadow = opts.cast !== false; m.receiveShadow = !!opts.receive; } });
      scene.add(obj);
      return obj;
    },
    frame(fn) { frames.push(fn); return st; },
    renderAt(t) {
      for (const fn of frames) fn(t, st);
      renderer.render(scene, camera);
    },
    bind() {
      const off = o.offset ?? 0;
      window.addEventListener("hf-seek", (e) => st.renderAt(Math.max(0, e.detail.time - off)));
      st.renderAt(0);
      return st;
    },
  };
  return st;
}
