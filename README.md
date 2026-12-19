# Cog & Code

**Story-driven YouTube Shorts about hidden mechanics and clever systems, made from a one-line prompt.**

Cog & Code (`@cogandcode`) explains the engineering, physics, algorithms and design tricks inside everyday things in tight vertical videos sized naturally to each story (`<= 180 s`). Agents research the facts, script the narrative, voice it once, craft bespoke HyperFrames code animation synced to the audio clock, check the finished cut, and schedule the private YouTube upload—stopping concisely for owner approval at the three gates.

## Principles

| Principle | What it means in practice |
| --- | --- |
| **Zero-AI media** | No AI-generated image, video, music, sound effect or VFX. Visuals are coded directly in HTML/SVG/CSS/Canvas/GSAP (and Three.js where helpful) using licensed CC0/royalty-free kits and vendored fonts; sound uses licensed libraries and a procedural engine. ElevenLabs supplies voice only. Zero remote media URLs. |
| **The narrator is heard, never seen** | Voice only—no mascot, logo or brand mark appears in any frame. |
| **Facts are sourced** | Every factual claim in a script traces to PostgreSQL claims with at least two independent sources. |
| **One-pass discipline & gates** | Every review, voice cast, delivery render, and upload runs **once** after its gate. Failures halt immediately and surface a clear fix plan to the owner instead of looping retries. |
| **State lives in the database** | Every stage writes through `cog`, so any fresh session resumes from `cog episode resume <id>`. |

## How it works

```text
prompt ─► 1 research (Antigravity) ─► [★1 topic_pick] ─► 1 dossier ─► 2 script (Producer + viewer) ─► [★2 script_lock]
                                                                                                             │
   7 retro (+7d) ◄─ 6 publish ◄─ [★3 final_approval] ◄─ 5 QA + frame-reviewer ◄─ 4 animation (HyperFrames) ◄─ 3 audio
   (Antigravity)    (Producer)                            (+ 06_publish meta)      (+ parallel 04_thumbnail)  (voice + align + mix)
```

The **producer** (Claude Code main session) writes the script & creative direction, builds aligned voice and sound (`cog-voice`, `cog-align`, `cog-audio`), scaffolds and authors bespoke HyperFrames animation (`cog-scene`), executes one delivery render + `cog-finalize`, runs `cog-qa`, and performs the single scheduled upload. Fresh cold reviews run **once** via `viewer` (script) and `frame-reviewer` (final cut). **Antigravity** supports Stage 1 (`researcher`), parallel `04_thumbnail/` (`thumbnail-designer`), `06_publish/` metadata (`publisher`), and Stage 7 (`retro-analyst`). See [AGENTS.md](AGENTS.md#how-a-short-is-made).

## Architecture

| Component | Location | Role |
| --- | --- | --- |
| Agent entry point | [`AGENTS.md`](AGENTS.md) (`CLAUDE.md`, `GEMINI.md` forward here) | Rules, routing, 6-stage + retro workflow, docs map |
| Skills & subagents | [`.agents/skills/`](.agents/skills/), [`.claude/agents/`](.claude/agents/) | Stage playbooks plus one-pass `viewer` and `frame-reviewer` agents |
| Conductor | `src/cogandcode/cli/conductor.py` (`cog-conductor`) | Validates run plans, checks prerequisites, prepares `01_research/` |
| DB state & contracts | `src/cogandcode/cli/cog.py` (`cog`), `db/migrations/` | PostgreSQL 18 (`pgvector`): episodes, gates, stages, claims, assets, QA, metrics, learnings |
| Script parser | `src/cogandcode/cli/cogscript.py` (`cog-script`) | Parses timed beat scripts & auto-generates `storyboard.json` |
| Voice & Aligner | `elevenlabs.py` (`cog-voice`), `align.py` (`cog-align`) | One-time locked TTS + local `faster-whisper` transcript check (`words.json`, `captions.srt`) |
| Audio Builder | [`src/cogandcode/audio/`](src/cogandcode/audio/) (`cog-audio`) | Procedural + licensed CC0 SFX/music, J-cut ambience, ducking mixer & masking check |
| Animation Kit & Scaffolder | [`render/`](render/), `scene.py` (`cog-scene`) | Brand tokens, finish grain/vignette, captions engine, GSAP + Three.js vendored bundles |
| QA & Finalize | [`src/cogandcode/qa/`](src/cogandcode/qa/) (`cog-qa`, `cog-spec`, `cog-finalize`) | Export spec, dead frames, silence gaps, caption sync, provenance, motion density & hold checks |
| Thumbnail | `src/cogandcode/cli/thumb.py` (`cog-thumb`) | Renders & checks one bespoke 9:16 HTML/SVG thumbnail (`04_thumbnail/`) |
| Publishing & Retro | `publish.py` (`cog-publish`), `yt.py` (`cog-yt`), `agy_run.py` (`cog-agy`) | Approval packet, IST→UTC scheduled private upload, +7 d analytics & Antigravity bridge |

## Getting started

**Requirements:** Windows 11 with PowerShell 7, Python 3.10+, Node.js 22+, Docker Desktop, FFmpeg 7 with `libx264`, Chrome/Chromium, and Claude Code with `/hyperframes`.

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -e ".[dev]"
npm ci
cmd /c mklink /J .claude\skills .agents\skills
.venv\Scripts\cog-conductor.exe preflight
.venv\Scripts\pytest.exe -m "not slow"
```

See [docs/SETUP.md](docs/SETUP.md) for PostgreSQL, secrets (`.env.local` from `.env.local.example`, `%USERPROFILE%\.config\cog-and-code\`), YouTube OAuth, ElevenLabs, and Antigravity setup.

## Where files go

Each Short gets `episodes/<YYYY-MM-DD-epNNN-slug>/` (`cog episode new` / `cog-conductor start`):

```text
run_plan.json   validated execution plan
01_research/    channel_brief.md, pillar_decision.md, topic_candidates.md, research_dossier.md
02_script/      story.md, script.md, direction.md, storyboard.json, viewer_read.json
03_audio/       cues.json, voice/ (voice.wav, words.json, captions.srt), sfx/, bgm/, mix/
04_animation/   shot_plan.md, scenes/ (bespoke HyperFrames project + data/timeline.js + kit/)
04_thumbnail/   brief.md, designs/main/index.html, thumbnail.jpg, thumbnail_report.json
05_qa/          checks.json, findings.json, frame_review.json, qa_report.md
06_publish/     metadata.json, upload_plan.json, approval_packet.md, upload_receipt.json
render/         picture.mp4, final.mp4   (gitignored)
retro.md        consolidated +7d post-publish retrospective
```

### Keeping it healthy

- Tests: `.venv\Scripts\pytest.exe -m "not slow"` (add `-m ""` for full render + DB QA suite)
- Machine preflight: `.venv\Scripts\cog-conductor.exe preflight`
- DB backup / restore test: `.venv\Scripts\cog.exe db backup`, `cog db restore-test`
- Antigravity permissions: `.venv\Scripts\cog-agy.exe install-permissions`
