-- Cog & Code v5 (plan of record step 5): origins for licensed, human-made library files.
-- cc0_library: CC0 packs (e.g. Kenney). royalty_free_library: royalty-free packs that allow monetised YouTube use
-- (e.g. Sonniss GDC bundle, YouTube Audio Library). AI-generated media stays banned (docs/standards/asset-policy.md).
ALTER TABLE assets DROP CONSTRAINT IF EXISTS assets_origin_check;
ALTER TABLE assets ADD CONSTRAINT assets_origin_check
    CHECK (origin IN ('code', 'cc0_stem', 'elevenlabs', 'font_ofl', 'cc0_library', 'royalty_free_library'));
