# QA report: 2026-12-09-ep001-next-short ("This Ice Won't Shatter")

| Item | Value |
| --- | --- |
| Round | 3 (thumbnail). Round 2 history is kept below. |
| Verdict | **PASS** (0 blocker, 0 major, 13 minor: 10 carried from round 2, 3 new thumbnail) |
| Reviewer | Claude Code, fresh subagent (did not build the episode) |
| Delivery file | `render/final.mp4`, 55.12 s, 1080x1920, 60 fps, **cog-spec PASS (delivery)** |
| Family / variant | illustrated-diorama / arctic night |

## Round 3 (thumbnail)

| Item | Value |
| --- | --- |
| Round | 3 |
| Verdict | **PASS**: 0 blocker, 0 major, 13 minor |
| Scope | The new mandatory thumbnail (`06_animation/thumbnail/`) plus a spot re-check of the round-2 video verdict |
| Reviewer | Claude Code, fresh subagent (built neither the video nor the thumbnail) |
| Delivery file | `render/final.mp4`, unchanged since round 2 (not re-rendered or re-finalized); cog-spec delivery passes in the suite's export_spec rows |

### Automated summary (`cog-qa`, round 3)

| Category | Result | Note |
| --- | --- | --- |
| export_spec | pass | every row, audio_bitrate 349 kbps |
| loudness | pass | −14.0 LUFS, −3.0 dBTP |
| duration | pass | 55.12 s |
| dead_frames | pass | no black or frozen stretches |
| audio_gaps | pass | none |
| caption_sync | pass | max drift 0 ms; picture 55.12 s outlasts the last word (54.78 s) |
| safe_zones | pass (minor warning) | hf check 0 errors. Same top-label warning as round 2 (B02, B07–B10) |
| provenance | pass | no remote URLs; media registered |
| loop_seam | pass | 0.007 |
| **thumbnail** | **pass** (13/13) | format jpeg; aspect 1440x2560 (9:16); resolution 1440; file size 0.20 MiB; headline 5 words, lines 9 and 11 chars; safe_zone lower; plate_from_video 4.9 s (inside 0–55.08); brightness 0.089 (window 0.06–0.80, near the floor); contrast 0.218; colourfulness 37.5; legible_at_shelf_size 0.283 (≥ 0.18); not_repeated: first thumbnail |

Suite verdict: PASS (1 minor finding, the carried safe-zone warning).

### Thumbnail test

Pick: variant **a**, "A WARSHIP / MADE OF **ICE**" (brass accent on ICE), lower band. Plate B02 at 4.9 s, zoom 1.2. `thumbnail.jpg` is byte-identical to `thumbnail_a.jpg`.

