-- =============================================================================
-- Migration 002: cinemas.area (Karachi neighbourhood) + Karachi as default city
-- For databases created before this column existed. New installs get it from
-- schema.sql. Safe to run more than once.
--
--   psql -U postgres -d moviebuddy -f migrations/002_cinema_area.sql
-- =============================================================================

BEGIN;

ALTER TABLE cinemas ADD COLUMN IF NOT EXISTS area VARCHAR(100);
UPDATE cinemas SET area = city WHERE area IS NULL;          -- best guess for old rows
ALTER TABLE cinemas ALTER COLUMN area SET NOT NULL;
ALTER TABLE cinemas ALTER COLUMN city SET DEFAULT 'Karachi';

DROP INDEX IF EXISTS idx_cinemas_city;
CREATE INDEX IF NOT EXISTS idx_cinemas_city_area ON cinemas (city, area);

COMMIT;
