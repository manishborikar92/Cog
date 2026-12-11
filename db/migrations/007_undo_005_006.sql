-- Cog & Code — schema v7: undo two short-lived migrations (owner decision, 2026-12-10: keep the system simple).
-- 005 added an owner-only voice_regen gate and 006 added claim-verification columns; both were replaced by plain
-- instructions, and their files were removed. Safe on a database that never had them (a no-op there).
-- Applied by `cog db migrate` inside one transaction (with a backup before and after).

DELETE FROM gates WHERE gate = 'voice_regen';
ALTER TABLE gates DROP CONSTRAINT IF EXISTS gates_gate_check;
ALTER TABLE gates ADD CONSTRAINT gates_gate_check CHECK (gate IN ('topic_pick', 'script_lock', 'final_approval'));

ALTER TABLE claim_sources DROP COLUMN IF EXISTS quote;
ALTER TABLE claim_sources DROP COLUMN IF EXISTS verified_via;
ALTER TABLE claim_sources DROP COLUMN IF EXISTS archive_url;
ALTER TABLE claim_sources DROP COLUMN IF EXISTS page_sha256;
ALTER TABLE claim_sources DROP COLUMN IF EXISTS verified_at;
