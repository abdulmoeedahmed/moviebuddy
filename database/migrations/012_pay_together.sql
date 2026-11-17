-- =============================================================================
-- Migration 012: pay for several bookings with one wallet transfer.
--
-- A customer booking more than one film can send the total once and report one
-- transaction ID for all of them. Bookings paid together share payment_group
-- (the booking_ref of the first one). A transaction ID may now appear on several
-- live bookings, but only within one group: the exclusion constraint below
-- replaces the old "one transaction ID = one booking" unique index.
-- Safe to run again.
--
--   psql -U postgres -d moviebuddy -f migrations/012_pay_together.sql
-- =============================================================================

BEGIN;

CREATE EXTENSION IF NOT EXISTS btree_gist;

ALTER TABLE bookings ADD COLUMN IF NOT EXISTS payment_group VARCHAR(12);

-- every payment made so far was for one booking: it is its own group
UPDATE bookings SET payment_group = booking_ref
 WHERE payment_reference IS NOT NULL AND payment_group IS NULL;

ALTER TABLE bookings DROP CONSTRAINT IF EXISTS chk_bookings_payment_group;
ALTER TABLE bookings ADD CONSTRAINT chk_bookings_payment_group
  CHECK (payment_reference IS NULL OR payment_group IS NOT NULL);

DROP INDEX IF EXISTS uq_bookings_payment_reference;
ALTER TABLE bookings DROP CONSTRAINT IF EXISTS ex_bookings_payment_reference;
ALTER TABLE bookings ADD CONSTRAINT ex_bookings_payment_reference
  EXCLUDE USING gist (payment_method WITH =, (upper(payment_reference)) WITH =, payment_group WITH <>)
  WHERE (payment_reference IS NOT NULL AND status IN ('pending', 'confirmed'));

CREATE INDEX IF NOT EXISTS idx_bookings_payment_group ON bookings (payment_group)
  WHERE payment_group IS NOT NULL;

COMMIT;
