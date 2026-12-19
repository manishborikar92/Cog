# Cog & Code — Canonical Specs (Single Source of Truth)

Every doc, skill, prompt, and check references these values. Never copy conflicting numbers elsewhere.

## Identity & Scope

- **Channel:** Cog & Code (`@cogandcode`) — **English-only (`en-US`)** science, engineering, technology, and hidden-mechanics explainers.
- **Voice:** One narrator voice only (`voices_one_active_narrator`), heard and never seen (no frog, monocle, mascot, or logo in any frame). No spoken character dialogue or character-specific voice synthesis.
- **Visual characters:** Optional **non-speaking** editorial/silhouette story characters (`render/brand/characters.js`). No lip-sync or visemes.
- **Asset policy:** Zero AI-generated image, video, music, SFX, or VFX. Licensed human-made CC0/royalty-free assets only, recorded via `cog asset add`. ElevenLabs is voice only. Zero remote media URLs in scenes.
- **Duration:** Story-driven, up to YouTube Shorts' **180 s** platform ceiling (no fixed duration band or cut-rate quota).

## Functional Workflow & Gates

| Folder | Function | Primary Owner | Gate Before Entry |
| --- | --- | --- | --- |
| `research/` | Topic discovery, scoring, multi-source dossier & `claims.json` | Antigravity (`researcher`) | — |
| `story/` | Narrative (`story.md`), timed `script.md`, `direction.md`, `storyboard.json`, cold `viewer_read.json` | Producer (Claude) + `viewer` | `topic_pick` (Owner) |
| `audio/` | Single `eleven_v4` TTS run, `base.en` transcript verify, procedural/CC0 SFX & BGM, `-14 LUFS` mix | Producer (Claude) | `script_lock` (Owner, SHA-256) |
| `animation/` | Bespoke HyperFrames scenes + 2.5D character kit + 1 delivery render + `cog-finalize` | Producer (Claude) | `audio_listen` (Owner; skipped if `wordless`) |
| `thumbnail/` | Parallel 1-design coded 9:16 HTML/SVG thumbnail (never a frame grab) | Antigravity (`thumbnail-designer`) | `audio_listen` (parallel with `animation/`) |
| `qa/` | Automated `cog-qa` checks + **one** AI video review (`video_review.json`) | Producer (Claude) + **1** reviewer (`antigravity` OR `claude`) | — |
| `publish/` | `metadata.json` (Antigravity draft) + `upload_plan.json`/`approval_packet.md` (`cog-publish`) + single private scheduled upload | Antigravity (draft) + Producer (upload) | `final_approval` (Owner — always waits before upload) |
| `retro.md` | `+7d` post-publish retention/metrics analysis & durable learnings | Antigravity (`retro-analyst`) | — |

## Frame & Safe Zones (`1080×1920`, `30 fps`)

| Constant | Value |
| --- | --- |
| Canvas | `1080 × 1920 px`, `30 fps` |
| UI margins | `top: 200 px`, `bottom: 420 px`, `left: 60 px`, `right: 140 px` |
| Caption band | `y: 1100–1400 px` (`--caption-center-y: 1250px`) |
| Subject safe area | `y: 220–1080 px` (keep primary visuals/faces above captions) |
| Default house accent | `--accent: #ffb23f` (episode overrides only `--accent`; `--signal: #ff5b4f` fixed for faults/danger) |

## Audio & Voice Targets

| Constant | Value |
| --- | --- |
| Model & endpoint | `eleven_v4` via `POST /v1/text-to-speech/{voice_id}/with-timestamps` (single run, zero automatic retries/retakes; no SSML `<break>`) |
| Word timing | ElevenLabs native `with-timestamps` primary; local English `faster-whisper` (`base.en`) independent transcript verifier (`min_match: 0.72`, rejects empty norm & unexpected non-English scripts) |
| Mix mastering | `48 kHz` stereo `pcm_s24le`, `-14.0 LUFS (±1.0 QA, ±0.5 mixer)`, `<= -1.0 dBTP`, AAC-LC `384k` (`340–400 kbps` QA) |
| Masking | No spoken word with speech SNR `< 0 dB` AND consonant SNR `< 6 dB` |
| Performance script | `cogandcode.core.performance`: twist/payoff beats tagged, `>= 1` tag per 2 narrated beats, `>= 4` spoken words per tag, no stage-direction or hyphenated tags ([voice-direction.md](../reference/voice-direction.md)) |
| Narrator settings | `eleven_v4` uses `stability` (narration `0.3`, range `0.3–0.5`) and `similarity_boost` (`0.8`) only; no `style`/`speed` |
| Pacing (`audio/voice/pacing_report.json`) | `cogandcode.audio.pacing` after the take: gaps opened to beat `0.75 s`, turn into twist/payoff/loop `0.90 s`, question `0.50 s`, sentence `0.45 s`, ellipsis `0.35 s`, `[pause N]` `N s`; only lengthened, never over `1.25 s`, all additions `<= 12%` of the take; voice never stretched. Script pace advisory `<= 165` words per planned minute |
| Delivery (`audio/voice/delivery_report.json`) | Majors: pitch range `>= 5 st` (p10–p90), pitch std `>= 2 st`, phrase-to-phrase pitch spread `>= 2.5 st`, `>= 14` pauses/min, `<= 1` pause over 1.4 s, `>= 60%` sentence ends with a breath, pace `<= 5.4` syl/s; with the script, `<= 170` words/min and a median `>= 0.55 s` pause at beat changes. Minors: pause CV `>= 0.35`, phrase length CV `>= 0.35`, pace CV `>= 0.10`, phrase loudness std `>= 1.5 dB`, `>= 130` words/min, median `>= 0.33 s` pause at sentence ends |
| SFX sync | Visual impact within `±80 ms` for `>= 80%` of sharp SFX hits |

