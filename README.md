# Cog & Code

**Story-driven YouTube Shorts about hidden mechanics and clever systems, made from a one-line prompt.**

Cog & Code (`@cogandcode`) explains the engineering, physics, algorithms and design tricks inside everyday things in 40–60 second vertical videos. This repository is the production system behind the channel. An owner types a prompt such as *"Make a Short about a hidden everyday mechanism"*. Agents then research it, script it, voice it, animate it in code, check it against a broadcast spec and schedule it on YouTube. They stop for the owner's approval at the points that matter.

## Principles

| Principle | What it means in practice |
| --- | --- |
| **Zero-AI media** | Every visual, VFX, sound effect and music cue is generated in code: SVG, CSS, GSAP, Three.js and procedural audio. ElevenLabs is used for the narrator's voice only. No stock, no generated images or video, no remote media. |
| **The narrator is heard, never seen** | "Cog" is a voice. No mascot, logo or brand mark appears in any frame. |
| **Facts are sourced** | Every factual line in a script traces to a claim with sources in the database. Key mechanism claims need two independent sources. |
| **Gates before money or publicity** | Paid steps (voice generation) and public steps (uploads) run only after an approval gate has passed in the database. |
| **State lives in the database** | Every stage writes through one CLI (`cog`), so any session can resume any episode without chat history. |

## How it works

```text
prompt ──► Conductor ──► 1 analysis ─► 2 pillar ─► 3 research ─► 4 script ──[script_lock]──►
           (plan, preflight,                                                                 │
            start episode)     ◄──────────────── PostgreSQL state (via cog.py) ─────────────────┤
                                                                                              ▼
        9 retro ◄── 8 publish ◄──[final_approval]── 7 QA ◄── 6 animation & VFX ◄── 5 audio
```

| # | Stage | Runner | Output |
| --- | --- | --- | --- |
| 1–2 | Channel analysis, pillar choice | Claude Code or Antigravity | Channel brief; pillar from deficit and performance rules |
| 3 | Research | Claude Code or Antigravity | Scored topic candidates, an anti-repetition check, sourced claims |
| 4 | Story and script | Claude Code or Antigravity | `story.md`, a timed-beat `script.md`, `storyboard.json`, and a 0-credit voice preflight |
| 5 | Audio | **Claude Code only** | Narrator voice (ElevenLabs), procedural SFX and music, a −14 LUFS master mix |
| 6 | Animation and VFX | **Claude Code only** | Style brief, HyperFrames scenes on a style family, draft render |
| 7 | Thumbnail | Claude Code or Antigravity | A brief, 3+ designed concepts (code-drawn, never a video frame), automated checks and an independent design review |
| 8 | QA | **Claude Code only**, fresh context | Automated spec and craft checks, reviewer tests, delivery encode |
| 9 | Publish | Claude Code or Antigravity | Metadata, approval packet, upload with YouTube scheduled publishing (public automatically at the slot), custom thumbnail |
| 10 | Retro (48 h, 7 d) | Claude Code or Antigravity | Metrics, `retro.md` and new learnings that feed the next brief |

Each stage follows the same three steps: `cog stage start`, then the work, then `cog stage finish`. The finish step validates the stage's contract (its files and database rows) before the episode moves on.

The full walkthrough is in **[docs/SYSTEM_GUIDE.md](docs/SYSTEM_GUIDE.md)**.

## Architecture

| Component | Location | Role |
| --- | --- | --- |
| Agent entry point | [`AGENTS.md`](AGENTS.md) (with `CLAUDE.md` and `GEMINI.md` forwarding to it) | Hard rules, routing, defaults and the docs map for every agent |
| Role skills | [`.agents/skills/`](.agents/skills/) | One procedure per role: conductor, analyst, researcher, writer, audio-producer, animator, qa-reviewer, publisher, retro-analyst |
| Conductor | `src/cogandcode/cli/conductor.py` (`cog-conductor`) | Turns a prompt into a run plan (options, gate modes, runners), runs the preflight checks and starts the episode |
| State and contracts | `src/cogandcode/cli/cog.py` (`cog`), `db/migrations/` | PostgreSQL 18 (`pgvector/pgvector:0.8.6-pg18`): episodes, gates, stage runs, topics (`pg_trgm` similarity), claims, assets, visual fingerprints, voice ledger, QA, videos, metrics, learnings |
| Script format | `src/cogandcode/cli/cogscript.py` (`cog-script`) | One parser for timed-beat scripts, shared by the writer, the voice caster and the checks |
| Voice | `src/cogandcode/cli/elevenlabs.py` (`cog-voice`) | Preflight, lockfile-guarded casting, a word-level voice timeline |
| Sound | [`src/cogandcode/audio/`](src/cogandcode/audio/) | 38 seeded procedural SFX, BGM presets per style family, the sonic motif, a ducking mixer |
| Picture | [`render/`](render/), `src/cogandcode/cli/scenes.py` (`cog-scenes`) | Pinned HyperFrames, GSAP and Three.js, the brand core (tokens, kinetic captions, finish pass, safe zones), the animation kit, and five style families |
| QA | [`src/cogandcode/qa/`](src/cogandcode/qa/) (`cog-qa`, `cog-spec`, `cog-finalize`) | Export-spec check, automated QA suite, delivery encode |
| Publishing | `src/cogandcode/cli/publish.py` (`cog-publish`), `src/cogandcode/cli/yt.py` (`cog-yt`) | Approval packet, IST→UTC scheduling, private upload, verification |
| Antigravity bridge | `src/cogandcode/cli/agy_run.py` (`cog-agy`), `.agents/antigravity/` | Runs the text stages in Antigravity under an allow-list |
| Tests | [`tests/`](tests/) | `pytest` suite (`unit/`, `integration/`, `fixtures/`) |

