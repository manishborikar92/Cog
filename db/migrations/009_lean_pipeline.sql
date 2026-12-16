-- Cog & Code — schema v9: Lean, one-pass, story-driven duration pipeline (v6).
-- * Removes the 20s/40s artificial floor on duration_target_s (remains optional, capped only by YouTube's 180s Short limit).
-- * Consolidates historical episodes (ep001-ep003) and stage_runs onto the 6+1 stage numbering:
--     1 research, 2 script, 3 audio, 4 animation, 5 qa, 6 publish, 7 retro.
-- Applied cleanly in one transaction by `cog db migrate` (with automatic pre/post backups).

ALTER TABLE episodes DROP CONSTRAINT IF EXISTS episodes_duration_target_s_check;
ALTER TABLE episodes ADD CONSTRAINT episodes_duration_target_s_check
    CHECK (duration_target_s IS NULL OR duration_target_s BETWEEN 1 AND 180);

ALTER TABLE episodes DROP CONSTRAINT IF EXISTS episodes_current_stage_check;
ALTER TABLE stage_runs DROP CONSTRAINT IF EXISTS stage_runs_stage_check;

UPDATE stage_runs
SET stage = CASE stage
    WHEN 1 THEN 1
    WHEN 2 THEN 1
    WHEN 3 THEN 1
    WHEN 4 THEN 2
    WHEN 5 THEN 3
    WHEN 6 THEN 4
    WHEN 7 THEN 4
    WHEN 8 THEN 5
    WHEN 9 THEN 6
    WHEN 10 THEN 7
    ELSE LEAST(stage, 7)
END;

UPDATE episodes
SET current_stage = CASE current_stage
    WHEN 1 THEN 1
    WHEN 2 THEN 1
    WHEN 3 THEN 1
    WHEN 4 THEN 2
    WHEN 5 THEN 3
    WHEN 6 THEN 4
    WHEN 7 THEN 4
    WHEN 8 THEN 5
    WHEN 9 THEN 6
    WHEN 10 THEN 7
    ELSE LEAST(current_stage, 7)
END;

ALTER TABLE episodes ADD CONSTRAINT episodes_current_stage_check CHECK (current_stage BETWEEN 1 AND 7);
ALTER TABLE stage_runs ADD CONSTRAINT stage_runs_stage_check CHECK (stage BETWEEN 1 AND 7);

COMMENT ON COLUMN episodes.duration_target_s IS 'Optional runtime hint (<= 180 s); organic story pacing decides length';
COMMENT ON COLUMN episodes.current_stage IS '1-6 = active pipeline stage; 7 = published/scheduled, single +7d retro pending';
COMMENT ON COLUMN stage_runs.stage IS '1 research, 2 script, 3 audio, 4 animation, 5 qa, 6 publish, 7 retro';
