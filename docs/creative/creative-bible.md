# Creative bible: how a Cog & Code Short tells its story, looks and sounds

**Status:** binding. This is the one creative document the producer reads before making a Short. It replaces the old storytelling page and brand core; the [visual playbook](visual-playbook.md) keeps the research notes behind it, and the [thumbnail playbook](thumbnail-playbook.md) covers stage 7.

## 1. Who we make it for

**Smart, curious adults with no background in the subject.** They enjoy a clever reveal and a good story, they scroll fast, and they leave the moment they feel lost or lectured.

- **Respect their intelligence, not their vocabulary.** Keep the depth; drop the jargon. One technical term at most, and only when it earns its place with a vivid everyday picture.
- **Mature, never childish.** Confident, witty, cinematic. Never cute, never talking down, never a lecture.
- **The dinner-table test:** a viewer can retell the Short to a friend in one sentence, and the friend leans in. That sentence tops `story.md`; the `viewer` agent checks it.

## 2. The story

**One idea, fully paid off.** A Short is one surprising truth, told through a story, with a twist an informed viewer still enjoys.

- **Lead with people or a thing that wants something:** the engineer who made the mistake, the machine under strain, you at the pump. The mechanism serves the story; it is never the story by itself.
- **Explain by picture, not by term.** Find the everyday analogy that makes the mechanism click (a spilled glass, a queue, a mirror), then show it. If the explanation needs a diagram with labels, the idea isn't simple enough yet.
- **Numbers only when they hit.** At most one number the viewer must remember, said in a way that lands ("four tiles to the left", not "0x03FC").
- **What should have happened, then what did.** A twist needs the expectation set first.

### The shape (six beats)

| Beat | Job |
| --- | --- |
| **Hook** (≤ 2 s) | The most surprising image plus a question, in sound and picture together. No greeting, intro or title card. |
| **Stakes** (by 5 s) | Why the viewer should care, in their own terms. |
| **Obstacle** | The rule, constraint or "impossible" thing. |
| **Twist** | The hidden truth. The biggest visual moment usually lands here. |
| **Payoff** | The clear, satisfying picture of why, as the reward. |
| **Loop** | The last line and image flow back into frame 1; the motif plays in the last 0.5 s. |

Each beat opens a new question before it closes the last. One protagonist, one throughline, no detours, and never a teaser: the payoff is delivered in this Short.

### Length and voice

- **40–60 s** by default; longer only with two or more real reveals, a re-hook every 15–20 s and a written retention plan.
- **At most 130 words per planned minute** (aim for 120–130). The narrator speaks at about 155 wpm, so the gap is written-in silence: `[pause 0.4]` before and after the big moments. `cog-script` refuses a script over 130 wpm.
- **Short spoken sentences.** Spell out what the voice must say ("forty-two", "N-A-S-A"). Audio tags only where the current model's docs list them.
- **The narrator is an off-screen guide** ("Watch this", "Here's the trick"), heard and never seen. On-screen characters appear only when they make the story clearer; real people only as stylised archetypes with a caption, never a likeness.

## 3. Directing (judge in this order)

1. **Sound:** the voice, the score and the effects carry the emotion. At least two real silences before the turn; let the twist breathe.
2. **Rhythm:** vary the pace. Fast through setup, slow at the turn, a beat of stillness before the payoff. A new visual idea about every 2 s on average.
3. **Camera:** designed moves with purpose (push in for importance, pull out for scale, whip for surprise), and **one signature shot** per Short that a viewer would remember.
4. **Directing:** every shot shows exactly what the narration is saying at that moment, no earlier and no later.

## 4. The house style: the night workshop

The channel has **one polished look**, refined Short after Short. Every subject (a lock, an app, an engine, a moment in history) is lit like a product shot on a deep ink stage, so it reads as precious and real, never as a cartoon or a slide. The look lives in `render/brand/` (`tokens.css`, `house.css`, `captions.js`, `finish.css`) and `render/lib/house.js`, on top of the component kit in `render/lib/`. The reference is the 10 s motion test in `render/house/motion-test/` (frames in `render/house/samples/house-samples.png`; to watch it, `cog-scenes kit render/house/motion-test`, then `hf render` it). The owner approved it on 2026-12-11 and approves any change to it.

