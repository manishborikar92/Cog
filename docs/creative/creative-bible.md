# Creative Bible — Cog & Code (`@cogandcode`)

Numeric specs, safe zones, palettes, and contracts live in **[docs/specs/canonical.md](../specs/canonical.md)**. This guide focuses on storytelling, directing, and visual/audio craft.

## Audience & Tone
- Smart, curious adults with **no specialist background** scrolling English YouTube Shorts.
- Respectful, crisp, vivid, never patronizing or textbook-dry. One calm, expressive English narrator — **heard, never seen**.

## Story Filters (Must Pass Before Writing)
1. **True everyday hidden mechanism** — surprising engineering, physics, math, UX, or systems trick.
2. **Clear cause-and-effect** — explainable visually on mute without paragraphs of text.
3. **One sharp core insight** — cut side tangents rather than cramming two topics together.
4. **Honest facts** — every factual claim verified with `>= 2` independent sources; hedge disagreements.

## 6-Beat Narrative Spine
Matches `cogscript.py` directly (`hook`, `stakes`, `obstacle`, `twist`, `payoff`, `loop`):
1. **`hook` (`<= 2.0 s`):** open on the surprising contradiction or physical paradox immediately.
2. **`stakes`:** show why this matters in daily life.
3. **`obstacle`:** show why the obvious solution fails.
4. **`twist`:** reveal the clever trick (pair with lighting shift + `reveal_hit`).
5. **`payoff`:** let the mechanism click emotionally and intellectually.
6. **`loop`:** echo frame 0 visually and verbally so rewatching feels intentional.

## Writing for `eleven_v4` (Single Narrator)
- Write short, natural spoken English sentences with contractions and concrete verbs.
- Punctuate for human breath and emphasis (`—`, `...`, `,`).
- Direct the read with inline `[audio tags]` that describe how each line is spoken, placed where the delivery changes (every beat opens in its tone; twist and payoff always carry their own tag); a tag holds until the next one. CAPITALISE the one word a punchline turns on. **Never** use SSML `<break>`. Full rules and the ep004 root cause: [voice-direction.md](../reference/voice-direction.md).
- Spell out ambiguous abbreviations/symbols/numbers for reliable pronunciation, or register a pronunciation dictionary rule.

## Visual & Motion Craft
- **Bespoke episode world:** deep ink stage, warm key + cool rim lighting, one episode `--accent` hex (`--signal: #ff5b4f` fixed for faults/danger).
- **Non-speaking characters:** optional editorial/silhouette rigs (`render/brand/characters.js`) to illustrate human scale, curiosity, reach, or reaction silently — zero dialogue, zero lip-sync.
- **Hierarchy & clarity:** one hero focus per frame; keep faces/diagrams above captions; label parts right next to what they name.
- **Organic motion:** anticipation, crisp ease-out/spring settle (`CC.springEase`), secondary ambient life, purposeful lighting shift on `twist`. No artificial cut-rate quotas.

## Sound Craft
- Custom episode procedural score (`cogandcode.audio.bgm`) or licensed CC0/library music bar-aligned to `twist`.
- Crisp procedural/CC0 SFX placed cleanly on visual impacts (`±80 ms`), avoiding vowel/consonant masking.
- Subtle J-cut ambience (`lead: 0.5 s`) smoothing scene transitions.