| Question | Answer | Note |
| --- | --- | --- |
| Would a viewer tap it? | **Yes** (moderate) | The headline is a real curiosity gap: a warship made of ice is surprising and true. The ice-blue hull is the one hero colour mass on navy. But the image is quiet: a flat side-on ship in a thin band, with about 55% of the card empty dark sky and sea. The headline does most of the selling. |
| Does the headline read at shelf size (180 px)? | **Yes** | In `preview.jpg` the shelf tile reads "A WARSHIP MADE OF ICE" in one glance. The white type has a heavy dark stroke on navy, and the brass ICE pops. The automated legibility check is 0.283. The small "1943" label does not read at shelf size (clutter only). |
| Does it show only what the video shows? | **Yes** | `hf snapshot --at 4.9 --no-end` shows the same frame in the video: the ice carrier with planes on deck, the island, the moon and the "1943" label, with the caption "warship six hundred metres" (captions are hidden on the plate). The headline matches the B02 narration ("Britain designed a warship … made of ice", claims #19 and #28). It claims design, not that the ship sailed, so it stays honest. It is not the title ("This Ice Won't Shatter") or the first caption ("won't shatter?"). Variant b, "THEY TRIED TO SAIL ICE", would overclaim (the ship was never built, SHELVED 1943), so picking a was right. |
| Is the bottom 20% clear? | **Yes** | The headline ends at y≈1850 of 2560. The bottom 20% (y ≥ 2048) is empty dark sea. |
| Are Cog, mascots and logos absent? | **Yes** | No Cog, frog, monocle, mark, wordmark, mascot or logo appears in the thumbnail, either variant, or the plate frame. |

Result: **PASS**. The thumbnail is honest, legible and correctly placed. It is not weak enough for a major finding, but it is not a strong card either. Weaknesses, graded minor (findings 11–13):

- **Composition (11).** The subject does not fill the card. Most of it is empty navy, and luminance 0.089 sits near the 0.06 floor. A zoom of about 1.6–1.8 on the hull would help most.
- **Crop (12).** The bow is clipped at the left edge.
- **Image does not say "ice" (13).** The headline carries the concept, and the "1943" label is illegible at shelf size.
- **Variety.** Both variants share the same plate, so they differ only in headline. The standard allows this, but a second plate (for example the B01 press on the cube, or the B05 crack stalling on a fibre) would have given a real choice.

### Round-2 video verdict re-check (spot check)

`render/final.mp4` and the scenes are unchanged since round 2. Re-run on `hf snapshot` frames at 0.6, 4.9, 14.25, 22.0 and 54.9 s:

| Test re-run | Result | Note |
| --- | --- | --- |
| Hook (0.6 s) | holds | The press is down on the cube and the crack has stalled. "won't shatter?" is on screen, with the caption "This ice won't shatter." |
| Narrative / gear-iris (14.25 s) | holds | The iris is fully closed at the reveal hit, with the caption "So they froze wood pulp into it." |
| Mute / craft (22.0 s) | holds | The crack bends and stalls on the amber fibre, and the caption reads "It hits a fibre, bends, stalls." |
| Loop / craft (54.9 s) | holds | The press is lifting off the intact cube, with "ice that refuses to break." This matches the opening frame for the loop. |
| Craft: no Cog or logo | holds | none in any spot frame |

The fact, audio and phone tests were not re-run, because the script, mix and render are unchanged. The automated suite re-confirms loudness, sync, export spec and safe zones as in round 2. The round-2 PASS verdict holds.

### Findings (round 3)

| # | Severity | Category | Beat / time | Description | Owner |
| --- | --- | --- | --- | --- | --- |
| 1 | minor | audio | B09 46.74–47.30 s | Carried: the riser crests on "than plain". Trim it 4–6 dB over its last 0.6 s. | 5 |
| 2 | minor | audio | B03 13.24–13.40 s | Carried: the burst onset is +2 to +3 dB under "sh-". Delay it 0.1 s or trim it 3 dB. | 5 |
| 3 | minor | audio | B09 47.38–47.80 s | Carried: "ice." is about 12 dB softer than "plain". An S018 regen is optional. | 5 |
| 4 | minor | audio | B04 15.96–16.16 s | Carried: "it." is very soft. Optional clip gain. | 5 |
| 5 | minor | audio | B08 37.60–37.80 s | Carried: scan_sweep sits over "-ty-". Trim it about 6 dB. | 5 |
| 6 | minor | caption_sync | B07, B08, B10 | Carried: line-final word times lag by 0.1–0.4 s, and the S007 segment end precedes its last word. | 5 |
| 7 | minor | craft | B07, B08 | Carried: caption orphans from the 18-char rule. | 6 (brand kit) |
| 8 | minor | craft | B05 23.1–23.4 s | Carried: the "crack: blocked" fade tail overlaps the cube top. | 6 |
| 9 | minor | export_spec | whole file | Carried: AAC 349 kbps has only 9 kbps of margin. | Conductor / tooling |
| 10 | minor | safe_zones | B02, B07–B10 top labels | Carried (auto): outside the strict platform heuristic, but inside the channel's strip. Recommend wontfix. | 6 |
| 11 | minor | thumbnail | plate 4.9 s | The ship fills only about 20% of the height, with a mostly empty dark card (luminance 0.089). Zoom about 1.6–1.8 or lift the values. | 6 |
| 12 | minor | thumbnail | plate 4.9 s | The bow is clipped at the left edge. Shift focus right by 40–60 px or recentre. | 6 |
| 13 | minor | thumbnail | plate 4.9 s | The image alone does not read as "ice", and "1943" is illegible at shelf size. Show the ice texture, and drop or enlarge the label. | 6 |

### Fixes asked for (round 3)

None required: there are no blocker or major findings. Findings 11–13 are optional stage-6 polish for the thumbnail. Findings 1–10 are unchanged from round 2 and are still open for the owner to accept (`wontfix`) or schedule. In the database, round 2's rows are closed as re-checked, and round 3 now carries these findings.

### Round 3 addendum: revised thumbnail

Re-graded by a fresh subagent (built neither the video nor the thumbnail). No database writes. Spec now: variant **a** at 4.9 s, zoom 1.1, focus [515, 720], `#b02 { filter: brightness(1.35) saturate(1.15) }`; variant **b** moved to 22.0 s, "ICE THAT / WON'T **SHATTER**". The pick is still a, and `thumbnail.jpg` is byte-identical to `thumbnail_a.jpg`. `cog-thumb check` passes 13/13: brightness 0.114, contrast 0.271, colourfulness 42.5, legible_at_shelf_size 0.282.

**Plate vs video.** `hf snapshot --at 4.9 --no-end` shows the same B02 frame: the carrier with nine planes, the island and mast, the moon, the stars and "1943". The thumbnail adds no object. The filter only grades it. The hull goes from steel-blue to bright aqua, the moon from cream to white, and "1943" from brass to lemon yellow. A brightness and saturation lift on a frame the viewer will see at 4.9 s is still honest. It changes how the frame looks, not what it shows or claims.

| Question | Answer | Note |
| --- | --- | --- |
| Would a viewer tap it? | **Yes** (moderate, a little stronger than before) | The aqua hull now glows as the one hero mass, and the headline is a true curiosity gap. The card is still mostly empty navy. |
| Does the headline read at 180 px? | **Yes** | In the `preview.jpg` shelf tile, "A WARSHIP MADE OF ICE" reads in one glance, with brass ICE (automated 0.282). |
| Does it show only what the video shows? | **Yes** | See "Plate vs video" above. The headline matches the B02 narration. |
| Is the bottom 20% clear? | **Yes** | The headline ends at y≈1860. Below y = 2048 is empty sea. |
| Are Cog, mascots and logos absent? | **Yes** | None in a, b or the plate. |

Variant b (the crack stalling on a fibre among ice shards) is honest, but at shelf size it reads as an abstract pattern. **a** is still the right pick. Now that b uses a different plate, the variety note above is resolved.

**Round-3 findings**

| # | Status | Note |
| --- | --- | --- |
| 11: subject small on a very dark card | **Improved, not fixed** | Brightness went from 0.089 to 0.114 and the hull now pops. But the ship is still only about 18% of the card height (mast to keel y≈722–1192 of 2560), because zoom went down from 1.2 to 1.1. About 45% of the card is still empty navy. |
| 12: bow clipped at the left edge | **Fixed** | The bow tip sits at x≈70, fully in frame. The stern sits at x≈1360. |
| 13: no sense of "ice"; "1943" is clutter | **Improved (ice); not fixed (1943)** | The bright aqua hull with glassy streaks now reads as ice. "1943" is still there and still does not read at shelf size. |

**New finding**

| # | Severity | Category | Description | Owner |
| --- | --- | --- | --- | --- |
| 14 | minor | thumbnail | The `#b02` filter also turns "1943" from brand brass to off-palette lemon yellow, so it competes with the brass accent on ICE. Hide or exclude the label from the filter (a thumbnail-only CSS rule; it is not video content the card promises). | 6 |

Result: **acceptable to publish: yes.** There are no blocker or major findings. Findings 11, 13 (the 1943 part) and 14 are optional minor polish.

---

# Round 2 (history)

## Delivery encode

- `hf render 06_animation/scenes --quality delivery --fps 60` → `render/picture.mp4` (53.7 MB, 55.1 s, rendered in 7 min 51 s, exit 0).
- `cog-finalize --episode 2026-12-09-ep001-next-short` → **PASS** (55.117 s).
- `cog-spec render/final.mp4` (delivery) → **PASS**. Video 12.5 Mbps, AAC-LC stereo 48 kHz at **349 kbps** (round 1: 330), −14.0 LUFS, −3.0 dBTP.

## Round-1 findings re-checked

| R1 # | Issue | Round-2 result |
| --- | --- | --- |
| 1 blocker | AAC 330 kbps | **Resolved.** 349 kbps, so cog-spec passes. The margin is thin (9 kbps over the 340 floor), so it is logged as minor. |
| 2 major | "shatters." masked (B03) | **Resolved.** The burst is 9 dB lower (glass_tink −14, thud −17), and the shards bloom at 13.92 and 14.09 s, after the word. Word-level speech-band SNR is +5 dB (vowel +7 to +12 dB), up from −4 to −8.5 dB. The burst onset still sits only +2 to +3 dB under "sh-" (minor). |
| 3 major | "ice." masked (B09) | **Resolved.** The riser ends at 47.29 and the confirm_beep is at 47.81, so 47.30–47.80 is free of SFX. "ice." sits about +10 dB over the bed. The riser now crests on "than plain" (speech band −1 to +5 dB, consonant band +6 to +21 dB): minor. "ice." is still about 12 dB softer than "plain" (minor). |
| 4 minor | liquid_rush under "into it." | SFX resolved (now 9–16 dB under the voice). "it." itself is very soft and level with the bed (minor). |
| 5 minor | S007 "it." timing | The word is fixed (15.96–16.16) and timeline.js is refreshed. The S007 segment end (16.06) still precedes its last word end (16.16), and other line-final words lag (minor). |
| 6 minor | gear-iris too short | **Resolved.** It closes 13.80–14.25 over the flying shards, holds closed to 14.45, and opens onto the vat by 15.05. |
| 7 minor | B05 label overlap | Mostly resolved. The label fades from about 23.1 s, but the last 0.2 s of the fade still touches the cube top (minor). |
| 8 minor | B07 caption paging | Not changed (shared caption rule). A second orphan exists in B08 ("it: nano…"). Minor. |
| 9 minor | top labels y≈206–250 | Not changed. Minor, recommend wontfix. |

## Automated summary (`cog-qa`)

| Category | Result | Note |
| --- | --- | --- |
| export_spec | pass | every row passes, including audio_bitrate 349 |
| loudness | pass | −14.0 LUFS, true peak −3.0 dBTP |
| duration | pass | 55.12 s (target 54 s, within 10%) |
| dead_frames | pass | no black stretch ≥ 0.2 s (the iris black is under 0.2 s and the captions stay up); no frozen picture |
| audio_gaps | pass | none |
| caption_sync | pass | max drift 0 ms (data); picture 55.12 s outlasts the last word (54.78 s) |
| safe_zones | pass (minor warning) | hf check 0 errors. Top labels in B02, B07–B10 are flagged by the stricter platform heuristic (minor) |
| provenance | pass | no remote URLs; media registered |
| loop_seam | pass | mean difference 0.007 |

Suite verdict: PASS (1 minor finding).

## Reviewer tests

| Test | Result | Note |
| --- | --- | --- |
| Hook | PASS | The press slams on frame 0 and a crack shoots in and stalls, with "won't shatter?" on screen. The first line runs 0.15–1.74 s. No logo or intro. |
| Mute | PASS | With the sound off, the captions and visuals tell the story: the 600 m ruler, "brittle" and the burst, "14% wood pulp" with fibres freezing in, the crack stalling on a fibre ("crack: blocked"), the dent, "= concrete, kilo for kilo", the sag and SHELVED 1943, the 2026 cellulose web with protein clasps, and the meter at 10×. The twist is visible. Minor: caption orphans in B07 and B08. |
| Narrative | PASS | Hook B01, stakes B02, obstacle B03, twist B04, payoff B05–B06, second obstacle B07, second twist B08, payoff B09, loop B10. The gear-iris now runs 13.80–15.05: it closes over the flying shards, is fully closed at the 14.25 reveal hit, and opens on the fibre vat. The loop pushes through the dome door to the opening press and cube (seam 0.007). |
| Fact | PASS | Every factual line maps to a sourced claim: 600 m (#19); brittle, one crack shatters (#18); 14% wood pulp (#20); crack hits a fibre and stalls (#22, #31); dents, doesn't shatter (#21); bullets, weight for weight as good as concrete (#24); sags above −15 °C (#27); never built, SHELVED 1943 (#28); 2026 Jerusalem, nano-cellulose plus protein glue (#29); 10× plain ice, close to concrete, in the lab (#30, #32); Arctic buildings (#32). Nothing on screen contradicts a claim. The script is unchanged since round 1. |
| Craft | PASS (minor notes) | It follows the illustrated-diorama rules: one hero mass per shot, amber for heat and load, flat fills, glow only on the moon and dome lamp, no glass cards or HUD frames, no decorative particles. The shards are story debris. Objects act (press anticipation and settle, crack accelerate and stall, scale damping, deck sag). Labels are 34 px or larger. **No Cog, frog, monocle, mark, wordmark, mascot or logo appears in any frame** (checked on a 1 fps contact sheet of the whole file and frame by frame across the iris and the loop). Minor: B05 label fade tail, caption orphans. |
| Audio | PASS | Ducking 8.41 dB (≥ 8). The reveal hit lands at 14.25 s while the iris is closed. The Cog motif plays in the last 0.5 s. `stand_in_voice` is false. SFX are now panned ±0.5–0.65 with the voice centred. Per-word speech-band SNR, measured from the stems: no key word is masked any more. "shatters." is +5 dB and "ice." (B09) is free of SFX. Residual minor notes: the riser crests on "than plain"; the scan_sweep sits on "twen-ty"; "it." in B04 and "ice." in B09 are soft takes. |
| Phone | PASS | The whole Short was viewed at 390 px wide. The captions (2 lines, centred at y≈1100–1400) read in one glance. The key action stays in the centre band, clear of the bottom and right UI strips. The top labels sit in the 200–250 px band, readable but near the platform's top UI (minor, as in round 1). |

## Findings

| # | Severity | Category | Beat / time | Description | Owner |
| --- | --- | --- | --- | --- | --- |
| 1 | minor | audio | B09 46.74–47.30 s | The shortened riser now crests on "than plain" (speech band −1 to +5 dB; consonants clear). Trim it 4–6 dB over its last 0.6 s. | 5 |
| 2 | minor | audio | B03 13.24–13.40 s | "shatters." is intelligible now, but the burst onset is only +2 to +3 dB under "sh-". Delay the burst about 0.1 s or trim it 3 dB. | 5 |
| 3 | minor | audio | B09 47.38–47.80 s | "ice." is clear of SFX but about 12 dB softer than "plain". A corrective S018 regen is optional. | 5 |
| 4 | minor | audio | B04 15.96–16.16 s | "it." is very soft and level with the ducked bed. Optional clip gain. | 5 |
| 5 | minor | audio | B08 37.60–37.80 s | scan_sweep sits 6–10 dB over "-ty-" in "twenty-six". Trim it about 6 dB. | 5 |
| 6 | minor | caption_sync | B07 34.2 s, B08 40.4 s, B10 54.3 s | Word times for "degrees.", "it:" and "break." lag the audio by 0.1–0.4 s; the S007 segment end precedes its last word. Re-align and re-run cog-scenes data. | 5 |
| 7 | minor | craft | B07 33.4–34.8 s, B08 40.5–41.2 s | Caption orphans "fifteen degrees." and "it: nano / cellulose, plus a" from the 18-char rule. Break at punctuation. | 6 (brand kit) |
| 8 | minor | craft | B05 23.1–23.4 s | The "crack: blocked" fade tail still overlaps the cube top for about 0.2 s. Start the fade 0.2 s earlier. | 6 |
| 9 | minor | export_spec | whole file | AAC 349 kbps passes, but with only 9 kbps of margin. Consider a finalize or tooling hardening. | Conductor / tooling |
| 10 | minor | safe_zones | B02, B07–B10 top labels | Outside the stricter platform heuristic at y≈206–250, but inside the channel's 200 px strip. Recommend wontfix. | 6 |

## Fixes asked for

None required: there are no blocker or major findings. All ten minor findings are polish the owner may accept (`wontfix`) or schedule:

- **Stage 5 (audio producer):** findings 1–6 (riser and scan_sweep trims, soft-word gains, word re-alignment).
- **Stage 6 (animator and brand kit):** findings 7, 8 and 10.
- **Conductor / tooling:** finding 9 (AAC bitrate margin).
