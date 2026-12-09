# Prompt book: how to drive the system

You start everything with a plain prompt to Claude Code in this repo. The Conductor (`.agents/skills/conductor/SKILL.md`) reads it and turns its control phrases into a run plan with `cog-conductor plan` (`src/cogandcode/cli/conductor.py`). It tells you that plan in one line, then runs the stages.

Every state change is in PostgreSQL, so you can stop at any point and resume later in a new session.

## Control phrases

Put these anywhere in the prompt; the wording is flexible.

| Say | Effect |
| --- | --- |
| "make a Short about …" | Starts a new episode. "about …" becomes the topic hint for research. |
| "stop before audio", "up to the script", "script only" | Stops after stage 4. Nothing paid happens. |
| "stop before animation" / "stop before thumbnail" / "stop before QA" / "stop before publishing" | Stops after stage 5, 6, 7 or 8 |
| "stop after research" | Stops after stage 3 |
| "animatic" | Stops before the paid voice, after building an animatic on the beat timings with a stand-in voice |
| "no review needed" | `script_lock` and `final_approval` pass automatically after their checks. Without it, both pause for you. |
| "let me pick the topic", "show me the topics" | `topic_pick` pauses with the top 3 scored candidates |
| "no upload", "don't upload", "don't schedule", "don't publish" (with no time planned) | Stage 9 writes the metadata and the approval packet, but nothing is uploaded |
| "don't publish yet … we plan to schedule it for 9:30 pm today" | Held for you: `final_approval` pauses (even with "no review needed"). On your yes the Short is uploaded with YouTube scheduled publishing at that slot and goes public automatically. |
| "wordless", "no narration" | No voice: music, SFX and captions from the storyboard only |
| "pillar A/B/C/D" | Overrides the pillar rules for this episode |
| "in the blueprint / diorama / editorial / micro-world / live interface style" | The preferred style family. The visual anti-repetition check can still refuse it. |
| "75 seconds" (any 40–180) | Target duration. Otherwise the story picks one, 40–60 s by default. |
| "schedule it for 2026-12-20 18:30", "publish at 18:00", "publish tomorrow 6 pm" | The publish slot. The Short is uploaded with YouTube scheduled publishing (private with `publishAt`), and YouTube makes it **public automatically** at that time. Times without a zone are IST, and the Publisher turns relative days into an exact date. Without a time, the Publisher proposes the next free day at 18:00 IST. |
| "use Antigravity for research and script" | Those stages run in Antigravity. Only stages 1–4, 7 (thumbnail), 9 (publish) and the retro can. |
| "use Antigravity for the thumbnail" | Stage 7 runs in Antigravity: brief, concepts, designs and refinement; the design review runs in a separate Antigravity conversation. |
| "use Antigravity for audio / animation / QA" | **Declined** in one line. Claude Code always runs stages 5, 6 and 8. |
| "dry run" | A test episode (kind `dry_run`) that never uploads |

Defaults when the prompt doesn't say:
- Claude runs every stage, and the Researcher picks the topic.
- The script lock and the final approval pause for you.
- The upload uses YouTube scheduled publishing: private until the slot, then public automatically. It always carries the custom thumbnail designed and approved in stage 7.
- Paid voice generation happens once, after the script lock.

## Standard prompts

1. **A full Short, with your reviews:**
   > Make a Short about how elevators decide which floor to stop at.

   Runs stages 1–4, pauses for the script lock, then does voice (paid), audio, animation and QA. It pauses again with the approval packet, then makes the scheduled private upload.
2. **Up to the script, nothing paid:**
   > Make a Short about a hidden everyday mechanism. Stop before audio.

   Analysis, pillar, research, story, script and storyboard. It stops at the script lock with everything in `04_script/`.
3. **Script plus animatic to review:**
   > Make a Short about QR codes. Animatic, then stop.

   Like #2, plus `06_animation/animatic/animatic.mp4` with a stand-in voice, so you can judge pacing before paying for the voice.
4. **Hands-off:**
   > Make a Short about tides, no review needed, schedule it for 2026-12-20 18:30.

   Runs end to end. The script lock and final approval pass after their automatic checks, and the upload is scheduled at 13:00Z.
5. **Resume:**
   > Resume the open episode. / Continue 2026-12-20-ep004-tides.

   Runs `cog episode resume` and carries on from `next`.
6. **Approve a pause:**
   > The script is good, lock it. / Approved, upload it.

   The Conductor passes the gate (`--by user`) and continues.
7. **Redo with direction:**
   > Redo the script for ep004: the hook is too slow, open on the overflowing tank.

   Re-runs stage 4 with your note. The new script needs a new lock, and every later stage re-runs.
8. **Status:**
   > What's the status of my Shorts?

   Runs `cog episode list`, plus the next action for each open episode.
9. **Antigravity for the text stages:**
   > Make a Short about vending machines, use Antigravity for research and script.

   Stages 3–4 run through `agy_run.py`. If Antigravity fails a contract twice, Claude takes the stage over.
10. **Retro:**
    > Run the retros that are due.

    Pulls the 48 h and 7 d metrics, writes `retro.md`, and updates the learnings.

## Recovery

| Situation | Say or do |
| --- | --- |
| A stage failed its contract | "Fix stage N for `<id>`". `cog validate <id> N` lists exactly what is missing. |
| Antigravity failed a stage (exit 2) | Nothing to do: the Conductor takes it over in Claude. To retry Antigravity anyway: "re-run stage N with Antigravity". |
| You rejected a gate | "Redo the script/topic with: …". The stage re-runs from your note. |
| QA escalated after 3 rounds | Read `08_qa/qa_report.md`, then say what to change. Or accept a minor finding: "accept the QA finding about …". |
| The voice has a genuine defect | "Fix line S00N". This is one corrective pass (`cog-voice cast --only-lines`), never a full re-cast. |
| The upload time is wrong | "Reschedule `<id>` to 2026-12-21 18:00". It needs your yes, then runs `cog-yt videos schedule` with UTC. |
| The database is down | `docker start local-postgres`, then `.venv\Scripts\cog.exe preflight` |
| The YouTube token expired (Testing mode: 7 days) | `.venv\Scripts\cog-yt.exe auth login` `[you]` |
| A session ended mid-stage | "Resume `<id>`". The stage restarts from its files; nothing is lost. |

## Maintenance

| Task | Command or prompt |
| --- | --- |
| Run every test | `.venv\Scripts\pytest.exe` (or `-m "not slow"` for fast unit + DB checks) |
| Check the machine | `.venv\Scripts\cog-conductor.exe preflight` |
| Back up the database | `.venv\Scripts\cog.exe db backup` |
| Add a style family | "Add a style family for …". This follows the steps in [style families](creative/style-families.md#adding-a-family). |
| Audition the sound library | `.venv\Scripts\python.exe -m cogandcode.audio.listening render`, then open `.build/audio/listening/index.html` |
| Design or replace the narrator voice (paid) | "Design a new narrator voice". This uses `cog-voice voices design`, then `save-design` and `cog voice add`, after your yes. |
| Update the render kit in an episode | `.venv\Scripts\cog-scenes.exe sync <id>` |
| Update GSAP, Three.js or the fonts | Change the versions in root `package.json`, then `npm install; npm run vendor`, then run `.venv\Scripts\pytest.exe` |
| Re-apply Antigravity's permissions | `.venv\Scripts\cog-agy.exe install-permissions` |
