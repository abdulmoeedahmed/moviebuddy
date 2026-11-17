-- =============================================================================
-- Migration 010: door check for e-tickets.
--
-- Each confirmed booking's e-ticket carries a signed QR code (app/core/tickets.py).
-- Staff scan it at the door; the first scan records when and by whom, so any
-- copy of the same QR is refused afterwards ("already used").
-- Safe to run again.
--
--   psql -U postgres -d moviebuddy -f migrations/010_ticket_checkin.sql
-- =============================================================================

BEGIN;

ALTER TABLE bookings ADD COLUMN IF NOT EXISTS checked_in_at TIMESTAMPTZ;
ALTER TABLE bookings ADD COLUMN IF NOT EXISTS checked_in_by BIGINT REFERENCES users (id) ON DELETE SET NULL;

COMMIT;
