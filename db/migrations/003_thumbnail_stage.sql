-- Cog & Code — schema v3: thumbnail becomes its own stage (owner decision, 2026-12-09).
-- New numbering: 1 analysis, 2 pillar, 3 research, 4 script, 5 audio, 6 animation, 7 thumbnail, 8 qa,
-- 9 publish, 10 retro (current_stage 10 = published, retros pending).
-- Applied by `cog db migrate` inside one transaction (with a backup before and after).

ALTER TABLE episodes DROP CONSTRAINT IF EXISTS episodes_current_stage_check;
ALTER TABLE stage_runs DROP CONSTRAINT IF EXISTS stage_runs_stage_check;

-- shift the old QA (7), publish (8) and retro (9) stages up by one
UPDATE stage_runs SET stage = stage + 1 WHERE stage >= 7;
UPDATE episodes SET current_stage = current_stage + 1 WHERE current_stage >= 7;

ALTER TABLE episodes ADD CONSTRAINT episodes_current_stage_check CHECK (current_stage BETWEEN 1 AND 10);
ALTER TABLE stage_runs ADD CONSTRAINT stage_runs_stage_check CHECK (stage BETWEEN 1 AND 10);

-- the stage folders moved with the numbers (cog migrates the episode folders to match)
UPDATE assets SET path = replace(path, '/08_publish/', '/09_publish/') WHERE path LIKE '%/08_publish/%';
UPDATE assets SET path = replace(path, '/07_qa/', '/08_qa/') WHERE path LIKE '%/07_qa/%';
UPDATE assets SET path = replace(path, '/06_animation/thumbnail/', '/07_thumbnail/') WHERE path LIKE '%/06_animation/thumbnail/%';

COMMENT ON COLUMN episodes.current_stage IS '1-9 = next stage to run; 10 = published, retros pending';
COMMENT ON COLUMN stage_runs.stage IS '1 analysis, 2 pillar, 3 research, 4 script, 5 audio, 6 animation, 7 thumbnail, 8 qa, 9 publish, 10 retro';
