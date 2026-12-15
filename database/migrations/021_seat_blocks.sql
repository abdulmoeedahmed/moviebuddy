-- =============================================================================
-- Migration 021: seat blocks (seats a cinema sets aside for MovieBuddy).
--
-- A cinema that works with MovieBuddy before its ticketing system can be linked
-- gives MovieBuddy a fixed block of seats in a hall (e.g. rows E-F) for every
-- show. Only those seats are sold online; the rest show as "Not sold online".
-- Unsold block seats go back to the cinema `online_cutoff_minutes` before each
-- show, so online booking for that show closes then. A hall with no rows here
-- is sold as before (every active seat). Safe to run again.
--
--   psql -U postgres -d moviebuddy -f migrations/021_seat_blocks.sql
-- =============================================================================

BEGIN;

CREATE TABLE IF NOT EXISTS hall_online_seats (
  hall_id  BIGINT NOT NULL REFERENCES halls(id) ON DELETE CASCADE,
  seat_id  BIGINT NOT NULL REFERENCES seats(id) ON DELETE CASCADE,
  PRIMARY KEY (hall_id, seat_id)
);

ALTER TABLE halls ADD COLUMN IF NOT EXISTS online_cutoff_minutes SMALLINT NOT NULL DEFAULT 0;
DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'ck_halls_online_cutoff') THEN
    ALTER TABLE halls ADD CONSTRAINT ck_halls_online_cutoff CHECK (online_cutoff_minutes BETWEEN 0 AND 1440);
  END IF;
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'moviebuddy_app') THEN
    GRANT SELECT, INSERT, UPDATE, DELETE ON hall_online_seats TO moviebuddy_app;
  END IF;
END $$;

COMMIT;
