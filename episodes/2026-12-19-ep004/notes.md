# Notes: 2026-12-19-ep004

- Run plan: stop_after 3 (audio), publish none. Owner asked: no animation, thumbnail, QA or render.
- Antigravity not available in this run; the producer (Claude) did research. topic_pick auto: topic 1, Bank of Vernal (85.9).
- Claims 1-8 recorded. Brick count hedged to the USPS Historian figure (~15,000, ~37 tons); retellings say 80,000.
- First viewer cold read: pass (notes: B05 has many numbers; "narrow-gauge" is jargon; B02 a little flat); addressed in the re-direct.
- script_lock passed 2026-12-19 by the owner (picked narrator Jason). Take 1 (Jason, 60 s, 497 credits) judged robotic by
  the owner. Root cause and fixes: docs/reference/voice-direction.md.
- Script re-directed (13 tone tags, two capitalised words, B05 tied to straight-line pricing, tonnage dropped) and re-locked
  on the owner's ask to improve and regenerate; viewer re-read: pass, B05 fixed after it (see viewer_read.json).
- Excerpt tests (868 credits): Jason/Nathan/Michael C. Vincent, original vs directed text, stability 0.5 vs 0.3.
  Listening pack and measures: /mnt/project-files/cog-and-code/bank-of-vernal/listening/.
- Narrator re-cast: Nathan "A Top Narrator VO PRO" (u4HtmbcjVZVpiJLQ2GZn), stability 0.3, similarity 0.8. Owner can switch back.
- Narration take 2 (current): 62.2 s, 1,160 characters, 580 credits. Take 1: 60.0 s, 994 characters, 497 credits. Both made through the ElevenLabs connector because no
  ELEVENLABS_API_KEY was available to `cog-voice` (take 1 on connector default settings, take 2 with stability 0.3 and
  similarity 0.8 set on the node). Word timings come from ElevenLabs speech-to-text (eleven_scribe_v1) on the take.
- Transcript check: faster-whisper base.en could not be downloaded here (huggingface.co not reachable), so words.json's check
  used the Scribe transcript, which followed the script word for word. That is not independent: re-run `cog-align` on a machine
  with base.en before animation.
- Delivery (take 2, as generated): 2 minors before the pacing measures existed (pause CV 0.21, phrase loudness std 1.36 dB);
  phrase pitch spread 2.89 st vs 2.28 for take 1. The owner judged it acceptable but rushed.
- Pacing (2026-12-19, 0 credits): `python -m cogandcode.audio.pacing --episode 2026-12-19-ep004` opened 21 pauses
  (+4.48 s): 62.2 s -> 66.7 s, 176 -> 164 words/min, median beat pause 0.37 -> 0.83 s, sentence pause 0.36 -> 0.45 s.
  voice.mp3 is the untouched take; voice.wav is paced; originals kept as voice.raw.wav and *.raw.json.
- Delivery (paced take 2): pass, 1 minor (phrase loudness std 1.35 dB); pause CV 0.43.
- Mix: D mixolydian 98 BPM procedural score, 16 procedural SFX retimed to take 2 and shifted with the pauses; rebuilt on
  the paced voice: -14 LUFS, -3.2 dBTP, masking pass.
- Stage 3 validated; stopped after stage 3 as planned. Waits on `audio_listen` (owner listens to audio/mix/mix.wav). WAVs are
  gitignored: rebuild voice.wav from voice.mp3 (48 kHz mono pcm_s24le), run the pacing step (it restores the raw
  timings and reproduces the same paced files), then `cog-audio render 2026-12-19-ep004`.
- Fast tests (after pacing): 81 pass, 2 fail. test_install_permissions_dry_run_and_merge fails on main too; test_clean_episode_id_creation_*
  expects the next new Short to be ep004, so it fails once a real ep004 exists in the catalog.
- To continue later: `cog gate pass 2026-12-19-ep004 audio_listen --by user`, then
  `cog episode set 2026-12-19-ep004 --options '{"stop_after": null}'` and start stage 4.
