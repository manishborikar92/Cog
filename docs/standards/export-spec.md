# Export Specification

Exact codec, frame rate, safe-zone, loudness, and motion constants live **once** in **[docs/specs/canonical.md](../specs/canonical.md)**.

- `cog-finalize --episode <id>` muxes `render/picture.mp4` + `audio/mix/mix.wav` into `render/final.mp4` (`libx264`, `yuv420p`, BT.709, `30 fps`, AAC-LC `384k` `48 kHz` stereo, `+faststart`, no `elst`).
- Never re-normalize loudness inside `cog-finalize`; re-run `cog-audio render <id>` if `mix_report.json` misses `-14 LUFS` / `<= -1 dBTP`.
- Verify every final cut with `cog-spec` (invoked automatically by `cog-qa --episode <id>`).
