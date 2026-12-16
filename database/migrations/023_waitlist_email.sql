-- =============================================================================
-- Migration 023: the waitlist asks for an e-mail instead of a mobile number.
--
-- The owner decided to contact waitlist people by e-mail, not WhatsApp. E-mail
-- becomes required and one place per e-mail (case doesn't matter; stored in
-- lower case); the phone column is dropped (the list was still empty).
-- Safe to run again.
-- =============================================================================

BEGIN;

ALTER TABLE waitlist DROP CONSTRAINT IF EXISTS uq_waitlist_phone;
ALTER TABLE waitlist DROP COLUMN IF EXISTS phone;
DELETE FROM waitlist WHERE email IS NULL;
UPDATE waitlist SET email = lower(email) WHERE email <> lower(email);
ALTER TABLE waitlist ALTER COLUMN email SET NOT NULL;

DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'uq_waitlist_email') THEN
    ALTER TABLE waitlist ADD CONSTRAINT uq_waitlist_email UNIQUE (email);
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'ck_waitlist_email_lower') THEN
    ALTER TABLE waitlist ADD CONSTRAINT ck_waitlist_email_lower CHECK (email = lower(email));
  END IF;
END $$;

COMMIT;
