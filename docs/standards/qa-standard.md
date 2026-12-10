# QA standard (stage 8)

**Status:** binding. QA is **Claude Code only**, run by the [qa-reviewer skill](../../.agents/skills/qa-reviewer/SKILL.md) in a **fresh subagent**, so the reviewer never grades its own animation work.
**Related:** [export spec](export-spec.md) · [asset policy](asset-policy.md) · [brand core](../creative/brand-core.md) · [storytelling](../creative/storytelling.md) · [visual playbook](../creative/visual-playbook.md)

Stage 8 has four parts:

1. Make the delivery file.
2. Run the automated suite.
3. Run the engagement tests: QA grades excellence, not only correctness.
4. Run the reviewer's own tests.

It records one QA round per pass in the database (`qa_runs`, `qa_findings`). The stage passes only when the latest round is `pass` and no blocker or major finding is still open.

## 1. Delivery file

```powershell
node $env:USERPROFILE\.claude\skills\hyperframes\scripts\plugin-cli.mjs render episodes\<id>\06_animation\scenes --quality delivery --fps 60 --output episodes\<id>\render\picture.mp4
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
| `export_spec` | Every row of the [export spec](export-spec.md): 1080×1920, H.264 High yuv420p, BT.709 TV range, constant 60 fps, GOP ≤ 30, B-frames, faststart, no edit list, AAC-LC stereo 48 kHz 384k, bitrate ≤ 16 Mbps | blocker |
| `loudness` | −14 LUFS ±1 integrated; true peak ≤ −1 dBTP | blocker |
| `duration` | 40–180 s and within 10% of `duration_target_s` (trials and dry runs are exempt) | blocker |
| `dead_frames` | No pure-black stretch of 0.2 s or more | blocker |
| | No frozen picture of 1.5 s or more | major |
| `audio_gaps` | No digital silence (below −55 dB) of 0.5 s or more, except in the first and last 0.25 s | major |
| `caption_sync` | The words in the scenes' `data/timeline.js` match `voice_timeline.json` within 40 ms, and the picture lasts past the last word | major |
| `safe_zones` | `hyperframes check` shows 0 errors (lint, runtime, layout, motion, contrast, craft, audio) | blocker |
| | Any non-caption element outside the platform safe areas is listed for the reviewer | minor |
| `provenance` | No remote URL or `fetch` in any scene file; every media file in the project is registered in `assets` | blocker |
| `loop_seam` | The last frame against frame 0 (mean difference ≤ 0.12). The reviewer judges whether the loop works. | minor |
| `engagement` | `avg_shot_len`, `max_hold`, `motion_density` and `sfx_visual_sync`, measured on the render against the quality bar ([section 3](#3-engagement-major)) | major |

The suite's verdict is **fail** when any blocker or major check fails. `checks.json` also carries a `motion` block (the cut times, every hold, the SFX sync table) for the reviewer.

Why caption sync is checked on data: the render is a pure function of `data/timeline.js` (the seek-determinism test proves it), so matching data means the burned-in captions are in sync with the voice. Drift appears when the voice changes and `cog-scenes data` was not run.

`tests/integration/test_qa_suite.py` proves the suite works:

- a clean fixture render passes;
- each planted defect fails on the check that names it: wrong fps, a loudness miss, a black stretch, a silence gap, caption drift, a remote media URL, a 1.3 s hold (`max_hold`), too few cuts (`avg_shot_len`) and SFX hits away from any visual impact (`sfx_visual_sync`).

## 3. Engagement (major)

A Short can pass every check above and still be forgettable: correct, clean, sourced and basic (Short #1). This section grades whether a viewer will stay. **Every failure here is major**, so the round fails until the Short meets the bar. The targets come from the quality bar in the [visual playbook](../creative/visual-playbook.md#4-the-quality-bar) and are re-calibrated at the retros.

### Automated metrics (`cog-qa`, category `engagement`)

All four are measured on `render/final.mp4` itself: every frame is scaled to a 108×192 grey proxy, and the caption band (y 1060–1440) is masked so caption pages never count as motion. The thresholds live in one block of `BAR_*` constants in `src/cogandcode/qa/run_qa.py`; change the playbook first, then the constants.

| Check | Measures | Bar |
| --- | --- | --- |
| `avg_shot_len` | Duration ÷ shots. Shots are split at hard cuts (a one-frame jump of ≥ 3 % mean difference, 3× the frames either side) and at fast transitions (the same test over 4-frame spans); detections within 0.25 s are one cut. The detail names the longest shot. | ≤ 2.0 s |
| `max_hold` | Stretches with no **meaningful change**: every frame stays within 2 % of the frame area changed by 10 % brightness against the stretch's first frame. A slow push-in or a wiggle does not reset a hold; a cut, a reveal or a real move does. | none over 1.0 s |
| `motion_density` | The share of frames with **visible motion** (≥ 0.2 % of the frame changed against the frame 0.1 s earlier, so slow camera drifts count). | ≥ 0.95 |
| `sfx_visual_sync` | Each SFX **hit** in `05_audio/cues.json` (sharp onsets such as `thud`, `glass_tink`, `reveal_hit`; beds, sweeps and risers are skipped; layered hits count once) has a visual impact, a sudden frame-to-frame jump of ≥ 3× the change in the 0.2 s before, within ±80 ms. Skipped when there is no `cues.json` (`--cues` in file mode). | ≥ 80 % of hits |

The two metrics work together: `motion_density` catches a picture that stops; `max_hold` catches one that only drifts. Each failed check lists the times to fix, so the animator knows where to add a cut, a move or an impact.

For calibration, Short #1 (`2026-12-09-ep001-next-short`) measures an average shot of 5.0 s (10 cuts, longest shot 10 s), 8 holds over 1.0 s (longest 1.4 s), motion density 0.96 (a slow push almost everywhere) and 10 of 28 SFX hits with a visual impact: it fails three of the four, as intended.

### Reviewer engagement tests

| Test | Pass when |
| --- | --- |
| **Hook strength (blind)** | Judged **before you read the script or the direction**, from the first second only (frames at 0, 0.25, 0.5, 0.75 and 1.0 s at phone width, then up to 2 s; the captions carry what is said). The question is "would you swipe at 1 s?" Pass only if frame 1 already shows something in motion that raises a question, and you would keep watching. A statement over an abstract object, a slow build or an empty frame fails. |
| **Stakes clarity** | By about 5 s a viewer can say who or what is at risk, and why it matters to them: a person, a character or a consequence, not only a premise. |
| **Visual variety** | No composition repeats as the default shot (for example "object on a plinth with a label" beat after beat). Shot sizes, angles and set pieces change with the energy curve in `direction.md`; a set piece lands about every 12–15 s. |
| **Motion standard** | Every shot has primary motion (the subject acts), secondary motion (follow-through, particles, small things reacting) and camera motion. Every SFX hit gets a visual impact (squash, shake, flash or cut). Holds are capped at 1.0 s. Confirm the automated metrics by watching, and check the misses they list. |

A metric the reviewer believes is a false alarm (for example a deliberate 1.2 s still beat before the twist that `direction.md` plans) is still recorded as major, with the reason in `qa_report.md`; only the owner can waive it. Nobody lowers a bar inside a round: the retro re-calibrates it.

## 4. Reviewer tests

The reviewer watches `render/final.mp4` (and frames from `snapshot`) with no knowledge of how it was made. Each test is pass or fail with a note.

| Test | Pass when |
| --- | --- |
| **Hook** | The first 2 s pose a question or show a surprising image, and the first spoken line lands by 0.5–2 s. Nothing is spent on a logo, intro or "in this video". |
| **Mute** | With the sound off, the captions and visuals still tell the story. The twist is visible, not only heard. |
| **Narrative** | The 6-step arc (hook, stakes, obstacle, twist, payoff, loop) is there, and the twist is a real reveal. |
| **Fact** | Every factual line in `script.md` maps to a claim in `cog claim list <id>` with a source. Nothing on screen contradicts a claim. |
| **Craft** | It delivers the look, set pieces and energy curve that `04_script/direction.md` promises, and the shot plan. Characters act (anticipation, settle, blink), and the motion standard in [section 3](#3-engagement-major) holds. Labels are 28 px or larger, and nothing important sits in the safe-zone strips. **No mascot or logo appears in any frame.** |
| **Audio** | The voice is clear over the bed (ducking ≥ 8 dB in `mix_report.json`), the hit points in the score spec land on their picture moments, the motif plays in the last 0.5 s, and no SFX masks a word (automated as `word_masking`, the same check the audio build runs at stage 5: speech-band SNR under 0 dB with consonant SNR under +6 dB is masked, major; under +4 dB is crowded, minor). `stand_in_voice` is false. |
| **Phone** | The whole Short has been watched at phone size (about 390 px wide). The captions read in one glance, and the key action is visible behind the platform UI. |
| **Thumbnail** | `07_thumbnail/thumbnail.jpg` passes the automated checks (merged into `checks.json`, category `thumbnail`) and the reviewer test in the [thumbnail standard](thumbnail-standard.md): you would tap it, it reads at shelf size (180 px), it shows only what the video shows, and the bottom 20 % is clear. No mascot or logo. It was designed and approved in stage 7; QA confirms it still matches the final video. A mismatch or a failed check is **major**, owned by stage 7. |

## Severity and verdict

| Severity | Meaning | Effect |
| --- | --- | --- |
| **blocker** | Breaks the spec, the policy or a hard rule (wrong format, remote media, a mascot on screen, a false fact) | The round fails. It must be fixed. |
| **major** | Clearly hurts the Short or misses the engagement bar (a hook you would swipe, no clear stakes, an average shot of 5 s, a 1.4 s hold, SFX hits with nothing on screen, captions out of sync, a masked line) | The round fails. It must be fixed. |
| **minor** | Polish | It is recorded, and the owner may accept it (`wontfix`) |

Recording a round:

1. Merge `auto_findings.json` with the reviewer's findings into `08_qa/findings.json`.
2. Write `08_qa/qa_report.md`: the verdict, every test with its note, and the fixes asked for.
3. Run `cog qa record <id> --verdict pass|fail --checks 08_qa/checks.json --findings 08_qa/findings.json`.

On a fail, the owning stage fixes the problem: the animator (stage 6) or the audio producer (stage 5). QA then runs again in a **new** fresh subagent. After **3 failed rounds**, record `escalated` and stop for the owner.
