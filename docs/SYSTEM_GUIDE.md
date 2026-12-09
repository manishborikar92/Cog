# System guide: how a prompt becomes a Short

**Status:** current. This is the walkthrough. The rules live in [AGENTS.md](../AGENTS.md), and each stage's procedure lives in its skill under `.agents/skills/`.
**Related:** [prompt book](PROMPT_BOOK.md) · [setup](SETUP.md) · [cog CLI](reference/cog-cli.md)

## The idea in one paragraph

You type one line into Claude Code, for example *"Make a Short about a hidden everyday mechanism."* Claude Code acts as the **Conductor**. It turns the line into a run plan, checks the machine, creates an episode, and walks it through eight stages. Some stages can be delegated to Antigravity on request: analysis, pillar, research, script and publishing. **Audio, animation and QA are always Claude Code.** Every state change goes into PostgreSQL through `cog`, and every creative file goes into one folder per episode. A run can stop and resume from any session. Paid steps (the ElevenLabs voice) and public steps (the YouTube upload) happen only after a gate in the database has passed.

## 1. Starting a video with a prompt

Open Claude Code in the repo (`C:\Users\manis\Projects\Cog&Code`) and type a prompt. Some examples:

| You type | What happens |
| --- | --- |
| `Make a Short about a hidden everyday mechanism.` | The full run with the defaults. It stops for you at the script lock, the paid voice and the final approval. |
| `Make a Short about a hidden everyday mechanism. Stop before audio.` | Stages 1–4 only, then it stops (this is how the first Short was made). |
| `Make a pillar B Short about why progress bars lie, 45 seconds, show me the topics.` | A pinned pillar and duration. It pauses after research so you pick the topic. |
| `Make a Short about …, animatic first.` | It builds a silent-voice animatic on the beat timings before any credit is spent. |
| `Make a Short about …, use Antigravity for research and script.` | Stages 3–4 run in Antigravity; everything else stays in Claude Code. |
| `Make a Short about …, no review needed, publish tomorrow 6 pm.` | No pauses at the script lock or the final approval. It is uploaded with YouTube scheduled publishing and goes public automatically at 18:00 IST, which is 12:30 UTC. |
| `Continue the door closer Short.` or `Where were we?` | It resumes from the database (`cog episode resume`). |
| `Redo the script for the door closer Short; the hook is weak.` | It reopens stage 4 with a note. Later stages must re-validate. |

Every control phrase, plus recovery and maintenance prompts, is in the [prompt book](PROMPT_BOOK.md).

### What the Conductor does with your line

