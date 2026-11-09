-- =============================================================================
-- MovieBuddy - roll the sample schedule forward (keeps users and bookings)
--
-- Seed showtimes cover 7 days from when seed.sql ran. Run this whenever the
-- deployed demo is running out of upcoming shows:
--
--   psql "<connection string>" -f refresh-shows.sql
--
-- For every show that has already finished and has no bookings, it schedules
-- the same film in the same hall at the same time of day, 7 days later
-- (repeating until it is in the future), then removes the finished copy.
-- Shows with booking history are never touched.
-- =============================================================================

BEGIN;

CREATE TEMP TABLE finished ON COMMIT DROP AS
SELECT s.id, s.movie_id, s.hall_id, s.starts_at, s.ends_at, s.base_price,
       -- whole weeks needed to move the start into the future
       ceil(extract(epoch FROM (now() - s.starts_at)) / (7 * 86400))::int AS weeks
FROM shows s
WHERE s.status = 'scheduled'
  AND s.ends_at < now()
  AND NOT EXISTS (SELECT 1 FROM bookings b WHERE b.show_id = s.id);

INSERT INTO shows (movie_id, hall_id, starts_at, ends_at, base_price)
SELECT f.movie_id, f.hall_id,
       f.starts_at + make_interval(days => 7 * f.weeks),
       f.ends_at   + make_interval(days => 7 * f.weeks),
       f.base_price
FROM finished f
JOIN movies m ON m.id = f.movie_id AND m.status = 'now_showing'
ON CONFLICT DO NOTHING;

DELETE FROM shows WHERE id IN (SELECT id FROM finished);

SELECT count(*) AS upcoming_shows FROM shows WHERE status = 'scheduled' AND starts_at > now();

COMMIT;
