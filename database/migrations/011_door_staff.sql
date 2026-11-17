-- =============================================================================
-- Migration 011: door staff accounts.
--
-- Adds the 'staff' role: accounts that can only check and admit e-tickets at the
-- cinema door (no admin dashboard, payments, bookings list or settings).
-- Safe to run again.
--
--   psql -U postgres -d moviebuddy -f migrations/011_door_staff.sql
-- =============================================================================

BEGIN;

ALTER TABLE users DROP CONSTRAINT IF EXISTS users_role_check;
ALTER TABLE users ADD CONSTRAINT users_role_check CHECK (role IN ('customer', 'admin', 'staff'));

COMMIT;
