-- =============================================================================
-- MovieBuddy - one-step setup (psql script)
-- Creates the database if needed, then runs schema, seed and constraint tests.
--
-- Run from anywhere:
--   psql -U postgres -f path\to\database\setup.sql
-- =============================================================================

\encoding UTF8
\set ON_ERROR_STOP on

-- Create the database only if it does not exist yet.
SELECT 'CREATE DATABASE moviebuddy ENCODING ''UTF8'''
WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = 'moviebuddy') \gexec

\c moviebuddy

\echo '>> Creating schema...'
\ir schema.sql
\echo '>> Loading sample data...'
\ir seed.sql
\echo '>> Running constraint tests...'
\ir constraint_tests.sql
\echo '>> Applying the current line-up...'
\ir migrations/004_posters.sql
\ir migrations/005_lineup_nov_2026.sql
\ir migrations/006_wallet_payments.sql
\ir migrations/007_hall_layouts.sql
\ir migrations/008_manual_payments.sql
\ir migrations/009_bahria_town.sql
\ir migrations/010_ticket_checkin.sql
\ir migrations/011_door_staff.sql
\ir migrations/012_pay_together.sql
\ir migrations/013_lineup_nov_20_2026.sql
\ir migrations/014_posters_nov_2026.sql
\ir migrations/015_seats_sold_at_cinema.sql
\ir migrations/016_lineup_nov_27_2026.sql
\ir migrations/017_ticket_prices.sql
\ir migrations/018_cinegold_seat_prices.sql
\ir migrations/019_password_resets.sql
\ir migrations/020_lineup_dec_11_2026.sql
\ir migrations/021_seat_blocks.sql
\ir migrations/022_waitlist.sql
\ir migrations/023_waitlist_email.sql
\ir migrations/024_advance_booking.sql
\ir migrations/025_customer_emails.sql
\ir migrations/026_cinema_listings.sql

\echo '>> Row counts:'
SELECT 'users' AS table_name, COUNT(*) FROM users
UNION ALL SELECT 'movies',        COUNT(*) FROM movies
UNION ALL SELECT 'cinemas',       COUNT(*) FROM cinemas
UNION ALL SELECT 'halls',         COUNT(*) FROM halls
UNION ALL SELECT 'seats',         COUNT(*) FROM seats
UNION ALL SELECT 'shows',         COUNT(*) FROM shows
UNION ALL SELECT 'bookings',      COUNT(*) FROM bookings
UNION ALL SELECT 'booking_seats', COUNT(*) FROM booking_seats;

\echo '>> MovieBuddy database is ready.'
