# Architecture

How Cog & Code produces a Short cleanly in one pass with bespoke code-driven animation, synced voice alignment, and minimal friction. [AGENTS.md](../AGENTS.md) holds hard rules; stage skills live under `.agents/skills/`.

## 1. Visual & Audio Design

Each Short is authored directly in HTML/CSS/SVG/Canvas/GSAP (and Three.js via `cog-scene scaffold --three` when 3D space genuinely clarifies the story) inside HyperFrames `0.10.23` at **1080×1920 @ 30 fps**:

| Layer | Approach |
| --- | --- |
| **Visual scenes (`04_animation/scenes/compositions/*.html`)** | Bespoke art direction per episode driven by `02_script/direction.md`: custom diagrams, layered depth, typography hierarchy, lighting shifts across the reveal, and purposeful camera motion cleanly synced to `data/timeline.js`. Zero rigid template lock-in. |
| **Captions & Brand Kit (`render/brand/`)** | Locked phone-safe caption renderer (`captions.js` fed by `CC_DATA.words`), channel typography tokens (`tokens.css`), seeded helpers (`cc-runtime.js`), and luminance grain/vignette (`finish.css`). |
| **Voice (`03_audio/voice/`)** | Paid ElevenLabs narrator generated **once** after `script_lock` (`cog-voice cast`), immediately verified locally against `script.md` via `faster-whisper` (`cog-align`) to produce canonical `words.json` + `captions.srt`. |
| **Sound (`03_audio/`)** | Episode-designed procedural score (`cogandcode.audio.bgm`) or licensed CC0 library music (`bar_cut_plan`), procedural/CC0 SFX placed cleanly around words, J-cut ambience, and `-14.0 LUFS` ducked stereo master (`cog-audio render`). |
| **Thumbnail (`04_thumbnail/`)** | One focused code-drawn 9:16 HTML/SVG composition (`designs/main/index.html`) rendered to `thumbnail.jpg` via `cog-thumb build` — never a frame grab, checked for contrast, safe margins, and anti-repeat (`cog-thumb check`). |

## 2. Core Decisions

1. **One producer, one clean pass.** Claude orchestrates every stage sequentially; reviews (`viewer`, `frame-reviewer`), voice TTS, delivery video render, and YouTube upload execute **once**. Critical failures halt immediately and surface concrete fix recommendations to the owner.
2. **Three owner touchpoints:** pick a topic (`topic_pick`), lock the script (`script_lock`, which authorises single voice synthesis), and approve final video + thumbnail (`final_approval`).
3. **Story-driven duration:** Let narrative pace dictate runtime up to YouTube Shorts' **180 s** limit. No `40–60 s` band, no WPM A/B quotas, no `avg_shot_len` cut quotas.
4. **No animatic or draft MP4 cycles:** `cog-script --write-storyboard` builds scene timings; `cog-align` measures exact real-voice timing; `hf check` + one `hf snapshot --review` inspects layout & visual polish directly on live HTML frames before a single `--quality delivery` render.
5. **Zero AI-generated media:** Only code, bundled vendored libraries (`render/vendor/`), and verified licensed CC0/royalty-free assets (`cog asset add`). Narrator never appears on screen.
6. **Verified facts:** Every factual claim carries >= 2 independent sources in PostgreSQL (`cog verify`).

## 3. Quality Bars (Automated + Human Judgment)

| Area | Standard | Checked by |
| --- | --- | --- |
| Story & Clarity | Plain-English cold comprehension, crisp `<= 2.0 s` hook, unexplained jargon = 0 | `cog-script`, `viewer` (1 pass) |
| Pacing & Motion | Continuous visual life (`motion_density >= 0.95`), no static dead holds `> 1.0 s` (`max_hold`), SFX hits synced within `±80 ms` | `cog-qa` |
| Sound & Masking | `-14 LUFS ± 1`, `<= -1 dBTP`, healthy stereo width, zero masked speech words, clean transcript match | `cog-align`, `cog-audio render`, `cog-qa` |
| Export & Framing | `1080×1920`, `30 fps`, H.264 High `yuv420p` BT.709, `384k` AAC, zero black/frozen frames, captions inside safe zone, zero remote URLs | `hf check`, `cog-finalize`, `cog-qa` |
| Thumbnail | `1080×1920`, `<= 2 MB`, clean anti-repeat against recent thumbnails | `cog-thumb check` |
| Final Craft | Story clarity, lighting contrast, typography hierarchy, factual accuracy against `research_dossier.md` | `frame-reviewer` (1 pass) |

## 4. The 6 Stages + Post-Publish Retro

Defined canonically in `src/cogandcode/core/episodes.py` and enforced by `cog validate <id> <stage>`:

1. **`01_research`** — `cog-conductor start` + Antigravity topic discovery -> `topic_pick` -> Antigravity sourced dossier.
2. **`02_script`** — `story.md`, `script.md`, `direction.md`, `storyboard.json`, `cog-script`, `cog-voice preflight`, 1 cold `viewer` read -> `script_lock`.
3. **`03_audio`** — Paid `cog-voice cast` (once), `cog-align` (`words.json`, `captions.srt`), `cog-audio` SFX/BGM/mix (`mix.wav`, `mix_report.json`).
4. **`04_animation` & `04_thumbnail`** — `cog-scene scaffold`, bespoke HTML/SVG/GSAP/Three.js scenes, `hf check` + 1 `hf snapshot --review`, 1 `--quality delivery` render + `cog-finalize`; parallel 1-design `04_thumbnail/` (`cog-thumb build/check`).
5. **`05_qa` & `06_publish` prep** — `cog-qa --episode`, 1 cold `frame-reviewer`, `cog qa add`, `qa_report.md`; Antigravity `metadata.json`/`upload_plan.json`, `cog-publish --dry-run` (`approval_packet.md`) -> `final_approval`.
6. **`06_publish`** — Single scheduled private upload (`cog-publish --slot`), verified with `cog-yt status` & `cog video add`.
7. **`retro.md` (+7 d)** — Antigravity pulls YouTube retention/metrics, writes consolidated `retro.md`, records learnings once.
