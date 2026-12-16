# Asset policy: zero AI-generated media and paid voice

**Status:** binding for every developer and agent (Claude Code and Antigravity). **Licensed, human-made CC0 and royalty-free assets are now allowed**, each with its licence recorded; AI-generated media stays banned.

## 1. What may make what

| Asset | Allowed | Banned |
| --- | --- | --- |
| **Voice** (the narrator, speaking characters) | **ElevenLabs only**, after the script lock, as one generation run per episode. Voices come from the ElevenLabs Voice Library (licensed by their owners for this use) or from Voice Design. | Draft or test calls on unlocked scripts; cloning a voice ourselves; any voice presented as, or imitating, a specific real person |
| **Music and beds** | Human-composed tracks from a curated library under CC0 or a royalty-free licence that allows YouTube use (for example the YouTube Audio Library); procedural synthesis in `src/cogandcode/audio/` | Any AI music (ElevenLabs Music, Suno, Udio, …); tracks without a recorded licence |
| **SFX** | Human-recorded CC0 or royalty-free library sounds, tagged in the studio library; procedural synthesis in `src/cogandcode/audio/` | ElevenLabs Sound Effects or any AI SFX generator |
| **Visuals, 3D sets, characters, diagrams** | Code: HyperFrames (HTML/CSS/SVG/Canvas/GSAP/Three.js); human-made CC0 or royalty-free 3D kits and art parts (for example Kenney, Quaternius, Open Peeps), assembled and lit by us | Any AI image, video or 3D model; stock footage or photos |
| **VFX, transitions, grading** | GSAP, SVG and CSS filters, Canvas, GLSL shaders, FFmpeg filtergraphs | AI VFX, AI upscalers or frame interpolators, external paid video APIs |
| **Fonts** | Open-licence (OFL), self-hosted in `render/brand/fonts/` | Remote font CDNs at render time; unlicensed fonts |

**Hard rule:** ElevenLabs is used for spoken voice only. No agent calls ElevenLabs, or any other AI or paid media API, for images, video, music, SFX or VFX. **Every library or kit is downloaded only after the owner approves it by name**, and a refused download is never routed around.

**Skills that break this rule are blocked for this project.** The globally installed `media-use` and `style-sampling` skills can fetch or generate AI or stock media. Agents in this repo must never invoke them (see `AGENTS.md`). Remote media URLs in scene code fail QA.

## 2. Provenance

Every non-code file that reaches a render is registered:

```powershell
.venv\Scripts\cog.exe asset add <path> --episode <id> --kind <sfx|bgm|stem|font|voice> --origin <code|cc0_stem|elevenlabs|font_ofl> --licence "<licence and source URL>"
```

- `origin` must be one of `code`, `cc0_stem`, `elevenlabs`, `font_ofl`, `cc0_library` (CC0 packs such as Kenney) or `royalty_free_library` (royalty-free packs that allow monetised YouTube use: Sonniss, the YouTube Audio Library). The last two came with migration 008 (2026-12-13).
- The SHA-256 of each file is stored. QA's provenance check fails a render that uses an unregistered or remote file.
- CC0 stems live only in `assets/audio/cc0/`. Each one has a sidecar `.json` with its source URL, licence and download date. The studio libraries keep the same sidecar for every file.

## 3. Voice generation protocol

Credits are finite, and a regeneration wastes budget. Every episode follows these steps:

1. **Research the model first.** Before you format the script for TTS, check the current official ElevenLabs docs for the latest suitable speech model. Confirm the model ID, the supported tags and pause syntax, the pronunciation controls and the character limits. Never assume an older model's conventions still apply.
2. **Lock the script.** `02_script/script.md` passes the script checks in the [writer skill](../../.agents/skills/writer/SKILL.md), `cog-voice preflight` passes, and `viewer` completes its single cold read. Then `cog gate pass <id> script_lock` stores the script's hash.
3. **Gate.** Generation spends credits, so it is a paid gate. It runs **once** only after `script_lock` passes.
4. **One run per episode + local alignment.** `cog-voice cast` generates every line in one run, writing to `03_audio/voice/`. Then `cog-align <id>` verifies transcript fidelity locally via `faster-whisper` and writes canonical `03_audio/voice/words.json` and `captions.srt`:
   - `03_audio/voice/segments/` and the assembled `voice.wav`;
   - `voice_timeline.json`, `words.json` (`cog-align`), `captions.srt`, and lockfile `metadata.json`.

   The run is recorded with `cog voice record-generation`.
5. **Checks before use:**
   - local Whisper transcript fidelity (`cog-align`, no clipping/truncation/missing words);
   - pacing cleanly matching beats without rushing;
   - consistency with the narrator's voice;
   - technical: `-14 LUFS`, `<= -1 dBTP`, zero word masking in `03_audio/mix/mix_report.json`.

**Corrective regeneration** happens only after explicit owner approval if a critical flaw requires it—never loop automated retries. There is no stand-in TTS animatic voice step.

### Voice cast

| Voice | Use | How it is chosen |
| --- | --- | --- |
| **Narrator** | Every Short; off-screen only | One voice chosen by the owner: a library voice or one from ElevenLabs Voice Design (paid, owner-approved from previews). It is stored with `cog voice add --role narrator`, and only one narrator can be active. Since 2026-12-10 it is the library voice "Archel – Calm, Clear Narrator" (`iLODXmmvhNvcXUUOnMgO`). |
| **Characters** | Speaking story characters | The recurring cast's voices are made once with Voice Design (a paid step the owner approves) and kept fixed; until then, library voices. Never presented as, or imitating, a specific real person. |

## 4. Checklist before any render is accepted

- [ ] No AI image, video, music, SFX or VFX call anywhere in the episode or the pipeline.
- [ ] The latest ElevenLabs model docs were checked before the script was formatted for TTS.
- [ ] The script lock passed (hash stored) before the single generation run.
- [ ] Voice was generated once, its lockfile and `voice_generations` row exist, and it passed the five checks.
- [ ] Every SFX, bed, kit, art part, animation and transition is code, or a registered human-made CC0 or royalty-free file with its licence.
- [ ] Every non-code file has an `assets` row, and the scene code references no remote URL.
- [ ] Script, story, scene source, stems and captions are in the episode folder.
