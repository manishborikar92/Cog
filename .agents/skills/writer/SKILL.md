---
name: writer
description: "Stage 4 of a Cog & Code Short (the director worker): writes story.md, script.md and storyboard.json on the 6-step arc, invents the episode's look and sound in direction.md, and runs the script gates before the script lock. Use when an episode is at stage 4."
---

# Director: story, script and direction (stage 4)

**Runner:** Claude Code or Antigravity. **Reads:** `03_research/research_dossier.md`, `cog claim list <id>`, `01_analysis/channel_brief.md` (learnings), and [storytelling](../../../docs/creative/storytelling.md), which holds the binding format. **Writes:** `04_script/angles.md`, `story.md`, `script.md`, `storyboard.json` and `direction.md`, plus the duration (through `cog`). Also read the dossier's **story assets** and the [visual playbook](../../../docs/creative/visual-playbook.md).

Story and picture are coupled, so one worker decides both (plan revision 3, section H). `direction.md` is how those decisions reach every later worker: audio, animation and the thumbnail read it first.

`cog` means `.venv\Scripts\cog.exe` (or `.venv\Scripts\python.exe -m cogandcode.cli.cog`). `cog-script` means `.venv\Scripts\cog-script.exe`. `cog-voice` means `.venv\Scripts\cog-voice.exe`.

## Steps

1. `cog stage start <id> 4 --runner …`
2. **Friends Test.** Write the one sentence. If it doesn't provoke "Wait, what? How?", rework the angle before writing anything else.
2b. **Angles and hooks.** Write `angles.md`: three genuinely different angles, five hooks each (the first spoken line plus what frame 1 shows), unranked (format in storytelling.md). Report it to the Conductor, who has the [scroll panel](../scroll-panel/SKILL.md) rank them blind. Write the script on the panel's top pick; in pause mode, keep the runner-up hook ready so the owner can switch at the lock.
3. **Choose the length.**
   - Default 40–60 s, for one mechanism and one twist.
   - Over 60 s only with 2 or more real reveals, plus a retention plan.
   - Then run `cog episode set <id> --duration <N>`.
4. **`story.md`:** use the template in storytelling.md. It covers the arc, the retention plan or pacing note, the loop design, the cast, the claims used (beat → claim id), and the exploration flag.
5. **`script.md`** in the exact beat format:
   - `## B01 · hook · 2.0 s`, then `NARRATOR:` / `CHARACTER:<Name>:` / `NONE:` lines, then `ON-SCREEN:`, `VISUAL:` and `SFX:`;
   - the header line holds `duration_target_s`, `words` and `model`;
   - write for the ear: short sentences, concrete nouns, one idea per line;
   - **word budget:** at most 130 words per planned minute; give the big visual moments written-in silence (`[pause 0.6]` and longer) instead of words;
   - **stakes by 5 s, a new question in every beat, one story, no teaser** for a video that doesn't exist;
   - the narrator speaks as an off-screen guide, and is never drawn;
   - pauses are `[pause N]`; numbers, units and acronyms are spelled the way they should be spoken;
   - every factual line must trace to a claim id. A claim marked low confidence may only be framed as uncertain ("engineers think…").
6. **`storyboard.json`:** the same beats in JSON (`id`, `arc`, `speaker`, `text`, `duration_s`, `visual`, `on_screen_text`, `characters`, `sfx`, `claims`, `start_s: null`). The `text` must equal the spoken text of the beat with pauses removed.
7. **Self-check with the parser:**

   ```powershell
   .venv\Scripts\cog-script.exe episodes\<id>\04_script\script.md --check-storyboard episodes\<id>\04_script\storyboard.json
   ```

   Fix every error it reports. The speech estimate should be within ±15% of the planned duration.
8. **`direction.md`, the episode's north star.** Invent the look and sound for *this* story. There is no family or preset to start from, and nothing here should be true of the last Short by default. Read the "Recent looks" in `01_analysis/channel_brief.md` and make this one clearly different. Cover, in short sections:
   - **Audience and promise:** who it is for and what they get by the end, in one line each.
   - **Mood and energy curve:** the feeling beat by beat, where it peaks, and where it breathes.
   - **Visual language:** palette (hex values, and which colour carries what), lighting, type treatment and caption colours (`--cap-text`, `--cap-hi-a`, `--cap-hi-b`, plate), camera and motion grammar, and the finish (grain, grade, none).
   - **Set pieces:** the 2–4 moments the viewer should remember, with their time windows: one every 12–15 s (the [quality bar](../../../docs/creative/visual-playbook.md#4-the-quality-bar)).
   - **Sound language:** the score (key, tempo, instruments, sections, hit points), the SFX palette, and where silence lands.
   - **Kit options used, if any:** the gear-iris, the reveal hit or the finish pass, and why the story wants them.
   - **References, when the story calls for them:** 2–3 abstracted patterns (for example "wartime poster palette"), never a specific video to imitate.

   Keep it to about one page. A later worker that wants to deviate reports it to the Conductor instead of deciding.
9. **Script gates:** check every row of the gates table in storytelling.md (facts, hook strength, stakes, escalation, one story, no teaser, mute test, loop, length, pronunciation, narrator rule). Then run the 0-credit preflight:

   ```powershell
   .venv\Scripts\cog-voice.exe preflight --script episodes\<id>\04_script\script.md --cog-script --model <current model id> --check-quota
   ```

   Antigravity is not allowed to run `cog-voice` (`cogandcode.cli.elevenlabs`). When Antigravity writes the script, the Conductor runs the preflight before the lock.
10. `cog stage finish <id> 4`. This validates the files (`direction.md` included), the storyboard fields and the duration.
11. **Visual development, judges, then the lock.** After you finish, the Conductor has a Claude worker run [visual development](../animator/SKILL.md#visual-development-end-of-stage-4) (shot plan, 3 key frames, stand-in animatic), then launches the [scroll panel](../scroll-panel/SKILL.md) on the script and the [art director](../art-director/SKILL.md) on the direction, boards and animatic. Their fixes come back to you (or the visual worker); apply them and re-run `cog validate <id> 4`. `cog gate pass … script_lock` refuses until both reviews exist. The `script_lock` gate is the Conductor's job, not the writer's:
    - In **pause** mode, the owner reads the script, then runs `cog gate pass <id> script_lock` (or approves in chat and the Conductor runs it with `--by user`).
    - In **auto** mode ("no review needed"), the Conductor runs `cog gate pass <id> script_lock --by auto` once the gates and preflight pass.

    The lock stores the hash of `script.md`. Any later edit means a re-lock.

Report to the Conductor in 10 lines or fewer: done or blocked, the files you wrote, and any open question.

## Done when

- `cog validate <id> 4` passes;
- the parser reports no errors;
- the preflight passes, or the episode is wordless.

The episode then waits at `script_lock`. Never call ElevenLabs generation from this stage.
