# QA standard (Stage 5)

**Status:** binding. QA runs in one clean pass by the producer ([producer skill](../../.agents/skills/producer/SKILL.md)). Automated checks measure the delivered render (`render/final.mp4`), the cold `frame-reviewer` evaluates creative and storytelling craft once, and the owner reviews the approval packet at `final_approval`.
**Related:** [export spec](export-spec.md) · [asset policy](asset-policy.md) · [creative bible](../creative/creative-bible.md)

## 1. Automated Suite (`cog-qa`)

```powershell
.venv\Scripts\cog-qa.exe --episode <id>
```

Reads `render/final.mp4`, `04_animation/scenes/`, `03_audio/voice/words.json` (fallback `voice_timeline.json`), `03_audio/cues.json`, `02_script/storyboard.json`, and `04_thumbnail/`. Writes `05_qa/checks.json` and `05_qa/auto_findings.json`.

| Category | Check | Fails as |
| --- | --- | --- |
| `export_spec` | [Export spec](export-spec.md): 1080×1920, H.264 High `yuv420p`, BT.709 TV range, constant 30 fps, keyframe `<= 0.5 s`, B-frames 2, faststart, no edit list, AAC-LC stereo 48 kHz 384k, bitrate `<= 16.5 Mbps` | blocker |
| `loudness` | `-14 LUFS ± 1` integrated; true peak `<= -1 dBTP` | blocker |
| `duration` | `<= 180 s` YouTube Shorts technical ceiling (story-driven runtime; trials exempt) | blocker |
| `dead_frames` | No pure-black stretch `>= 0.2 s` (`blocker`); no frozen picture `>= 1.5 s` (`major`) | blocker / major |
| `audio_gaps` | No digital silence (`< -55 dB`) `>= 0.5 s` inside the piece | major |
| `caption_sync` | Words in `scenes/data/timeline.js` match `words.json` within `40 ms` and picture ends `>=` last word | major |
| `safe_zones` | `hyperframes check` reports 0 errors (`blocker`); non-caption elements outside safe zones flagged (`minor`) | blocker / minor |
| `provenance` | Zero remote URLs/`fetch` in scene files; every media asset registered in `assets` | blocker |
| `loop_seam` | Last frame vs frame 0 mean difference `<= 0.12` | minor |
| `engagement` | `max_hold` (no hold `> 1.0 s`), `motion_density >= 0.95`, `sfx_visual_sync >= 80%` within `±80 ms` | major |
| `thumbnail` | Merged `cog-thumb check <id>` results (`04_thumbnail/thumbnail_report.json` present and passing) | blocker / major |
| `audio` | Merged `cogandcode.audio.masking` check (`word_masking`: zero masked spoken words) | major |

Note: there is **no `avg_shot_len` cut quota** and **no `cog-motion` camera gate**—pacing follows the story organically while `motion_density`, `max_hold`, and `sfx_visual_sync` guard visual energy and continuity.

## 2. Cold Frame Review (`frame-reviewer`, One Pass)

After `cog-qa`, invoke `.claude/agents/frame-reviewer.md` **once** on `render/final.mp4`. It writes `05_qa/frame_review.json`.

## 3. Recording & One-Pass Halt Policy

1. Combine `auto_findings.json` and `frame_review.json` into `05_qa/findings.json` and write `05_qa/qa_report.md`.
2. Record via `.venv\Scripts\cog.exe qa record <id> --verdict pass|fail --checks 05_qa/checks.json --findings 05_qa/findings.json`.
3. **One-pass rule:** If `cog-qa` or `frame-reviewer` fails with any blocker or major finding, **stop immediately**—report exact failed checks/timestamps and your recommended fix to the owner for approval rather than auto-retrying or looping renders.
