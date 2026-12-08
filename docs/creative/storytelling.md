# Storytelling: arc, duration, script format and script gates

**Status:** current (plan rev 44). The Writer skill (`.agents/skills/writer/SKILL.md`) applies this page. Audio and animation both consume the outputs.

## The 6-step arc

Every Short follows these six steps, written as timed beats:

| Step | Job | Rule |
| --- | --- | --- |
| 1. **Hook** (0.0–2.0 s) | Open on the single most surprising image plus a curiosity gap | No greeting, no channel intro, no title card. The first spoken line and the first visual both work in under 2 s. |
| 2. **Stakes** | Who or what is at stake, in one sentence | |
| 3. **Obstacle** | The constraint, paradox or "impossible" rule | |
| 4. **Twist** | The hidden mechanism or counterintuitive insight | This is where the **gear-iris** signature transition goes (once per Short). |
| 5. **Payoff** | The clear visual explanation, as the reward | |
| 6. **Loop** | The last line and image flow back into frame 1 | The last 0.5 s carries the Cog motif. |

**Friends Test:** before any writing, the core idea must make a friend say "Wait, what? How?" in one sentence. That sentence goes at the top of `story.md`.

## Duration

- **Budget:** about **155 words per minute** of narration, plus the planned pauses. 45 s is about 105 words; 60 s about 140; 120 s about 280.
- **Default band: 40–60 s,** for one mechanism and one twist.
- **60–180 s** only when the story has 2 or more real reveals or a narrative arc (usually pillar C or D). It then needs:
  - a re-hook every 15–20 s;
  - a mid-point twist;
  - a written **retention plan** in `story.md`.
- The Writer states the chosen length and the reason in `story.md`, and sets it with `cog episode set <id> --duration N`. QA checks that the final runtime is within ±10%.

## Cast

- **Cog (NARRATOR)** is heard, never seen. Write Cog's lines as an off-screen guide: "Watch this", "Here's the trick". No visual ever shows who is speaking them.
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
     "family_hint": "blueprint-cutaway", "claims": [1], "start_s": null}
  ]
}
```

`start_s` stays `null` until audio. The Audio Producer fills it from `voice_timeline.json`, and a wordless piece fills it from the beat durations.

## Script gates

All of these must pass before `cog gate pass <id> script_lock`:

| Gate | Check |
| --- | --- |
| **Facts** | Every factual line maps to a claim id with a source (`cog claim list <id>`). No claim, no line. |
| **Hook** | Beat B01 is ≤ 2.0 s, opens on motion and a gap, with no greeting or intro. |
| **Mute test** | Reading only the `VISUAL` and `ON-SCREEN` lines tells the story. |
| **Loop** | The last line or image flows into B01. |
| **Length** | The word count fits the duration budget (±10%). |
| **Pronunciation** | Numbers, units, acronyms and names are spelled for TTS. Dictionary rules are added where needed. |
| **Narrator rule** | No beat draws Cog or any mark. Characters only from the cast list. |
| **Preflight** | `elevenlabs_cli.py preflight --script 04_script/script.md --strip-markdown --model <id> --check-quota` passes. It costs 0 credits; skip it only for a wordless episode. |

The lock stores the SHA-256 of `script.md`. If the file changes after the lock, stage 4 and stage 5 validation fail until it is re-locked, so a credit is never spent on a script nobody approved.