1. **Plan:** `cog-conductor plan "<prompt>"`. This reads the options (stop point, pillar, duration, topic hint, review mode, publish time, Antigravity stages, family) and works out the gate modes and the runner for each stage. You get a one-line summary. Anything it must decline comes with a note. For example, "Antigravity for animation" is declined because animation is Claude Code only.
2. **Preflight:** `cog-conductor preflight --stages a-b`. It checks Docker and PostgreSQL, the schema, FFmpeg, Node, the pinned HyperFrames CLI, the vendored render kit, the ElevenLabs key (presence only, never printed), the YouTube token age and Antigravity when it is needed, and that the blocked skills are absent. A failed required check stops the run with its one fix.
3. **Start:** `cog-conductor start "<prompt>" --slug <topic-slug>`. This creates the episode row, its gates and the folder `episodes\<YYYY-MM-DD>-epNNN-<slug>\`, and writes `run_plan.json`.

## 2. How the workflow runs

Each stage follows the same three steps: `cog stage start <id> <n>`, then the work (the stage's skill), then `cog stage finish <id> <n>`. `finish` validates the stage's **contract** (its files and database rows) and only then moves the episode on. A stage is never done "because the chat says so".

| # | Stage | Who | What it produces | Gate after it |
| --- | --- | --- | --- | --- |
| 1 | Channel analysis | Claude or Antigravity | A one-page brief from the database: pillar mix, recent topics, performance, learnings | |
| 2 | Pillar | Claude or Antigravity | The pillar, chosen by the deficit and performance rules (or your override) | |
| 3 | Research | Claude or Antigravity | 8–12 candidates with anti-repetition checks, the top ones scored out of 100, a selected topic, and sourced claims (two independent sources for key claims) | `topic_pick`: automatic unless you asked to see the topics |
| 4 | Story and script | Claude or Antigravity | `story.md` (the 6-step arc), `script.md` (timed beats), `storyboard.json`, and a 0-credit ElevenLabs preflight | `script_lock`: **pauses for you**; stores the script's hash |
| 5 | Audio | **Claude Code** | The narrator voice through `cog-voice cast` (**paid**, once), procedural SFX and BGM from `cogandcode.audio`, and the master mix at −14 LUFS | |
| 6 | Animation and VFX | **Claude Code** | A style brief that passes visual anti-repetition, HyperFrames scenes on the brand core and a style family, and a draft render | |
| 7 | Thumbnail | Claude or Antigravity | A brief, 3+ distinct designed concepts (code-drawn compositions, never a video frame), `cog-thumb` checks and an independent design review (fresh context) that must pass | |
| 8 | QA | **Claude Code, fresh subagent** | The automated suite (spec, loudness, dead frames, gaps, caption sync, safe zones, provenance, loop seam, thumbnail), the reviewer tests and the delivery encode. A fail goes back to stage 5 or 6, with at most 3 rounds. | `final_approval`: **pauses for you** |
| 9 | Publish | Claude or Antigravity | Metadata, an approval packet, then an upload with **YouTube scheduled publishing** (private until the slot, then public automatically; a public step), verified and registered, then the custom thumbnail; `cog-publish verify` after the slot | |
| 10 | Retro (48 h, 7 d) | Claude or Antigravity | Metrics pulled into the database, `retro.md`, and new learnings that feed the next brief | |

**Gates in practice:**

- When a run pauses, the Conductor shows you what to decide: the script, or the approval packet.
- You answer in chat. On a clear yes, it runs `cog gate pass <id> <gate> --by user`.
- `cog` itself refuses to start stage 5 until `script_lock` has passed, and refuses to upload before `final_approval`. A forgotten step can't slip through.
- Editing `script.md` after the lock breaks the hash, and stages 4 and 5 fail until it is re-locked. A credit is never spent on a script you didn't approve.

**Where the creative work comes from:**

- **Brand core:** `render/brand/` holds the tokens, the kinetic captions, the finish pass and the safe zones.
- **Kit:** `render/lib/` holds the camera, parallax, rigs, counters, diagrams, springs and gears, and the gear-iris transition.
- **Style families:** `render/families/<name>/family.json` holds five families: Illustrated Diorama, Blueprint Cutaway, Editorial Paper, Micro-world Characters and Live Interface.
- **Sound:** `src/cogandcode/audio/` holds 38 procedural SFX, the BGM engine, the Cog motif and the mixer.
- **Voice:** ElevenLabs makes the narrator's voice and nothing else.

## 3. Where everything is stored

### Each episode: `episodes\<YYYY-MM-DD>-epNNN-<slug>\`

| Path | Stage | Contents | In git? |
| --- | --- | --- | --- |
| `README.md`, `run_plan.json` | start | The folder map and the Conductor's plan for this run | yes |
| `01_analysis\channel_brief.md` | 1 | The channel brief | yes |
| `02_pillar\pillar_decision.md` | 2 | The pillar table and the choice | yes |
| `03_research\topic_candidates.md`, `research_dossier.md` | 3 | Scored candidates; the mechanism, numbers, claims table, myths and visual notes | yes |
| `04_script\story.md`, `script.md`, `storyboard.json` | 4 | The story, the locked script and the machine-readable beats | yes |
| `05_audio\cues.json` | 5 | The SFX cue sheet and BGM settings | yes |
| `05_audio\voice\segments\*.mp3`, `voice_timeline.json`, `captions.srt`, `metadata.json` | 5 | The raw voice lines, the word-level timeline, the captions and the voice lockfile | yes |
| `05_audio\voice\voice.wav`, `sfx\sfx.wav`, `bgm\bgm.wav` and `bgm\stems\`, `mix\mix.wav` | 5 | The assembled stems and the master mix | no: rebuildable `.wav` |
| `05_audio\mix\mix_report.json` | 5 | Measured loudness, true peak and ducking | yes |
| `06_animation\style_brief.md` | 6 | The direction and the beat-by-beat shot plan | yes |
| `06_animation\scenes\` | 6 | The HyperFrames project: `index.html`, `compositions\*.html`, `data\timeline.js`, and `kit\KIT.json` (the kit's source revision; the copied kit is rebuilt by `cog-scenes sync`) | yes, except `kit\*` and `.hyperframes\` |
| `06_animation\animatic\animatic.mp4` | 6 (before voice) | The animatic on beat timings with the stand-in voice | no |
| `07_thumbnail\brief.md`, `concepts.md`, `designs\`, `thumbnail.json`, `thumbnail.jpg`, `thumbnail_report.json`, `design_review.json` | 7 | The thumbnail brief, concepts, designs, the pick and its checks and review | yes (`masks\` and `thumbnail_<name>.jpg` are rebuildable) |
| `08_qa\checks.json`, `auto_findings.json`, `findings.json`, `qa_report.md` | 8 | The automated results and the reviewer's report | yes |
| `09_publish\metadata.json`, `approval_packet.md`, `upload_plan.json`, `description.txt`, `upload_receipt.json` | 9 | Upload metadata, the packet you approve, the plan and the API receipt | yes |
| `render\draft.mp4`, `picture.mp4`, `final.mp4` | 6–7 | The draft, the delivery picture and the **final delivered file** | no: episode `render\` is gitignored |
| `retro.md` | 10 | The 48 h and 7 d retro | yes |

### The state: PostgreSQL (`cogandcode`, in Docker)

- **What it holds:** the episodes (stage, status, options), the gates (mode, decision, script hash), the stage runs (attempts, runner, contract results), topics and scores, claims and sources, assets (sha256, origin, licence), the visual fingerprints, the voice generations (credits), QA runs, videos, metrics and learnings.
- **How to look at it:** `cog episode status <id>` for one episode, `cog episode list` for the open ones, and `cog --json brief` for the channel view.

### Shared, outside episodes

| Path | Contents |
| --- | --- |
| `render\` | The brand core, the kit, the five family definitions (`family.json`), and the pinned HyperFrames, GSAP and Three.js (`npm run vendor`) |
| `src\cogandcode\audio\` | The procedural sound: SFX, BGM, the Cog motif and the mixer |
| `src\cogandcode\cli\`, `qa\` | `cog.py` (database), `conductor.py` (plan, preflight, start), `scenes.py` (scene projects), `cogscript.py` (script parser), `elevenlabs.py` (voice), `yt.py` and `publish.py` (YouTube), `agy_run.py` (Antigravity), `qa\` (spec, suite, delivery encode) |
| `.build\` | Local ephemeral builds and caches (`audio\listening`, `db_exports`) — gitignored |
| `.agents\skills\` | One skill per role: conductor, analyst, researcher, writer, audio-producer, animator, qa-reviewer, publisher, retro-analyst |
| `db\migrations\` | The schema |
| `tests\` | `pytest` suite (`unit/`, `integration/`, and `fixtures/`) |
| `.env` (from `.env.example`) | The database connection string and optional `cog` settings. Gitignored; `.env.example` lists every environment variable with placeholders. |
| `%USERPROFILE%\.config\cog-and-code\` | Keys and OAuth tokens. They never go in git or chat. |

## 4. Resuming a paused Short

A run that stopped (at a stop point or a gate) waits in the database. `cog episode list` shows it. To carry on:

1. **Approve what it is waiting for.** At `script_lock`, read `04_script\script.md` and approve it in chat, or run `cog gate pass <id> script_lock`.
2. **Clear the stop point,** if the prompt set one: `cog episode set <id> --options "{\"stop_after\": null}"`.
3. **Tell Claude Code** *"Continue the <topic> Short."* It runs `cog episode resume <id>` and picks up at the next stage.

To throw away an episode, take `cog db backup`, set `cog episode set <id> --status abandoned`, then `cog episode delete <id> --yes`, and remove its folder.

## 5. Keeping it healthy

- `.venv\Scripts\pytest.exe`: the whole regression suite (database, audio, routing, QA, publish, determinism).
- `.venv\Scripts\cog-conductor.exe preflight`: the machine check.
- After changing `render\brand` or `render\lib`, run `cog-scenes sync <id>` for any open episode.
- After changing `.agents\antigravity\permissions.template.json`, run `cog-agy install-permissions`.
