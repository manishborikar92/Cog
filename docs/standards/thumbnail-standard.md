# Thumbnail standard (stage 7)

**Status:** binding. Thumbnail design is its own mandatory production stage, **stage 7**, between animation (6) and QA (8). It is never merged into animation or video rendering, and it is never a frame extracted from the video.
**Applied by:** the [thumbnail-designer skill](../../.agents/skills/thumbnail-designer/SKILL.md) (Claude Code **or Antigravity**), the [thumbnail-critic skill](../../.agents/skills/thumbnail-critic/SKILL.md) (independent review), and `cog-thumb` (`src/cogandcode/cli/thumb.py`).
**Knowledge base:** [thumbnail playbook](../creative/thumbnail-playbook.md) (researched principles, concept patterns, our own data).
**Related:** [QA standard](qa-standard.md) · [metadata standard](metadata.md) · [brand core](../creative/brand-core.md)

## 1. What stage 7 delivers

A professionally designed, story-specific, click-worthy 9:16 thumbnail that has passed automated checks **and** an independent design review, before QA and publishing.

| | |
| --- | --- |
| Folder | `07_thumbnail/` |
| Inputs | `04_script/direction.md` (the episode's look), `story.md`, `script.md`, `storyboard.json`, the research dossier's claims; when they exist, the scene kit and the episode's drawing code (`06_animation/scenes/kit`, `ep/`) and the rendered draft (to know what the video shows). The stage may start right after `script_lock`, beside audio and animation; `cog-thumb check` then defers `not_a_frame` until a render exists, and QA refuses a deferred check. |
| Outputs | `brief.md`, `concepts.md`, `designs/<a,b,c…>/index.html`, `thumbnail.json`, `thumbnail_<name>.jpg`, `thumbnail.jpg` (the pick), `thumbnail_report.json`, `preview.jpg`, `design_review.json`; the `thumbnail` asset in the database |
| Runner | Claude Code or Antigravity (`cog-agy run <id> 7`). The reviewer always runs in a **fresh context**: a new Claude subagent, or a separate Antigravity conversation. |
| Gate after it | none of its own: its approval criteria (section 5) are enforced by the stage contract. The owner sees the thumbnail in the `final_approval` packet. |
| Media rule | Zero-AI. Every pixel is drawn in code (HTML/CSS/SVG/canvas in a static HyperFrames composition), reusing the brand kit and the episode's own drawn assets when useful. No generated, stock, traced or remote images. No mascot, mark or logo. |

## 2. The design process

1. **Brief** (`brief.md`): audience, promise, emotion, curiosity gap, subject, title pairing (with a working title), honesty. Written from the story, not from a template.
2. **Research when needed:** read the playbook; for an unfamiliar subject or era, study how strong references handle it (visual language of the period, how the object is usually shown) and note the *abstracted* lessons in the brief. Never copy a specific thumbnail.
3. **Concepts** (`concepts.md`): **at least three genuinely different ideas** (different subject, framing or emotional angle), each with its subject and scale, emotion, headline and accent, palette and lighting, the three-read hierarchy, and why it opens the gap. Use the playbook's concept patterns as lenses.
4. **Design** each concept as its own composition in `designs/<name>/index.html` (scaffolded by `cog-thumb init`), composed for the click at 1080×1920: the subject marked `data-thumb="subject"`, the headline marked `data-thumb="headline"`.
5. **Render and self-check:** `cog-thumb build` (renders each design, plus subject and headline masks) and `cog-thumb check`. Look at every concept at full size, at 360 px and at 180 px. Fix and rebuild until the checks pass.
6. **Independent review:** a fresh-context reviewer (thumbnail-critic skill) ranks the concepts blind and scores the strongest against the rubric, writing `design_review.json`.
7. **Refine:** apply the reviewer's fixes, rebuild and check, and review again. At most **3 review rounds**; still failing after that, the stage stops and reports to the owner.
8. **Register:** `cog asset add … --kind thumbnail --origin code`, then `cog stage finish <id> 7`.

## 3. Design rules

1. **One dominant subject** whose box covers ≥ 18 % of the frame (in practice much more), clearly separated from its ground.
2. **A curiosity gap:** the thumbnail shows the question; the video answers it.
3. **Headline:** 1–5 words, at most 2 lines of 14 characters, heavy display type with a stroke or plate, one accent word. It **complements** the title and never repeats it (the stage 9 contract refuses a title that contains the headline).
4. **Story-specific:** it could not belong to another episode. Generic layouts and stock compositions fail review.
5. **Honest:** everything depicted happens or is shown in the video, and the claim matches the sourced script. Dramatised but true (a crack frozen mid-split, a scale comparison) is allowed; a promise the video doesn't keep is not.
6. **Designed, not extracted:** the composition differs from every video frame (correlation < 0.80, measured).
7. **Phone-first:** reads at 180 px wide and as shapes when blurred; text in y 6–80 %; nothing important in the bottom 20 % or the bottom-right corner.
8. **Variety:** three distinct concepts per episode, and the pick must not look like an earlier episode's thumbnail.

## 4. Format and automated checks

| Property | Value |
| --- | --- |
| Aspect | **9:16**. YouTube centre-crops Shorts thumbnails to 9:16 (up to 2160×3840). |
| Size | 1440×2560 delivered (1080–2160 px wide accepted) |
| File | JPEG (PNG accepted), **≤ 2 MiB**. The API allows 50 MiB (2 MiB for the Movies category); 2 MiB keeps every case valid. |

`cog-thumb check` (also re-run inside `cog-qa` at stage 8):

| Check | Severity | Rule |
| --- | --- | --- |
| `format`, `aspect_9x16` | blocker | JPEG or PNG, 9:16 |
| `concepts` | blocker | ≥ 3 designs, all rendered |
| `designed_not_scaffold` | blocker | every design replaces the scaffold |
| `not_a_frame` | blocker | correlation with every video frame (2 fps) < 0.80, text area excluded |
| `resolution`, `file_size` | major | 1080–2160 px wide, ≤ 2 MiB |
| `concepts_distinct` | major | ≥ 12 bits dHash between any two concepts |
| `headline_words`, `headline_lines` | major | 1–5 words; ≤ 2 lines of ≤ 14 characters |
| `headline_marked`, `text_safe_zone` | major | a measured headline inside y 6–80 % |
| `legible_at_shelf_size` | major | headline luminance std ≥ 0.18 at 180 px wide |
| `subject_marked`, `subject_dominant` | major | a measured subject box ≥ 18 % of the frame |
| `subject_stands_out` | major | subject vs surround separation ≥ 0.06 |
| `brightness`, `contrast` | major | mean luminance 0.06–0.80; luminance std ≥ 0.12 |
| `squint_read` | major | luminance std ≥ 0.12 at 27×48 px |
| `colourfulness` | minor | ≥ 25 (Hasler–Süsstrunk) |
| `not_repeated` | minor | ≥ 10 bits dHash, and < 90 % colour-histogram overlap, from every earlier episode's thumbnail |

## 5. Approval criteria (independent design review)

The reviewer (fresh context, not the designer) looks at `preview.jpg` and every render, ranks all concepts, then scores the top one from 1 to 5 on each criterion:

| Criterion | What a 5 looks like |
| --- | --- |
| `stops_scroll` | You would stop on it in a busy feed. |
| `single_focal_subject` | The eye lands on one thing instantly. |
| `curiosity_gap` | It plants a specific question only the video answers. |
| `emotion` | One clear feeling, pushed hard. |
| `story_specific` | It could only be this episode. |
| `typography` | Few, strong words; readable; one accent; integrated with the image. |
| `colour_contrast` | Two or three masses; the subject pops; bright enough for a feed. |
| `composition_hierarchy` | Subject, then headline, then one supporting cue; nothing else. |
| `shelf_readability` | Works at 180 px and when blurred. |
| `title_pairing` | Adds to the working title; never repeats it. |
| `honesty` | The video delivers everything it shows and implies. |

`design_review.json` passes (computed by `cog-thumb review`; the stage 7 contract enforces it) when **all** hold:

- every score ≥ 3, and the mean ≥ 4.0;
- `stops_scroll`, `curiosity_gap`, `story_specific` and `shelf_readability` ≥ 4;
- `honesty` = 5;
- the ranking orders every concept and puts the pick first;
- the reviewer is not the designer, and `thumbnail_sha256` matches the current `thumbnail.jpg` (a stale review fails).

```json
{"round": 1, "reviewer": "fresh-subagent (thumbnail-critic)", "designer": "claude stage-7 session",
 "thumbnail_sha256": "<from thumbnail_report.json>", "ranking": ["b", "a", "c"], "design": "b",
 "scores": {"stops_scroll": 4, "single_focal_subject": 5, "curiosity_gap": 4, "emotion": 4, "story_specific": 5,
            "typography": 4, "colour_contrast": 4, "composition_hierarchy": 4, "shelf_readability": 4,
            "title_pairing": 4, "honesty": 5},
 "notes": "…", "fixes": ["…"], "verdict": "pass"}
```

## 6. Later stages

- **QA (stage 8)** re-runs the automated checks inside `cog-qa` and the reviewer confirms the thumbnail still matches the final video. A mismatch is a **major** finding owned by stage 7.
- **Publish (stage 9)**: `metadata.json` names `"thumbnail": "07_thumbnail/thumbnail.jpg"`; the approval packet shows it next to the title. `cog-publish upload` applies it with `thumbnails.set` **after** the video is uploaded, verified and registered, waiting for processing (up to 15 min), and writes `09_publish/thumbnail_receipt.json`. If applying it fails, the upload is **not** repeated: the receipt holds the single retry command and the owner is told.
- **Retro (stage 10)** records the thumbnail's pattern and CTR in the playbook's section 7.
