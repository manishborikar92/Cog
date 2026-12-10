# Storytelling: arc, duration, script format and script gates

**Status:** current (quality plan, sections C–D). The director worker (`.agents/skills/writer/SKILL.md`) applies this page; the [scroll panel](../../.agents/skills/scroll-panel/SKILL.md) judges it blind. Audio and animation both consume the outputs.

## The 6-step arc

Every Short follows these six steps, written as timed beats:

| Step | Job | Rule |
| --- | --- | --- |
| 1. **Hook** (0.0–2.0 s) | Open on the single most surprising image plus a curiosity gap | No greeting, no channel intro, no title card. The first spoken line and the first visual both work in under 2 s. |
| 2. **Stakes** | Who or what is at stake, in one sentence | |
| 3. **Obstacle** | The constraint, paradox or "impossible" rule | |
| 4. **Twist** | The hidden mechanism or counterintuitive insight | The biggest visual moment usually lands here; how it is staged is the episode's choice (`direction.md`). |
| 5. **Payoff** | The clear visual explanation, as the reward | |
| 6. **Loop** | The last line and image flow back into frame 1 | The last 0.5 s carries the channel motif. |

**Friends Test:** before any writing, the core idea must make a friend say "Wait, what? How?" in one sentence. That sentence goes at the top of `story.md`.

## Angles and hooks (before the script)

The first idea is rarely the best one. Before writing the script, write `04_script/angles.md`:

- **Three angles:** three genuinely different ways into the same story (for example the person who was fooled, the impossible number, the object under stress). Each gets one line of stakes in the viewer's own terms.
- **Five hooks per angle:** each is the first 1–2 s, sound and picture together: the first spoken line plus what frame 1 shows. Mix the types: a contradiction, an impossible image, a stake, a number with a jolt, a question the picture asks.
- **Unranked, with no favourite marked:** the [scroll panel](../../.agents/skills/scroll-panel/SKILL.md) ranks them blind and predicts the swipe point.
- At `script_lock` in pause mode the owner sees the panel's top two; with "no review needed" the panel's top pick goes ahead, so nothing waits on the owner.

## Duration

- **Budget:** at most **130 words per planned minute** (aim for 120–130). The narrator speaks at about 155 wpm, so the difference is **written-in silence** for the big visual moments: a 50 s Short is about 100–108 words, not 125. 45 s is about 95 words; 60 s about 125; 120 s about 250. `cog-script` refuses a script over 130 wpm.
- **Default band: 40–60 s,** for one mechanism and one twist.
- **60–180 s** only when the story has 2 or more real reveals or a narrative arc (usually pillar C or D). It then needs:
  - a re-hook every 15–20 s;
  - a mid-point twist;
  - a written **retention plan** in `story.md`.
- The Writer states the chosen length and the reason in `story.md`, and sets it with `cog episode set <id> --duration N`. QA checks that the final runtime is within ±10%.

## Cast

- **The NARRATOR** is heard, never seen. Write the narrator's lines as an off-screen guide: "Watch this", "Here's the trick". No visual ever shows who is speaking them.
- **Characters** appear on screen only when they make the story clearer or more engaging: the inventor who made the mistake, the machine under stress, the cell that cheats, a data packet.
  - They are code-drawn with the rig toolkit.
  - Real people only as stylised archetypes, with a caption naming them, never a likeness.
  - Speaking characters are tagged `CHARACTER:<Name>` and get a library voice. Most Shorts need none.
- The cast list in `story.md` decides who appears and who speaks.

## Files (stage 4, `04_script/`)

### `story.md`

```markdown
# <working title>
**Friends Test:** <one sentence>
**Logline:** <two sentences>
**Pillar:** A–D · **Duration:** <N> s, because <reason> · **Exploration:** <what is new, or "none">
## Arc
1. Hook: … 2. Stakes: … 3. Obstacle: … 4. Twist: … 5. Payoff: … 6. Loop: …
## Retention plan        (required over 60 s; otherwise one line on pacing)
## Loop design           how the last beat sets up frame 1
## Cast                  on screen: … · speaking: NARRATOR (+ CHARACTER:<Name> if any)
## Claims used           beat → claim id (from `cog claim list`)
```

