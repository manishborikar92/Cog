-- Cog & Code — schema v1 (approved plan, 2026-12-08).
-- Applied by `cog db migrate` inside one transaction. Plain SQL, no ORM.
-- Write path: cog (`src/cogandcode/cli/cog.py`) only. Agents never run raw SQL.

-- ---------------------------------------------------------------- episodes & runs
CREATE TABLE episodes (
    id                text PRIMARY KEY,                 -- 2026-12-09-ep001-elevator-buttons
    slug              text NOT NULL,
    kind              text NOT NULL DEFAULT 'short' CHECK (kind IN ('short', 'trial', 'style_test', 'dry_run')),
    status            text NOT NULL DEFAULT 'active'
                      CHECK (status IN ('active', 'awaiting_gate', 'paused', 'scheduled', 'published', 'abandoned')),
    current_stage     smallint NOT NULL DEFAULT 1 CHECK (current_stage BETWEEN 1 AND 9),  -- 9 = done
    pillar            text CHECK (pillar IN ('A', 'B', 'C', 'D')),
    topic_id          bigint,
    duration_target_s numeric(6, 1) CHECK (duration_target_s IS NULL OR duration_target_s BETWEEN 20 AND 180),
    folder_path       text NOT NULL,
    prompt            text,                              -- the prompt that started the run
    options           jsonb NOT NULL DEFAULT '{}'::jsonb, -- routing, stops, publish action, no_review, wordless
    retro_due         jsonb NOT NULL DEFAULT '{}'::jsonb, -- {"48h": "...", "7d": "..."}
    created_at        timestamptz NOT NULL DEFAULT now(),
    updated_at        timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE stage_runs (
    id                  bigserial PRIMARY KEY,
    episode_id          text NOT NULL REFERENCES episodes (id) ON DELETE CASCADE,
    stage               smallint NOT NULL CHECK (stage BETWEEN 1 AND 9),  -- 9 = retro
    runner              text NOT NULL CHECK (runner IN ('claude', 'antigravity')),
    status              text NOT NULL DEFAULT 'running'
                        CHECK (status IN ('running', 'failed', 'validated', 'invalid', 'superseded')),
    attempt             smallint NOT NULL DEFAULT 1,
    started_at          timestamptz NOT NULL DEFAULT now(),
    finished_at         timestamptz,
    agy_conversation_id text,
    tokens              jsonb,
    cost_usd            numeric(10, 4),
    validation          jsonb,
    notes               text
);
CREATE INDEX stage_runs_episode_idx ON stage_runs (episode_id, stage, attempt);

CREATE TABLE gates (
    id          bigserial PRIMARY KEY,
    episode_id  text NOT NULL REFERENCES episodes (id) ON DELETE CASCADE,
    gate        text NOT NULL CHECK (gate IN ('topic_pick', 'script_lock', 'final_approval')),
    mode        text NOT NULL DEFAULT 'pause' CHECK (mode IN ('pause', 'auto')),
    status      text NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'passed', 'rejected')),
    decided_by  text CHECK (decided_by IN ('user', 'auto')),
    decided_at  timestamptz,
    note        text,
    script_hash text,
    UNIQUE (episode_id, gate)
);

