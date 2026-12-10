---
name: thumbnail-designer
description: "Stage 7 of a Cog & Code Short (Claude Code or Antigravity): researches and writes a thumbnail brief, develops 3+ distinct concepts, designs each as a code-drawn composition (never a video frame), renders and checks them with cog-thumb, gets an independent design review and refines until the approval criteria pass. Use when an episode is at stage 7."
---

# Thumbnail designer (stage 7)

**Runner:** Claude Code or Antigravity (`cog-agy run <id> 7`). The review in step 7 always comes from a fresh context: a new Claude subagent running the [thumbnail-critic skill](../thumbnail-critic/SKILL.md), or, under Antigravity, a fresh conversation the Conductor starts with `cog-agy turn`. You never score your own work.

**Reads:**
- the [thumbnail standard](../../../docs/standards/thumbnail-standard.md) (binding) and the [thumbnail playbook](../../../docs/creative/thumbnail-playbook.md) (principles, concept patterns, our data);
- `04_script/direction.md` first (the episode's palette, look and set pieces: the thumbnail belongs to the same piece), then `story.md` (the Friends Test, hook, stakes, payoff), `script.md`, `storyboard.json`;
- `03_research/research_dossier.md` and `cog claim list <id>` (what is true);
- when they exist, the scene kit (`06_animation/scenes/kit/`) and the episode's drawing code (`06_animation/scenes/ep/`). This stage usually starts right after `script_lock`, beside audio and animation, so they may not exist yet: share drawing code with the animator through `ep/` once it does.
- the draft render, once it exists: take a few snapshots to know what the video really shows (for honesty, never as the image). Before it exists, `cog-thumb check` defers `not_a_frame`; re-run the check when `render/draft.mp4` appears, because QA refuses a deferred check.

**Writes:** `07_thumbnail/` only, and the database only through `cog`.

`thumb` means `.venv\Scripts\cog-thumb.exe` (or `.venv\Scripts\python.exe -m cogandcode.cli.thumb`). `cog` means `.venv\Scripts\cog.exe`.

Read `AGENTS.md` first; its hard rules apply: zero-AI media (everything drawn in code), never invoke `media-use` or `style-sampling`, no mascot or logo in any pixel, no git writes.

## Steps

1. `cog stage start <id> 7 --runner claude|antigravity` (`cog-agy run <id> 7 --no-finish` does this for Antigravity), then `thumb init <id>` (scaffolds `brief.md`, `concepts.md`, `thumbnail.json` and `designs/a`, `b`, `c`).
2. **Brief.** Fill every section of `brief.md` from the story: audience, promise, emotion, curiosity gap, subject, title pairing (write a working title that the thumbnail text will complement), honesty (what the video shows that you will depict).
3. **Research when it helps.** If the subject, era or object has a strong visual language (WWII posters, lab equipment, a famous machine), study how good references depict it, and write the *abstracted* lessons into the brief (palette, silhouette, lighting, the angle that reads best). Analysis only: never copy or trace a specific image.
4. **Three concepts.** In `concepts.md`, write at least three genuinely different ideas, using the playbook's concept patterns as lenses (impossible object, moment before, absurd scale, before/after, cutaway, the number, human reaction, odd one out). For each: subject and scale, emotion, headline (1–5 words) and accent word, palette and lighting, the three-read hierarchy, and why it opens the gap. Record each in `thumbnail.json` (`name`, `concept`, `headline`, `accent`) with the `working_title`.
5. **Design each concept** in `designs/<name>/index.html` as a static 1080×1920 composition. Draw it for the click, not for the video:
   - the subject large (its box ≥ 18 % of the frame, usually much more), cropped boldly, separated from the ground with a rim light, glow, shadow or vignette; mark it `data-thumb="subject"`;
   - a simple background (a gradient, one silhouette or texture) and one motivated key light;
   - the headline in the brand display face (Space Grotesk 700), with a dark stroke or plate and one accent word, inside y 6–80 %, where the subject is not; mark it `data-thumb="headline"`;
   - two or three colour masses; bright enough for a feed;
   - reuse the brand tokens (`kit/brand/tokens.css`) and the episode's drawing functions (`ep/*.js`) when they help, but compose a new image: bigger, closer, more dramatic than any frame.

   Keep it static: no timeline, no animation.
6. **Render and self-check.** `thumb build <id>` renders every design (with subject and headline masks), then `thumb check <id>`. Look at each render at full size, at 360 px and at 180 px wide (`preview.jpg` shows them). Improve weak concepts, not only failing ones. Set `pick` in `thumbnail.json` to the strongest and rebuild until `thumb check` prints **PASS**.
7. **Independent review (the Conductor runs it).** Stop after step 6 and report to the Conductor in 10 lines or fewer. The Conductor launches a fresh thumbnail-critic judge (a new subagent, or `cog-agy turn` with no conversation), reads `thumb review <id>`, and on **REVISE** sends the fixes back to you. Apply them (and adopt the reviewer's top-ranked concept as the pick if it differs), rebuild, re-check and report again. Never tell a critic which concept you prefer. At most 3 review rounds; after that the Conductor asks the owner.
   - Only when you are the main session yourself (no Conductor above you) do you launch the critic: a fresh subagent with the Agent tool, "Run the thumbnail-critic skill for episode `<id>`, review round `<n>`."
8. **Register and finish:** `cog asset add episodes\<id>\07_thumbnail\thumbnail.jpg --episode <id> --kind thumbnail --origin code --licence "original, designed in code for this episode"`, then `cog stage finish <id> 7`.

## Done when

- `brief.md` and `concepts.md` are complete, and three or more distinct concepts are designed and rendered;
- `thumb check` passes and `thumb review` passes (independent reviewer, current render, the pick ranked first);
- the thumbnail is story-specific, honest, readable at shelf size, with no mascot or logo;
- `cog stage finish <id> 7` validates.
