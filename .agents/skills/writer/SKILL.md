---
name: writer
description: "Stage 4a and 4b of a Cog & Code Short done by the producer: angles and hooks, story.md with its scene list, script.md written in scenes, storyboard.json, direction.md, the script checks and the viewer's cold read, then the scene and camera plan (scene_plan.json) until plan_check passes. The animatic (4c) and script_lock follow in the animator skill. Use when an episode is at stage 4."
---

# Story, script and scene plan (stage 4a, 4b)

**Runner:** the producer (the Claude main session). Antigravity never writes the script or the plan.
**Reads:** the [creative bible](../../../docs/creative/creative-bible.md) (the storytelling bar), [camera and continuity](../../../docs/creative/camera-and-continuity.md) (the camera grammar, the transitions, continuity), the [architecture](../../../docs/architecture.md#3-quality-bars-each-one-is-measured) bars, `03_research/research_dossier.md` (its story assets and numbers table) and `cog claim list <id>`.
**Writes:** `04_script/angles.md`, `story.md`, `script.md`, `storyboard.json`, `direction.md` and `scene_plan.json`, plus the duration (through `cog`).

`cog` is `.venv\Scripts\cog.exe`; `cog-script` and `cog-voice` live beside it.

## Steps

1. `cog stage start <id> 4 --runner claude`.
2. **The dinner-table sentence.** Write the one sentence a viewer would retell. If a smart friend with no background wouldn't lean in, rework the angle before writing anything else.
3. **Angles and hooks** (`angles.md`): three genuinely different ways into the story (the person who acted, the impossible result, the object under stress), each with five hooks (the first spoken line plus what frame 1 shows). Pick the strongest yourself, and note the runner-up for the owner.
4. **Length and the A/B arms.** 40–60 s for one twist; longer only with two or more real reveals and a retention plan. `cog episode set <id> --duration <N>`. Look up the last Short's arms in its `story.md`: alternate the **pace** arm Short by Short (`fast` first), and the **caption** arm every two Shorts (house style, then the 1–2 word style).
5. **`story.md`:**

   ```markdown
   # <working title>
   **Dinner-table sentence:** <one sentence>
   **Logline:** <two sentences>
   **Pillar:** A–D · **Duration:** <N> s, because <reason>
   **A/B arms:** pace <current|fast> · captions <house|short>
   ## Arc        hook · stakes · obstacle · twist · payoff · loop, one line each
   ## Scenes     S1…Sn: place · time of day · beats · how it is entered (a transition from the bible's list) · the light state
   ## Signature  the shot a viewer remembers, and the camera move that delivers it
   ## The picture that explains it   the everyday analogy, shown in the world
   ## Loop design   how the last frame matches frame 1
   ## Cast          on screen (each with a role and a look) · speaking: NARRATOR (+ CHARACTER:<Name>)
   ## Claims used   beat → claim id
   ```

   Aim for 3–5 scenes in 60 s; more than about 5 place or time jumps is a warning. At least 2 light states, and the light change carries the turn.
6. **`script.md`** (the file that gets locked and hashed), one block per beat, beats in scene order:

   ```markdown
   # Script: <title>
   duration_target_s: 53 · words: 113 · model: <ElevenLabs model id> · pace: fast

   ## B06 · obstacle · 5.6 s
   NARRATOR: He couldn't stop the plan. [pause 0.3] But he knew one thing a road can't do.
   ON-SCREEN: (none)
   VISUAL: S2, night (a locked relight from day). Randall alone by the stakes with a lantern; defeat, then the idea.
   SFX: crickets, lantern creak
   ```

   - `NARRATOR:` and `CHARACTER:<Name>:` lines are spoken; a wordless beat uses `NONE:`. Everything else is direction.
   - Each `VISUAL:` names its scene; **every change of place or time is said in the words** ("That night,", "By morning,") and the `VISUAL:` names its transition.
   - Pauses are `[pause N]` in seconds; they are kept on the timeline and stripped before the voice.
   - Every factual line traces to a claim id with 2+ sources; disputed facts are hedged. Every number comes from the dossier's numbers table.
   - Apply the bible's storytelling bar: picture before term, what should have happened before what did, one number at most that must be remembered.
7. **`storyboard.json`:** the same beats (`id`, `arc`, `speaker`, `text`, `duration_s`, `visual`, `on_screen_text`, `characters`, `sfx`, `claims`, `start_s: null`). `text` equals the spoken text with the pauses removed. Then:

   ```powershell
   .venv\Scripts\cog-script.exe episodes\<id>\04_script\script.md --check-storyboard episodes\<id>\04_script\storyboard.json
   ```

   Fix every error (it enforces the `pace` arm's word budget). The speech estimate should be within ±15% of the planned duration.
8. **`direction.md`** (about one page): the promise; the mood and energy curve beat by beat; the scenes with their light states; the signature shot and move; the one big VFX moment; the key acting beats (who feels what, the expression and the gesture); the sound plan (the music bed's mood and tempo, where silence lands, the swell at the turn, ambience per scene); the accent colour.
9. **Script checks.** Each must hold:

   | Check | Holds when |
   | --- | --- |
   | Facts | every factual line maps to a claim with 2+ sources |
   | Hook | B01 ≤ 2.0 s, the question in sound and picture, no greeting or intro |
   | Stakes | why a viewer should care, in their own terms, by 5 s |
   | Clarity | no term the dinner-table friend wouldn't know, unless the picture explains it |
   | Escalation | each beat opens a new question before it closes the last |
   | Scenes | 3–5 scenes; every place or time change said in the words, with a named transition |
   | Mute test | reading only `VISUAL` and `ON-SCREEN` tells the story |
   | Loop | the last line and image flow into B01 |
   | Pace | within the arm's budget (`cog-script` checks it) |
   | Pronunciation | numbers, units, acronyms and names are spelled for the voice |

   Then the 0-credit preflight: `.venv\Scripts\cog-voice.exe preflight --script episodes\<id>\04_script\script.md --cog-script --model <id> --check-quota`.
10. **The cold read.** Launch the `viewer` agent on the episode. On `revise`, fix what it lists (lost and jargon first), then one more fresh `viewer` read. At most 2 rounds; anything still open goes to the owner with the animatic.
11. **Stage 4b: the scene and camera plan** (`04_script/scene_plan.json`). The reference plan (`tests/fixtures/pilot/04_script/scene_plan.json`) is the format reference; its `_doc` field explains the units. It holds:
    1. **`set`:** a set map per place with fixed coordinates (metres, +x east), the same in every scene that uses it;
    2. **`blocking`:** each character's marks as one timeline through the whole film, with `enter` and `exit` (walking ≤ 2.6 m/s);
    3. **`scenes`:** for each scene, its beats, its `line_of_action` (the camera's side), its `transition_in` (from the allowed list), its `time_changes` (relight, lapse, rewind) and **one camera path**: keys with `t`, `pos`, `look`, `fov`, `size`, `subject`, `hold`, the `word` it serves (`B05:worthless`), `pass` for a waypoint it moves through, `look_end` for a hold that drifts, `exact` to switch off the creep top-up;
    4. **`world`:** the world-state timeline (`tod` and every prop or building that changes, with its cause), on-screen text (`ost`) and labels;
    5. **`sound`:** the music bed, ambience per scene with its J-cut, and the events that make a sound (`steps`, `thud`, `hit`);
    6. **`loop`:** whether the last frame matches the first.

    The word clock: until the voice exists, make the stand-in voice and its alignment first ([animator](../animator/SKILL.md) A2), so landings are planned on real word times.

    **Compose the keys against the real character heights** with the frame probe (`node render\studio\director\direct.mjs probe episodes\<id> --at t1,t2,...`): faces and actions in y 0.22–0.60, nothing important in the caption band (y 0.64–0.78). Re-probe whenever the cast changes.

    Then, until it passes:

    ```powershell
    .venv\Scripts\python.exe -m cogandcode.qa.plan_check episodes\<id>\04_script\scene_plan.json
    ```

    Fix every FAIL. Weigh every WARN (the framing rate below 18 a minute, a swoop, a short text hold): fix it, or note in `notes.md` why it stays.
12. Continue with the animatic ([animator](../animator/SKILL.md), part A). `cog stage finish <id> 4` and the `script_lock` come at its end: they need the passing plan, the passing motion gate and the frame review.

## Done when

The parser reports no errors, the preflight passes (or the Short is wordless), the viewer passed (or its open notes go to the owner with the animatic), and `scene_plan.json` passes `plan_check`.
