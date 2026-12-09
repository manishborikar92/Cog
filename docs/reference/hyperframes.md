# HyperFrames and the render toolchain

**Owner:** Claude Code only (stages 6 and 7). Antigravity's permissions deny render commands.

## Stack

| Layer | Tool | Notes |
| --- | --- | --- |
| Renderer | **HyperFrames** (Apache 2.0), pinned in root `package.json` | HTML/CSS/SVG/GSAP/Three.js become a deterministic MP4. It renders by seeking a paused timeline frame by frame. |
| Motion | GSAP (the global `gsap-skills`) | One paused timeline per composition, registered in `window.__timelines` |
| 3D | Three.js (the global `threejs-skills`) | Driven only by timeline time, never by the wall clock. See the determinism test below. |
| Characters | the `svg-character-animation` skill plus `render/lib/rig.js` | Bones, blink, look-at, mouth shapes, squash and stretch |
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
| `render [dir] --quality draft\|delivery --fps 60 --output <file>` | `draft` for animatics and reviews, `delivery` for the final picture. FFmpeg then makes the delivery file. |

## Project layout

```text
render/                    the render kit (source of truth, tracked; no node_modules or build caches)
  vendor/                  gsap.min.js, three/ (module + core + LICENSE), MANIFEST.json
  brand/                   tokens.css (+ fonts/), finish.css, captions.js, safezone.html
  lib/                     rand.js, springs.js, camera.js, paper.js, particles.js, counter.js, diagrams.js,
                           gear-iris.js, rig.js
  families/<name>/         family.json + authored style-test/ (test.json + compositions/scene.html)
  tools/vendor.mjs         copies pinned runtime deps from root node_modules/ into render/vendor/ and brand/fonts/
tests/fixtures/seek/       the Three.js seek-determinism fixture
episodes/<id>/06_animation/scenes/   the episode's own HyperFrames project
  index.html               root: one host per beat (track 0), overlay (track 1), safezone guides (track 2,
                           --guides only), the mix (track 3)
  compositions/            B01.html … one per beat, overlay.html, safezone.html
  data/timeline.js         window.CC_DATA: beats, word times, twist_at (a script, never a fetch)
  kit/                     a copy of render/brand, lib and vendor (only kit/KIT.json is tracked)
  assets/audio/mix.wav     copied from 05_audio/mix/ when it exists
.build/style-tests/<name>/ assembled runnable style-test projects (gitignored)
```

Each project is **self-contained**: the kit is copied in, not linked, so a project renders offline and a
finished episode keeps rendering the same even after the kit changes. `kit/KIT.json` records the git revision
and a digest of what was copied. `cog-scenes` (`src/cogandcode/cli/scenes.py`) manages all of it:

| Command | Does |
| --- | --- |
| `cog-scenes init <episode> [--family F] [--guides] [--force]` | Builds the animatic project from `storyboard.json` (and `voice_timeline.json` when present): a placeholder composition per beat, the caption overlay, the gear-iris at the first twist, the finish pass and the mix |
| `cog-scenes data <episode>` | Rewrites `data/timeline.js` after the voice or the storyboard changes |
| `cog-scenes sync <episode>` | Re-copies the kit (after a kit fix) |
| `cog-scenes kit <dir> [--three]` | Copies the kit into any folder |
| `cog-scenes styletest <family> [--out DIR]` | Assembles a family's style test into `.build/style-tests/<family>/` around its `compositions/scene.html` |

## The kit's JavaScript API

All kit scripts are classic scripts that attach to `window.CC`, loaded in the order `scenes.py` writes them.

| Call | Use |
| --- | --- |
| `CC.register(id, tl)` | **Every composition ends with this** instead of assigning `window.__timelines` itself. It primes the timeline (renders it to the end and back) so a frame never depends on which frames were seeked before it. |
| `CC.rand(seed)`, `CC.hash(s)`, `CC.noise1(x, seed)` | Seeded randomness and smooth noise |
| `CC.spring`, `CC.springEase`, `CC.gearPath`, `CC.gearTrain` | Springs, gear outlines and meshed gear trains at the right ratios |
| `CC.camera`, `CC.parallax`, `CC.kick` | Camera keys, multi-plane parallax, impact shake |
| `CC.paperDefs(host, opts)` | SVG filters: paper, hero, part, grain, ink and a hatch pattern |
| `CC.drive`, `CC.particles` | Drive a canvas from timeline time; seeded analytic particles |
| `CC.counter` | Animated numbers |
| `CC.drawOn`, `CC.flowAlong`, `CC.labelIn`, `CC.callout` | Diagram line draw-on, flow dots, labels and callouts |
| `CC.gearIris(tl, host, at, opts)` | The signature transition (brand core), centred on the impact time |
| `CC.rig(root)` | Character rig: `pose`, `blink`, `autoBlink`, `look`, `breathe`, `talk`, `squash`, `hop` (bones from `data-pivot`) |
| `CC.captions(tl, host, words, opts)` | The brand kinetic captions (used by the overlay; scenes never draw their own) |

Three.js scenes import `./kit/vendor/three/three.module.js` and draw only from `e.detail.time` in an
`hf-seek` listener.

## Determinism test

`tests/integration/test_seek_determinism.py` snapshots the Three.js fixture and the diorama style test in two different
orders and requires identical pixels (max difference 2, mean 0.01). Run it after any change to `render/lib`
or `render/brand`.

## Rules that matter here

- Every timed element has `class="clip"`, `data-start` and `data-duration`. Each composition registers one paused timeline.
- No `Date.now()`, no unseeded `Math.random()` (use `render/lib/rand.js`), no network fetches, no timers, no `repeat: -1`.
- Assets are referenced by relative path only. **No remote URLs:** QA's provenance check fails them.
- Fonts come only from `render/brand/fonts/`, through `@font-face`.
- 1080×1920 at 60 fps, and every composition declares it.

## Blocked skills

The globally installed `media-use` and `style-sampling` skills source or generate AI and stock media. **They must not be invoked in this project** (see `AGENTS.md` and the [asset policy](../standards/asset-policy.md)). Treat `npx hyperframes init` and `skills update` with the same care: they reinstall the core skill set. If either runs inside this repo, delete any `media-use` folder it creates under `.claude/skills` or `.agents/skills`.
