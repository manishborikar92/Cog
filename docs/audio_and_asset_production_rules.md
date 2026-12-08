# Cog & Code (`@cogandcode`) — Audio Generation & Programmatic Asset Production Rules

**Document Role:** Authoritative Production Standard for All Developers & AI Agents  
**Effective Date:** December 8, 2026  
**Applies To:** All YouTube Shorts episodes, reusable rendering libraries, audio pipelines, and automation scripts in this repository  
**Related Docs:** `docs/cog_and_code_final_decisions.md` (Channel Strategy & Tech Stack) | `docs/cog_and_code_launch_plan.md` (Launch & Export Specs)

All developers and AI agents working on **Cog & Code** must follow these rules strictly without exception.

## 1. Strict Asset-Generation Restrictions (Zero-Waste Cost Policy)

To control API spending, prevent credit burn, and maintain 100% programmatic originality for YouTube Partner Program (YPP) compliance:

| Asset Category | Allowed Production Method | Prohibited Methods |
| :--- | :--- | :--- |
| **Voiceover Narration** | **ElevenLabs ONLY** (paid commercial tier, strict one-time generation per episode) | Unauthorized re-generations, draft/test API calls with unreviewed scripts |
| **Music & Background Beds** | **Programmatic synthesis & mixing** (code-generated audio, open-source DSP/DAW pipelines, verified royalty-free local stems) | ElevenLabs Music, Suno/Udio, or any paid AI music API; copyrighted commercial music |
| **Sound Effects (SFX)** | **Programmatic synthesis & procedural audio** (Python DSP, Web Audio API, Tone.js, FFmpeg filters) | ElevenLabs Sound Effects API, any TTS/AI SFX generator, or external paid audio APIs |
| **Visuals, Diagrams & 3D Scenes** | **100% code-rendered** (HyperFrames, Remotion, HTML/CSS/GSAP, SVG, Canvas, Three.js, Manim) | Any AI image-generation or AI video-generation model |
| **VFX, Transitions & Motion** | **Programmatic code & shaders** (GSAP timelines, CSS/SVG filters, WebGL/GLSL shaders, FFmpeg compositing) | AI VFX generators, AI upscalers/interpolators, or external paid video-processing APIs |

**Hard Rule:** **ElevenLabs is used exclusively for spoken voiceover narration.** Do not invoke ElevenLabs—or any other AI service or external paid API—to generate images, video clips, music, SFX, or VFX.

## 2. ElevenLabs Voiceover Generation Protocol

Because voiceover credits are finite and regeneration wastes budget, every episode's voiceover must follow this exact five-step workflow.

### Step 1: Research the Latest Model Before Every Prompt
- Always select the **latest suitable ElevenLabs speech model** available at the time of generation.
- **Never assume** that parameters, stability/style sliders, SSML syntax, pause tags, or prompting conventions from earlier ElevenLabs models apply to the current model.
- Before writing or formatting a voiceover prompt, consult the latest official ElevenLabs documentation for the active model to verify:
  - Supported model ID and language/accent strengths (neutral global English).
  - Supported expressive tags, punctuation behaviors, pause syntax, and pronunciation controls (e.g., phonetic respelling or pronunciation dictionaries).
  - Character limits, context-window behavior, and known pacing or prosody limitations.

### Step 2: Prepare & Optimize the Script Before Calling the API
- Finalize the full episode script (`episodes/epXX-.../script.md`) so it passes the 6-step curiosity-gap arc, 40–58 second target duration, and Friends Test *before* preparing the ElevenLabs input.
- Apply the **current model's documented prompting techniques** (exact punctuation, emphasis cues, phonetic spellings for technical terms/acronyms, and clean sentence cadence) to optimize delivery on the first attempt.
- Run a local pre-flight check (read aloud or local dry-run timing estimate at ~150–165 words/minute) to confirm:
  - Zero typos, awkward phrasing, or ambiguous pronunciations (e.g., numbers, units, brand names, math notation).
  - Exact target runtime fits within the episode's planned duration.

### Step 3: Mandatory Pre-Generation Review Gate
- **One-Time Generation Policy:** Treat ElevenLabs audio generation as a **strict one-time operation per video**.
- Developers and AI agents **must not** call the ElevenLabs API to "experiment," test rough drafts, or iterate live on unfinished scripts.
- Verify that the script, selected voice ID, latest model ID, and model-specific prompt formatting are completely finalized and approved before executing the single generation call.

### Step 4: Execute Single Generation & Archive Raw Output
- Generate the episode's voiceover **once** and immediately save the raw output stem and exact generation metadata (model ID, voice ID, settings, prompt text, timestamp) inside the episode folder (`episodes/epXX-.../audio/`) tracked in Git.

### Step 5: Post-Generation Quality Verification
Before accepting the generated voiceover into the render pipeline, inspect the audio file against all five gates:

