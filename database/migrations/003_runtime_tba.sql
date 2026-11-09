-- =============================================================================
-- Migration 003: allow "runtime TBA" for films that haven't been released yet.
-- Studios often announce release dates long before running times.
--
--   psql -U postgres -d moviebuddy -f migrations/003_runtime_tba.sql
-- =============================================================================

BEGIN;

ALTER TABLE movies ALTER COLUMN duration_minutes DROP NOT NULL;

ALTER TABLE movies DROP CONSTRAINT IF EXISTS chk_movies_runtime_known;
ALTER TABLE movies ADD CONSTRAINT chk_movies_runtime_known
  CHECK (status = 'coming_soon' OR duration_minutes IS NOT NULL);

COMMIT;
