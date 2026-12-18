-- =============================================================================
-- Migration 025: automatic e-mails.
--
--   * bookings.reminder_sent_at: when the "your show is today" reminder went out
--   * movie_alerts: people who pressed "Notify me" on a coming-soon film; e-mailed
--     once (sent_at) when the film opens for booking somewhere
--   * waitlist.launch_emailed_at: when the "MovieBuddy is open" e-mail went out
-- Safe to run again.
--
--   psql -U postgres -d moviebuddy -f migrations/025_customer_emails.sql
-- =============================================================================

BEGIN;

ALTER TABLE bookings ADD COLUMN IF NOT EXISTS reminder_sent_at TIMESTAMPTZ;

CREATE TABLE IF NOT EXISTS movie_alerts (
  id          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  movie_id    BIGINT       NOT NULL REFERENCES movies(id) ON DELETE CASCADE,
  email       VARCHAR(255) NOT NULL,
  user_id     BIGINT       REFERENCES users(id) ON DELETE SET NULL,
  created_at  TIMESTAMPTZ  NOT NULL DEFAULT now(),
  sent_at     TIMESTAMPTZ,
  CONSTRAINT uq_movie_alerts UNIQUE (movie_id, email),
  CONSTRAINT ck_movie_alerts_email_lower CHECK (email = lower(email))
);
CREATE INDEX IF NOT EXISTS ix_movie_alerts_unsent ON movie_alerts (movie_id) WHERE sent_at IS NULL;

ALTER TABLE waitlist ADD COLUMN IF NOT EXISTS launch_emailed_at TIMESTAMPTZ;

DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'moviebuddy_app') THEN
    GRANT SELECT, INSERT, UPDATE, DELETE ON movie_alerts TO moviebuddy_app;
    GRANT USAGE, SELECT ON SEQUENCE movie_alerts_id_seq TO moviebuddy_app;
  END IF;
END $$;

COMMIT;
