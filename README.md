# Cog & Code

**Story-driven YouTube Shorts about hidden mechanics and clever systems, made from a one-line prompt.**

Cog & Code (`@cogandcode`) explains the engineering, physics, algorithms and design tricks inside everyday things in 40–60 second vertical videos. This repository is the production system behind the channel. An owner types a prompt such as *"Make a Short about a hidden everyday mechanism"*. Agents then research it, script it, voice it, animate it in code, check it against a broadcast spec and schedule it on YouTube. They stop for the owner's approval at the points that matter.

## Principles

| Principle | What it means in practice |
| --- | --- |
| **Zero-AI media** | Every visual, VFX, sound effect and music cue is generated in code: SVG, CSS, GSAP, Three.js and procedural audio. ElevenLabs is used for the narrator's voice only. No stock, no generated images or video, no remote media. |
| **The narrator is heard, never seen** | The narrator is a voice only. No mascot, logo or brand mark appears in any frame. |
| **Facts are sourced** | Every factual line in a script traces to a claim with sources in the database. Key mechanism claims need two independent sources. |
| **Gates before money or publicity** | Paid steps (voice generation) and public steps (uploads) run only after an approval gate has passed in the database. |
| **State lives in the database** | Every stage writes through one CLI (`cog`), so any session can resume any episode without chat history. |

## How it works

```text
prompt ──► Conductor ──► 1 analysis ─► 2 pillar ─► 3 research ─► 4 story, script, direction ──[script_lock]──┐
           (run plan,     (automatic)  (automatic)  worker+judge   director worker + judges                     │
            gates, paid    ◄──────────────────── PostgreSQL state (via cog) ──────────────────────────────────┤
            and public                                                                                         ▼
            calls)      10 retro ◄── 9 publish ◄──[final_approval]── 8 QA ◄── 6 animation ◄── 5 audio
                                                                         ◄── 7 thumbnail (beside 5–6)
```

