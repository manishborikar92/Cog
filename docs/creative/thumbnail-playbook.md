# Thumbnail playbook

**Status:** the researched design knowledge behind stage 7. The [thumbnail standard](../standards/thumbnail-standard.md) makes it binding; the [thumbnail-designer](../../.agents/skills/thumbnail-designer/SKILL.md) and [thumbnail-critic](../../.agents/skills/thumbnail-critic/SKILL.md) skills apply it.
**Maintained by:** the pipeline itself. The 48 h retro adds what our own click-through data teaches (section 7), and the designer may refresh section 6 with new research when a story needs it.

## 1. What a thumbnail is for

Viewers usually see the thumbnail and the title first, and choose from those alone ([YouTube Help: thumbnail and title tips](https://support.google.com/youtube/answer/12340300)). A thumbnail is not a summary of the video: it is an **advertisement for one question**. Its job is to make a specific viewer feel *"wait, what?"* in about a second, at the size of a phone shelf card, and to promise only what the video really delivers.

Evidence quality, stated honestly: most published guidance comes from creators and tool vendors, not controlled studies. The principles below are the ones that recur across independent sources and match basic visual-perception practice; our own retro data (section 7) outranks all of them.

## 2. The six principles

1. **One dominant subject.** A single large image with a clear focal point beats a collage of several ([vidIQ, 10 thumbnail tips](https://vidiq.com/blog/post/10-reasons-custom-thumbnails-work/); [Snappa](https://snappa.com/blog/youtube-thumbnail-best-practices/)). The subject fills the card (our rule: its box covers ≥ 18 % of the frame, usually far more). Ask: *what is the one thing the eye lands on?*
2. **A curiosity gap, not an answer.** The click is driven by the gap between what the viewer knows and what they want to know ([Aprilynne Alter, via StarNow](https://www.starnow.com/magazine/article/how-to-make-an-effective-youtube-thumbnail-80388/)). Show the *question* (the impossible object, the moment before it fails, the absurd scale); keep the answer for the video.
3. **Thumbnail and title work together and never repeat.** Use 3–5 words that add to the title rather than restate it ([StarNow](https://www.starnow.com/magazine/article/how-to-make-an-effective-youtube-thumbnail-80388/); [Descript](https://www.descript.com/blog/article/5-tips-for-creating-a-click-worthy-youtube-thumbnail); [Streamlabs](https://streamlabs.com/content-hub/post/how-to-make-clickworthy-thumbnails-and-titles); [Thomas Frank](https://thomasjfrank.com/creator/youtube-thumbnail-design-the-ultimate-guide/)). The title carries the searchable words; the thumbnail carries the emotion.
4. **Contrast that survives a phone.** Contrasting colours and values make the subject and text noticeable at small sizes ([Snappa](https://snappa.com/blog/youtube-thumbnail-best-practices/)). Design for the small mobile card first ([vidIQ design tips](https://vidiq.com/blog/post/youtube-thumbnail-design-tips/); [Descript](https://www.descript.com/blog/article/5-tips-for-creating-a-click-worthy-youtube-thumbnail)). Our tests: readable at 180 px wide, and the composition still reads as shapes when blurred to 27×48 px (the squint test).
5. **Emotion is the hook.** Pick one feeling and push it: awe at scale, dread before a failure, disbelief at an impossible object, delight at a clever trick. Faces and expressive characters carry emotion fastest; in our style they are code-drawn people (the narrator is never seen).
6. **Clear the overlays.** Shelves put the view count and title over the bottom of a Shorts card, and players put the duration in a bottom corner ([Hello Thematic](https://hellothematic.com/youtube-thumbnails-playbook/)). Keep text in y 6–80 % and the subject's key detail out of the bottom 20 %.

## 3. Composition

- **Hierarchy in three reads:** 1st the subject (largest, highest contrast), 2nd the headline (one accent word), 3rd a supporting cue (a scale reference, a crack, an arrow of motion). Nothing else.
- **Scale and depth:** crop in tighter than feels comfortable; let the subject break the frame edge; use a foreground/background separation (rim light, glow, shadow, a darker vignette behind the subject).
- **Simplify the background:** a gradient, a simple environment silhouette or one texture. A busy background competes with the subject at 180 px.
- **Directional energy:** diagonals and tilted horizons read as action; a centred, level subject reads as calm or monumental. Choose for the emotion.
- **Lighting is design:** one motivated key light, a rim to separate the subject, a hot spot where the eye should land.

## 4. Typography

- 1–5 words, at most 2 lines of 14 characters; heavy display weight (Space Grotesk 700, the brand display face) in capitals or tight title case.
- One accent word in a hero colour (brass `#fbbf24` by default) carries the twist.
- A dark stroke or a soft dark plate behind the type keeps it readable over any picture; never thin type over detail.
- Type is part of the composition: place it where the subject is not, and keep it out of the bottom 20 %.
- The headline is never the title and never a full sentence. Good forms: a contradiction ("ICE THAT WON'T BREAK"), a stake ("IT WAS MEANT TO SINK U-BOATS"), a number with a jolt ("600 METRES OF ICE"), an open question ("WHY DIDN'T IT MELT?").

## 5. Colour

- Two or three colour masses, not ten: a dominant field, a subject colour that contrasts with it, and one accent.
- Complementary pairs pop on a feed (warm subject on cool ground, or the reverse). Our navy ground plus brass or cyan accents works when the subject is bright enough.
- Brightness: avoid mostly black cards (the feed around it is bright); our automated floor is mean luminance 0.06, and in practice aim higher.
- Saturate the subject, desaturate the background.

## 6. Concept patterns (starting points, never templates)

Every episode starts from its own story (the brief), then tries these lenses to find three genuinely different concepts:

| Pattern | The question it plants | Example |
| --- | --- | --- |
| **Impossible object** | "That can't exist." | A battleship hull that is glassy, glowing ice |
| **Moment before** | "What happens next?" | A crack racing towards the bow, frozen mid-split |
| **Absurd scale** | "How big?" | A tiny sailor beside a 600 m ice wall |
| **Before / after split** | "What changed?" | Shattered plain ice vs the same blow denting pykrete |
| **X-ray / cutaway** | "What's inside?" | The hull cut open to show the wood-pulp fibres |
| **The number** | "Is that real?" | "14%" as a giant figure beside the ice block |
| **Human reaction** | "Why is he reacting like that?" | A code-drawn admiral staring at a block that won't break |
| **Odd one out** | "Why is that one different?" | A row of ice blocks; one, with fibres, untouched |

Each pattern only works when it carries *this* story's specific twist. A thumbnail that could belong to another episode fails `story_specific`.

## 7. What our own data teaches (retro-maintained)

At each 48 h and 7 d retro, record the thumbnail's concept pattern, emotion, headline form and click-through rate (Home and Suggested in the first 24 h, per [YouTube Help](https://support.google.com/youtube/answer/12340300)), then add a line here when a pattern clearly wins or loses. When YouTube's Test & Compare is available for Shorts on this channel, use it to compare the top two concepts.

| Episode | Pattern | Emotion | Headline form | CTR (24 h) | Lesson |
| --- | --- | --- | --- | --- | --- |
| ep001 | frame-based v1 (pre-stage-7) | — | statement | pending | the baseline before designed thumbnails |
