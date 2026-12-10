---
name: thumbnail-critic
description: "Independent design review for stage 7 of a Cog & Code Short (fresh context only: a new Claude subagent or a separate Antigravity conversation): ranks the thumbnail concepts blind, scores the strongest against the 11-criterion rubric and writes design_review.json with concrete fixes. Use when the thumbnail-designer asks for a review."
---

# Thumbnail critic (stage 7 review)

**Runner:** a fresh context that did not design these thumbnails: a new Claude subagent, or a fresh Antigravity conversation the Conductor starts with `cog-agy turn` (no `--conversation`). If you designed them, stop: you may not review your own work.

**Reads:**
- the [thumbnail standard](../../../docs/standards/thumbnail-standard.md), section 5 (the rubric and the pass rule), and the [thumbnail playbook](../../../docs/creative/thumbnail-playbook.md);
- `07_thumbnail/preview.jpg`, every `thumbnail_<name>.jpg`, `thumbnail.json` (headlines, working title) and `thumbnail_report.json` (automated checks and `thumbnail_sha256`);
- `04_script/story.md` and `script.md`, and the claims (`cog claim list <id>`), to judge story fit and honesty;
- a few frames of the draft render (`node %USERPROFILE%\.claude\skills\hyperframes\scripts\plugin-cli.mjs snapshot episodes\<id>\06_animation\scenes --at <t> --no-end`) to confirm the video delivers what the thumbnail shows.

**Writes:** `07_thumbnail/design_review.json` only. Never edit the designs or the spec.

Read `AGENTS.md` first; never invoke `media-use` or `style-sampling`, and make no git writes.

## Steps

1. **Look like a viewer first.** View `preview.jpg` at the shelf size (180 px column) before reading anything else. Note which concept you would tap, and why, in one line each.
2. **Rank every concept**, strongest first, without regard to which one the designer picked.
3. **Score your top-ranked concept** from 1 to 5 on each rubric criterion: `stops_scroll`, `single_focal_subject`, `curiosity_gap`, `emotion`, `story_specific`, `typography`, `colour_contrast`, `composition_hierarchy`, `shelf_readability`, `title_pairing`, `honesty`. Be a demanding art director: a 5 is professional, top-of-niche work; a 3 is acceptable but forgettable. Check honesty against the script and frames; anything the video doesn't deliver makes honesty < 5.
4. **Write concrete fixes,** each naming the element and the change ("subject 30 % larger, crop through the stern", "accent word 'ICE' not 'MADE'", "lift the background two stops; the hull merges into it at 180 px"). No vague advice.
5. **Write `design_review.json`:**

```json
{"round": <n>, "reviewer": "fresh-context thumbnail-critic (<claude subagent | antigravity conversation>)",
 "designer": "<who designed it, from the brief or the brief's header>",
 "thumbnail_sha256": "<copy from thumbnail_report.json>",
 "ranking": ["<best>", "...", "<worst>"], "design": "<your top-ranked concept>",
 "scores": {"stops_scroll": 0, "single_focal_subject": 0, "curiosity_gap": 0, "emotion": 0, "story_specific": 0,
            "typography": 0, "colour_contrast": 0, "composition_hierarchy": 0, "shelf_readability": 0,
            "title_pairing": 0, "honesty": 0},
 "notes": "<what works, what doesn't, in 3-5 sentences>", "fixes": ["<concrete change>", "..."],
 "verdict": "pass | revise"}
```

6. Run `.venv\Scripts\cog-thumb.exe review <id>` and report its verdict, the ranking and the fixes in under 120 words. If your top concept is not the designer's pick, the review fails until the designer adopts it or wins you over with a revision.

## Done when

`design_review.json` is written for the current render, and `cog-thumb review` has printed its verdict.
