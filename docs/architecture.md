# Architecture

How **Cog & Code (`@cogandcode`)** turns a one-line prompt into a verified, English-only science/engineering/technology Short. Hard rules live in [AGENTS.md](../AGENTS.md); all numeric specs and schemas live in [docs/specs/canonical.md](specs/canonical.md).

## Design Principles

1. **One source of truth per concern.** `AGENTS.md` holds policy, `docs/specs/canonical.md` holds numeric constants/schemas, `docs/templates/` holds document layouts, and `.agents/skills/` holds procedural runbooks.
2. **Functional workflow naming.** Active folders and contracts are named for what they do: `research/`, `story/`, `audio/`, `animation/`, `thumbnail/`, `qa/`, `publish/`, and `retro.md`.
3. **Strict one-pass discipline.** Narration generation (`eleven_v4` `/with-timestamps`, zero retries/retakes, no AI audio reviewer), script cold read (`viewer`), video review (**one** reviewer: Antigravity native `video-reviewer` **OR** Claude `frame-reviewer`, never both), delivery render, and scheduled private upload each run **once**.
4. **English-only, single narrator, zero AI media.** Narrator is heard, never seen. Optional non-speaking story characters use `render/brand/characters.js` (2.5D layered SVG/Canvas rigs + GSAP, no lip-sync).
5. **Four owner checkpoints:** `topic_pick`, `script_lock` (SHA-256), `audio_listen` (owner listens to `audio/mix/mix.wav` before animation; skipped if `wordless`), and `final_approval` (always waits before upload).
6. **Git-tracked JSON catalog + per-episode manifests.** Channel history lives in `episodes/catalog.json` (plus `config/narrator.json` and `config/learnings.json`), and full episode state lives under `episodes/<id>/` (`episode.json`, `research/claims.json`, `assets.json`, `metrics.json`), managed atomically through `cog` (`core/store.py`). No database server or Docker required.

## Components

| Layer | Location | Role |
| --- | --- | --- |
| Entry & rules | `AGENTS.md`, `CLAUDE.md`, `GEMINI.md` | Lean root instructions with minimal tool deltas |
| Canonical specs & templates | `docs/specs/canonical.md`, `docs/templates/` | Single source for safe zones, metadata, thumbnail, audio, QA, rubric |
| Skills & subagents | `.agents/skills/` (junctioned at `.claude/skills/`), `.claude/agents/` | Role playbooks + `viewer` + fallback `frame-reviewer` |
| State & contracts | `src/cogandcode/cli/cog.py`, `core/store.py`, `core/episodes.py` | Atomic locked JSON store (`episodes/catalog.json`, `episode.json`, `config/`), gates, claims, assets, QA, videos, learnings |
| Bootstrap & bridge | `cli/conductor.py`, `cli/agy_run.py` | Preflight, run-plan validation, research prep, hardened single-pass Antigravity bridge |
| Script & voice | `cli/cogscript.py`, `cli/elevenlabs.py`, `audio/align.py` | Single-narrator parser, `eleven_v4` `/with-timestamps`, `faster-whisper` `base.en` verifier |
| Audio engine | `src/cogandcode/audio/` (`bgm`, `sfx`, `library`, `mixer`, `masking`, `build`) | Procedural + licensed CC0/royalty-free sound, tempo-stretched bar cuts, J-cut ambience, `-14 LUFS` master |
| Render & character kit | `render/brand/` (`tokens.css`, `captions.js`, `finish.css`, `cc-runtime.js`, `characters.js`), `cli/scene.py` | Brand tokens, captions, parallax camera, deterministic 2.5D non-speaking character rigs, vendored GSAP/Three.js |
| Thumbnail | `cli/thumb.py` | One bespoke 9:16 HTML/SVG thumbnail, rendered and checked against anti-repeat rules |
| QA & publishing | `qa/` (`run_qa`, `check_spec`, `finalize`), `cli/publish.py`, `cli/yt.py` | Automated checks, single-reviewer enforcement, approval packet, scheduled private upload |
