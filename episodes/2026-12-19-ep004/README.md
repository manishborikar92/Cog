# 2026-12-19-ep004

Episode folder (creative files and local manifests). Summary synced in `episodes/catalog.json`.
Check state with `cog episode status 2026-12-19-ep004`.
Pipeline rules and numeric specs live in `AGENTS.md` and `docs/specs/canonical.md`.

| Folder | Role | Contract (checked by `cog validate 2026-12-19-ep004 <index>`) |
| --- | --- | --- |
| research/ | research | research/channel_brief.md, pillar_decision.md, topic_candidates.md, research_dossier.md; pillar + topic in episode.json + >= 3 claims (>= 2 independent sources) in research/claims.json; topic_pick gate |
| story/ | story | story/story.md, script.md, direction.md, storyboard.json (auto-generated), viewer_read.json (1 cold read); script_lock gate (SHA-256) |
| audio/ | audio | audio/voice/voice.wav, voice_timeline.json, words.json (ElevenLabs timing + base.en check), captions.srt (unless wordless); audio/mix/mix.wav & passing mix_report.json; generations.json + audio assets in assets.json; audio_listen owner gate before animation |
| animation/ | animation | animation/shot_plan.md, animation/scenes/index.html, scenes/data/timeline.js, render/final.mp4, visual fingerprint in episode.json; plus thumbnail/brief.md, designs/main/index.html, thumbnail.jpg & passing non-deferred thumbnail_report.json + asset in assets.json |
| qa/ | qa | qa/qa_report.md, checks.json, auto_findings.json, video_review.json (1 AI reviewer: antigravity OR claude, never both); passing entry in qa/history.json; publish/metadata.json, upload_plan.json & approval_packet.md ready for final_approval |
| publish/ | publish | final_approval gate; single scheduled private upload verified + video recorded in episode.json (unless publish=none); retro.md at episode root completes +7d post-publish retro |
| thumbnail/ | thumbnail (parallel) | Custom 1-design 9:16 HTML/SVG thumbnail + `thumbnail_report.json` |
| render/ | outputs (gitignored) | `picture.mp4`, `final.mp4` |
| retro.md | retro (+7d) | Single consolidated post-publish retrospective |
