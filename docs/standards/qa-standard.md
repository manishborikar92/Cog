# QA Standard

Numeric thresholds and the `qa/video_review.json` schema live **once** in **[docs/specs/canonical.md](../specs/canonical.md)**.

## Two Complementary Checks (Strict One-Pass)
1. **Automated suite (`cog-qa --episode <id>`):** verifies export spec, dead/frozen frames, silence gaps, caption sync (`<= 40 ms`), remote URLs, asset provenance, `loop_seam`, `max_hold`, `motion_density`, `sfx_visual_sync`, thumbnail report, and per-word masking → writes `qa/checks.json` and `qa/auto_findings.json`.
2. **Exactly ONE AI video reviewer → `qa/video_review.json` (never both):**
   - **Default:** Antigravity `video-reviewer` (`reviewer: "antigravity"`, `inspection_mode: "native_video"`) reads `render/final.mp4` natively with continuous video + audio.
   - **Fallback:** Claude `frame-reviewer` (`reviewer: "claude"`, `inspection_mode: "sampled_frames"`) inspects FFmpeg PNG contact sheets, motion strips, and stills (never claims audio review).

On any `blocker` or `major` failure, halt immediately, record findings via `cog qa record <id>`, summarize root cause + fix plan in `qa/qa_report.md`, and wait for owner direction.