-- ---------------------------------------------------------------- research
CREATE TABLE topics (
    id                bigserial PRIMARY KEY,
    title             text NOT NULL,
    pillar            text CHECK (pillar IN ('A', 'B', 'C', 'D')),
    mechanism_summary text NOT NULL,
    status            text NOT NULL DEFAULT 'candidate' CHECK (status IN ('candidate', 'selected', 'used', 'rejected')),
    scores            jsonb NOT NULL DEFAULT '{}'::jsonb,
    total_score       numeric(5, 2),
    episode_id        text REFERENCES episodes (id) ON DELETE SET NULL,
    search            tsvector GENERATED ALWAYS AS (
                          to_tsvector('english', coalesce(title, '') || ' ' || coalesce(mechanism_summary, ''))
                      ) STORED,
    created_at        timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX topics_search_idx ON topics USING gin (search);
CREATE INDEX topics_summary_trgm_idx ON topics USING gin (mechanism_summary gin_trgm_ops);
CREATE INDEX topics_title_trgm_idx ON topics USING gin (title gin_trgm_ops);
ALTER TABLE episodes ADD CONSTRAINT episodes_topic_fk FOREIGN KEY (topic_id) REFERENCES topics (id) ON DELETE SET NULL;

CREATE TABLE sources (
    id          bigserial PRIMARY KEY,
    url         text NOT NULL UNIQUE,
    publisher   text,
    title       text,
    accessed_at date NOT NULL DEFAULT current_date
);

CREATE TABLE claims (
    id         bigserial PRIMARY KEY,
    episode_id text NOT NULL REFERENCES episodes (id) ON DELETE CASCADE,
    text       text NOT NULL,
    confidence text NOT NULL DEFAULT 'high' CHECK (confidence IN ('high', 'medium', 'low')),
    beat_id    text,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE claim_sources (
    claim_id  bigint NOT NULL REFERENCES claims (id) ON DELETE CASCADE,
    source_id bigint NOT NULL REFERENCES sources (id) ON DELETE CASCADE,
    PRIMARY KEY (claim_id, source_id)
);

-- ---------------------------------------------------------------- voice
CREATE TABLE voices (
    id                  bigserial PRIMARY KEY,
    role                text NOT NULL CHECK (role IN ('narrator', 'character')),
    name                text NOT NULL,
    elevenlabs_voice_id text NOT NULL,
    model               text,
    settings            jsonb NOT NULL DEFAULT '{}'::jsonb,
    dictionary_id       text,
    active              boolean NOT NULL DEFAULT true,
    created_at          timestamptz NOT NULL DEFAULT now(),
    UNIQUE (elevenlabs_voice_id)
);
CREATE UNIQUE INDEX voices_one_active_narrator ON voices (role) WHERE role = 'narrator' AND active;

CREATE TABLE voice_generations (
    id         bigserial PRIMARY KEY,
    episode_id text REFERENCES episodes (id) ON DELETE SET NULL,
    voice_id   bigint REFERENCES voices (id),
    characters integer NOT NULL,
    credits    integer,
    lock_hash  text NOT NULL,
    reason     text NOT NULL,                 -- 'initial' or a written corrective reason
    created_at timestamptz NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------- visuals & assets
CREATE TABLE style_families (
    id         bigserial PRIMARY KEY,
    name       text NOT NULL UNIQUE,          -- folder name in render/families/
    title      text NOT NULL,
    version    text NOT NULL DEFAULT '1.0',
    status     text NOT NULL DEFAULT 'testing' CHECK (status IN ('testing', 'approved', 'retired')),
    bgm_preset text,
    best_for   text
);

CREATE TABLE episode_visuals (
    episode_id           text PRIMARY KEY REFERENCES episodes (id) ON DELETE CASCADE,
    family_primary       text NOT NULL REFERENCES style_families (name),
    family_secondary     text REFERENCES style_families (name),
    palette_variant      text NOT NULL,
    hero_motif           text NOT NULL,
    signature_shot       text NOT NULL,
    novelty_element      text NOT NULL,
    on_screen_characters text[] NOT NULL DEFAULT '{}',
    created_at           timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE assets (
    id         bigserial PRIMARY KEY,
    episode_id text REFERENCES episodes (id) ON DELETE CASCADE,
    path       text NOT NULL,
    kind       text NOT NULL,                 -- voice, sfx, bgm, mix, render, thumbnail, font, stem, image
    origin     text NOT NULL CHECK (origin IN ('code', 'cc0_stem', 'elevenlabs', 'font_ofl')),
    licence    text NOT NULL,
    sha256     text NOT NULL,
    bytes      bigint,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (path, sha256)
);

-- ---------------------------------------------------------------- QA & publishing
CREATE TABLE qa_runs (
    id         bigserial PRIMARY KEY,
    episode_id text NOT NULL REFERENCES episodes (id) ON DELETE CASCADE,
    round      smallint NOT NULL DEFAULT 1,
    automated  jsonb NOT NULL DEFAULT '{}'::jsonb,
    verdict    text NOT NULL CHECK (verdict IN ('pass', 'fail', 'escalated')),
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE qa_findings (
    id          bigserial PRIMARY KEY,
    qa_run_id   bigint NOT NULL REFERENCES qa_runs (id) ON DELETE CASCADE,
    severity    text NOT NULL CHECK (severity IN ('blocker', 'major', 'minor')),
    category    text NOT NULL,
    description text NOT NULL,
    status      text NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'fixed', 'wontfix'))
);

CREATE TABLE videos (
    id               bigserial PRIMARY KEY,
    youtube_video_id text NOT NULL UNIQUE,
    episode_id       text REFERENCES episodes (id) ON DELETE SET NULL,
    title            text NOT NULL,
    description      text,
    tags             text[] NOT NULL DEFAULT '{}',
    privacy          text NOT NULL,
    publish_at       timestamptz,
    receipt          jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at       timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE metric_snapshots (
    id                  bigserial PRIMARY KEY,
    video_id            bigint NOT NULL REFERENCES videos (id) ON DELETE CASCADE,
    "window"            text NOT NULL CHECK ("window" IN ('48h', '7d', '28d')),
    views               bigint,
    engaged_views       bigint,
    avg_view_pct        numeric(6, 2),
    avg_view_duration_s numeric(8, 2),
    likes               bigint,
    subs_gained         bigint,
    tier1_share         numeric(5, 4),
    raw                 jsonb NOT NULL DEFAULT '{}'::jsonb,
    pulled_at           timestamptz NOT NULL DEFAULT now(),
    UNIQUE (video_id, "window")
);

CREATE TABLE manual_metrics (
    id                  bigserial PRIMARY KEY,
    video_id            bigint NOT NULL REFERENCES videos (id) ON DELETE CASCADE,
    stayed_to_watch_pct numeric(5, 2),
    note                text,
    entered_at          timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE learnings (
    id          bigserial PRIMARY KEY,
    statement   text NOT NULL,
    evidence    jsonb NOT NULL DEFAULT '[]'::jsonb,
    sample_size integer NOT NULL DEFAULT 0,
    status      text NOT NULL DEFAULT 'hypothesis' CHECK (status IN ('hypothesis', 'rule', 'retired')),
    created_at  timestamptz NOT NULL DEFAULT now(),
    updated_at  timestamptz NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------- views (agent context without SQL)
CREATE VIEW v_open_episodes AS
SELECT e.id, e.kind, e.status, e.current_stage, e.pillar, t.title AS topic,
       (SELECT string_agg(g.gate || ':' || g.status, ', ' ORDER BY g.id) FROM gates g WHERE g.episode_id = e.id) AS gates,
       (SELECT max(r.finished_at) FROM stage_runs r WHERE r.episode_id = e.id) AS last_activity,
       e.retro_due, e.created_at
FROM episodes e
LEFT JOIN topics t ON t.id = e.topic_id
WHERE e.status NOT IN ('published', 'abandoned') OR e.retro_due <> '{}'::jsonb;

CREATE VIEW v_recent_visuals AS
SELECT v.*, e.pillar, e.created_at AS episode_created_at
FROM episode_visuals v
JOIN episodes e ON e.id = v.episode_id
WHERE e.kind = 'short'
ORDER BY e.created_at DESC
LIMIT 20;

CREATE VIEW v_short_performance AS
SELECT e.id AS episode_id, e.pillar, t.title AS topic, vis.family_primary, vid.youtube_video_id, vid.publish_at,
       (SELECT ms.engaged_views FROM metric_snapshots ms WHERE ms.video_id = vid.id
        ORDER BY array_position(ARRAY['28d', '7d', '48h'], ms."window") LIMIT 1) AS engaged_views,
       (SELECT ms.avg_view_pct FROM metric_snapshots ms WHERE ms.video_id = vid.id
        ORDER BY array_position(ARRAY['28d', '7d', '48h'], ms."window") LIMIT 1) AS avg_view_pct
FROM episodes e
LEFT JOIN topics t ON t.id = e.topic_id
LEFT JOIN episode_visuals vis ON vis.episode_id = e.id
LEFT JOIN videos vid ON vid.episode_id = e.id
WHERE e.kind = 'short' AND e.status IN ('scheduled', 'published');

CREATE VIEW v_channel_brief AS
WITH last20 AS (
    SELECT * FROM v_short_performance ORDER BY publish_at DESC NULLS LAST LIMIT 20
)
SELECT
    (SELECT count(*) FROM v_short_performance) AS shorts_total,
    (SELECT coalesce(jsonb_object_agg(p, n), '{}'::jsonb)
       FROM (SELECT pillar AS p, count(*) AS n FROM last20 WHERE pillar IS NOT NULL GROUP BY pillar) x) AS pillar_mix_last20,
    (SELECT coalesce(jsonb_agg(to_jsonb(l) ORDER BY l.publish_at DESC NULLS LAST), '[]'::jsonb) FROM last20 l) AS last_shorts,
    (SELECT coalesce(jsonb_agg(to_jsonb(x)), '[]'::jsonb)
       FROM (SELECT * FROM v_short_performance WHERE engaged_views IS NOT NULL ORDER BY engaged_views DESC LIMIT 3) x) AS top_performers,
    (SELECT coalesce(jsonb_agg(to_jsonb(x)), '[]'::jsonb)
       FROM (SELECT * FROM v_short_performance WHERE engaged_views IS NOT NULL ORDER BY engaged_views ASC LIMIT 3) x) AS bottom_performers,
    (SELECT coalesce(jsonb_agg(jsonb_build_object('id', id, 'statement', statement, 'status', status, 'n', sample_size)
                               ORDER BY status, updated_at DESC), '[]'::jsonb)
       FROM learnings WHERE status <> 'retired') AS learnings;

-- ---------------------------------------------------------------- seed: the curated style families (plan, Layer 2)
INSERT INTO style_families (name, title, status, bgm_preset, best_for) VALUES
    ('illustrated-diorama', 'Illustrated Diorama', 'testing', 'diorama_night', 'Pillar C what-ifs, physics in the world'),
    ('blueprint-cutaway', 'Blueprint Cutaway', 'testing', 'blueprint_pulse', 'Pillar A mechanisms'),
    ('editorial-paper', 'Editorial Paper', 'testing', 'editorial_tick', 'Pillar D history and loopholes'),
    ('micro-world', 'Micro-world Characters', 'testing', 'microworld_bounce', 'Inside-things stories, systems with actors'),
    ('live-interface', 'Live Interface', 'testing', 'interface_glide', 'Pillar B apps and algorithms'),
    ('kinetic-type', 'Kinetic Type (accent)', 'testing', NULL, 'Stats and twists inside any family');
