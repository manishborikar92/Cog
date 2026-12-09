# Brand core: what every Short shares

**Status:** current (plan rev 44). The code that implements this lives in `render/brand/`, and the families live in `render/families/<name>/`.
**Related:** [style families](style-families.md) · [storytelling](storytelling.md) · [export spec](../standards/export-spec.md)

Each Short is built in three layers:

1. The **brand core** (this page), which is identical on every Short.
2. A curated **style family**, which gives the Short its world.
3. A per-episode **direction** (`06_animation/style_brief.md`), which makes it unique.

The brand core is what makes a Short recognisably Cog & Code without anything drawn on screen to say so.

## The narrator rule (hard)

**Cog is heard, never seen.** No frame of any video may contain:

- the frog;
- the monocle;
- the gear-monocle mark;
- the wordmark;
- any other mascot or logo.

Lines like "I" or "watch this" belong to an off-screen guide, so the visuals never show who is speaking them. Identity comes from four things:

- the captions;
- the palette accents;
- the signature transition;
- the sound.

The mascot artwork in `assets/branding/` exists only for the channel profile picture and banner.

## Colour tokens

These accents appear on every Short as highlight colours, even when a family changes the base palette. The CSS variables are defined in `render/brand/tokens.css`.

| Token | Hex | Use |
| --- | --- | --- |
| `--frog-emerald` / `--frog-emerald-deep` | `#22C55E` / `#10B981` | Positive states, "alive", success |
| `--brass` / `--brass-deep` | `#FBBF24` / `#F59E0B` | Mechanism, emphasis, caption highlight A |
| `--code-cyan` | `#38BDF8` | Data, signal, caption highlight B |
| `--navy` | `#0B1120` | Deep base (Blueprint, night scenes) |
| `--chalk` | `#F8FAFC` | Primary text |
| `--slate` | `#CBD5E1` | Secondary text, labels |

## Typography

The fonts are open-licence and self-hosted in `render/brand/fonts/`. Each one is registered with `cog asset add --origin font_ofl`.

| Role | Face | Notes |
| --- | --- | --- |
| Display | **Space Grotesk** (OFL) | Titles, big numbers, twist cards |
| Text and captions | **Inter** (OFL) | The kinetic captions; weight 600 and 700 (mapped up to 900 in `tokens.css`) |
| Mono | **JetBrains Mono** (OFL) | Labels, code, measurements |

The caption type ramp:

- Caption: 64 px, weight 700, line height 1.1, at most 2 lines and 18 characters per line.
- Label: 34 px mono.
- Title card: 120 px display.

## Kinetic captions

- There is one caption component, `render/brand/captions.js`, and every family uses it.
- It is driven by `05_audio/voice/voice_timeline.json` (word times). A wordless piece drives it from the storyboard's beat timings instead.
- The block is centred horizontally inside the safe area, with its vertical centre between **y = 1100 and 1400**.
- The word being spoken is highlighted in brass or cyan (alternating by beat). The other words are chalk, with a soft navy shadow so they stay legible on any background.
- The look is the same in every family. A family may change only the backing plate (paper, glass or none).

## Safe zones (1080×1920)

Keep every critical visual, label and caption clear of these strips:

| Edge | Clear strip | Covered by |
| --- | --- | --- |
| Top | 200 px | Search bar, status bar |
| Bottom | 420 px | Title, handle, music row |
| Right | 140 px | Action icon stack |
| Left | 60 px | Edge cut-off |

A preview overlay (`render/brand/safezone.html`) draws these strips in drafts. QA checks the same numbers.

## Signature transition: the gear-iris

- Used **once per Short, at the twist**.
- An eight-blade gear-shaped iris closes onto a point and opens on the reveal.
- It is a movement, not a logo: no frog and no wordmark.
- It always carries the **reveal-hit** sound.
- The implementation is `render/lib/gear-iris.js`.

## Finish pass

Every family runs the same finish pass so all Shorts feel like one channel:

- fine grain (2–4% luminance noise, seeded);
- a gentle vignette (12–18%);
- bloom on emissive accents only;
- a grade range that keeps the chalk and accent tokens recognisable.

The implementation is `render/brand/finish.css` plus the family's grade.

## Sonic identity

With nothing on screen, sound carries recall.

- **Cog motif:** 3–5 notes in a brass-and-cyan timbre (a plucked metallic tone with a soft digital shimmer). It lands on the **loop beat**, the last 0.5 s.
- **Reveal hit:** one consistent timbre, paired with the gear-iris at the twist.
- Both come from `src/cogandcode/audio/identity.py` and must sound the same on every Short. Only the key may follow the episode's BGM.

## Loop rule

The last 0.5 s, both visual and sound, sets up frame 1. The final spoken line flows back into the opening line or the opening image.
