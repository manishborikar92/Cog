# QA report: 2026-12-10-ep002-next-short, stage 8

**Round:** 2 · **Verdict: PASS** (0 blocker, 0 major, 2 minor) · **Reviewer:** a new fresh Claude subagent (qa-reviewer skill); neither the builder nor the round 1 reviewer.

## Round 1 findings re-checked

| R1 # | Severity | Re-check this round | Status |
| --- | --- | --- | --- |
| 1 | blocker (duration) | The episode target is now 57 s. `cog-finalize` re-run on the existing picture: **PASS**, final.mp4 57.017 s; `cog-spec` delivery with `--target 57`: every row ok, duration vs target 57.02 within 57.0 s ±10%. | fixed |
| 2 | major (thumbnail) | `design_review.json` (round 2, fresh critic) scores sha256 `442fd2e9…`, which equals the current `thumbnail.jpg`; `cog-thumb review` = **PASS** (mean 4.55). | fixed |
| 3 | minor (tooling) | Unchanged: `_need_thumbnail_stage` still calls `review_verdict` without the thumbnail sha. Reported to the owner; left open (minor, owner's call). | open |

## Delivery file (step 2)

- No scene file under `06_animation/scenes/` changed after `frame_review.json` (round 3, pass, 01:52) or after `render/picture.mp4` (02:36); only HyperFrames' own `.hyperframes/` cache and state files are newer. `mix.wav` (22:00) and `voice_timeline.json` predate both. The round 1 picture is therefore the current picture, so it was not re-rendered; `cog-finalize` was re-run against the new target.
- `render/final.mp4`: 1080×1920, H.264 High yuv420p, BT.709 tv, 60 fps CFR, GOP ≤ 30, 2 B-frames, faststart, no edit list, AAC-LC stereo 48 kHz 373 kbps, 12.52 Mbps, −13.9 LUFS, −2.7 dBTP, 57.02 s. **cog-spec delivery: PASS.**

## Blind hook test (written before opening the script or direction)

Would I swipe at 1 s? No, narrowly: frame 1 already shows a glowing "1" in mid-leap over a flashing red H|L boundary, with sparks, a dashed trajectory and a target reticle, and the caption is half a sentence ("A single bit crossing this line…"), so I want to see what the crossing breaks. Weak spot: nothing by 1 s says the stakes are a game (no maze or ghost), so the hook runs on curiosity about an abstract register row alone. PASS (minor note).

## Automated summary (`cog-qa`: PASS, 1 minor)

| Category | Result |
| --- | --- |
| export_spec, loudness, duration | pass (57.02 s vs 57.0 s ±10%) |
| dead_frames, audio_gaps | pass (no black, no freeze, no silence gap) |
| caption_sync | pass (max drift 0 ms; picture 57.02 s, last word 56.75 s) |
| safe_zones | hyperframes check 0 errors; **safe_area_warnings: 5 platform-edge warnings (minor)** |
| provenance | pass (no remote URLs; 1 media file, registered) |
| loop_seam | pass (0.048 ≤ 0.12) |
| thumbnail | pass (all 21 checks) |
| audio word_masking | pass (15 words under SFX, none masked or crowded) |

**Engagement metrics:**

| Check | Value | Bar | Result |
| --- | --- | --- | --- |
| avg_shot_len | 1.73 s (32 cuts; longest shot 28.93–33.28 s) | ≤ 2.0 s | pass |
| max_hold | none | none over 1.0 s | pass |
| motion_density | 1.00 | ≥ 0.95 | pass |
| sfx_visual_sync | 17/18 (94%); miss: metal_click 1.53 s | ≥ 80% | pass |

Spot-checks by eye: the longest shot (28.93–33.28 s) is one continuous probe move along the lamp row (pan, H = 00 label, L lamps lighting, pull-out to the 0x00FF readout), never still. The 1.53 s metal_click miss: the carry orb reaches the H lamp and the lamp flashes red at about 1.6 s, so the impact exists but lands just outside ±80 ms; not a finding. Safe-area warnings: checked by eye at 2.4 s, 32.9 s and against the brand-core strips (see findings).

## Engagement tests

| Test | Result | Note |
| --- | --- | --- |
| Hook strength (blind) | pass | See the blind verdict above; one minor (no game context by 1 s). |
| Stakes clarity | pass | By 2–5 s: "broke Pac-Man's smartest ghost", Pinky and her crosshair on screen, then "Every time you turned up, you thought you dodged Pinky. You didn't." The viewer knows the player's escape from Pinky is at stake and that it wasn't skill. |
| Visual variety | pass | Maze wides and mediums, a pull-out to the 28×36 grid, a Z80 chip diagram, lamp-level register closes, the red breach, the warm escape lane: shot sizes climb the ladder each sequence and the colour script follows direction.md (carbon → register steel → red breach → carbon bracket → warm lane → carbon loop). Set pieces land at 0, 18–27, 34–43 and 43–57 s. No default composition repeats. |
| Motion standard | pass | Metrics confirmed by eye: primary motion (orbs, wedge, Pinky, lamps), secondary (sparks, trails, glow pulses, scan) and a constant camera drift with whip-ins; SFX hits land on flashes, shakes and cuts (17/18); no hold over 1.0 s. |

## Reviewer tests

| Test | Result | Note |
| --- | --- | --- |
| Hook | pass | Moving carry bit and flashing wall at frame 0; first word at 0.15 s; no intro or logo. |
| Mute | pass | Captions plus the visible mechanism carry it: lamps 00\|FF, two ADD HL, HL steps, the carry orb into H, `H = 03 → 04`, `LARGER X = LEFT`, and the `4 UP, 4 LEFT` bracket onto an empty wall. The twist is seen, not only heard. |
| Narrative | pass | Hook (B01), stakes (B02), obstacle (B03–B04), twist (B05 doubling), payoff (B06 carry, 4 up 4 left), loop (B07 "all because…" back into "A single bit crossing this line"). The twist is a real reveal. |
| Fact | pass | Every factual line maps to a sourced claim: 28×36 grid #33; Blinky/Pinky targeting #34; 1980 #49; HL holds Up as 0x00FF (FF = −1) #36; two ADD HL,HL to 0x01FE, 0x03FC #48; the extra carry 03→04, larger X = left #38; 4 up, 4 left #35. On-screen numbers agree (0x00FF, 0x01FE, 0x03FC, 0x18 + 0xFC = 0x114). "Smartest ghost" is framing, not a claim. |
| Craft | pass | The delivery file matches what passed frame review round 3 (no scene changes since); its accepted items F01–F15 spot-checked at 3.5, 8.8, 18.2, 32.9, 44.2, 48.0, 51.5 and 54.7–55.2 s hold in the delivery render. The phosphor-bench look, colour roles and the 37.1 s breach signature are delivered. Labels ≥ 28 px (smallest, "ADD HL, HL" and "OFFSET", ≈ 40 px). No frog, monocle, mark, wordmark, mascot or logo in any sampled frame (1 fps sweep of all 57 s plus spot frames). |
| Audio | pass | Ducking 9.23 dB (≥ 8); master −14.0 LUFS / −2.7 dBTP; `stand_in_voice` false; word_masking none; reveal_hit at 37.10 s lands on the breach; the motif enters at 56.07 s and covers the last 0.5 s. |
| Phone | pass | Whole Short reviewed at 300–390 px wide: captions read in one glance on the glass plate; key action sits above the caption band and inside the brand-core strips. |
| Thumbnail | pass | thumbnail.jpg (concept b, "ALWAYS TURN UP") shows only what the video shows: the amber wedge, Pinky, her crosshair, the `4 UP, 4 LEFT` L-bracket and the amber lane (as at 51–53 s). Reads at shelf size, bottom 20% clear, no mascot or logo, all automated checks pass, and the fresh critic's review matches the current file. I would tap it. |

## Findings

| # | Severity | Category | Finding | Owner |
| --- | --- | --- | --- | --- |
| 1 | minor | safe_zones | Tags '1 BIT · BROKE IT' and 'NOT SKILL' (top ~236–270, left 84), 'H = 00', 'L = FF = −1' and one caption page are flagged against stricter TikTok/Reels/YouTube platform areas; all sit inside the brand-core strips by eye. | stage 6 polish, or owner wontfix |
| 2 | minor | engagement | Blind hook: no game context (maze, wedge or ghost) in the first second; the hook rides on an abstract register row. | stage 6 polish, or owner wontfix |

Round 1's minor tooling finding (#3) stays open.

## Fixes asked for

None required to pass. Optional polish: stage 6 could lower and inset the top-left tags (top ≥ 300, x ≥ 120) and let the maze or crosshair read inside 0–1 s. Code: pass the thumbnail sha to `review_verdict` in `_need_thumbnail_stage` (round 1 minor #3).