### `script.md` (the file that gets locked and hashed)

The format is one block per beat. The `NARRATOR:` and `CHARACTER:<Name>:` lines are what TTS speaks. Everything else is direction.

```markdown
# Script: <title>
duration_target_s: 50 · words: 112 · model: <ElevenLabs model id checked at lock time>

## B01 · hook · 2.0 s
NARRATOR: This nozzle has no sensor. [pause 0.3] So how does it know your tank is full?
ON-SCREEN: no sensor?
VISUAL: macro cutaway of a nozzle in a filler neck, fuel rising toward the tip
SFX: fuel gurgle rising, a tick on "full"
```

- **Pauses** are written `[pause 0.4]`, in seconds. They are stripped before TTS and kept on the timeline.
- **Audio tags** (for example `[curious]`) are allowed only where the current model's docs list them.
- Spell out what TTS must say: "forty-two", "five hundred milliseconds", "N-A-S-A" or "nasa", as intended.
- A **wordless** beat uses `NONE:`, with an empty line.

### `storyboard.json`

The machine-readable version of the script. `cog validate … 4` checks that every beat has `id`, `speaker`, `text`, `duration_s` and `visual`.

```json
{
  "episode": "<id>", "duration_target_s": 50, "fps": 60,
  "beats": [
    {"id": "B01", "arc": "hook", "speaker": "NARRATOR",
     "text": "This nozzle has no sensor. So how does it know your tank is full?",
     "duration_s": 2.0, "visual": "macro cutaway of a nozzle in a filler neck, fuel rising",
     "on_screen_text": "no sensor?", "characters": [], "sfx": ["fuel_gurgle_rise", "tick"],
     "claims": [1], "start_s": null}
  ]
}
```

`start_s` stays `null` until audio. The Audio Producer fills it from `voice_timeline.json`, and a wordless piece fills it from the beat durations.

## Script gates

All of these must pass before `cog gate pass <id> script_lock`:

| Gate | Check |
| --- | --- |
| **Facts** | Every factual line maps to a claim id with a source (`cog claim list <id>`). No claim, no line. |
| **Hook strength** | The Friends Test sentence, or something stronger, is in frame 1 (sound and picture). B01 is ≤ 2.0 s, opens on motion and a gap, with no greeting or intro. |
| **Stakes** | One sentence says why a viewer should care, in their own terms, by 5 s. |
| **Escalation** | Each beat opens a new question before it closes the last one. |
| **One story** | One protagonist and one throughline; no detours. |
| **No teaser** | Never promise a video that doesn't exist; the payoff is delivered in this Short. |
| **Mute test** | Reading only the `VISUAL` and `ON-SCREEN` lines tells the story. |
| **Loop** | The last line or image flows into B01. |
| **Length** | ≤ 130 wpm of planned duration, with silences written in as `[pause N]` on the big moments (`cog-script` checks it). |
| **Panel** | The scroll panel's `04_script/panel_review.json` says `pass` (or, in pause mode, the owner passes over its `revise` after reading it). |
| **Visual development** | The shot plan, 3 key frames and the stand-in animatic exist, and the art director's `04_script/art_review.json` says `pass` (see the [animator skill](../../.agents/skills/animator/SKILL.md#visual-development-end-of-stage-4)). |
| **Pronunciation** | Numbers, units, acronyms and names are spelled for TTS. Dictionary rules are added where needed. |
| **Narrator rule** | No beat draws the narrator or any mark. Characters only from the cast list. |
| **Preflight** | `cog-voice preflight --script 04_script/script.md --strip-markdown --model <id> --check-quota` passes. It costs 0 credits; skip it only for a wordless episode. |

`cog gate pass … script_lock` refuses the lock while the visual-development files or either judge review are missing (plan version 3 and later), and refuses an auto pass over a `revise` verdict. The lock stores the SHA-256 of `script.md`. If the file changes after the lock, stage 4 and stage 5 validation fail until it is re-locked, so a credit is never spent on a script nobody approved.
