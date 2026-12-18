-- =============================================================================
-- Migration 026: showtimes fetched from the cinemas' own websites.
--
-- Once a day (and from Admin -> Cinema listings) MovieBuddy reads the showtimes
-- the cinemas publish (app.services.listings) and adds, or removes, its own
-- shows to match.
--   * listing_runs: one row per check, with what changed (summary)
--   * listing_titles: every title a cinema used, matched to one of our films
--     (movie_id), or waiting for an admin (a new film), or ignored
-- Safe to run again.
--
--   psql -U postgres -d moviebuddy -f migrations/026_cinema_listings.sql
-- =============================================================================

BEGIN;

CREATE TABLE IF NOT EXISTS listing_runs (
  id           BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  started_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
  finished_at  TIMESTAMPTZ,
  trigger      VARCHAR(10) NOT NULL DEFAULT 'daily' CHECK (trigger IN ('daily', 'admin')),
  ok           BOOLEAN,
  summary      JSONB       NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS ix_listing_runs_started ON listing_runs (started_at DESC);

CREATE TABLE IF NOT EXISTS listing_titles (
  title_key    VARCHAR(200) PRIMARY KEY,              -- normalised title, e.g. 'avengers doomsday'
  sample_title VARCHAR(255) NOT NULL,                 -- as a cinema wrote it
  movie_id     BIGINT       REFERENCES movies(id) ON DELETE SET NULL,
  ignored      BOOLEAN      NOT NULL DEFAULT false,
  sources      TEXT[]       NOT NULL DEFAULT '{}',    -- which cinemas list it
  details      JSONB        NOT NULL DEFAULT '{}',    -- poster, runtime, release date... when published
  first_seen   TIMESTAMPTZ  NOT NULL DEFAULT now(),
  last_seen    TIMESTAMPTZ  NOT NULL DEFAULT now()
);

DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'moviebuddy_app') THEN
    GRANT SELECT, INSERT, UPDATE, DELETE ON listing_runs, listing_titles TO moviebuddy_app;
    GRANT USAGE, SELECT ON SEQUENCE listing_runs_id_seq TO moviebuddy_app;
  END IF;
END $$;

COMMIT;
