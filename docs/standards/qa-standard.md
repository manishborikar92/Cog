# QA standard (stage 8)

**Status:** binding. QA is automated and run by the producer ([producer skill](../../.agents/skills/producer/SKILL.md), section 5). The judgment came earlier: the `viewer` read the script, the `frame-reviewer` reviewed the draft frame by frame, and the owner approves the final video. QA measures the delivery file and confirms nothing changed since the frame review.
**Related:** [export spec](export-spec.md) · [asset policy](asset-policy.md) · [creative bible](../creative/creative-bible.md)

Stage 8 makes the delivery file, runs the automated suite, takes one brief look, and records one round per pass in the database (`qa_runs`, `qa_findings`). The stage passes only when the latest round is `pass` and no blocker or major finding is still open.

## 1. Delivery file

```powershell
node $env:USERPROFILE\.claude\skills\hyperframes\scripts\plugin-cli.mjs render episodes\<id>\06_animation\scenes --quality delivery --fps 30 --output episodes\<id>\render\picture.mp4
.venv\Scripts\cog-finalize.exe --episode <id>
```

`cog-finalize` muxes the picture with `05_audio/mix/mix.wav` using the export-spec encode and writes `render/final.mp4`. It exits non-zero if the result fails `cog-spec`.

## 2. Automated suite

```powershell
.venv\Scripts\cog-qa.exe --episode <id>
```

It writes `08_qa/checks.json` (every check with its value) and `08_qa/auto_findings.json` (only the failed checks, in the `qa_findings` format).

