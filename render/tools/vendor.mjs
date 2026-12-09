// Copy the pinned runtime libraries and OFL fonts out of root node_modules into the render kit.
//   npm ci; npm run vendor
// Scenes load these by relative path only: no CDN, no network at render time (docs/reference/hyperframes.md).
import { copyFileSync, mkdirSync, readFileSync, writeFileSync, existsSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const renderDir = join(dirname(fileURLToPath(import.meta.url)), "..");
const repoRoot = join(renderDir, "..");
const nm = join(repoRoot, "node_modules");
const pkg = JSON.parse(readFileSync(join(repoRoot, "package.json"), "utf8"));

const copies = [
  ["gsap/dist/gsap.min.js", "vendor/gsap.min.js"],
  ["three/build/three.module.js", "vendor/three/three.module.js"],
  ["three/build/three.core.js", "vendor/three/three.core.js"],
  ["three/LICENSE", "vendor/three/LICENSE"],
];
const fonts = {
  "space-grotesk": [400, 500, 700],
  inter: [400, 600, 700],
  "jetbrains-mono": [400, 700],
};
for (const [fam, weights] of Object.entries(fonts)) {
  for (const w of weights) copies.push([`@fontsource/${fam}/files/${fam}-latin-${w}-normal.woff2`, `brand/fonts/${fam}-${w}.woff2`]);
  copies.push([`@fontsource/${fam}/LICENSE`, `brand/fonts/${fam}-OFL.txt`]);
}

const manifest = { generated_by: "render/tools/vendor.mjs", versions: pkg.dependencies, files: [] };
for (const [src, dst] of copies) {
  const from = join(nm, src);
  if (!existsSync(from)) throw new Error(`missing ${src}: run npm ci in the repo root first`);
  mkdirSync(dirname(join(renderDir, dst)), { recursive: true });
  copyFileSync(from, join(renderDir, dst));
  manifest.files.push(dst);
}
writeFileSync(join(renderDir, "vendor/MANIFEST.json"), JSON.stringify(manifest, null, 1) + "\n");
console.log(`vendored ${manifest.files.length} files (gsap ${pkg.dependencies.gsap}, three ${pkg.dependencies.three})`);
