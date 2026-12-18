-- =============================================================================
-- Migration 024: advance booking, per cinema.
--
-- A film that is still "coming soon" can be booked ahead only at the cinemas
-- that have opened advance booking for it (a row here). Admin -> Advance booking
-- opens or closes it per cinema. Shows of a coming-soon film at other cinemas
-- stay hidden from customers until their cinema opens it.
-- Existing coming-soon films that already have upcoming shows are opened at
-- those cinemas, so nothing that is bookable today disappears.
-- Safe to run again.
--
--   psql -U postgres -d moviebuddy -f migrations/024_advance_booking.sql
-- =============================================================================

BEGIN;

CREATE TABLE IF NOT EXISTS advance_bookings (
  id         BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  movie_id   BIGINT      NOT NULL REFERENCES movies(id)  ON DELETE CASCADE,
  cinema_id  BIGINT      NOT NULL REFERENCES cinemas(id) ON DELETE CASCADE,
  opened_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT uq_advance_bookings UNIQUE (movie_id, cinema_id)
);

CREATE INDEX IF NOT EXISTS ix_advance_bookings_cinema ON advance_bookings (cinema_id);

INSERT INTO advance_bookings (movie_id, cinema_id)
SELECT DISTINCT s.movie_id, h.cinema_id
FROM shows s
JOIN halls h  ON h.id = s.hall_id
JOIN movies m ON m.id = s.movie_id
WHERE m.status = 'coming_soon' AND s.status = 'scheduled' AND s.starts_at > now()
ON CONFLICT (movie_id, cinema_id) DO NOTHING;

DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'moviebuddy_app') THEN
    GRANT SELECT, INSERT, UPDATE, DELETE ON advance_bookings TO moviebuddy_app;
    GRANT USAGE, SELECT ON SEQUENCE advance_bookings_id_seq TO moviebuddy_app;
  END IF;
END $$;

COMMIT;
