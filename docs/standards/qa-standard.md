# QA standard (stage 8)

**Status:** binding. QA is **Claude Code only**, run by the [qa-reviewer skill](../../.agents/skills/qa-reviewer/SKILL.md) in a **fresh subagent**, so the reviewer never grades its own animation work.
**Related:** [export spec](export-spec.md) · [asset policy](asset-policy.md) · [brand core](../creative/brand-core.md) · [storytelling](../creative/storytelling.md)

Stage 8 has three parts:

1. Make the delivery file.
2. Run the automated suite.
3. Run the reviewer's own tests.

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

The suite's verdict is **fail** when any blocker or major check fails.

Why caption sync is checked on data: the render is a pure function of `data/timeline.js` (the seek-determinism test proves it), so matching data means the burned-in captions are in sync with the voice. Drift appears when the voice changes and `cog-scenes data` was not run.

`tests/integration/test_qa_suite.py` proves the suite works:

- a clean fixture render passes;
- each planted defect fails on the check that names it: wrong fps, a loudness miss, a black stretch, a silence gap, caption drift and a remote media URL.

## 3. Reviewer tests

The reviewer watches `render/final.mp4` (and frames from `snapshot`) with no knowledge of how it was made. Each test is pass or fail with a note.

| Test | Pass when |
| --- | --- |
| **Hook** | The first 2 s pose a question or show a surprising image, and the first spoken line lands by 0.5–2 s. Nothing is spent on a logo, intro or "in this video". |
| **Mute** | With the sound off, the captions and visuals still tell the story. The twist is visible, not only heard. |
| **Narrative** | The 6-step arc (hook, stakes, obstacle, twist, payoff, loop) is there, the twist is a real reveal, and the gear-iris sits on it. |
| **Fact** | Every factual line in `script.md` maps to a claim in `cog claim list <id>` with a source. Nothing on screen contradicts a claim. |
| **Craft** | It follows the family's `rules.do` and `rules.dont` and the style brief. Characters act (anticipation, settle, blink), and nothing is static for long. Labels are 28 px or larger, and nothing important sits in the safe-zone strips. **No Cog, mascot or logo appears in any frame.** |
| **Audio** | The voice is clear over the bed (ducking ≥ 8 dB in `mix_report.json`), the reveal hit lands on the iris, the motif plays in the last 0.5 s, and no SFX masks a word. `stand_in_voice` is false. |
| **Phone** | The whole Short has been watched at phone size (about 390 px wide). The captions read in one glance, and the key action is visible behind the platform UI. |
| **Thumbnail** | `07_thumbnail/thumbnail.jpg` passes the automated checks (merged into `checks.json`, category `thumbnail`) and the reviewer test in the [thumbnail standard](thumbnail-standard.md): you would tap it, it reads at shelf size (180 px), it shows only what the video shows, and the bottom 20 % is clear. No Cog, mascot or logo. It was designed and approved in stage 7; QA confirms it still matches the final video. A mismatch or a failed check is **major**, owned by stage 7. |

## Severity and verdict

| Severity | Meaning | Effect |
| --- | --- | --- |
| **blocker** | Breaks the spec, the policy or a hard rule (wrong format, remote media, a mascot on screen, a false fact) | The round fails. It must be fixed. |
| **major** | Clearly hurts the Short (a weak hook, captions out of sync, a frozen shot, a masked line) | The round fails. It must be fixed. |
| **minor** | Polish | It is recorded, and the owner may accept it (`wontfix`) |

Recording a round:

1. Merge `auto_findings.json` with the reviewer's findings into `08_qa/findings.json`.
2. Write `08_qa/qa_report.md`: the verdict, every test with its note, and the fixes asked for.
3. Run `cog qa record <id> --verdict pass|fail --checks 08_qa/checks.json --findings 08_qa/findings.json`.

On a fail, the owning stage fixes the problem: the animator (stage 6) or the audio producer (stage 5). QA then runs again in a **new** fresh subagent. After **3 failed rounds**, record `escalated` and stop for the owner.
