-- Cog & Code — schema v4: simplification (plan revision 3, section I; owner-approved 2026-12-09).
-- * Style families are removed: every episode invents its own look in 04_script/direction.md.
-- * episode_visuals keeps only what the measured anti-repetition check needs: a short direction summary and
--   the dHashes of the episode's key frames. Short #1's taxonomy row is folded into its summary as history.
-- * Stages 1-2 are written by code (cog-conductor start), so a stage run may have the runner 'auto'.
-- Applied by `cog db migrate` inside one transaction (with a backup before and after).

-- views that read the old columns are rebuilt at the end
DROP VIEW IF EXISTS v_channel_brief;
DROP VIEW IF EXISTS v_short_performance;
DROP VIEW IF EXISTS v_recent_visuals;

ALTER TABLE episode_visuals ADD COLUMN direction_summary text;
ALTER TABLE episode_visuals ADD COLUMN keyframe_hashes text[] NOT NULL DEFAULT '{}';
UPDATE episode_visuals SET direction_summary =
    concat_ws('; ', 'family ' || family_primary, 'palette ' || palette_variant, 'hero motif ' || hero_motif,
              'signature shot ' || signature_shot, 'novelty ' || novelty_element);
ALTER TABLE episode_visuals ALTER COLUMN direction_summary SET NOT NULL;
ALTER TABLE episode_visuals
    DROP COLUMN family_primary,
    DROP COLUMN family_secondary,
    DROP COLUMN palette_variant,
    DROP COLUMN hero_motif,
    DROP COLUMN signature_shot,
    DROP COLUMN novelty_element;
COMMENT ON COLUMN episode_visuals.direction_summary IS 'one paragraph from 04_script/direction.md: palette, light, motion language, set pieces';
COMMENT ON COLUMN episode_visuals.keyframe_hashes IS '64-bit dHash (hex) of each key frame; compared with recent Shorts by cog visual check';

DROP TABLE style_families;

ALTER TABLE stage_runs DROP CONSTRAINT IF EXISTS stage_runs_runner_check;
ALTER TABLE stage_runs ADD CONSTRAINT stage_runs_runner_check CHECK (runner IN ('claude', 'antigravity', 'auto'));

CREATE VIEW v_recent_visuals AS
SELECT v.*, e.pillar, e.created_at AS episode_created_at
FROM episode_visuals v
JOIN episodes e ON e.id = v.episode_id
WHERE e.kind = 'short'
ORDER BY e.created_at DESC
LIMIT 20;

CREATE VIEW v_short_performance AS
SELECT e.id AS episode_id, e.pillar, t.title AS topic, vis.direction_summary, vid.youtube_video_id, vid.publish_at,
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
