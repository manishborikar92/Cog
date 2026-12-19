# HyperFrames and the Render Toolchain

**Owner:** Claude Code only (`animation/` + delivery render). Antigravity's permissions deny render commands.

## Stack

| Layer | Tool | Notes |
| --- | --- | --- |
| Renderer | **HyperFrames** (version pinned in root `package.json` `config.hyperframes`) | Resolved via `cogandcode.core.hyperframes`. Renders HTML/CSS/SVG/Canvas/GSAP/Three.js deterministically frame-by-frame. |
| Motion | GSAP (`render/vendor/gsap.min.js`) | One paused timeline per composition registered via `CC.register(id, tl)`. |
| Character Kit | `render/brand/characters.js` | Deterministic 2.5D editorial/silhouette rigs for **non-speaking** story characters (zero lip-sync/visemes). |
| 3D (optional) | Three.js (`render/vendor/three/`) | Included via `cog-scene scaffold <id> --three` when 3D geometry clarifies the explanation. |
| Brand & Captions | `render/brand/` (`tokens.css`, `finish.css`, `captions.js`, `cc-runtime.js`, OFL fonts) | Copied into `animation/scenes/kit/brand/` by `cog-scene scaffold`. |

## Running the CLI

Run from `episodes/<id>/animation/scenes/`:

```powershell
node $env:USERPROFILE\.claude\skills\hyperframes\scripts\plugin-cli.mjs <command> [dir]
```

- `check --json [dir]` — must pass with 0 errors before snapshot/render.
- `snapshot --review [dir]` — one visual spot-check before the single delivery render.
- `render [dir] --quality delivery --fps 30 --output ../../render/picture.mp4` — single delivery render, muxed with `audio/mix/mix.wav` via `cog-finalize --episode <id>`.

See [docs/specs/canonical.md](../specs/canonical.md) for safe zones, codec targets, and motion bars.
