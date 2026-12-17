-- Minimal PostgreSQL schema for Cog & Code topic and story deduplication.

CREATE EXTENSION IF NOT EXISTS pg_trgm;

CREATE TABLE IF NOT EXISTS covered_topics (
    id               bigserial PRIMARY KEY,
    episode_id       text NOT NULL UNIQUE,
    youtube_video_id text UNIQUE,
    title            text NOT NULL,
    story_summary    text NOT NULL,
    published_at     timestamptz NOT NULL DEFAULT now(),
    search           tsvector GENERATED ALWAYS AS (
                         to_tsvector('english', coalesce(title, '') || ' ' || coalesce(story_summary, ''))
                     ) STORED
);

CREATE INDEX IF NOT EXISTS covered_topics_search_idx ON covered_topics USING gin (search);
CREATE INDEX IF NOT EXISTS covered_topics_title_trgm_idx ON covered_topics USING gin (title gin_trgm_ops);
CREATE INDEX IF NOT EXISTS covered_topics_summary_trgm_idx ON covered_topics USING gin (story_summary gin_trgm_ops);