## Motion & Export Spec

| Constant | Value |
| --- | --- |
| Video codec | H.264 High (`libx264`), `yuv420p`, BT.709 `tv`, `-g 15`, `-bf 2`, `12M` avg / `16M` max / `24M` buf, `+faststart`, no `elst` |
| Motion life | `motion_density >= 0.95` (caption band masked), `max_hold <= 1.0 s`, `loop_seam <= 0.12`, zero black/frozen frames |
| Caption sync | `caption_drift <= 40 ms` |
| HyperFrames CLI | Single source in `package.json` `config.hyperframes` (resolved by `cogandcode.core.hyperframes`) |

## Thumbnail Spec

| Constant | Value |
| --- | --- |
| Dimensions & size | `1080×1920` design snapshot rendered at `2×` to `1440×2560` JPEG, `<= 2 MiB` |
| Headline | `1–5` bold words, `<= 2` lines, `<= 14` chars/line, must not repeat video title |
| Readability preview | `180×320 px` phone feed scale |
| Anti-repeat & masks | `TEXT_TOP/BOTTOM: 0.06–0.80`, `SUBJECT_MIN_AREA >= 0.18`, `FRAME_CORR_MAX <= 0.80`, dHash distance `>= 10`, colour overlap `< 0.90` |

## Metadata Schema (`publish/metadata.json`)

```json
{
  "title": "1-55 chars, no hashtags, does not repeat thumbnail headline",
  "description": "Plain-English summary + key sources (<= 5000 chars total with hashtags)",
  "hashtags": ["#Shorts"],
  "tags": ["optional", "comma-total <= 500 chars"],
  "category_id": "28",
  "language": "en-US",
  "caption_lang": "en",
  "made_for_kids": false,
  "synthetic_media": false,
  "notify_subscribers": true,
  "thumbnail": "thumbnail/thumbnail.jpg",
  "captions": "audio/voice/captions.srt",
  "publish_at_ist": "YYYY-MM-DD HH:MM"
}
```

`cog-publish` generates `publish/upload_plan.json`, `publish/description.txt`, and `publish/approval_packet.md`. `publish` always uploads `private` with `publishAt` (IST default `18:00` → UTC).

## Topic Rubric (100 points)

`story: 20`, `clarity: 20`, `curiosity: 15`, `spectacle: 10`, `demand: 10`, `visual: 10`, `evidence: 5`, `originality: 5`, `feasibility: 3`, `policy: 2`. Every score requires `{"score": 0-10, "evidence": "..."}`. Drop if `clarity < 7` or total `< 60`. Require `>= 3` claims and `>= 2` independent sources per episode in `research/claims.json` (via `cog claim add`).

## Single AI Video Review Schema (`qa/video_review.json`)

Exactly **one** AI video reviewer runs per episode review — **never both**:
- Default: `"reviewer": "antigravity"`, `"inspection_mode": "native_video"` (reads `render/final.mp4` directly with video + audio).
- Fallback: `"reviewer": "claude"`, `"inspection_mode": "sampled_frames"` (inspects FFmpeg PNG contact sheets, strips, and stills; never claims audio inspection).

```json
{
  "reviewer": "antigravity | claude",
  "inspection_mode": "native_video | sampled_frames",
  "video": "render/final.mp4",
  "verdict": "pass | fail",
  "issues": [
    {
      "id": "V01",
      "t": 12.25,
      "beat": "B05",
      "area": "story | motion | audio_sync | lighting | framing | typography | accuracy",
      "severity": "blocker | major | minor",
      "what": "...",
      "recommended_fix": "..."
    }
  ],
  "accepted": [{"id": "OK1", "why": "..."}],
  "recommended_fixes": null,
  "summary": "Two concise sentences on overall film quality."
}
```
