// stage.js: the renderer, the sky, the key light and fill, the light states, the post chain (depth of field, bloom,
// grain, vignette) and the transition overlays (dissolve, foreground wipe, push-through). Browser only.
// Everything is set from the seek time t: no clocks, no rAF, no Math.random.
import * as THREE from "three";
import { EffectComposer } from "three/addons/postprocessing/EffectComposer.js";
import { RenderPass } from "three/addons/postprocessing/RenderPass.js";
import { UnrealBloomPass } from "three/addons/postprocessing/UnrealBloomPass.js";
import { BokehPass } from "three/addons/postprocessing/BokehPass.js";
import { OutputPass } from "three/addons/postprocessing/OutputPass.js";
import { ShaderPass } from "three/addons/postprocessing/ShaderPass.js";
import { rng } from "../cast/util.js";
import { lerp } from "./timeline.js";

const C = (h) => new THREE.Color(h);
// the light states: sky (top, mid, horizon), fog, fill (sky, ground, intensity), key (colour, intensity, direction),
// exposure, stars, practical lights (lamp: 0 off by day .. 1 full at night), cloud colour
export const LIGHT_STATES = {
  dawn:   { top: 0x3a5482, mid: 0xa99cb6, hor: 0xf6b27c, fog: 0xe6c6aa, fogD: 0.0022, hs: 0xbfc6e0, hg: 0x4a3a2e, hi: 1.0,  key: 0xffb978, ki: 1.9, kd: [50, 30, -16], exp: 1.0,  stars: 0.15, lamp: 0.25, cloud: 0xf0b8a8 },
  day:    { top: 0x3b78c8, mid: 0x86b6e6, hor: 0xd8e6ee, fog: 0xc8d8e4, fogD: 0.004,  hs: 0xcfe0ff, hg: 0x5a4a35, hi: 1.0,  key: 0xfff1da, ki: 2.4, kd: [30, 50, -25], exp: 0.95, stars: 0,    lamp: 0,    cloud: 0xffffff },
  golden: { top: 0x4a6fae, mid: 0xd9b89a, hor: 0xffc890, fog: 0xe6c8a8, fogD: 0.0015, hs: 0xf2e2cc, hg: 0x5a4a35, hi: 1.05, key: 0xffc488, ki: 2.2, kd: [55, 30, -24], exp: 1.0,  stars: 0,    lamp: 0.1,  cloud: 0xffd2a0 },
  dusk:   { top: 0x1c2450, mid: 0x6a5a8a, hor: 0xe08a5a, fog: 0x4a4060, fogD: 0.006,  hs: 0x8a88c0, hg: 0x2a2018, hi: 0.8,  key: 0xff9a5a, ki: 1.2, kd: [60, 14, -20], exp: 1.15, stars: 0.4,  lamp: 0.7,  cloud: 0x9a7a90 },
  night:  { top: 0x03071a, mid: 0x0b1430, hor: 0x1f2a4a, fog: 0x10162a, fogD: 0.010,  hs: 0x7080b8, hg: 0x1a1410, hi: 0.95, key: 0x9fb4ff, ki: 1.0, kd: [-30, 40, 20], exp: 1.25, stars: 1,    lamp: 1,    cloud: 0x39425e },
};
const COLOR_KEYS = new Set(["top", "mid", "hor", "fog", "hs", "hg", "key", "cloud"]);
export function lightStates(overrides = {}) {
  const out = {};
  const all = { ...LIGHT_STATES };
  for (const k in overrides) all[k] = { ...(LIGHT_STATES[overrides[k].base] || LIGHT_STATES.day), ...overrides[k] };
  for (const k in all) { const s = all[k], o = {}; for (const f in s) o[f] = COLOR_KEYS.has(f) ? C(typeof s[f] === "string" ? s[f].replace("#", "0x") * 1 : s[f]) : s[f]; out[k] = o; }
  return out;
}
export function mixState(a, b, u) {
  const o = {};
  for (const k in a) { const va = a[k], vb = b[k] ?? va; o[k] = va && va.isColor ? va.clone().lerp(vb, u) : Array.isArray(va) ? va.map((v, i) => lerp(v, vb[i], u)) : typeof va === "number" ? lerp(va, vb, u) : va; }
  return o;
}