The **Conductor** (Claude Code) reads your prompt, writes the run plan, holds every gate and makes every paid or public call itself. Each stage's production goes to a fresh **worker** (a Claude subagent, or Antigravity where allowed and asked), and every artifact is reviewed by an independent **judge** that didn't make it. Stages 1–2 are automatic. The stage table, the routing rules and the roles live in [AGENTS.md](AGENTS.md#how-a-short-is-made).

Each stage follows the same three steps: `cog stage start`, then the work, then `cog stage finish`. The finish step validates the stage's contract (its files, hashes, gates, measured checks and judge verdicts) before the episode moves on.

**Every Short has its own look and sound.** There are no style families or presets. The director worker invents the palette, light, camera language, set pieces and score for each story in `04_script/direction.md`, and anti-repetition is measured against recent Shorts. What every Short shares is identity only: the narrator is heard and never seen, one narrator voice, the motif at the loop, legible captions inside the safe zones, and zero-AI media ([brand core](docs/creative/brand-core.md)).

## Architecture

| Component | Location | Role |
| --- | --- | --- |
| Agent entry point | [`AGENTS.md`](AGENTS.md) (with `CLAUDE.md` and `GEMINI.md` forwarding to it) | Hard rules, routing, defaults and the docs map for every agent |
| Role skills | [`.agents/skills/`](.agents/skills/) | One procedure per role: conductor, analyst (automatic), researcher, writer (director), audio-producer, animator, thumbnail-designer, thumbnail-critic, qa-reviewer, publisher, retro-analyst |
| Conductor | `src/cogandcode/cli/conductor.py` (`cog-conductor`) | Validates the agent-written run plan (routing, gates, paid and public steps), runs the preflight checks, starts the episode and writes stages 1–2 |
| State and contracts | `src/cogandcode/cli/cog.py` (`cog`), `db/migrations/` | PostgreSQL 18 (`pgvector/pgvector:0.8.6-pg18`): episodes, gates, stage runs, topics (`pg_trgm` similarity), claims, assets, visual fingerprints, voice ledger, QA, videos, metrics, learnings |
| Script format | `src/cogandcode/cli/cogscript.py` (`cog-script`) | One parser for timed-beat scripts, shared by the writer, the voice caster and the checks |
| Voice | `src/cogandcode/cli/elevenlabs.py` (`cog-voice`) | Preflight, lockfile-guarded casting, a word-level voice timeline |
| Sound | [`src/cogandcode/audio/`](src/cogandcode/audio/) | 38 seeded procedural SFX, a score engine driven by a per-episode spec, the sonic motif, a ducking mixer |
| Picture | [`render/`](render/), `src/cogandcode/cli/scenes.py` (`cog-scenes`) | Pinned HyperFrames, GSAP and Three.js, the caption engine and safe zones, default tokens, and a technique library (camera, parallax, rigs, particles, diagrams); each episode draws its own objects in `ep/*.js` |
| QA | [`src/cogandcode/qa/`](src/cogandcode/qa/) (`cog-qa`, `cog-spec`, `cog-finalize`) | Export-spec check, automated QA suite, delivery encode |
| Publishing | `src/cogandcode/cli/publish.py` (`cog-publish`), `src/cogandcode/cli/yt.py` (`cog-yt`) | Approval packet, IST→UTC scheduling, private upload, verification |
| Antigravity bridge | `src/cogandcode/cli/agy_run.py` (`cog-agy`), `.agents/antigravity/` | A generic runner: one stage or one turn (a judge, or a resumed worker) in Antigravity under an allow-list |
| Tests | [`tests/`](tests/) | `pytest` suite (`unit/`, `integration/`, `fixtures/`) |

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

## Prompts

Open Claude Code in the repository and say what you want in plain words. The Conductor reads your intent, writes the run plan (`cog-conductor template` shows every field), has the code validate it, and tells you the plan in one line before it starts. There is no phrase grammar to learn. These are examples:

| You say | What happens |
| --- | --- |
| *Make the next Short. Use Antigravity for every stage it's allowed to run. Run any due retro first. Schedule it for 2026-12-12 9:30 PM IST.* | **The standard start.** Due retros run first, so their learnings shape the next Short. Antigravity runs research, script, thumbnail, publish and retro (stages 3, 4, 7, 9, 10); Claude Code runs audio, animation and QA, and the judges stay independent. It pauses at the script lock and the final approval, then uploads privately and goes public at the slot. The topic is the researcher's pick unless you add "about …". |
| *Make a Short about how elevators decide which floor to stop at.* | The full run with the defaults. It pauses at the script lock (story, script, direction, the panel's top two hooks, key frames and the stand-in animatic, each already judged), then voices it (paid, once), builds it and runs QA, and pauses again with the approval packet before the scheduled private upload. |
| *Make a Short about a hidden everyday mechanism. Stop before audio.* | Stages 1–4, then it stops at the script lock. Nothing paid happens. |
| *Make a Short about QR codes. Animatic, then stop.* | Like the one above, but stops at the script lock with the stand-in-voice animatic (every Short gets one now) so you can judge the pacing before paying for the voice. |
| *Make a pillar B Short about why progress bars lie, 45 seconds, show me the topics.* | Pins the pillar and duration, and pauses after research so you pick the topic. |
| *Make a Short about tides, no review needed, schedule it for 2026-12-20 18:30.* | Runs end to end without pausing; the upload is private and goes public automatically at 18:30 IST. |
| *Make our next Short but don't publish yet; we plan to schedule it for 9:30 PM today.* | Holds at the final approval; on your yes it is uploaded and goes public automatically at 21:30 IST. |
| *…, don't upload it.* | Stage 9 writes the metadata and the approval packet, but nothing is uploaded. |
| *…, wordless.* | No voice: music, SFX and captions only. |
| *…, use Antigravity for research and the thumbnail.* | Stages 3 and 7 run in Antigravity. Audio, animation and QA are always Claude Code; asking for them is declined in one line. |
| *Continue the door closer Short.* / *Where were we?* | Resumes from the database (`cog episode resume`). |
| *The script is good, lock it.* / *Approved, upload it.* | The Conductor passes the gate (`--by user`) and continues. |
| *Redo the script for ep004: the hook is too slow.* | Re-runs stage 4 with your note. The new script needs a new lock, and every later stage re-validates. |
| *What's the status of my Shorts?* | `cog episode list`, plus the next action for each open episode. |
| *Run the retros that are due.* | Pulls the 48 h and 7 d metrics, writes `retro.md` and updates the learnings. |

Paid voice generation happens once, after the script lock. Every upload is private with YouTube scheduled publishing and carries the custom thumbnail from stage 7.

### When something goes wrong

| Situation | Say or do |
| --- | --- |
| A stage failed its contract | "Fix stage N for `<id>`". `cog validate <id> N` lists exactly what is missing. |
| Antigravity failed a stage (exit 2) | Nothing to do: the Conductor takes it over with a Claude worker. |
| You rejected a gate | "Redo the script/topic with: …". The stage re-runs from your note. |
| QA escalated after 3 rounds, or a review hit its round limit | Read the report, then say what to change, or approve one more round. |
| The voice has a genuine defect | "Fix line S00N": one corrective pass (`cog-voice cast --only-lines`), never a full re-cast. |
| The upload time is wrong | "Reschedule `<id>` to 2026-12-21 18:00". It needs your yes, then runs `cog-yt videos schedule`. |
| The database is down | `docker start local-postgres`, then `.venv\Scripts\cog.exe preflight` |
| The YouTube token expired (Testing mode: 7 days) | `.venv\Scripts\cog-yt.exe auth login` |
| A session ended mid-stage | "Resume `<id>`". The stage restarts from its files; nothing is lost. |

### Resuming a paused Short

A run that stopped waits in the database, and `cog episode list` shows it. Approve what it is waiting for in chat (or `cog gate pass <id> <gate>`). If the plan had a stop point, clear it with `cog episode set <id> --options '{"stop_after": null}'`. Then say *"Continue the <topic> Short."* To throw an episode away: `cog db backup`, `cog episode set <id> --status abandoned`, `cog episode delete <id> --yes`, then remove its folder.

The underlying commands are in [docs/reference/cog-cli.md](docs/reference/cog-cli.md). Useful ones:

```powershell
.venv\Scripts\cog.exe episode list
```

```powershell
.venv\Scripts\cog.exe episode status <episode-id>
```

## Where files go

Each Short gets a folder, `episodes/<YYYY-MM-DD>-epNNN-<slug>/`. Its `README.md` (written by `cog episode new`) maps every stage folder to its contract:

```text
run_plan.json  the validated run plan
01_analysis/   channel_brief.md                         (automatic)
02_pillar/     pillar_decision.md                       (automatic)
03_research/   topic_candidates.md, research_dossier.md, blind_scores.json (the topic-scorer judge)
04_script/     angles.md, story.md, script.md, storyboard.json, direction.md (the episode's north star),
               panel_review.json (scroll panel), art_review.json (art director)
05_audio/      cues.json, voice/ (lines, timeline, captions), sfx/, bgm/, mix/
06_animation/  shot_plan.md, keyframes/ (hook, twist, payoff), animatic/ (stand-in voice, before the lock),
               scenes/ (HyperFrames project, with ep/ for the episode's own drawing code)
07_thumbnail/  brief.md, concepts.md, designs/, thumbnail.jpg, thumbnail_report.json, design_review.json
08_qa/         checks.json, findings.json, qa_report.md
09_publish/    metadata.json, approval_packet.md, upload_plan.json, upload_receipt.json
render/        draft.mp4, picture.mp4, final.mp4   (gitignored)
retro.md
```

Scripts, timelines, scene code and reports are tracked in git. Renders, `.wav` stems and the copied scene kit (`scenes/kit/`) are gitignored because they can be rebuilt. Episode state (stages, gates, claims, assets, visual fingerprints, the voice ledger, QA, videos, metrics, learnings) lives in PostgreSQL; `cog episode status <id>` and `cog --json brief` show it. Keys and OAuth tokens live in `%USERPROFILE%\.config\cog-and-code\` and never go in git or chat.

### Keeping it healthy

| Task | Command or prompt |
| --- | --- |
| Run every test | `.venv\Scripts\pytest.exe` (or `-m "not slow"` for the fast unit and DB checks) |
| Check the machine | `.venv\Scripts\cog-conductor.exe preflight` |
| Back up the database | `.venv\Scripts\cog.exe db backup` |
| Audition the sound library | `.venv\Scripts\python.exe -m cogandcode.audio.listening render`, then open `.build/audio/listening/index.html` |
| Refresh the visual playbook (every 10 Shorts or monthly) | "Refresh the visual playbook": the visual-researcher skill studies top niche Shorts (`cog-yt videos search`) and updates `docs/creative/visual-playbook.md` |
| Design or replace the narrator voice (paid) | "Design a new narrator voice": `cog-voice voices design`, then `save-design` and `cog voice add`, after your yes |
| Update the render kit in an episode | `.venv\Scripts\cog-scenes.exe sync <id>` (never touches `ep/`) |
| Update GSAP, Three.js or the fonts | Change the versions in root `package.json`, then `npm install; npm run vendor`, then run the tests |
| Re-apply Antigravity's permissions | `.venv\Scripts\cog-agy.exe install-permissions` |

## Documentation

| Topic | Document |
| --- | --- |
| Rules, stages, roles and routing (for agents) | [AGENTS.md](AGENTS.md) |
| Machine setup | [docs/SETUP.md](docs/SETUP.md) |
| Channel strategy and KPIs | [docs/strategy/channel.md](docs/strategy/channel.md) |
| Pillar, topic and learning rules | [docs/strategy/decision-rules.md](docs/strategy/decision-rules.md) |
| Story arc and script format | [docs/creative/storytelling.md](docs/creative/storytelling.md) |
| Brand core (identity) and kit options | [docs/creative/brand-core.md](docs/creative/brand-core.md) |
| Export spec, asset policy, QA, metadata | [docs/standards/](docs/standards/) |
| CLI references | [docs/reference/](docs/reference/) |

## Contributing

- Work on a feature branch. `main` holds released system changes.
- Run `.venv\Scripts\pytest.exe` before committing, and use conventional commit messages (`feat(render): …`, `fix(cog): …`, `docs: …`).
- Write to the database only through `cog` (`cogandcode.cli.cog`), never through raw SQL.
- Never commit secrets, renders or rebuildable audio.
