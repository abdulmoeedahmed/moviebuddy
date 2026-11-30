-- =============================================================================
-- Migration 019: "Forgot password" links.
--
-- A customer asks for a reset link; MovieBuddy e-mails a one-time link that
-- works for 15 minutes. Only a SHA-256 hash of the link's token is stored, so
-- someone who reads this table still can't use a link. A link is marked used
-- as soon as it changes the password, and asking for a new one cancels older
-- ones. Safe to run again.
--
--   psql -U postgres -d moviebuddy -f migrations/019_password_resets.sql
-- =============================================================================

BEGIN;

CREATE TABLE IF NOT EXISTS password_resets (
  id          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  user_id     BIGINT      NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  token_hash  CHAR(64)    NOT NULL UNIQUE,          -- sha256 hex of the token in the link
  expires_at  TIMESTAMPTZ NOT NULL,
  used_at     TIMESTAMPTZ,                          -- set when used, or cancelled by a newer link
  created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_password_resets_user ON password_resets (user_id);

-- The docker-compose API login (see database/docker-init) needs rights on new tables
DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'moviebuddy_app') THEN
    GRANT SELECT, INSERT, UPDATE, DELETE ON password_resets TO moviebuddy_app;
    GRANT USAGE, SELECT ON SEQUENCE password_resets_id_seq TO moviebuddy_app;
  END IF;
END $$;

COMMIT;
