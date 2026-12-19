# Notes: 2026-12-19-ep004

- Run plan: stop_after 3 (audio), publish none. Owner asked: no animation, thumbnail, QA or render.
- Antigravity not available in this run; the producer (Claude) did research. topic_pick auto: topic 1, Bank of Vernal (85.9).
- Claims 1-8 recorded. Brick count hedged to the USPS Historian figure (~15,000, ~37 tons); retellings say 80,000.
- Viewer cold read: pass (notes: B05 has many numbers; "narrow-gauge" is jargon; B02 a little flat). Not revised.
- script_lock passed 2026-12-19 by the owner (picked narrator Jason). Narrator registered: Jason - Warm American Storyteller
  (FmtiHEcHpocK7YiZwa46), eleven_v4.
- Narration: one take, 60.0 s, 994 characters, 497 credits charged. Made through the ElevenLabs connector because no
  ELEVENLABS_API_KEY was available to `cog-voice`, so voice settings were the connector defaults and there is no native
  with-timestamps alignment. Word timings come from ElevenLabs speech-to-text (eleven_scribe_v1) on the take.
- Transcript check: faster-whisper base.en could not be downloaded here (huggingface.co not reachable), so words.json's check
  used the Scribe transcript, which followed the script word for word. That is not independent: re-run `cog-align` on a machine
  with base.en before animation.
- Mix: D mixolydian 98 BPM procedural score, 16 procedural SFX; -14.0 LUFS, -3.1 dBTP, ducking 9.3 dB, masking pass.
- Stage 3 validated; stopped after stage 3 as planned. Waits on `audio_listen` (owner listens to audio/mix/mix.wav; WAVs are
  gitignored, rebuild with `cog-audio render 2026-12-19-ep004`).
- Fast tests: 74 pass, 2 fail. test_install_permissions_dry_run_and_merge fails on main too; test_clean_episode_id_creation_*
  expects the next new Short to be ep004, so it fails once a real ep004 exists in the catalog.
- To continue later: `cog gate pass 2026-12-19-ep004 audio_listen --by user`, then
  `cog episode set 2026-12-19-ep004 --options '{"stop_after": null}'` and start stage 4.
