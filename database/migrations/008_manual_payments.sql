-- =============================================================================
-- Migration 008: real wallet payments, checked by an admin.
--
-- Customers send the ticket amount from their own Easypaisa / JazzCash app to
-- MovieBuddy's wallet (payment_accounts), then enter the transaction ID. The
-- booking waits (seats held) until an admin sees the money arrive and approves
-- it, or rejects it.
--
--   psql -U postgres -d moviebuddy -f migrations/008_manual_payments.sql
-- =============================================================================

BEGIN;

ALTER TABLE bookings
  ADD COLUMN IF NOT EXISTS payment_reference    VARCHAR(30)
      CHECK (payment_reference IS NULL OR payment_reference ~ '^[A-Za-z0-9]{6,30}$'),
  ADD COLUMN IF NOT EXISTS payer_account        VARCHAR(11)
      CHECK (payer_account IS NULL OR payer_account ~ '^03[0-9]{9}$'),
  ADD COLUMN IF NOT EXISTS payment_submitted_at TIMESTAMPTZ,
  ADD COLUMN IF NOT EXISTS payment_note         VARCHAR(200);

CREATE UNIQUE INDEX IF NOT EXISTS uq_bookings_payment_reference
  ON bookings (payment_method, upper(payment_reference))
  WHERE payment_reference IS NOT NULL AND status IN ('pending', 'confirmed');

CREATE TABLE IF NOT EXISTS payment_accounts (
  method          VARCHAR(20)  PRIMARY KEY
                  CHECK (method IN ('easypaisa', 'jazzcash', 'nayapay', 'sadapay')),
  account_number  VARCHAR(11)  NOT NULL CHECK (account_number ~ '^03[0-9]{9}$'),
  account_title   VARCHAR(100) NOT NULL CHECK (length(trim(account_title)) > 0),
  is_active       BOOLEAN      NOT NULL DEFAULT TRUE,
  updated_at      TIMESTAMPTZ  NOT NULL DEFAULT now()
);

DROP TRIGGER IF EXISTS trg_payment_accounts_updated_at ON payment_accounts;
CREATE TRIGGER trg_payment_accounts_updated_at
  BEFORE UPDATE ON payment_accounts FOR EACH ROW EXECUTE FUNCTION set_updated_at();

COMMIT;
