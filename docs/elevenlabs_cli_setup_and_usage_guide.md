# Cog & Code — ElevenLabs Voiceover CLI Setup & Usage Guide

This guide covers setting up and running `scripts/elevenlabs_cli.py`, the zero-dependency Python 3 CLI for managing **Cog & Code (`@cogandcode`)** voiceover narration using the official [ElevenLabs Text-to-Speech API](https://elevenlabs.io/docs/api-reference/text-to-speech/convert-with-timestamps).

> **Strict Cost & Policy Guardrail:** Per `docs/audio_and_asset_production_rules.md`, this CLI is strictly scoped to **spoken voiceover narration only** (zero SFX, Music, Dubbing, or Image/Video endpoints) and enforces a **one-time generation lockfile** per episode folder.

## 1. Prerequisites & Installation

- **Python 3.9+** (`python3 --version`) — `scripts/elevenlabs_cli.py` uses the Python standard library only (**no `pip install` required**).
- *(Optional)* Local **`ffmpeg`** in your `PATH` if you want to use `--normalize` for \$0-credit loudness normalization (`48 kHz`, `-14 LUFS`, `≤ -1.0 dBTP`).

Verify the CLI works immediately:

```bash
python3 scripts/elevenlabs_cli.py --help
```

## 2. Create an ElevenLabs Account & API Key

1. Sign in to [ElevenLabs](https://elevenlabs.io/) on a commercial plan (**Starter \$6/mo** or **Creator \$22/mo**, per `docs/cog_and_code_final_decisions.md`).
2. Open **Developers → API Keys** (or **Profile → API Keys**) and click **Create API Key**.
3. Name the key `cog-and-code-cli` and restrict its permissions to **Text to Speech**, **Voices (Read)**, **Models (Read)**, **User (Read)**, **History (Read)**, and **Pronunciation Dictionaries** (leave Sound Effects, Music, and Agents disabled).
4. Copy the generated key (`sk_...`)—you will only see it once.

## 3. Configure Your API Key Securely

Never place your API key inside the Git repository. Choose either method:

**Option A — Save locally with `chmod 600` (recommended):**

```bash
python3 scripts/elevenlabs_cli.py auth set-key
```

This stores the key at `~/.config/cog-and-code/elevenlabs_api_key` with owner-only (`600`) permissions.

**Option B — Environment variable:**

```bash
export ELEVENLABS_API_KEY="sk_your_key_here"
```

Verify your key and inspect remaining credits (**0 credits used**):

```bash
python3 scripts/elevenlabs_cli.py auth status --verify
python3 scripts/elevenlabs_cli.py account status
```

## 4. Zero-Credit Discovery & Pre-Flight Workflow

Before generating any episode's voiceover, run these **0-credit** commands to confirm the latest model, pick your narrator `voice_id`, and audit your script:

```bash
# 1. Verify active TTS models and character limits (0 credits)
python3 scripts/elevenlabs_cli.py models list

# 2. Search available voices to lock in Cog & Code's narrator voice ID (0 credits)
python3 scripts/elevenlabs_cli.py voices list --accent american --query "clear"

# 3. Audit script duration (40–58s target), char cost, Eleven v4 syntax & remaining quota (0 credits)
python3 scripts/elevenlabs_cli.py preflight \
  --script episodes/ep01-qr-codes/script.md \
  --strip-markdown \
  --model eleven_v4 \
  --check-quota
```

### Key Eleven v4 Prompting Notes

- **Default model:** `eleven_v4` (90+ languages, 100,000-character limit; [Eleven v4 Docs](https://elevenlabs.io/docs/overview/capabilities/text-to-speech/eleven-v4)).
- **Pauses & Expression:** Use natural punctuation, ellipses (`...`), and bracketed audio tags like `[curious]` or `[whispers]`. Do **not** use SSML `<break>` tags—`preflight` automatically blocks them on `eleven_v4` and `eleven_v3`.
- **Technical Pronunciations:** Either use inline IPA (`"/ˌbaɪoʊˈkemɪstri/"`) directly in the script ([Best Practices](https://elevenlabs.io/docs/overview/capabilities/text-to-speech/best-practices)) or attach a reusable pronunciation dictionary with `--pronunciation-dict <id>:<version_id>`.
- **Voice Settings:** `eleven_v4` uses `--stability` and `--similarity`; `--style` and `--speed` apply only to legacy models like `eleven_multilingual_v2` / `eleven_flash_v2_5`.

## 5. One-Time Voiceover Generation (Audio + Word Timings + `.srt`)

Always run `--dry-run` first (0 credits), then execute the single generation call:

```bash
# Step 1: Dry-run preview (0 credits)
python3 scripts/elevenlabs_cli.py generate \
  --script episodes/ep01-qr-codes/script.md \
  --strip-markdown \
  --voice-id YOUR_VOICE_ID \
  --out-dir episodes/ep01-qr-codes/audio \
  --model eleven_v4 \
  --output-format mp3_44100_128 \
  --stability 0.55 \
  --similarity 0.80 \
  --normalize \
  --dry-run

# Step 2: Execute single generation (creates MP3, timings.json, .srt, master WAV & metadata.json)
python3 scripts/elevenlabs_cli.py generate \
  --script episodes/ep01-qr-codes/script.md \
  --strip-markdown \
  --voice-id YOUR_VOICE_ID \
  --out-dir episodes/ep01-qr-codes/audio \
  --model eleven_v4 \
  --output-format mp3_44100_128 \
  --stability 0.55 \
  --similarity 0.80 \
  --normalize
```

### What Gets Saved in `episodes/epXX-.../audio/`

- `voiceover.mp3` — Raw ElevenLabs voiceover stem.
- `voiceover_timings.json` — Exact word-level & character-level timestamps from `/with-timestamps` (zero extra credits) for HyperFrames/Remotion kinetic caption sync.
- `voiceover.srt` — Ready-to-upload Shorts `.srt` subtitles (pass directly to `scripts/yt_cli.py videos upload --captions ...`).
- `voiceover_master_48k_lufs14.wav` — *(When `--normalize` is used)* Local FFmpeg master normalized to **48 kHz, stereo, -14 LUFS, ≤ -1.0 dBTP**.
- `metadata.json` — Audit trail and **one-time generation lockfile**.

### Corrective Regeneration (Exception Only)

If `metadata.json` already exists in `--out-dir`, the CLI blocks re-generation to prevent accidental credit burn. If a genuine defect requires a single corrective pass, document the root cause explicitly:

```bash
python3 scripts/elevenlabs_cli.py generate \
  --script episodes/ep01-qr-codes/script.md \
  --strip-markdown \
  --voice-id YOUR_VOICE_ID \
  --out-dir episodes/ep01-qr-codes/audio \
  --allow-regenerate \
  --reason "Fixed mispronounced acronym Reed-Solomon"
```

## 6. Zero-Credit History Recovery & Pronunciation Dictionaries

```bash
# List recent generations and re-download audio at 0 credits if a local file is lost
python3 scripts/elevenlabs_cli.py history list --limit 15
python3 scripts/elevenlabs_cli.py history download HISTORY_ITEM_ID --out ./recovered.mp3

# Create a reusable tech-term pronunciation dictionary (0 credits)
# rules.json example: [{"string_to_replace": "Nginx", "type": "alias", "alias": "engine X"}]
python3 scripts/elevenlabs_cli.py dict create --name "cog-and-code-tech" --rules-file ./rules.json
python3 scripts/elevenlabs_cli.py dict list
python3 scripts/elevenlabs_cli.py dict add-rules DICTIONARY_ID --rules-file ./more_rules.json
```

## 7. Output Format Tier Limits & Troubleshooting

| Output Format | Minimum ElevenLabs Plan |
| :--- | :--- |
| `mp3_44100_128` *(CLI default)* | **Starter (\$6/mo)** and above |
| `mp3_44100_192` | **Creator (\$22/mo)** and above |
| `pcm_44100`, `pcm_48000` | **Pro** and above |

- **HTTP 401 (`invalid_api_key`):** Check `ELEVENLABS_API_KEY` or re-run `python3 scripts/elevenlabs_cli.py auth set-key`.
- **HTTP 403 on output format:** Switch to `--output-format mp3_44100_128` if on Starter, or `mp3_44100_192` if on Creator.
- **Pre-flight fails on `<break>` tags:** Remove SSML `<break>` tags when using `eleven_v4` or `eleven_v3`; use ellipses (`...`) or sentence breaks instead.
- **`ffmpeg not found` with `--normalize`:** Install `ffmpeg` locally (`brew install ffmpeg` / `apt install ffmpeg`); your raw ElevenLabs audio is still saved without wasting credits.
