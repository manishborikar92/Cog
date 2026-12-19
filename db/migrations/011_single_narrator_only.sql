-- Cog & Code — schema v11: enforce single English narrator role only (no character voice rows).
-- Preserves voices_one_active_narrator unique index.

ALTER TABLE voices DROP CONSTRAINT IF EXISTS voices_role_check;
ALTER TABLE voices ADD CONSTRAINT voices_role_check CHECK (role = 'narrator');
COMMENT ON TABLE voices IS 'Single English narrator voice registry; character-specific voices are prohibited';
