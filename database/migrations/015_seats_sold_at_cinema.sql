-- =============================================================================
-- Migration 015: seats sold at the cinema's own counter.
--
-- MovieBuddy can't see sales made at a cinema's counter. When the admin finds out
-- (while reserving a customer's seats with the cinema), those seats are recorded
-- here for that show: the seat map shows them as taken and nobody can book them
-- on MovieBuddy. A trigger on booking_seats is the final guard, reported like the
-- live-seat unique index so the API answers "Just taken by someone else".
-- Safe to run again.
--
--   psql -U postgres -d moviebuddy -f migrations/015_seats_sold_at_cinema.sql
-- =============================================================================

BEGIN;

CREATE TABLE IF NOT EXISTS cinema_sold_seats (
  show_id     BIGINT      NOT NULL REFERENCES shows(id) ON DELETE CASCADE,
  seat_id     BIGINT      NOT NULL REFERENCES seats(id) ON DELETE CASCADE,
  booking_id  BIGINT      REFERENCES bookings(id) ON DELETE SET NULL,  -- the MovieBuddy booking that found out
  marked_by   BIGINT      REFERENCES users(id) ON DELETE SET NULL,     -- the admin
  created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY (show_id, seat_id)
);

CREATE OR REPLACE FUNCTION check_seat_not_sold_at_cinema() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
  IF NEW.released_at IS NULL AND EXISTS (
    SELECT 1 FROM cinema_sold_seats WHERE show_id = NEW.show_id AND seat_id = NEW.seat_id
  ) THEN
    RAISE EXCEPTION 'Seat % was sold at the cinema for show %', NEW.seat_id, NEW.show_id
      USING ERRCODE = 'unique_violation', CONSTRAINT = 'uq_booking_seats_show_seat_live';
  END IF;
  RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_booking_seats_not_sold_at_cinema ON booking_seats;
CREATE TRIGGER trg_booking_seats_not_sold_at_cinema
  BEFORE INSERT OR UPDATE OF seat_id, show_id ON booking_seats
  FOR EACH ROW EXECUTE FUNCTION check_seat_not_sold_at_cinema();

COMMIT;
