# System guide: how a prompt becomes a Short

**Status:** current. This is the walkthrough. The rules live in [AGENTS.md](../AGENTS.md), and each stage's procedure lives in its skill under `.agents/skills/`.
**Related:** [prompt book](PROMPT_BOOK.md) · [setup](SETUP.md) · [cog CLI](reference/cog-cli.md) · [implementation checklist](IMPLEMENTATION_CHECKLIST.md)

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
| `Make a Short about …, no review needed, publish tomorrow 6 pm.` | No pauses at the script lock or the final approval. A private upload is scheduled for 18:00 IST, which is 12:30 UTC. |
| `Continue the seatbelt Short.` or `Where were we?` | It resumes from the database (`cog episode resume`). |
| `Redo the script for the seatbelt Short; the hook is weak.` | It reopens stage 4 with a note. Later stages must re-validate. |

Every control phrase, plus recovery and maintenance prompts, is in the [prompt book](PROMPT_BOOK.md).

### What the Conductor does with your line

1. **Plan:** `scripts\conductor.py plan "<prompt>"`. This reads the options (stop point, pillar, duration, topic hint, review mode, publish time, Antigravity stages, family) and works out the gate modes and the runner for each stage. You get a one-line summary. Anything it must decline comes with a note. For example, "Antigravity for animation" is declined because animation is Claude Code only.
2. **Preflight:** `conductor.py preflight --stages a-b`. It checks Docker and PostgreSQL, the schema, FFmpeg, Node, the pinned HyperFrames CLI, the vendored render kit, the ElevenLabs key (presence only, never printed), the YouTube token age and Antigravity when it is needed, and that the blocked skills are absent. A failed required check stops the run with its one fix.
3. **Start:** `conductor.py start "<prompt>" --slug <topic-slug>`. This creates the episode row, its gates and the folder `episodes\<YYYY-MM-DD>-epNNN-<slug>\`, and writes `run_plan.json`.

## 2. How the workflow runs

Each stage follows the same three steps: `cog stage start <id> <n>`, then the work (the stage's skill), then `cog stage finish <id> <n>`. `finish` validates the stage's **contract** (its files and database rows) and only then moves the episode on. A stage is never done "because the chat says so".

| # | Stage | Who | What it produces | Gate after it |
| --- | --- | --- | --- | --- |
| 1 | Channel analysis | Claude or Antigravity | A one-page brief from the database: pillar mix, recent topics, performance, learnings | |
| 2 | Pillar | Claude or Antigravity | The pillar, chosen by the deficit and performance rules (or your override) | |
| 3 | Research | Claude or Antigravity | 8–12 candidates with anti-repetition checks, the top ones scored out of 100, a selected topic, and sourced claims (two independent sources for key claims) | `topic_pick`: automatic unless you asked to see the topics |
| 4 | Story and script | Claude or Antigravity | `story.md` (the 6-step arc), `script.md` (timed beats), `storyboard.json`, and a 0-credit ElevenLabs preflight | `script_lock`: **pauses for you**; stores the script's hash |
| 5 | Audio | **Claude Code** | The narrator voice through `elevenlabs_cli.py cast` (**paid**, once), procedural SFX and BGM from `audio_kit`, and the master mix at −14 LUFS | |
| 6 | Animation and VFX | **Claude Code** | A style brief that passes visual anti-repetition, HyperFrames scenes on the brand core and a style family, and a draft render | |
| 7 | QA | **Claude Code, fresh subagent** | The automated suite (spec, loudness, dead frames, gaps, caption sync, safe zones, provenance, loop seam), the reviewer tests and the delivery encode. A fail goes back to stage 5 or 6, with at most 3 rounds. | `final_approval`: **pauses for you** |
| 8 | Publish | Claude or Antigravity | Metadata, an approval packet, then a **private upload with a UTC schedule** (public step), verified and registered | |
| 9 | Retro (48 h, 7 d) | Claude or Antigravity | Metrics pulled into the database, `retro.md`, and new learnings that feed the next brief | |

**Gates in practice:**

- When a run pauses, the Conductor shows you what to decide: the script, or the approval packet.
- You answer in chat. On a clear yes, it runs `cog gate pass <id> <gate> --by user`.
- `cog` itself refuses to start stage 5 until `script_lock` has passed, and refuses to upload before `final_approval`. A forgotten step can't slip through.
- Editing `script.md` after the lock breaks the hash, and stages 4 and 5 fail until it is re-locked. A credit is never spent on a script you didn't approve.

**Where the creative work comes from:**

- **Brand core:** `render/brand/` holds the tokens, the kinetic captions, the finish pass and the safe zones.
- **Kit:** `render/lib/` holds the camera, parallax, rigs, counters, diagrams, springs and gears, and the gear-iris transition.
- **Style families:** `render/families/<name>/` holds five families, each with a `family.json` and a style test: Illustrated Diorama, Blueprint Cutaway, Editorial Paper, Micro-world Characters and Live Interface.
- **Sound:** `audio_kit/` holds 38 procedural SFX, the BGM engine, the Cog motif and the mixer.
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
| `06_animation\scenes\` | 6 | The HyperFrames project: `index.html`, `compositions\*.html`, `data\timeline.js`, and `kit\KIT.json` (the kit's source revision; the copied kit is rebuilt by `scenes.py sync`) | yes, except `kit\*` and `.hyperframes\` |
| `06_animation\animatic\animatic.mp4` | 6 (before voice) | The animatic on beat timings with the stand-in voice | no |
| `07_qa\checks.json`, `auto_findings.json`, `findings.json`, `qa_report.md` | 7 | The automated results and the reviewer's report | yes |
| `08_publish\metadata.json`, `approval_packet.md`, `upload_plan.json`, `description.txt`, `upload_receipt.json` | 8 | Upload metadata, the packet you approve, the plan and the API receipt | yes |
| `render\draft.mp4`, `picture.mp4`, `final.mp4` | 6–7 | The draft, the delivery picture and the **final delivered file** | no: `render\` is gitignored |
| `retro.md` | 9 | The 48 h and 7 d retro | yes |

### The state: PostgreSQL (`cogandcode`, in Docker)

- **What it holds:** the episodes (stage, status, options), the gates (mode, decision, script hash), the stage runs (attempts, runner, contract results), topics and scores, claims and sources, assets (sha256, origin, licence), the visual fingerprints, the voice generations (credits), QA runs, videos, metrics and learnings.
- **How to look at it:** `cog episode status <id>` for one episode, `cog episode list` for the open ones, and `cog --json brief` for the channel view.

### Shared, outside episodes

| Path | Contents |
| --- | --- |
| `render\` | The brand core, the kit, the five families with their style tests, and the pinned HyperFrames, GSAP and Three.js (`npm run vendor`) |
| `audio_kit\` | The procedural sound: SFX, BGM, the Cog motif and the mixer |
| `scripts\` | `cog.py` (database), `conductor.py` (plan, preflight, start), `scenes.py` (scene projects), `cogscript.py` (script parser), `elevenlabs_cli.py` (voice), `yt_cli.py` and `publish.py` (YouTube), `agy_run.py` (Antigravity), `qa\` (spec, suite, delivery encode) |
| `.agents\skills\` | One skill per role: conductor, analyst, researcher, writer, audio-producer, animator, qa-reviewer, publisher, retro-analyst |
| `db\migrations\` | The schema |
| `tests\` | `run_all.py`, plus the regression tests and their fixtures |
| `%USERPROFILE%\.config\cog-and-code\` | Keys and OAuth tokens. They never go in git or chat. |

## 4. The first Short (system test)

Episode `2026-12-08-ep001-hidden-mechanism`, "Why your seatbelt locks when you yank it", was made from prompt #2 ("… Stop before audio."):

- **Stages 1–4:** validated. The topic is pillar A, scored 82.5. The 7 claims rest on a federal standard and independent explainers. The script is 48 s and 121 words, and the 0-credit preflight passed.
- **Style brief:** Blueprint Cutaway, navy, a "two-path split" signature shot. It passed the visual check.
- **Animatic:** built with the stand-in voice at `06_animation\animatic\animatic.mp4`. It passes `hyperframes check` and the draft spec.
- **Where it stops:** at `script_lock`. It waits for you before any ElevenLabs credit is spent.

To continue it:

1. Read `04_script\script.md` and approve it in chat, or run `cog gate pass 2026-12-08-ep001-hidden-mechanism script_lock`.
2. Clear the stop point: `cog episode set 2026-12-08-ep001-hidden-mechanism --options "{\"stop_after\": null}"`.
3. Tell Claude Code: *"Continue the seatbelt Short."*

## 5. Keeping it healthy

- `.venv\Scripts\python.exe tests\run_all.py`: the whole regression suite (database, audio, routing, QA, publish, determinism).
- `.venv\Scripts\python.exe scripts\conductor.py preflight`: the machine check.
- After changing `render\brand` or `render\lib`, run `scenes.py sync <id>` for any open episode and `scenes.py styletest <family>` for the style tests.
- After changing `.agents\antigravity\permissions.json`, run `agy_run.py install-permissions`.
