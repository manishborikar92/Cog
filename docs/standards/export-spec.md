# Export specification (delivery file)

**Status:** binding for every upload. `cog-finalize` (`src/cogandcode/qa/finalize.py`) produces it, and `cog-spec` (`src/cogandcode/qa/check_spec.py`) verifies it.

| Parameter | Value |
| --- | --- |
| Resolution | **1080×1920** (9:16), square pixels, no padding or black bars |
| Container | **MP4**, `-movflags +faststart`, no edit lists |
| Video codec | **H.264 High profile**, progressive, `yuv420p` (4:2:0) |
| Colour | **BT.709**: primaries, transfer and matrix all tagged `bt709`, TV range |
| Frame rate | **30 fps** constant (pipeline v5, plan of record D13; episodes before v5 were made at 60 fps, and `cog-finalize`, `cog-spec` and `cog-qa` take the rate from the episode) |
| Bitrate | VBR, target **~12 Mbps** (maxrate 16M, bufsize 24M). Flat animation often comes in lower, which is fine; QA fails a file only above the maxrate or below 2 Mbps (a broken encode). |
| GOP | Closed GOP, a keyframe every 0.5 s: **`-g 15`**, keyint_min 15 at 30 fps (30 at 60 fps), scene-cut off |
| B-frames | **2** (`-bf 2`) |
| Audio codec | **AAC-LC**, stereo, **48 kHz**, **384 kbps** |
| Loudness | Integrated **-14 LUFS** (the mixer aims for ±0.5; QA accepts ±1), true peak **≤ -1.0 dBTP** |
| Duration | Matches `duration_target_s` within ±10%, and stays inside 40–180 s (trials and dry runs are exempt) |
| Captions | A clean English `captions.srt` is uploaded with every Short, alongside the burned-in kinetic captions |
| Safe zones | Top 200, bottom 420, right 140, left 60 px; captions in the band y 0.64–0.78 (about 1230–1500 px) (see the [creative bible](../creative/creative-bible.md#captions-and-safe-zones)) |

## Reference encode

HyperFrames renders the picture. FFmpeg then makes the delivery file from it and the mastered mix:

```powershell
ffmpeg -y -i render\picture.mp4 -i 05_audio\mix\mix.wav `
  -map 0:v:0 -map 1:a:0 `
  -c:v libx264 -profile:v high -pix_fmt yuv420p -r 30 `
  -b:v 12M -maxrate 16M -bufsize 24M -g 15 -keyint_min 15 -sc_threshold 0 -bf 2 `
  -x264-params "open-gop=0" `
  -color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv `
  -c:a aac -profile:a aac_low -b:a 384k -ar 48000 -ac 2 `
  -movflags +faststart -use_editlist 0 render\final.mp4
```

The mix is already mastered to -14 LUFS and ≤ -1 dBTP by `src/cogandcode/audio/mixer.py`. The encode does not renormalise it.

## How it is checked

`cog-spec <file>` reads `ffprobe -show_streams -show_format`, walks the MP4 boxes (faststart, edit lists), counts frames between keyframes, and measures loudness with `ffmpeg -af ebur128=peak=true`. It fails the file if any row above is off. `--draft` checks only the picture rows, for animatics and review renders.

`cog-finalize` runs it after every delivery encode. `cog-qa` runs it as the first part of the stage 8 suite and writes the results to `08_qa/checks.json` (see the [QA standard](qa-standard.md)).