| Category | Check | Fails as |
| --- | --- | --- |
| `export_spec` | Every row of the [export spec](export-spec.md): 1080×1920, H.264 High yuv420p, BT.709 TV range, constant 30 fps (60 before v5), a keyframe at least every 0.5 s, B-frames, faststart, no edit list, AAC-LC stereo 48 kHz 384k, bitrate ≤ 16 Mbps | blocker |
| `loudness` | −14 LUFS ±1 integrated; true peak ≤ −1 dBTP | blocker |
| `duration` | 40–180 s and within 10% of `duration_target_s` (trials and dry runs are exempt) | blocker |
| `dead_frames` | No pure-black stretch of 0.2 s or more | blocker |
| | No frozen picture of 1.5 s or more | major |
| `audio_gaps` | No digital silence (below −55 dB) of 0.5 s or more, except in the first and last 0.25 s | major |
| `caption_sync` | The words in the scenes' `data/timeline.js` match `voice_timeline.json` within 40 ms, and the picture lasts past the last word | major |
| `safe_zones` | `hyperframes check` shows 0 errors (lint, runtime, layout, motion, contrast, craft, audio) | blocker |
| | Any non-caption element outside the platform safe areas is listed for the producer | minor |
| `provenance` | No remote URL or `fetch` in any scene file; every media file in the project is registered in `assets` | blocker |
| `loop_seam` | The last frame against frame 0 (mean difference ≤ 0.12). The frame reviewer judges whether the loop works. | minor |
| `engagement` | `avg_shot_len`, `max_hold`, `motion_density` and `sfx_visual_sync`, measured on the render against the targets in the [creative bible](../creative/creative-bible.md#7-what-the-checks-measure) ([section 3](#3-engagement-metrics-cog-qa-category-engagement)) | major |

The suite's verdict is **fail** when any blocker or major check fails. `checks.json` also carries a `motion` block (the cut times, every hold, the SFX sync table) for the producer.

Why caption sync is checked on data: the render is a pure function of `data/timeline.js` (the render seeks a paused timeline), so matching data means the burned-in captions are in sync with the voice. Drift appears when the voice changes and `data/timeline.js` was not rewritten.

`tests/integration/test_qa_suite.py` proves the suite works:

- a clean fixture render passes;
- each planted defect fails on the check that names it: wrong fps, a loudness miss, a black stretch, a silence gap, caption drift, a remote media URL, a 1.3 s hold (`max_hold`), too few cuts (`avg_shot_len`) and SFX hits away from any visual impact (`sfx_visual_sync`).

## 3. Engagement metrics (`cog-qa`, category `engagement`)

All four are measured on `render/final.mp4` itself: every frame is scaled to a 108×192 grey proxy, and the caption band (y 1060–1440) is masked so caption pages never count as motion. The thresholds live in one block of `BAR_*` constants in `src/cogandcode/qa/run_qa.py`; change the creative bible first, then the constants.

| Check | Measures | Bar |
| --- | --- | --- |
| `avg_shot_len` | Duration ÷ shots. Shots are split at hard cuts (a one-frame jump of ≥ 3 % mean difference, 3× the frames either side) and at fast transitions (the same test over 4-frame spans); detections within 0.25 s are one cut. The detail names the longest shot. | ≤ 2.0 s |
| `max_hold` | Stretches with no **meaningful change**: every frame stays within 2 % of the frame area changed by 10 % brightness against the stretch's first frame. A slow push-in or a wiggle does not reset a hold; a cut, a reveal or a real move does. | none over 1.0 s |
| `motion_density` | The share of frames with **visible motion** (≥ 0.2 % of the frame changed against the frame 0.1 s earlier, so slow camera drifts count). | ≥ 0.95 |
| `sfx_visual_sync` | Each SFX **hit** in `05_audio/cues.json` (sharp onsets such as `thud`, `glass_tink`, `reveal_hit`; beds, sweeps and risers are skipped; layered hits count once) has a visual impact, a sudden frame-to-frame jump of ≥ 3× the change in the 0.2 s before, within ±80 ms. Skipped when there is no `cues.json` (`--cues` in file mode). | ≥ 80 % of hits |

The two metrics work together: `motion_density` catches a picture that stops; `max_hold` catches one that only drifts. Each failed check lists the times to fix, so the producer knows where to add a cut, a move or an impact.

For calibration, Short #1 (`2026-12-09-ep001-next-short`) measures an average shot of 5.0 s (10 cuts, longest shot 10 s), 8 holds over 1.0 s (longest 1.4 s), motion density 0.96 (a slow push almost everywhere) and 10 of 28 SFX hits with a visual impact: it fails three of the four, as intended.

## 4. The brief look

The producer looks once at a 6×4 contact sheet of `render/final.mp4` and at its first second at phone width (about 390 px), and confirms:

- it matches the draft the frame reviewer passed (no missing shot, no broken composition);
- the captions read in one glance, and nothing important sits behind the platform UI;
- no frog, monocle, mark, wordmark, mascot or logo appears in any frame;
- the thumbnail (`07_thumbnail/thumbnail.jpg`) still shows only what the video shows; `cog-qa` merges its automated checks into `checks.json` (category `thumbnail`).

A metric the producer believes is a false alarm (for example a deliberate still beat before the twist that `direction.md` plans) is still recorded as major, with the reason in `qa_report.md`; only the owner can waive it. Nobody lowers a bar inside a round: the retro re-calibrates it.

## Severity and verdict

| Severity | Meaning | Effect |
| --- | --- | --- |
| **blocker** | Breaks the spec, the policy or a hard rule (wrong format, remote media, a mascot on screen, a false fact) | The round fails. It must be fixed. |
| **major** | Clearly hurts the Short (a failed engagement metric, captions out of sync, a masked line, a missing shot) | The round fails. It must be fixed, or the owner waives it. |
| **minor** | Polish | It is recorded, and the owner may accept it (`wontfix`) |

Recording a round:

1. Merge `auto_findings.json` with the brief look's findings into `08_qa/findings.json`.
2. Write a short `08_qa/qa_report.md`: the verdict, the failed checks, the findings, and the fixes with the stage that owns each.
3. Run `cog qa record <id> --verdict pass|fail --checks 08_qa/checks.json --findings 08_qa/findings.json`.

On a fail, the producer fixes the problem in the stage that owns it (6 for the picture, 5 for the sound, 7 for the thumbnail), re-renders, and runs QA again. After **2 failed rounds**, the producer stops for the owner.