1. **Audio Quality:** Clean signal, zero clipping, zero robotic artifacts, no truncated endings or breathing glitches.
2. **Pronunciation:** Every technical term, number, acronym, and proper noun is pronounced accurately in natural global English.
3. **Pacing & Timing:** Opening hook lands punchily in seconds 0–2, pauses align cleanly with visual reveals, and the final line supports a seamless loop back to Frame 1.
4. **Channel Consistency:** Matches Cog & Code's established narrator voice, tone (curious, crisp, authoritative), and energy across episodes.
5. **Technical Compliance:** Post-processed locally via FFmpeg to **48 kHz**, **AAC-LC Stereo 384 kbps** (in final MP4), integrated loudness **-14 LUFS**, true peak **≤ -1.0 dBTP**.

*Exception Handling:* If a genuine defect makes the audio unusable (e.g., severe mispronunciation or audio corruption), document the exact failure and root cause in the prompt before authorizing a single corrective regeneration—never loop automated retries blindly.

## 3. Programmatic Audio Production (Music & SFX)

All non-voice audio must be produced programmatically using local, zero-credit tools and reusable code modules:

- **Recommended Local Tooling:**
  - **Python DSP (`numpy`, `scipy`, `soundfile`, `pydub`):** Procedural synthesis of mechanical clicks, gear ticks, whooshes, risers, bass impacts, UI pops, harmonic chimes, and subtle ambient beds.
  - **Web Audio API / Tone.js:** Deterministic synth patches, algorithmic arpeggios, and interactive UI sound cues exported cleanly to WAV.
  - **FFmpeg Audio Filtergraph:** Deterministic mixing, sidechain ducking (ducking music/SFX cleanly under voiceover), EQ, high-pass filtering, limiting, and `-14 LUFS` loudness normalization (`loudnorm`).
- **Reusable Sound Library Architecture:**
  - Build and maintain a shared, version-controlled library of programmatic SFX generators (e.g., `audio_kit/sfx/` for mechanical ticks, gear ratchets, digital clicks, swooshes, reveal hits, and subtle pulse beds) parameterized by duration, pitch, and intensity so every episode can synthesize tailored cues with zero API cost.
- **Copyright & Licensing Guardrail:**
  - Never import copyrighted commercial tracks. Any optional non-synthesized stem must be locally stored, verified 100% copyright-free/CC0, and never trigger Content ID claims (essential to prevent global blocking on >60s Shorts).

## 4. Programmatic Visual & VFX Production

All visuals, animations, transitions, and effects must be created strictly through code:

- **Primary Visual Stack:** **HyperFrames** (HTML/CSS/GSAP + SVG + Three.js) or **Remotion + Three.js**, supplemented selectively with **Manim Community Edition** for precision math/geometry segments.
- **VFX & Transitions in Code:** Build camera zooms, motion blur, glow halos, particle systems, cutaway reveals, glitch/UI states, and seamless loop transitions programmatically using GSAP timelines, SVG filters, Canvas 2D, Three.js/GLSL shaders, or FFmpeg filtergraphs.
- **Modular Reuse Without Template Fatigue:** Share low-level primitives (camera rigs, diagram helpers, caption sync, audio-reactive triggers, safe-zone overlays) across episodes while authoring bespoke visual choreography per story so every Short remains demonstrably original under YouTube's **Inauthentic Content** policy.
- **Export Standard:** Render deterministically to **1080×1920 (9:16), 60 fps, H.264 High Profile (`yuv420p`, BT.709, ~12 Mbps VBR, closed GOP 30, 2 B-frames), MP4 `+faststart`**, keeping all visuals and kinetic captions inside YouTube's Shorts safe zone (`Top ≥ 200 px`, `Bottom ≥ 420 px`, `Right ≥ 140 px`, `Left ≥ 60 px`) with accompanying clean English `.srt` subtitles.

## 5. Mandatory Checklist for Developers & AI Agents

Before committing or rendering any episode, confirm every item below:

- [ ] **No banned AI calls:** Zero AI image, video, music, SFX, or VFX API calls exist in the episode code or pipeline.
- [ ] **Latest ElevenLabs model verified:** Official documentation for the active ElevenLabs model was consulted *before* drafting the narration prompt; no outdated model rules were assumed.
- [ ] **Pre-generation script lock:** Full script, pronunciation spellings, pacing, and model-specific prompt formatting were reviewed and approved before the single ElevenLabs call.
- [ ] **One-time generation respected:** Voiceover was generated once, stored in `episodes/epXX-.../audio/` with generation metadata, and verified for quality, pronunciation, pacing, consistency, and `-14 LUFS` loudness.
- [ ] **Programmatic SFX/Music/VFX:** All sound effects, background beds, animations, and transitions are generated and mixed programmatically using local libraries/FFmpeg with zero external API credits.
- [ ] **Git audit trail complete:** `script.md`, source code, audio stems, `.srt` captions, and final render config are cleanly organized and version-controlled.
