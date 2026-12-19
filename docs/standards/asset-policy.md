# Asset & Voice Policy

All hard rules live in **[AGENTS.md](../../AGENTS.md)** and numeric targets in **[docs/specs/canonical.md](../specs/canonical.md)**.

## Permitted Sources
- **Visuals:** code-drawn HTML/CSS/SVG/Canvas/GSAP (plus `render/brand/characters.js` for non-speaking characters and optional Three.js), vendored libraries (`render/vendor/`), vendored OFL fonts (`render/brand/fonts/`), and licensed human-made CC0 or royalty-free assets.
- **Audio:** procedural engine (`cogandcode.audio`) and licensed human-made CC0/royalty-free audio files with `<file>.json` sidecars (`source_url`, `licence`, `origin`).
- **Voice:** ElevenLabs **single English narrator only** (`voices_one_active_narrator`), generated **once** via `cog-voice generate` (`eleven_v4`, `/with-timestamps`) after `script_lock`.

## Prohibited
- Any AI-generated image, video, music, SFX, or VFX.
- Any remote media URL (`http://` / `https://`) in scene or thumbnail code.
- Any spoken character dialogue or character-specific voice synthesis.
- Automatic TTS retries or retakes; `--allow-regenerate --reason` requires explicit owner authorization.
- Unregistered assets (every file used in `audio/` or `animation/` must be recorded via `cog asset add`).
