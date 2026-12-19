-- Cog & Code — schema v10: add audio_listen owner gate and functional comments.
-- Preserves single active English narrator constraint (voices_one_active_narrator).
-- Applied cleanly by `cog db migrate`.

ALTER TABLE gates DROP CONSTRAINT IF EXISTS gates_gate_check;
ALTER TABLE gates ADD CONSTRAINT gates_gate_check
    CHECK (gate IN ('topic_pick', 'script_lock', 'audio_listen', 'final_approval'));

COMMENT ON COLUMN episodes.current_stage IS 'Internal order: 1 research, 2 story, 3 audio, 4 animation/thumbnail, 5 qa, 6 publish, 7 retro';
COMMENT ON COLUMN stage_runs.stage IS 'Internal order: 1 research, 2 story, 3 audio, 4 animation, 5 qa, 6 publish, 7 retro';
COMMENT ON TABLE voices IS 'English narrator voice registry; voices_one_active_narrator enforces one active narrator';
