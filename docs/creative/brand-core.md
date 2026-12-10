# Brand core: the identity every Short shares

**Status:** current (plan revision 3, section I item 3, approved 2026-12-09). The code lives in `render/brand/` (captions, safe zones, default tokens) and `src/cogandcode/audio/identity.py` (the motif).
**Related:** [storytelling](storytelling.md) · [visual playbook](visual-playbook.md) · [export spec](../standards/export-spec.md)

The brand core is **identity, not style**. It is the short list below, and nothing else is fixed. Everything else belongs to the episode and is chosen in `04_script/direction.md`: the palette, the type pairing, the finish, the transitions and the camera language. Two Shorts should never look alike because of a rule on this page.

## 1. The narrator rule (hard)

**The narrator is heard, never seen.** No frame of any video may contain:

- the frog;
- the monocle;
- the gear-monocle mark;
- the wordmark;
- any other mascot or logo.

Lines like "I" or "watch this" belong to an off-screen guide, so the visuals never show who is speaking them. The mascot artwork in `assets/branding/` exists only for the channel profile picture and banner.

## 2. The narrator's voice

Every narrated Short uses the one active narrator voice, cast through `cog-voice` (see the audio-producer skill). A wordless Short has no voice at all, never a different one.

## 3. The motif at the loop

The **channel motif** is about 1 s long: four notes (root, fifth, octave, ninth) in a brass-and-cyan timbre, from `identity.py`. It lands on the **loop beat**, the last 0.5 s, on every Short. Only its key may change, to follow the episode's score. It is the channel's sonic logo.

**The loop rule:** the last 0.5 s, both picture and sound, sets up frame 1. The final spoken line flows back into the opening line or the opening image.

## 4. Caption legibility and safe zones

There is one caption component, `render/brand/captions.js`. `cog-scenes init` mounts it.

- It is driven by `05_audio/voice/voice_timeline.json` (word times). A wordless piece drives it from the beat timings.
- Pages follow phrases: a cue never splits a number from its unit, an adjective from its noun or a comparison ("as strong as concrete"); breaks prefer punctuation and pauses, and a sentence end or a 0.6 s pause always starts a new cue (`render/brand/captions.js`).
- Its layout is fixed: 64 px, weight 700, line height 1.1, at most 2 lines and 18 characters per line, centred in the safe area with its vertical centre between **y = 1100 and 1400**, and a soft shadow that keeps it legible on any background.
- **Its look follows the episode.** Set `--cap-text`, `--cap-hi-a` and `--cap-hi-b` (the spoken-word highlight alternates between the two by beat) and choose a backing plate (`--plate none|paper|glass`). The colours must keep a 4.5:1 contrast against the frames behind them; the QA reviewer checks legibility on every caption frame it samples.

Keep every critical visual, label and caption clear of these strips (1080×1920):

| Edge | Clear strip | Covered by |
| --- | --- | --- |
| Top | 200 px | Search bar, status bar |
| Bottom | 420 px | Title, handle, music row |
| Right | 140 px | Action icon stack |
| Left | 60 px | Edge cut-off |

A preview overlay (`cog-scenes init --guides`) draws these strips in drafts. QA checks the same numbers.

## 5. Zero-AI media and honesty

- Every image, motion and sound is drawn or synthesised in code. ElevenLabs is used for the voice only.
- Nothing on screen claims more than the dossier supports, and a dramatisation is shown as one.

## 6. The motion standard (a craft floor, not a style)

What every Short shares is how *alive* it is, never how it looks. Each rule is measured or judged; the targets live in the [visual playbook's quality bar](visual-playbook.md#4-the-quality-bar).

- **Every shot has three motions:** primary (the subject acts), secondary (something reacts: dust, a wobble, a shadow, a glint) and camera (a designed move, or at least a seeded handheld drift).
- **Nothing holds still for more than 1.0 s.** QA measures `max_hold` on the render.
- **A new visual idea at least every 2 s** on average. QA measures `avg_shot_len`.
- **Every SFX hit has a visual impact** (squash, shake, flash or cut) within about 80 ms. QA measures `sfx_visual_sync`.
- **Anticipation, follow-through and settle** on every significant move; ease, never linear, unless mechanical motion is the point.

## Kit options (never obligations)

The kit keeps these because they are useful, not because a Short must use them. The episode's `direction.md` decides.

| Option | Where | Note |
| --- | --- | --- |
| Default palette (emerald, brass, cyan, navy, chalk, slate) | `render/brand/tokens.css` | Defaults for an episode that does not override them |
| Space Grotesk, Inter, JetBrains Mono (OFL, self-hosted) | `render/brand/fonts/` | Any other OFL face is fine; register it with `cog asset add --origin font_ofl` |
| The gear-iris transition | `render/lib/gear-iris.js` | A movement, not a logo |
| The reveal hit | `identity.py` (`reveal_hit`) | Pairs well with a big reveal |
| Grain, vignette and grade finish | `render/brand/finish.css` | Tint with `--cc-grade`, `--cc-vignette` and `--cc-grain` |
