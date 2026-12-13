// shade.js: the cel-shading pass for the cut-out cards. Browser only (THREE, canvas).
//
// A flat card lit by a flat normal is one flat tone. Each part instead gets a normal map grown from its own
// silhouette (the alpha, blurred, then its slope), so its edges turn away from the card like a rounded volume.
// A toon material then lights it with the scene's real lights through a two-step gradient: one light tone and
// one shadow tone per part, decided by the key light's direction against that part's shape. When the key light
// swings (a lantern is lifted, the sun goes down), the shadow side of every part follows it.
import * as THREE from "three";

// the gradient: u = (N.L + 1) / 2; below the threshold the shadow tone, above it the light tone
export function gradientMap({ shadow = 0.42, light = 1.0, threshold = 0.56, tint = [0.92, 0.9, 1.0], steps = 16 } = {}) {
  const data = new Uint8Array(steps * 4);
  for (let i = 0; i < steps; i++) {
    const u = (i + 0.5) / steps, v = u < threshold ? shadow : light, t = u < threshold ? tint : [1, 1, 1];
    data.set([Math.round(255 * v * t[0]), Math.round(255 * v * t[1]), Math.round(255 * v * t[2]), 255], i * 4);
  }
  const tex = new THREE.DataTexture(data, steps, 1, THREE.RGBAFormat);
  tex.minFilter = tex.magFilter = THREE.NearestFilter; tex.generateMipmaps = false; tex.needsUpdate = true;
  return tex;
}

// a tangent-space normal map from a canvas's alpha: blur, slope, normal (OpenGL convention: +y up)
export function normalCanvas(cv, { radius = 0.08, strength = 3.0, maxR = 22 } = {}) {
  const W = cv.width, H = cv.height, src = cv.getContext("2d").getImageData(0, 0, W, H).data;
  const r = Math.max(2, Math.min(maxR, Math.round(Math.min(W, H) * radius)));
  let a = new Float32Array(W * H), b = new Float32Array(W * H);
  for (let i = 0; i < W * H; i++) a[i] = src[i * 4 + 3] / 255;
  const blurH = (s, d) => { for (let y = 0; y < H; y++) { let acc = 0; const row = y * W;
    for (let x = -r; x <= r; x++) acc += s[row + Math.min(W - 1, Math.max(0, x))];
    for (let x = 0; x < W; x++) { d[row + x] = acc / (2 * r + 1); acc += s[row + Math.min(W - 1, x + r + 1)] - s[row + Math.max(0, x - r)]; } } };
  const blurV = (s, d) => { for (let x = 0; x < W; x++) { let acc = 0;
    for (let y = -r; y <= r; y++) acc += s[Math.min(H - 1, Math.max(0, y)) * W + x];
    for (let y = 0; y < H; y++) { d[y * W + x] = acc / (2 * r + 1); acc += s[Math.min(H - 1, y + r + 1) * W + x] - s[Math.max(0, y - r) * W + x]; } } };
  for (let pass = 0; pass < 2; pass++) { blurH(a, b); blurV(b, a); }
  const out = document.createElement("canvas"); out.width = W; out.height = H;
  const g = out.getContext("2d"), img = g.createImageData(W, H), o = img.data, k = strength * r;
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const i = y * W + x;
    const gx = a[y * W + Math.min(W - 1, x + 1)] - a[y * W + Math.max(0, x - 1)];
    const gy = a[Math.min(H - 1, y + 1) * W + x] - a[Math.max(0, y - 1) * W + x];
    let nx = -gx * k, ny = gy * k, nz = 1; const l = Math.hypot(nx, ny, nz); nx /= l; ny /= l; nz /= l;
    o[i * 4] = Math.round((nx * 0.5 + 0.5) * 255); o[i * 4 + 1] = Math.round((ny * 0.5 + 0.5) * 255); o[i * 4 + 2] = Math.round((nz * 0.5 + 0.5) * 255); o[i * 4 + 3] = 255;
  }
  g.putImageData(img, 0, 0);
  return out;
}

export function canvasTexture(cv, { srgb = true } = {}) {
  const t = new THREE.CanvasTexture(cv);
  if (srgb) t.colorSpace = THREE.SRGBColorSpace; else t.colorSpace = THREE.NoColorSpace;
  t.anisotropy = 4;
  return t;
}

// the material every card uses; emissive keeps a card readable when its whole face is turned from the key
export function celMaterial({ map, normalMap, gradient, emissive = 0.16, normalScale = 1 }) {
  const m = new THREE.MeshToonMaterial({ map, gradientMap: gradient, alphaTest: 0.5, side: THREE.DoubleSide,
    emissive: 0xffffff, emissiveMap: map, emissiveIntensity: emissive });
  if (normalMap) { m.normalMap = normalMap; m.normalScale = new THREE.Vector2(normalScale, normalScale); }
  return m;
}

// a horizontally mirrored copy of a canvas (a character facing left)
export function mirrorCanvas(cv) {
  const o = document.createElement("canvas"); o.width = cv.width; o.height = cv.height;
  const g = o.getContext("2d"); g.translate(cv.width, 0); g.scale(-1, 1); g.drawImage(cv, 0, 0); return o;
}
