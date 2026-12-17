# AGENTS.md — Cog & Code

**Cog & Code (`@cogandcode`)** makes original, story-driven YouTube Shorts (`<= 180 s`, 1080×1920) about hidden mechanics, engineering tricks, and clever systems inside everyday things, written for curious adults with no background in the subject.

## Essential Rules

1. **Avoid duplicate topics/stories using PostgreSQL (`covered_topics`).**
   - Always check `covered_topics` in `local-postgres` before proposing or writing a new story (check both titles and `story_summary` similarity, because two different titles can explain the same underlying mechanism).
   - After publishing a new video via `cog-yt`, insert its record into `covered_topics`.
2. **Owner confirmation before spending credits or touching YouTube.**
   - Run `cog-voice preflight` (0 credits) first and get explicit approval before running `cog-voice generate`, `cast`, or `voices design`.
   - Run `cog-yt ... --dry-run` before uploads, updates, scheduling, or deletes, and never run `cog-yt videos upload` (or `delete`) without explicit owner approval. Never upload directly as `public`; schedule via `--privacy private --publish-at "<ISO8601>"` (IST `+05:30` default if unspecified).
3. **Secrets & backups.**
   - `.env.local` (and any backup files in `%USERPROFILE%\.config\cog-and-code\`) stay strictly out of git and chat output.
4. **Git safety.**
   - Never run `git add`, `git commit`, or `git push` unless explicitly authorized in the current turn. Keep local renders/WAVs out of git.

## PostgreSQL Topic Deduplication

Schema lives in [`db/schema.sql`](db/schema.sql) (`covered_topics` table with `pg_trgm` + full-text `tsvector` GIN indexes). Access via Docker `psql` as `cogandcode_app` (ensure `docker start local-postgres` if stopped):

```powershell
# List all covered stories
docker exec local-postgres psql -U cogandcode_app -d cogandcode -c "SELECT episode_id, youtube_video_id, title, story_summary, published_at FROM covered_topics ORDER BY published_at;"

# Check similarity against a proposed story or angle
docker exec local-postgres psql -U cogandcode_app -d cogandcode -c "SELECT episode_id, title, round(similarity(story_summary, '<proposed summary>')::numeric, 3) AS sim, round(ts_rank_cd(search, websearch_to_tsquery('english', '<keywords>'))::numeric, 3) AS fts FROM covered_topics ORDER BY sim DESC LIMIT 5;"

# Record a newly published Short
docker exec local-postgres psql -U cogandcode_app -d cogandcode -c "INSERT INTO covered_topics (episode_id, youtube_video_id, title, story_summary, published_at) VALUES ('<episode_id>', '<yt_id>', '<title>', '<1-3 sentence core mechanism & twist>', '<ISO8601>');"
```

## Available Tools & References

| Tool / Area | Purpose | Reference |
| --- | --- | --- |
| `cog-yt` | YouTube Data v3 & Analytics v2 CLI (auth, upload/schedule, thumbnails, captions, search, analytics) | [`docs/reference/yt-cli.md`](docs/reference/yt-cli.md) |
| `cog-voice` | ElevenLabs TTS CLI (narrator `Archel` `iLODXmmvhNvcXUUOnMgO`, `eleven_v4`; preflight, generate, cast, history, dicts) | [`docs/reference/elevenlabs-cli.md`](docs/reference/elevenlabs-cli.md) |
| Setup | Windows `.venv`, PostgreSQL container, OAuth, API keys | [`docs/SETUP.md`](docs/SETUP.md) |
| Branding & Archive | Channel art in [`assets/branding/`](assets/branding/); published Short archives in [`episodes/`](episodes/) | — |
