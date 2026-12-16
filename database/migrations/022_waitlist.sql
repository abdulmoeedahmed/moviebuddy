-- =============================================================================
-- Migration 022: the waitlist.
--
-- Before MovieBuddy opens for bookings, people join a waitlist from /waitlist
-- (linked from Instagram). One entry per mobile number. Admins see the list and
-- the count (Admin -> Waitlist) to show cinemas how many people are waiting.
-- Safe to run again.
--
--   psql -U postgres -d moviebuddy -f migrations/022_waitlist.sql
-- =============================================================================

BEGIN;

CREATE TABLE IF NOT EXISTS waitlist (
  id               BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  name             VARCHAR(80)  NOT NULL,
  phone            VARCHAR(11)  NOT NULL CHECK (phone ~ '^03[0-9]{9}$'),   -- Pakistani mobile, 03XXXXXXXXX
  email            VARCHAR(255),
  favourite_cinema VARCHAR(100),
  source           VARCHAR(40),                                            -- e.g. 'instagram', from ?ref=
  created_at       TIMESTAMPTZ  NOT NULL DEFAULT now(),
  CONSTRAINT uq_waitlist_phone UNIQUE (phone)
);

DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'moviebuddy_app') THEN
    GRANT SELECT, INSERT, UPDATE, DELETE ON waitlist TO moviebuddy_app;
    GRANT USAGE, SELECT ON SEQUENCE waitlist_id_seq TO moviebuddy_app;
  END IF;
END $$;

COMMIT;
