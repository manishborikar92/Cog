# HyperFrames and the render toolchain

**Owner:** Claude Code only (stages 6 and 7). Antigravity's permissions deny render commands.

## Stack

| Layer | Tool | Notes |
| --- | --- | --- |
| Renderer | **HyperFrames** (Apache 2.0), pinned in root `package.json` | HTML/CSS/SVG/GSAP/Three.js become a deterministic MP4. It renders by seeking a paused timeline frame by frame. |
| Motion | GSAP (the global `gsap-skills`) | One paused timeline per composition, registered in `window.__timelines` |
| 3D | Three.js (the global `threejs-skills`) | Driven only by timeline time, never by the wall clock. See the determinism test below. |
| Characters | the `svg-character-animation` skill plus `render/lib/rig.js` | Bones, blink, look-at, mouth shapes, facial expressions, squash and stretch |
| Maths inserts | Manim CE 0.19 in `.venv` | Renders transparent clips that are composited as `<video>` layers. `MathTex` needs MiKTeX. |
| QA frames | `npx hyperframes snapshot`, `check`, and playwright-cli | |
| Encode | FFmpeg 7.1 (libx264) | `cog-finalize` (`src/cogandcode/qa/finalize.py`), following the [export spec](../standards/export-spec.md) |

## Running the CLI

The CLI is pinned. Run it from `render/`, or point it at an episode's scenes folder:

```powershell
node $env:USERPROFILE\.claude\skills\hyperframes\scripts\plugin-cli.mjs <command> [dir]
```

| Command | Use |
| --- | --- |
| `check --json [dir]` | Contract lint. Must show 0 errors before any render. |
| `timeline --json [dir]` | What plays when |
| `snapshot --review [dir]` / `snapshot --at 1.5,3.2` | Frame stills for review |
| `preview [dir]` | Studio preview. The HyperFrames desktop app can edit the same files. |
| `render [dir] --quality draft\|delivery --fps 30 --output <file>` | `draft` for animatics and reviews, `delivery` for the final picture. FFmpeg then makes the delivery file. |

## Project layout

```text
render/                    the render kit (source of truth, tracked; no node_modules or build caches)
  vendor/                  gsap.min.js, three/ (module + core + LICENSE), MANIFEST.json
  brand/                   tokens.css (house tokens + fonts/), house.css, captions.js, safezone.html, finish.css
  lib/                     techniques, plus house.js (the house look): rand.js, geom.js, springs.js, camera.js, paper.js,
                           particles.js, counter.js, diagrams.js, gear-iris.js, rig.js, light.js, fracture.js, house.js (the house style),
                           atmosphere.js, generators.js (classic scripts, in LIB_ORDER) and hero3d.mjs (ES module)
  tools/vendor.mjs         copies pinned runtime deps from root node_modules/ into render/vendor/ and brand/fonts/
tests/fixtures/seek/       the Three.js and GSAP seek-determinism fixtures
episodes/<id>/06_animation/scenes/   the episode's own HyperFrames project
  index.html               root: one host per beat (track 0), overlay (track 1), safezone guides (track 2,
                           --guides only), the mix (track 3)
  compositions/            B01.html … one per beat, overlay.html, safezone.html
  data/timeline.js         window.CC_DATA: beats, word times, twist_at (a script, never a fetch)
  kit/                     a copy of render/brand, lib and vendor (only kit/KIT.json is tracked)
  assets/audio/mix.wav     copied from 05_audio/mix/ when it exists
```

Each project is **self-contained**: the kit is copied in, not linked, so a project renders offline and a
finished episode keeps rendering the same even after the kit changes. `kit/KIT.json` records the git revision
and a digest of what was copied. `cog-scenes` (`src/cogandcode/cli/scenes.py`) manages all of it:

| Command | Does |
| --- | --- |
| `cog-scenes init <episode> [--plate none\|paper\|glass] [--three] [--guides] [--force]` | Sets up the frame only: the kit, `data/timeline.js` (from `storyboard.json`, or `voice_timeline.json` when present), the captions layer, an empty root, `ep/` for the episode's drawing code, and the mix. No per-beat placeholders and no fixed look: the shot plan decides the structure. |
| `cog-scenes data <episode>` | Rewrites `data/timeline.js` after the voice or the storyboard changes |
| `cog-scenes sync <episode>` | Re-copies the kit (after a kit fix) |
| `cog-scenes kit <dir> [--three]` | Copies the kit into any folder |

## The kit's JavaScript API

All kit scripts are classic scripts that attach to `window.CC`, loaded in the order `cog-scenes` writes them.

