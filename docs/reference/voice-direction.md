# Voice direction for `eleven_v4` narration

**Status:** current. How Cog & Code directs its single narrator so the read sounds like a voice actor telling a story,
not a voice reading a page. The checks named here run in `cog-script`, `cog-voice preflight --cog-script`,
`cog validate <id> 2`, `cogandcode.audio.pacing` and `cogandcode.audio.delivery`. Numeric targets live in [canonical.md](../specs/canonical.md).

## Why ep004's first take sounded flat (root cause, 2026-12-19)

The first Bank of Vernal take (Jason, `eleven_v4`, 60 s) was judged robotic by the owner. Measured and read back:

1. **The script carried almost no direction.** Two tags in 170 words. In `eleven_v4` a tag colours every word after it
   until the next tag, so the whole second half, payoff and punchline included, was read `[curious]`. The writer skill
   told us to use tags "sparingly, only on earned turns", which in practice meant none.
2. **Punchlines were written flat.** "Less than half the freight bill" and "The bricks were already in the wall" had no
   emphasis, no pause before them and no change of tone; measured pitch range on those lines was 4 semitones against
   9 to 13 elsewhere.
3. **The text was written for the eye.** Dense number runs ("fifteen thousand bricks, roughly thirty-seven tons, ...
   four hundred miles ... a hundred and twenty-five") read as a list.
4. **The voice was picked from its description alone.** Jason's own card says "understated emotion".
5. **Nothing checked the delivery.** Stage 3 checked the transcript and the mix, never how the read moves.

Excerpt tests on the same B05 to B07 lines (Jason vs Nathan vs Michael C. Vincent; original vs directed text; stability
0.5 vs 0.3) showed the directed text raising phrase-to-phrase pitch movement by about 50 % for both Jason and Nathan
(2.3 to 3.1-3.7 st), with more varied pauses and wider phrase dynamics. Voice choice mattered less in the numbers than
the script did; Michael C. Vincent measured flatter than both.

## Writing the performance (story/script.md)

The NARRATOR lines are the prompt. `cog-script --speech` sends them as written, tags included, and the tags are
stripped from captions.

- **Direct every change in the story.** Open each beat with the tone it is told in, and change the tag where the
  delivery changes inside a beat (a setup line, then a dry aside). A twist or payoff beat always carries its own tag.
  About one tag per 10 to 20 spoken words reads naturally; denser than one per 4 is refused.
- **Describe how the line is spoken.** `[warmly]`, `[dryly]`, `[serious]`, `[curious]`, `[mischievously]`,
  `[amused]`, `[softly]`, `[slowly]`, `[satisfied]`. Stage directions are not performed and are refused: `[grinning]`,
  `[pacing]`, `[music]`. No hyphens: write `[high voice]`, not `[high-pitched]`.
- **Reactions are seasoning.** `[chuckles]`, `[sighs]`, `[exhales]` at most twice a Short, on a line that earns it.
- **Emphasis by capitals.** One to three CAPITALISED words per Short, on the word a punchline turns on
  ("Less than HALF the freight bill").
- **Pauses by punctuation.** An ellipsis before a reveal, an em dash for a short beat, a full stop to land a line.
  The pipeline sets the pause lengths after the take (see Pacing below), so do not stack ElevenLabs `[pause]` tags;
  write `[pause N]` (seconds, stripped before ElevenLabs) only where a pause must be exact. No SSML `<break>`.
- **Leave room to breathe.** Aim for 165 or fewer spoken words per planned minute; `cog-script` warns above it.
  `[slowly]` on one line at most, where a closing line must land.
- **Write for the ear.** Short sentences next to longer ones; contractions; at most two numbers in a sentence; no
  sentence over about 26 words. Keep the one technical word the story needs and ground it on screen.
- **Do not repeat the same tag more than twice.** Repeated moods sound canned. A tag holds until the next one, so let a
  good tag carry instead of restating it.
- **Do not over-direct.** The words should already carry most of the feeling; a tag nudges a line the text sets up.

`cog-script`, `cog-voice preflight --cog-script` and `cog validate <id> 2` run `cogandcode.core.performance.check`:
errors (no tag on a twist/payoff, fewer tags than one per two narrated beats, stage-direction or hyphenated tags,
over-dense tags) block `script_lock`; warnings (an arc change with no tag, repeated tags, too many reactions, no or too
many capitalised words, breathless or number-heavy sentences) are for the writer to weigh.

## The narrator (fixed)

The channel has one narrator voice, registered once in `config/narrator.json` and used for every episode. Production
makes exactly **one take per episode** with that voice and its settings; there is no audition, voice comparison or test
take in the pipeline, and a failed delivery check never switches the voice. Changing the narrator is the owner's
decision alone, recorded with `cog voice add --role narrator ...`.

Current narrator (chosen 2026-12-19): **Nathan, "A Top Narrator VO PRO"** (`u4HtmbcjVZVpiJLQ2GZn`), `eleven_v4`,
stability 0.3, similarity 0.8. It was picked once, from short excerpt tests made while fixing ep004 (Jason, Nathan and
Michael C. Vincent on the same directed lines); those tests were a one-off channel decision, not a pipeline step.

## Settings (`eleven_v4`)

`eleven_v4` takes only `stability` and `similarity_boost`; `style` and `speed` are not used (the ElevenLabs connector's
`eleven_v4` guide: v4 and v3 have no speed, pace with `[slowly]` and `[pause]`; `cog-voice` drops `--speed` on v4).
Mood comes from tags and punctuation; pause lengths come from the pacing step below.

| Setting | Narration value | Why |
| --- | --- | --- |
| stability | 0.3 (0.3 to 0.5) | Lower gives more variation between phrases. 0.5 and up flattens a story read; ElevenLabs' own preset for expressive character reads is 0.3. In the ep004 excerpt test 0.3 gave the most varied pauses and widest dynamics. |
| similarity_boost | 0.8 | Holds the voice; lower it only if a take has artefacts. |

## Pacing (stage 3, after the take, 0 credits)

Ep004's second take (Nathan) was judged acceptable but rushed: 176 words a minute, about 0.37 s between beats and
0.36 s at sentence ends, with every pause about the same length, while each phrase itself was spoken at a normal
3.9 syllables a second. The rush was in the gaps, not the words. `eleven_v4` gives no reliable way to set gap lengths
(no speed, no `<break>`; ellipses gave about 0.15 to 0.3 s), so the pipeline sets them the way a narration editor does:

`python -m cogandcode.audio.pacing --episode <id>` runs right after the take and before `cog-align`, cues and the mix.
It reads the script to know what follows each word, measures each gap in the take, and inserts the take's own room
tone into the silent part of a gap that is shorter than its target:

| After | Target gap |
| --- | --- |
| the last word of a beat | 0.75 s |
| the last word of a beat that turns into a twist, payoff or loop | 0.90 s |
| a question | 0.50 s |
| a sentence end | 0.45 s |
| an ellipsis inside a line | 0.35 s |
| `[pause N]` | N s |

Gaps are only lengthened, never past 1.25 s, and all additions stay under 12 % of the take. The voice is never
stretched or re-pitched, so phrasing, timbre and pace inside phrases stay ElevenLabs' own. Commas and dashes are left
alone. Every timing file moves with it (`voice_timeline.json`, `words.json`, `captions.srt`, absolute SFX times in
`cues.json`), the untouched files stay as `*.raw.*`, `voice.mp3` stays the ElevenLabs original, and
`voice/pacing_report.json` lists each pause before and after. `cog validate <id> 3` requires the report to match
`voice.wav`. A gap with no silence to open is reported, not forced: that line runs on, so re-direct it in the script.
Global time-stretching is not used: it smears consonants and makes the voice sound more processed.

## Checking the take (stage 3)

`python -m cogandcode.audio.delivery --episode <id>` measures the generated narration and writes
`audio/voice/delivery_report.json`; `cog validate <id> 3` requires it to pass. It reports pitch range and spread,
phrase-to-phrase pitch movement, pauses per minute and their variety, dead air over 1.4 s, phrase-length variety,
breaths at sentence ends, pace and its variation, phrase loudness spread and, with the script, words per minute
(170 at most) and the median pause at beat changes (0.55 s at least) and sentence ends. Take 2 before pacing fails
the pacing measures; after pacing it passes them. A failure means the read is
measurably monotone, breathless, metronomic or flat: re-direct the script (tags, punctuation, fewer words) or the stability, and ask the
owner before a second paid take. The measures cannot hear timbre or acting, so the owner still listens at
`audio_listen`.

## Sources

- ElevenLabs, Text to speech best practices: https://elevenlabs.io/docs/overview/capabilities/text-to-speech/best-practices
- ElevenLabs, Eleven v4: https://elevenlabs.io/v4
- ElevenLabs skills, voice settings reference: https://github.com/elevenlabs/skills/blob/main/text-to-speech/references/voice-settings.md
- ElevenLabs connector model guide for `eleven_v4` (tags hold until the next tag; describe how a line is spoken; v4 and
  v3 have no speed setting, pace with `[slowly]` and `[pause]`)
- ElevenLabs, Pauses: https://elevenlabs.io/docs/product/prompting/pauses (no `<break>` on v4/v3; dashes and ellipses
  "less consistent")
- ElevenLabs, Eleven v4 prompting: https://elevenlabs.io/docs/best-practices/prompting/eleven-v4
- Morphic, Eleven v4 prompt guide: https://morphic.com/resources/how-to/eleven-v4-guide
