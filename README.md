# Cog & Code

**Story-driven, English-only YouTube Shorts about the hidden mechanics inside everyday science, engineering, and technology.**

Cog & Code (`@cogandcode`) turns a one-line prompt into a verified, code-animated vertical video (`1080×1920 @ 30 fps`, story-driven duration `<= 180 s`) with one natural English narrator (`eleven_v4`), deterministic HyperFrames visuals (including optional non-speaking 2.5D SVG characters), procedural/licensed audio, automated QA, one AI video review, and a scheduled private YouTube upload.

## How It Works

```text
prompt ─► research (Antigravity) ─► [topic_pick] ─► dossier ─► story (Producer + viewer) ─► [script_lock]
                                                                                                  │
retro (+7d) ◄─ publish (Producer) ◄─ [final_approval] ◄─ qa + 1 video review ◄─ animation ◄─ [audio_listen] ◄─ audio
(Antigravity)  (+ metadata draft)                        (Agy native OR Claude) (+ thumbnail)  (Owner)       (1x TTS + mix)
```

Start with [AGENTS.md](AGENTS.md) for hard rules and roles, and [docs/specs/canonical.md](docs/specs/canonical.md) for every numeric spec and schema.

## Requirements & Setup

Windows 11, PowerShell, Python 3.10+, Node.js 22+, FFmpeg 7 with `libx264`, Chrome/Chromium, Claude Code, and Antigravity (`agy`). No database server or Docker required.

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -e ".[dev]"
cmd /c mklink /J .claude\skills .agents\skills
.venv\Scripts\cog.exe index check
.venv\Scripts\cog-agy.exe install-permissions
.venv\Scripts\cog-conductor.exe preflight
.venv\Scripts\pytest.exe -m "not slow"
```

*(GSAP, Three.js, and OFL fonts are already vendored under `render/vendor/` and `render/brand/fonts/`; `npm ci` is only needed when changing vendored versions.)*

See [docs/SETUP.md](docs/SETUP.md) for `.env.local` (from `.env.local.example`), YouTube OAuth, ElevenLabs, and Antigravity setup.

## Episode Layout

New episodes live under `episodes/<YYYY-MM-DD-epNNN>/` (e.g., `2026-12-20-ep004`, with no mutable title/topic slug; `ep001`–`ep003` remain untouched as read-only historical archive):

```text
run_plan.json   validated execution plan
research/       channel_brief.md, pillar_decision.md, topic_candidates.md, research_dossier.md
story/          story.md, script.md, direction.md, storyboard.json, viewer_read.json
audio/          cues.json, voice/ (voice.wav, voice_timeline.json, words.json, captions.srt), sfx/, bgm/, mix/
animation/      shot_plan.md, scenes/ (HyperFrames + kit/brand/characters.js + data/timeline.js)
thumbnail/      brief.md, thumbnail.json, designs/main/index.html, thumbnail.jpg, thumbnail_report.json
qa/             checks.json, auto_findings.json, findings.json, video_review.json, qa_report.md
publish/        metadata.json, description.txt, upload_plan.json, approval_packet.md, upload_receipt.json
render/         picture.mp4, final.mp4   (gitignored)
retro.md        consolidated +7d post-publish retrospective
```

## Health Checks

- Fast tests: `.venv\Scripts\pytest.exe -m "not slow"`
- Lint: `.venv\Scripts\ruff.exe check src tests`
- Machine preflight: `.venv\Scripts\cog-conductor.exe preflight`
- Catalog rebuild / check: `.venv\Scripts\cog.exe index rebuild` · `index check`
