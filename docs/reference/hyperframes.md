# HyperFrames and the render toolchain

**Owner:** Claude Code only (stages 6 and 7). Antigravity's permissions deny render commands.

## Stack

| Layer | Tool | Notes |
| --- | --- | --- |
| Renderer | **HyperFrames** (Apache 2.0), pinned in root `package.json` | HTML/CSS/SVG/GSAP/Three.js become a deterministic MP4. It renders by seeking a paused timeline frame by frame. |
| Motion | GSAP (the global `gsap-skills`) | One paused timeline per composition, registered in `window.__timelines` |
| 3D | Three.js (the global `threejs-skills`) | Driven only by timeline time, never by the wall clock. See the determinism test below. |
| Characters and direction | `render/v5/cast/` (2D cut-out rig) and `render/v5/director/` (`direct.mjs`) | The cast, acting, camera and sets, compiled from `scene_plan.json`. See `render/v5/cast/README.md` and `render/v5/director/README.md`. |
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
render/
  vendor/                  gsap.min.js, three/ (module + core + LICENSE), MANIFEST.json (the director copies from here)
  brand/                   tokens.css (house tokens + fonts/), captions.js, safezone.html (the house captions, stage 6)
  tools/vendor.mjs         copies pinned runtime deps from root node_modules/ into render/vendor/ and brand/fonts/
  v5/cast/                 the character library (parts, acting presets, cast files, the sheet and reel)
  v5/director/             the engine: direct.mjs (build, probe, snap, render, log), sets, kits, tools
episodes/<id>/04b_animatic/project/   the compiled animatic project (rebuildable: node render/v5/director/direct.mjs build <episode>)
```

Episodes before v5 keep their own self-contained HyperFrames project in `06_animation/scenes/` (the old kit was copied in
and is not linked); `cog validate` still reads them. The v4 scaffold (`cog-scenes`) and technique library (`render/lib`) were
removed in the WP4 cleanup (2026-12-13).

## Rules that matter here

- Every timed element has `class="clip"`, `data-start` and `data-duration`. Each composition registers one paused timeline.
- No `Date.now()`, no unseeded `Math.random()` (use a seeded generator), no network fetches, no timers, no `repeat: -1`.
- Assets are referenced by relative path only. **No remote URLs:** QA's provenance check fails them.
- Fonts come only from `render/brand/fonts/`, through `@font-face`.
- 1080×1920 at 30 fps (pipeline v5; 60 before), and every composition declares it. Animatics are 540×960 at 30 fps.

## Blocked skills

The globally installed `media-use` and `style-sampling` skills source or generate AI and stock media. **They must not be invoked in this project** (see `AGENTS.md` and the [asset policy](../standards/asset-policy.md)). Treat `npx hyperframes init` and `skills update` with the same care: they reinstall the core skill set. If either runs inside this repo, delete any `media-use` folder it creates under `.claude/skills` or `.agents/skills`.