export function makeStage(canvas, W, H, opts = {}) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true, powerPreference: "high-performance" });
  renderer.setPixelRatio(1);
  renderer.setSize(W, H, false);
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  renderer.localClippingEnabled = true;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.outputColorSpace = THREE.SRGBColorSpace;

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(40, W / H, 0.1, 900);
  scene.add(camera);
  scene.fog = new THREE.FogExp2(0xc8d8e4, 0.004);

  // the sky dome: a three-colour gradient with seeded stars
  const sky = new THREE.Mesh(new THREE.SphereGeometry(450, 32, 16), new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, fog: false,
    uniforms: { top: { value: C(0x3b78c8) }, mid: { value: C(0x86b6e6) }, horizon: { value: C(0xd8e6ee) }, stars: { value: 0 } },
    vertexShader: "varying vec3 vP; void main(){ vP = normalize(position); gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.0); }",
    fragmentShader: `uniform vec3 top; uniform vec3 mid; uniform vec3 horizon; uniform float stars; varying vec3 vP;
      float h(vec3 p){ return fract(sin(dot(p, vec3(12.9898,78.233,45.164)))*43758.5453); }
      void main(){ float y = vP.y;
        vec3 c = mix(horizon, mid, smoothstep(-0.02, 0.18, y)); c = mix(c, top, smoothstep(0.18, 0.7, y));
        vec3 q = floor(vP*700.0); float s = step(0.9985, h(q)) * smoothstep(0.12, 0.5, y);
        gl_FragColor = vec4(c + vec3(s)*0.9*stars, 1.0); }`,
  }));
  sky.renderOrder = -2;
  scene.add(sky);

  const hemi = new THREE.HemisphereLight(0xcfe0ff, 0x5a4a35, 1.0);
  scene.add(hemi);
  const key = new THREE.DirectionalLight(0xffffff, 2);
  key.castShadow = true;
  key.shadow.mapSize.set(opts.shadowMap ?? 2048, opts.shadowMap ?? 2048);
  const box = opts.shadowBox ?? 45, sc = key.shadow.camera;
  sc.left = -box; sc.right = box; sc.top = box; sc.bottom = -box; sc.near = 1; sc.far = 300; sc.updateProjectionMatrix();
  key.shadow.bias = -0.0004; key.shadow.normalBias = 0.03; key.shadow.radius = 4;
  const target = opts.shadowCentre ?? [0, 0, 0];
  key.target.position.set(target[0], 0, target[2]);
  scene.add(key, key.target);

  // post: render -> depth of field -> bloom -> tone map -> grain and vignette
  const composer = new EffectComposer(renderer);
  composer.setPixelRatio(1);
  composer.setSize(W, H);
  composer.addPass(new RenderPass(scene, camera));
  const bokeh = new BokehPass(scene, camera, { focus: 10, aperture: 0.0015, maxblur: 0.008 });
  composer.addPass(bokeh);
  const bloom = new UnrealBloomPass(new THREE.Vector2(W / 2, H / 2), opts.bloom ?? 0.3, 0.6, opts.bloomThreshold ?? 1.1);
  composer.addPass(bloom);
  composer.addPass(new OutputPass());
  const finish = new ShaderPass({
    uniforms: { tDiffuse: { value: null }, seed: { value: 0 }, grain: { value: opts.grain ?? 0.03 }, vig: { value: opts.vignette ?? 0.3 } },
    vertexShader: "varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.0); }",
    fragmentShader: `uniform sampler2D tDiffuse; uniform float seed; uniform float grain; uniform float vig; varying vec2 vUv;
      float h(vec2 p){ return fract(sin(dot(p + seed, vec2(12.9898,78.233)))*43758.5453); }
      void main(){ vec4 c = texture2D(tDiffuse, vUv);
        float n = h(floor(vUv*vec2(${W}.0,${H}.0))) - 0.5; c.rgb += n*grain;
        vec2 d = vUv - 0.5; d.x *= ${(W / H).toFixed(4)}; c.rgb *= 1.0 - vig*smoothstep(0.25, 0.75, length(d)*1.35);
        gl_FragColor = c; }`,
  });
  composer.addPass(finish);

  // overlays drawn after the post chain: the outgoing shot of a dissolve, or a push-through's texture
  const shotTex = new THREE.FramebufferTexture(W, H);
  const overlayScene = new THREE.Scene(), overlayCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  const overlayMat = new THREE.MeshBasicMaterial({ map: shotTex, transparent: true, opacity: 1, depthTest: false, depthWrite: false, toneMapped: false });
  overlayScene.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), overlayMat));

  // the foreground wipe: a drawn tree trunk that crosses the lens (in the world, just in front of the camera)
  const wipeCv = document.createElement("canvas"); wipeCv.width = 256; wipeCv.height = 1024;
  {
    const g = wipeCv.getContext("2d"), r = rng(31);
    const gr = g.createLinearGradient(0, 0, 256, 0); gr.addColorStop(0, "#1b130e"); gr.addColorStop(0.5, "#3a2a1e"); gr.addColorStop(1, "#140e0a");
    g.fillStyle = gr; g.fillRect(0, 0, 256, 1024);
    g.strokeStyle = "rgba(10,6,4,0.6)"; g.lineWidth = 3;
    for (let i = 0; i < 60; i++) { const x = r() * 256, y = r() * 1024; g.beginPath(); g.moveTo(x, y); g.lineTo(x + (r() - 0.5) * 14, y + 40 + r() * 120); g.stroke(); }
  }
  const wipeTex = new THREE.CanvasTexture(wipeCv); wipeTex.colorSpace = THREE.SRGBColorSpace;
  const wipe = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: wipeTex, fog: false, depthTest: false, depthWrite: false }));
  wipe.renderOrder = 999; wipe.visible = false; camera.add(wipe);

  const st = {
    renderer, scene, camera, composer, bokeh, bloom, finish, key, hemi, sky, W, H,
    applyLight(p) {
      const u = sky.material.uniforms;
      u.top.value.copy(p.top); u.mid.value.copy(p.mid); u.horizon.value.copy(p.hor); u.stars.value = p.stars;
      scene.fog.color.copy(p.fog); scene.fog.density = p.fogD;
      hemi.color.copy(p.hs); hemi.groundColor.copy(p.hg); hemi.intensity = p.hi;
      key.color.copy(p.key); key.intensity = p.ki;
      const tg = key.target.position; key.position.set(tg.x + p.kd[0], p.kd[1], tg.z + p.kd[2]);
      renderer.toneMappingExposure = p.exp;
    },
    setCamera(c) {
      camera.position.set(...c.pos); camera.fov = c.fov; camera.updateProjectionMatrix();
      camera.lookAt(...c.look); camera.updateMatrixWorld();
      bokeh.uniforms.focus.value = Math.hypot(c.look[0] - c.pos[0], c.look[1] - c.pos[1], c.look[2] - c.pos[2]);
      bokeh.uniforms.aperture.value = c.ap ?? 0.0012;
    },
    draw(t) { finish.uniforms.seed.value = Math.floor(t * 30) * 0.618; renderer.setRenderTarget(null); composer.render(); },
    // keep the frame just drawn (for a dissolve's outgoing shot)
    grab() { renderer.setRenderTarget(null); renderer.copyFramebufferToTexture(shotTex); },
    // draw the grabbed shot over the current frame at an opacity, or a flat colour (a push-through's texture)
    overlay(opacity, color = null) {
      overlayMat.map = color ? null : shotTex; overlayMat.color.set(color || 0xffffff); overlayMat.opacity = opacity; overlayMat.needsUpdate = true;
      const ac = renderer.autoClear; renderer.autoClear = false; renderer.setRenderTarget(null);
      renderer.render(overlayScene, overlayCam); renderer.autoClear = ac;
    },
    // the wipe's trunk across the lens: u 0 -> 1 crosses from left to right; covers the frame at u = 0.5
    setWipe(u, on) {
      wipe.visible = on; if (!on) return;
      const d = 0.6, h = 2 * d * Math.tan((camera.fov * Math.PI) / 360), w = h * camera.aspect;
      wipe.scale.set(w * 1.25, h * 1.1, 1); wipe.position.set(lerp(-1.4 * w, 1.4 * w, u), 0, -d);
    },
  };
  return st;
}
export { THREE };
