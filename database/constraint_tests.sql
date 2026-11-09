-- =============================================================================
-- MovieBuddy - constraint tests
-- Each block tries something the database must REJECT. The block passes when
-- the expected error is raised; otherwise it stops with an error.
-- Run after schema.sql + seed.sql. Changes nothing (all tests are rolled back).
-- =============================================================================

DO $$
DECLARE
  v_show BIGINT;
  v_other_show BIGINT;
  v_user BIGINT;
  v_booking BIGINT;
  v_seat BIGINT;
  v_foreign_seat BIGINT;
BEGIN
  SELECT id INTO v_user FROM users WHERE email = 'hamza.raza@example.com';
  SELECT show_id INTO v_show FROM bookings WHERE booking_ref = 'MB7K2Q9X';   -- Dune, IMAX
  SELECT bs.seat_id INTO v_seat
    FROM booking_seats bs JOIN bookings b ON b.id = bs.booking_id
   WHERE b.booking_ref = 'MB7K2Q9X' LIMIT 1;                                -- already sold

  -- Test 1: double-booking a seat for the same show
  BEGIN
    INSERT INTO bookings (booking_ref, user_id, show_id, status, expires_at)
    VALUES ('MBTEST0001', v_user, v_show, 'pending', now() + interval '10 minutes')
    RETURNING id INTO v_booking;
    INSERT INTO booking_seats (booking_id, show_id, seat_id, price) VALUES (v_booking, v_show, v_seat, 1800);
    RAISE EXCEPTION 'FAIL test 1: double booking was allowed';
  EXCEPTION WHEN unique_violation THEN
    RAISE NOTICE 'PASS 1: a seat cannot be sold twice for the same show';
  END;

  -- Test 2: booking a seat from a different hall than the show's hall
  SELECT se.id INTO v_foreign_seat
    FROM seats se JOIN shows sh ON sh.id = v_show
   WHERE se.hall_id <> sh.hall_id LIMIT 1;
  BEGIN
    INSERT INTO bookings (booking_ref, user_id, show_id, status, expires_at)
    VALUES ('MBTEST0002', v_user, v_show, 'pending', now() + interval '10 minutes')
    RETURNING id INTO v_booking;
    INSERT INTO booking_seats (booking_id, show_id, seat_id, price) VALUES (v_booking, v_show, v_foreign_seat, 1800);
    RAISE EXCEPTION 'FAIL test 2: seat from another hall was accepted';
  EXCEPTION WHEN check_violation THEN
    RAISE NOTICE 'PASS 2: seat must belong to the show''s hall';
  END;

  -- Test 3: booking_seats.show_id must match the booking's show
  -- (same hall, so only the foreign key - not the hall trigger - can catch it)
  SELECT id INTO v_other_show FROM shows
   WHERE id <> v_show AND hall_id = (SELECT hall_id FROM shows WHERE id = v_show) LIMIT 1;
  BEGIN
    SELECT id INTO v_booking FROM bookings WHERE booking_ref = 'MB7K2Q9X';
    SELECT seat_id INTO v_seat FROM v_show_seat_availability
     WHERE show_id = v_other_show AND NOT is_booked LIMIT 1;               -- a free seat
    INSERT INTO booking_seats (booking_id, show_id, seat_id, price) VALUES (v_booking, v_other_show, v_seat, 1800);
    RAISE EXCEPTION 'FAIL test 3: mismatched show accepted';
  EXCEPTION WHEN foreign_key_violation THEN
    RAISE NOTICE 'PASS 3: booking seats cannot point at a different show';
  END;

  -- Test 4: overlapping shows in the same hall
  BEGIN
    INSERT INTO shows (movie_id, hall_id, starts_at, ends_at, base_price)
    SELECT movie_id, hall_id, starts_at + interval '30 minutes', ends_at + interval '30 minutes', base_price
    FROM shows WHERE id = v_show;
    RAISE EXCEPTION 'FAIL test 4: overlapping show accepted';
  EXCEPTION WHEN exclusion_violation THEN
    RAISE NOTICE 'PASS 4: a hall cannot host overlapping shows';
  END;

  -- Test 5: duplicate e-mail with different letter case
  BEGIN
    INSERT INTO users (full_name, email, password_hash) VALUES ('Dup', 'AYESHA.KHAN@example.com', 'x');
    RAISE EXCEPTION 'FAIL test 5: duplicate email accepted';
  EXCEPTION WHEN unique_violation THEN
    RAISE NOTICE 'PASS 5: e-mails are unique (case-insensitive)';
  END;

  -- Test 6: invalid values rejected by CHECK constraints
  BEGIN
    INSERT INTO movies (slug, title, duration_minutes, certificate, release_date)
    VALUES ('bad-movie', 'Bad', -5, 'XYZ', CURRENT_DATE);
    RAISE EXCEPTION 'FAIL test 6: invalid movie accepted';
  EXCEPTION WHEN check_violation THEN
    RAISE NOTICE 'PASS 6: CHECK constraints reject invalid movie data';
  END;

  -- Test 7: a movie with shows cannot be deleted (ON DELETE RESTRICT)
  BEGIN
    DELETE FROM movies WHERE slug = 'clayface';
    RAISE EXCEPTION 'FAIL test 7: movie with shows was deleted';
  EXCEPTION WHEN restrict_violation OR foreign_key_violation THEN
    RAISE NOTICE 'PASS 7: movies with scheduled shows cannot be deleted';
  END;

  -- Test 8: total_amount is maintained by trigger
  IF (SELECT total_amount FROM bookings WHERE booking_ref = 'MB4H8N2P') <> 3600 THEN
    RAISE EXCEPTION 'FAIL test 8: total_amount not maintained';
  END IF;
  RAISE NOTICE 'PASS 8: booking total = sum of seat prices';

  -- Test 9: cancelled booking released its seats, and D6 was re-sold
  IF EXISTS (SELECT 1 FROM booking_seats bs JOIN bookings b ON b.id = bs.booking_id
              WHERE b.booking_ref = 'MB6C1V4M' AND bs.released_at IS NULL) THEN
    RAISE EXCEPTION 'FAIL test 9: cancelled booking still holds seats';
  END IF;
  RAISE NOTICE 'PASS 9: cancelling a booking releases its seats for re-sale';

  RAISE NOTICE 'All constraint tests passed.';
END;
$$;