**Style families:** Illustrated Diorama, Blueprint Cutaway, Editorial Paper, Micro-world Characters and Live Interface. Each one is a package with a palette, materials, camera grammar and character rules in `family.json`. See [docs/creative/style-families.md](docs/creative/style-families.md).

## Getting started

**Requirements:** Windows 11 with PowerShell 7, Python 3.10+, Node.js 22.19+, Docker Desktop, FFmpeg 7 with libx264, Chrome or Chromium, and Claude Code with the HyperFrames skill. An ElevenLabs key and YouTube OAuth credentials are needed for the paid and publishing stages.

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -e ".[dev]"
npm ci
cmd /c mklink /J .claude\skills .agents\skills
```

Then follow [docs/SETUP.md](docs/SETUP.md) for PostgreSQL, secrets, the YouTube API, ElevenLabs, Antigravity and the YouTube Studio settings. Verify the machine:

```powershell
.venv\Scripts\cog-conductor.exe preflight
```

```powershell
.venv\Scripts\pytest.exe -m "not slow"   # fast unit + DB tests; omit filter for full suite
```

Configuration starts from [`.env.example`](.env.example): copy it to `.env` and set the database connection string (setup section 3 does this for you). It lists every environment variable the system reads, with placeholders only. Secrets live in `.env` and `%USERPROFILE%\.config\cog-and-code\`, and both stay out of git.

## Usage

Open Claude Code in the repository and give it a prompt:

| Prompt | Effect |
| --- | --- |
| `Make a Short about how noise-cancelling headphones erase sound.` | Full run with the defaults. It pauses at the script lock, the paid voice and the final approval. |
| `Make a Short about a hidden everyday mechanism. Stop before audio.` | Stages 1–4 only |
| `Make a Short about door closers, animatic first.` | Builds a rough timed animatic before any voice credit is spent |
| `Make a pillar B Short about why progress bars lie, 45 seconds, show me the topics.` | Pins the pillar and duration, and pauses for you to pick the topic |
| `Make a Short about …, use Antigravity for research and script.` | Delegates stages 3–4 to Antigravity |
| `Make a Short about …, no review needed, publish tomorrow 6 pm.` | No approval pauses; a private upload scheduled for 18:00 IST |
| `Continue the door closer Short.` | Resumes from the database |

All control phrases are in [docs/PROMPT_BOOK.md](docs/PROMPT_BOOK.md). The underlying commands are in [docs/reference/cog-cli.md](docs/reference/cog-cli.md). Useful ones:

```powershell
.venv\Scripts\cog.exe episode list
```

```powershell
.venv\Scripts\cog.exe episode status <episode-id>
```

## Where files go

Each Short gets a folder, `episodes/<YYYY-MM-DD>-epNNN-<slug>/`:

```text
01_analysis/   channel_brief.md
02_pillar/     pillar_decision.md
03_research/   topic_candidates.md, research_dossier.md
04_script/     story.md, script.md, storyboard.json
05_audio/      cues.json, voice/ (lines, timeline, captions), sfx/, bgm/, mix/
06_animation/  style_brief.md, scenes/ (HyperFrames project), animatic/
08_qa/         checks.json, findings.json, qa_report.md
09_publish/    metadata.json, approval_packet.md, upload_receipt.json
render/        draft.mp4, picture.mp4, final.mp4   (gitignored)
retro.md
```

Scripts, timelines, scene code and reports are tracked in git. Renders and `.wav` stems are gitignored because they can be rebuilt. Episode state (stages, gates, claims, metrics) lives in PostgreSQL.

## Documentation

| Topic | Document |
| --- | --- |
| System walkthrough | [docs/SYSTEM_GUIDE.md](docs/SYSTEM_GUIDE.md) |
| Machine setup | [docs/SETUP.md](docs/SETUP.md) |
| Prompts and control phrases | [docs/PROMPT_BOOK.md](docs/PROMPT_BOOK.md) |
| Channel strategy and KPIs | [docs/strategy/channel.md](docs/strategy/channel.md) |
| Pillar, topic and learning rules | [docs/strategy/decision-rules.md](docs/strategy/decision-rules.md) |
| Story arc and script format | [docs/creative/storytelling.md](docs/creative/storytelling.md) |
| Brand core | [docs/creative/brand-core.md](docs/creative/brand-core.md) |
| Export spec, asset policy, QA, metadata | [docs/standards/](docs/standards/) |
| CLI references | [docs/reference/](docs/reference/) |

## Contributing

- Work on a feature branch. `main` holds released system changes.
- Run `.venv\Scripts\pytest.exe` before committing, and use conventional commit messages (`feat(render): …`, `fix(cog): …`, `docs: …`).
- Write to the database only through `cog` (`cogandcode.cli.cog`), never through raw SQL.
- Never commit secrets, renders or rebuildable audio.