| Call | Use |
| --- | --- |
| `CC.register(id, tl)` | **Every composition ends with this** instead of assigning `window.__timelines` itself. It primes the timeline (renders it to the end and back) so a frame never depends on which frames were seeked before it. |
| `CC.rand(seed)`, `CC.hash(s)`, `CC.noise1(x, seed)` | Seeded randomness and smooth noise |
| `CC.spring`, `CC.springEase`, `CC.gearPath`, `CC.gearTrain` | Springs, gear outlines and meshed gear trains at the right ratios |
| `CC.lerp`, `CC.clamp`, `CC.seg`, `CC.svgPts`, `CC.svgPath`, `CC.polyArea`, `CC.polyCentroid`, `CC.clipHalf`, `CC.pointInPoly`, `CC.polyLen`, `CC.pointAt`, `CC.uid` | Shared 2D geometry (`geom.js`) |
| `CC.camera`, `CC.parallax`, `CC.kick` | Camera keys, multi-plane parallax, impact shake |
| `CC.whip`, `CC.whipCut`, `CC.dollyZoom`, `CC.dive`, `CC.stage3d`, `CC.orbit` | Camera moves: whip pan with directional motion blur, whip from shot to shot, vertigo dolly-zoom over depth planes, push through a point into the next shot, CSS 3D stage and orbit. Give each move its own wrapper element. |
| `CC.paperDefs(host, opts)` | SVG filters: paper, hero, part, grain, ink and a hatch pattern |
| `CC.drive`, `CC.particles` | Drive a canvas from timeline time; seeded analytic particles |
| `CC.counter` | Animated numbers |
| `CC.shards`, `CC.shardSvg`, `CC.shatter`, `CC.fracture`; `CC.crack`, `CC.crackSvg`, `CC.crackGrow`, `CC.crackSet`, `CC.crackTip` | Fracture (`fracture.js`): split any polygon into seeded Voronoi or recursive-cut shards; shatter them (burst, spin, gravity, floor bounce, settle, or `reverse` to assemble) from a simulation computed once and sampled by seek time; a growing, forking crack |
| `CC.canvas`, `CC.fog`, `CC.smoke`, `CC.sparks`, `CC.rays`, `CC.water` (`.surface(x, t)`), `CC.precip` (rain or snow), `CC.fxDrive`, `CC.drawAll`, `CC.rgba` | Atmosphere (`atmosphere.js`): canvas effects drawn as pure functions of time, each taking the episode's palette and `scale` |
| `CC.glow`, `CC.rimLight`, `CC.shade`, `CC.dropShadow`, `CC.haze`, `CC.lightWash`; `CC.contactShadow`, `CC.lightPool`; `CC.depthOfField`, `CC.focusPull`, `CC.glowPulse`, `CC.flash` | Light and depth (`light.js`): SVG filters for bloom, rim and key-light shading, contact shadows and light pools, blur and haze by depth, focus pulls, impact flash |
| `CC.waveLine`, `CC.wavePath`, `CC.ridge`, `CC.ridgePath`, `CC.skyline`, `CC.scatter`, `CC.crowd`, `CC.crowdSvg`, `CC.figureSvg`, `CC.crowdPose`, `CC.crowdDrive`, `CC.mix` | Generators (`generators.js`): wave lines, terrain and skyline silhouettes, spaced scatter, crowds of simple figures (bob, sway, stadium wave), colour mixing for depth tints |
| `CC.drawOn`, `CC.flowAlong`, `CC.labelIn`, `CC.callout` | Diagram line draw-on, flow dots, labels and callouts |
| `CC.gearIris(tl, host, at, opts)` | An optional gear-shaped iris transition, centred on the impact time (a kit option, never an obligation) |
| `CC.rig(root)` | Character rig: `pose`, `blink`, `autoBlink`, `look`, `breathe`, `talk`, `squash`, `hop` (bones from `data-pivot`), plus the face: `expressions({...})` to define or override, `express(tl, name, at)` and `react(tl, name, at, {hold, back})`. Built-in expressions (neutral, happy, surprised, worried, angry, sceptical, determined) are relative offsets on the markup `.brow-l/.brow-r`, `.lid-l/.lid-r`, `.cheek`, `.pupil` and `.mouth > .m-<shape>`; the episode draws the face. |
| `CC.captions(tl, host, words, opts)` | The brand kinetic captions (used by the overlay; scenes never draw their own) |

Three.js scenes import `./kit/vendor/three/three.module.js` and draw only from `e.detail.time` in an
`hf-seek` listener. For a lit 2.5D hero shot, `import { heroStage, camPath, lerpKeys } from "./kit/lib/hero3d.mjs"`
(kit copied with `--three`): `heroStage(THREE, canvas, { background, fog, key, rim, fill, ground })` sets up key,
rim and fill lights, soft shadows and distance fog; add meshes with `st.add`, animate in `st.frame((t) => …)`,
move the camera with `camPath(camera, t, keys)`, then `st.bind()`.

The library holds techniques; `house.js` and `house.css` hold the one house look (creative bible, section 4). Elsewhere every colour, scale, seed and shape comes from the caller
(defaults are neutral greys), and each episode draws its own objects in its own `ep/*.js`. Effects that are
drawn per frame (shatter, atmosphere, crowds, focus pulls, dolly-zoom) run through `CC.drive`, so they are pure
functions of seek time; anything simulated is computed once at build time and sampled. Their seek tests are
`tests/integration/test_seek_determinism_techlib.py` (fixtures `techlib.html`, `hero3d.html`) and `tests/unit/test_techlib.py`.

## Determinism test

`tests/integration/test_seek_determinism.py` snapshots the Three.js and GSAP fixtures (`tests/fixtures/seek/`) in two different
orders and requires identical pixels (max difference 2, mean 0.01). Run it after any change to `render/lib`
or `render/brand`.

## Rules that matter here

- Every timed element has `class="clip"`, `data-start` and `data-duration`. Each composition registers one paused timeline.
- No `Date.now()`, no unseeded `Math.random()` (use `render/lib/rand.js`), no network fetches, no timers, no `repeat: -1`.
- Assets are referenced by relative path only. **No remote URLs:** QA's provenance check fails them.
- Fonts come only from `render/brand/fonts/`, through `@font-face`.
- 1080×1920 at 30 fps (pipeline v5; 60 before), and every composition declares it. Animatics are 540×960 at 30 fps.

## Blocked skills

The globally installed `media-use` and `style-sampling` skills source or generate AI and stock media. **They must not be invoked in this project** (see `AGENTS.md` and the [asset policy](../standards/asset-policy.md)). Treat `npx hyperframes init` and `skills update` with the same care: they reinstall the core skill set. If either runs inside this repo, delete any `media-use` folder it creates under `.claude/skills` or `.agents/skills`.