| Element | The house rule |
| --- | --- |
| **Stage** | Deep ink ground (`--ink-1`), darkest at the edges, a warm key-light pool behind the subject, a floor plane with its own pool and a soft horizon, slow dust in the light (`CC.stage`). |
| **Light** | A warm key from the upper left (`--key`), a cool rim on the right edge (`--rim`), a soft contact shadow where things meet the floor (`CC.lit`, `CC.contactShadow`). Subjects are lit and readable; nothing murky. |
| **Colour** | Neutral subjects in steel and paper tones. **`--accent`** (default amber) is the thing to watch: the hero part, "you". **`--signal`** red is only what goes wrong. Nothing else is saturated. |
| **Type** | Space Grotesk 700 for the rare callout, Inter 600 caps for labels, JetBrains Mono 700 for numbers and readouts. Labels 36 px, readouts 88 px; nothing under 28 px. |
| **Labels** | `CC.tag`: an accent tick grows, then the words blur in, beside the part they name, held long enough to read (0.5 s + 0.3 s a word). A red tick for the fault. |
| **Flagging** | `CC.flag`: the accent ring draws around the part on the word that names it. `CC.isolate`: everything but the subject steps back. |
| **Readouts** | `.cc-readout`: a live number that carries the escalation, top left, driven from the action. |
| **Cutaways** | Clean technical sections: dark slots, steel parts, thin `.cc-line` linework; the important line turns accent, then red when it fails. |
| **The fault** | `CC.fault`: a short signal-red flash, a hit on the camera, and the failing part, its line and its readout turn red together. |
| **Camera** | Always alive: `CC.drift` (a slow push and a seeded handheld drift) on every shot; designed push-ins for importance; `CC.whipCut` between places; `CC.kick` on impacts. The gear iris is optional, once, at the twist. |
| **Finish** | Fine grain (3 %) and a 22 % vignette on every Short (`finish.css`). |
| **Captions** | Warm white, the spoken word in the accent, alternating with the rim colour by beat; no plate. |

**What each episode varies:** `--accent` (set in its own stylesheet), its subject drawings and characters in `ep/*.js`, its set pieces and its signature shot. **What stays:** everything above. Build from `house.js`, the kit and registry blocks before writing anything new, and add what you build well to the kit.

## 5. Picture craft

- **Clarity:** one focal point per shot. Big shapes and clear silhouettes; the eye knows where to look within half a second. Text on screen only when it adds what the voice can't (a key word, the one number); never a sentence the narrator is already saying. No unexplained symbols.
- **Every shot is alive:** primary motion (the subject acts), secondary motion (something reacts: dust, a wobble, a glint) and camera motion (a designed move, or at least a gentle drift). Nothing sits dead for more than about 1 s.
- **Motion with weight:** anticipation, follow-through and settle on every significant move; eased, never linear unless mechanical motion is the point.
- **Every sound hit has a visual impact** (squash, shake, flash or cut) within about 80 ms.
- **Light:** lit, readable subjects with clear contrast; nothing murky. Colour carries meaning consistently within the Short (one colour for the hero, one for the danger).
- **Hero shots** fill the frame: the subject takes 40% or more of it.

### Identity rules (hard)

- **The narrator is heard, never seen:** no frog, monocle, gear-monocle mark, wordmark, mascot or logo in any frame. The mascot art in `assets/branding/` is for the channel profile only.
- **Zero-AI media:** every image, motion and sound is drawn or synthesised in code; ElevenLabs is the voice only. Nothing on screen claims more than the dossier supports, and a dramatisation is shown as one.
- **One narrator voice** (the active one in `cog voice list`); a wordless Short has no voice at all.

### Captions and safe zones

One caption component, `render/brand/captions.js` (mounted by `cog-scenes init`, driven by `voice_timeline.json`). Its layout is fixed: 64 px, weight 700, at most 2 lines of 18 characters, vertically centred between y = 1100 and 1400. Its colours (`--cap-text`, `--cap-hi-a`, `--cap-hi-b`) and plate (`--plate none|paper|glass`) follow the house style and keep a 4.5:1 contrast.

Keep every critical visual, label and caption clear of these strips (1080×1920):

| Edge | Clear strip | Covered by |
| --- | --- | --- |
| Top | 200 px | search bar, status bar |
| Bottom | 420 px | title, handle, music row |
| Right | 140 px | action icons |
| Left | 60 px | edge cut-off |

`cog-scenes init --guides` draws them in drafts.

## 6. Sound

- **The voice** is generated once from the locked script and never regenerated; voice issues are fixed in the mix.
- **The score** follows the story's energy curve: it builds through the obstacle, drops away before the twist, and lands with the payoff. It ducks under the voice (8 dB or more).
- **Effects** sit on visible actions and in the gaps between words, never over a key word.
- **The channel motif** (about 1 s, four notes, `src/cogandcode/audio/identity.py`) lands on the loop beat, the last 0.5 s, in the score's key. It is the channel's sonic logo.

## 7. What the checks measure

These are feedback, not rules to memorise: `hf check`, `cog-qa` and `cog-script` measure them, and the producer fixes what they report.

| Check | Target | Tool |
| --- | --- | --- |
| `narration_wpm` | ≤ 130 wpm of planned duration | `cog-script` |
| `avg_shot_len` | ≤ about 2 s per new visual idea | `cog-qa` |
| `max_hold` | no dead stretch over about 1 s | `cog-qa` |
| `motion_density` | visible motion in essentially every frame | `cog-qa` |
| `sfx_visual_sync` | each hit has a visual impact within ±80 ms | `cog-qa` |
| text legibility | ≥ 28 px, held long enough to read, inside the safe zones | `hf check`, `cog-qa` |
| loudness | −14 LUFS, true peak ≤ −1 dBTP, ducking ≥ 8 dB, no masked word | the mix report |
| export | 1080×1920, 60 fps, the duration target ±10% | `cog-spec` |

The judgment that no tool can make (is it clear, is it gripping, is it beautiful) comes from the `viewer`, the `frame-reviewer` and the owner.
