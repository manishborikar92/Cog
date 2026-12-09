---
name: writer
description: "Stage 4 of a Cog & Code Short: writes story.md, script.md and storyboard.json on the 6-step arc and runs the script gates before the script lock. Use when an episode is at stage 4."
---

# Story and script writer (stage 4)

**Runner:** Claude Code or Antigravity. **Reads:** `03_research/research_dossier.md`, `cog claim list <id>`, `01_analysis/channel_brief.md` (learnings), and [storytelling](../../../docs/creative/storytelling.md), which holds the binding format. **Writes:** `04_script/story.md`, `script.md` and `storyboard.json`, plus the duration (through `cog`).

`cog` means `.venv\Scripts\cog.exe` (or `.venv\Scripts\python.exe -m cogandcode.cli.cog`). `cog-script` means `.venv\Scripts\cog-script.exe`. `cog-voice` means `.venv\Scripts\cog-voice.exe`.

## Steps

1. `cog stage start <id> 4 --runner …`
2. **Friends Test.** Write the one sentence. If it doesn't provoke "Wait, what? How?", rework the angle before writing anything else.
3. **Choose the length.**
   - Default 40–60 s, for one mechanism and one twist.
   - Over 60 s only with 2 or more real reveals, plus a retention plan.
   - Then run `cog episode set <id> --duration <N>`.
4. **`story.md`:** use the template in storytelling.md. It covers the arc, the retention plan or pacing note, the loop design, the cast, the claims used (beat → claim id), and the exploration flag.
5. **`script.md`** in the exact beat format:
   - `## B01 · hook · 2.0 s`, then `NARRATOR:` / `CHARACTER:<Name>:` / `NONE:` lines, then `ON-SCREEN:`, `VISUAL:` and `SFX:`;
   - the header line holds `duration_target_s`, `words` and `model`;
   - write for the ear: short sentences, concrete nouns, one idea per line;
   - Cog speaks as an off-screen guide, and is never drawn;
   - pauses are `[pause N]`; numbers, units and acronyms are spelled the way they should be spoken;
   - every factual line must trace to a claim id. A claim marked low confidence may only be framed as uncertain ("engineers think…").
6. **`storyboard.json`:** the same beats in JSON (`id`, `arc`, `speaker`, `text`, `duration_s`, `visual`, `on_screen_text`, `characters`, `sfx`, `family_hint`, `claims`, `start_s: null`). The `text` must equal the spoken text of the beat with pauses removed.
7. **Self-check with the parser:**

   ```powershell
   .venv\Scripts\cog-script.exe episodes\<id>\04_script\script.md --check-storyboard episodes\<id>\04_script\storyboard.json
   ```

   Fix every error it reports. The speech estimate should be within ±15% of the planned duration.
8. **Script gates:** check every row of the gates table in storytelling.md (facts, hook, mute test, loop, length, pronunciation, narrator rule). Then run the 0-credit preflight:

   ```powershell
   .venv\Scripts\cog-voice.exe preflight --script episodes\<id>\04_script\script.md --cog-script --model <current model id> --check-quota
   ```

   Antigravity is not allowed to run `cog-voice` (`cogandcode.cli.elevenlabs`). When Antigravity writes the script, the Conductor runs the preflight before the lock.
9. `cog stage finish <id> 4`. This validates the files, the storyboard fields and the duration.
10. **Lock.** The `script_lock` gate is the Conductor's job, not the writer's:
    - In **pause** mode, the owner reads the script, then runs `cog gate pass <id> script_lock` (or approves in chat and the Conductor runs it with `--by user`).
    - In **auto** mode ("no review needed"), the Conductor runs `cog gate pass <id> script_lock --by auto` once the gates and preflight pass.

    The lock stores the hash of `script.md`. Any later edit means a re-lock.

## Done when

- `cog validate <id> 4` passes;
- the parser reports no errors;
- the preflight passes, or the episode is wordless.

The episode then waits at `script_lock`. Never call ElevenLabs generation from this stage.
