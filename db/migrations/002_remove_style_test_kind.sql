-- Cog & Code — schema v2: remove obsolete 'style_test' episode kind.
-- Applied by `cog db migrate` inside one transaction.

DELETE FROM episodes WHERE kind = 'style_test';

ALTER TABLE episodes DROP CONSTRAINT IF EXISTS episodes_kind_check;
ALTER TABLE episodes ADD CONSTRAINT episodes_kind_check
    CHECK (kind IN ('short', 'trial', 'dry_run'));
