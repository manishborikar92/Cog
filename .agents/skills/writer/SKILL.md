---
name: writer
description: "Stage 4 of a Cog & Code Short, done by the producer: angles and hooks, story.md, script.md, storyboard.json and direction.md, the script checks, the viewer's cold read, then the script lock. Use when an episode is at stage 4."
---

# Story, script and direction (stage 4)

**Runner:** the producer (the Claude main session). Antigravity never writes the script.
**Reads:** the [creative bible](../../../docs/creative/creative-bible.md) (the storytelling bar), `03_research/research_dossier.md` (its story assets and numbers table) and `cog claim list <id>`.
**Writes:** `04_script/angles.md`, `story.md`, `script.md`, `storyboard.json` and `direction.md`, plus the duration (through `cog`).

`cog` is `.venv\Scripts\cog.exe`; `cog-script` and `cog-voice` live beside it.

## Steps

1. `cog stage start <id> 4 --runner claude`.
2. **The dinner-table sentence.** Write the one sentence a viewer would retell. If a smart friend with no background wouldn't lean in, rework the angle before writing anything else.
3. **Angles and hooks** (`angles.md`): three genuinely different ways into the story (the person who was fooled, the impossible number, the object under stress), each with five hooks (the first spoken line plus what frame 1 shows). Pick the strongest yourself, and note the runner-up for the owner.
4. **Length:** 40–60 s for one twist; longer only with two or more real reveals and a retention plan. `cog episode set <id> --duration <N>`.
5. **`story.md`:**

   ```markdown
   # <working title>
   **Dinner-table sentence:** <one sentence>
   **Logline:** <two sentences>
   **Pillar:** A–D · **Duration:** <N> s, because <reason>
   ## Arc        hook · stakes · obstacle · twist · payoff · loop, one line each
   ## The picture that explains it   the everyday analogy the viewer will remember
   ## Loop design   how the last beat sets up frame 1
   ## Cast          on screen: … · speaking: NARRATOR (+ CHARACTER:<Name> if any)
   ## Claims used   beat → claim id
   ```

6. **`script.md`** (the file that gets locked and hashed), one block per beat:

   ```markdown
   # Script: <title>
   duration_target_s: 50 · words: 104 · model: <ElevenLabs model id>

   ## B01 · hook · 2.0 s
   NARRATOR: This nozzle has no sensor. [pause 0.3] So how does it know your tank is full?
   ON-SCREEN: no sensor?
   VISUAL: macro cutaway of a nozzle in a filler neck, fuel rising toward the tip
   SFX: fuel gurgle rising, a tick on "full"
   ```

   - `NARRATOR:` and `CHARACTER:<Name>:` lines are spoken; a wordless beat uses `NONE:`. Everything else is direction.
   - Pauses are `[pause N]` in seconds; they are kept on the timeline and stripped before the voice.
   - Every factual line traces to a claim id; a low-confidence claim is framed as uncertain. Every number comes from the dossier's numbers table.
   - Apply the bible's storytelling bar: picture before term, what should have happened before what did, one number at most that must be remembered.
7. **`storyboard.json`:** the same beats (`id`, `arc`, `speaker`, `text`, `duration_s`, `visual`, `on_screen_text`, `characters`, `sfx`, `claims`, `start_s: null`). `text` equals the spoken text with the pauses removed. Then:

   ```powershell
   .venv\Scripts\cog-script.exe episodes\<id>\04_script\script.md --check-storyboard episodes\<id>\04_script\storyboard.json
   ```

   Fix every error. The speech estimate should be within ±15% of the planned duration.
8. **`direction.md`** (about one page): the promise, the mood and energy curve beat by beat, the 2–4 set pieces with time windows and the signature shot, the sound plan (score key and tempo, sections, hit points, where silence lands) and the episode's accent colour. The house style covers everything else.
9. **Script checks.** Each must hold:

   | Check | Holds when |
   | --- | --- |
   | Facts | every factual line maps to a claim with a source |
   | Hook | B01 ≤ 2.0 s, the question in sound and picture, no greeting or intro |
   | Stakes | why a viewer should care, in their own terms, by 5 s |
   | Clarity | no term the dinner-table friend wouldn't know, unless the picture explains it |
   | Escalation | each beat opens a new question before it closes the last |
   | Mute test | reading only `VISUAL` and `ON-SCREEN` tells the story |
   | Loop | the last line or image flows into B01 |
   | Length | ≤ 130 wpm of planned duration (`cog-script` checks it) |
   | Pronunciation | numbers, units, acronyms and names are spelled for the voice |

   Then the 0-credit preflight: `.venv\Scripts\cog-voice.exe preflight --script episodes\<id>\04_script\script.md --cog-script --model <id> --check-quota`.
10. `cog stage finish <id> 4`.
11. **The cold read.** Launch the `viewer` agent on the episode. On `revise`, fix what it lists (lost and jargon first), then one more fresh `viewer` read. At most 2 rounds; anything still open goes to the owner with the script.
12. **The lock.** In pause mode, show the owner `story.md`, `script.md`, the runner-up hook and the viewer's retelling; on a clear yes, `cog gate pass <id> script_lock --by user`. In auto mode, `--by auto` once the viewer passes. The lock stores the script's hash, and the voice is generated from it once, so the script is final.

## Done when

`cog validate <id> 4` passes, the parser reports no errors, the preflight passes (or the Short is wordless), the viewer passed or the owner passed the gate over it, and `script_lock` is passed or waiting on the owner.
