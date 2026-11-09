-- =============================================================================
-- Migration 006: checkout offers mobile wallets only (Easypaisa, JazzCash,
-- NayaPay, SadaPay). Card and cash are no longer offered; 'card', 'wallet'
-- and 'cash' stay valid so bookings made before this change still load.
--
--   psql -U postgres -d moviebuddy -f migrations/006_wallet_payments.sql
-- =============================================================================

BEGIN;

ALTER TABLE bookings DROP CONSTRAINT IF EXISTS bookings_payment_method_check;
ALTER TABLE bookings ADD CONSTRAINT bookings_payment_method_check
  CHECK (payment_method IN ('easypaisa', 'jazzcash', 'nayapay', 'sadapay', 'card', 'wallet', 'cash'));

COMMIT;
