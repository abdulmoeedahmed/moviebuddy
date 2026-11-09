-- =============================================================================
-- MovieBuddy - example queries the backend will need
-- Run after schema.sql + seed.sql:   psql -U postgres -d moviebuddy -f queries.sql
-- =============================================================================

-- 1. Home page: movies now showing, best rated first
SELECT slug, title, genres, duration_minutes, certificate, rating
FROM movies
WHERE status = 'now_showing'
ORDER BY rating DESC NULLS LAST, title;

-- 2. Genre filter (uses the GIN index on genres)
SELECT title FROM movies WHERE genres @> ARRAY['Animation'] ORDER BY title;

-- 3. Search by title, director or cast member (case-insensitive)
SELECT title, director
FROM movies
WHERE title ILIKE '%' || 'koji' || '%'
   OR director ILIKE '%' || 'koji' || '%'
   OR EXISTS (SELECT 1 FROM unnest(cast_members) c WHERE c ILIKE '%' || 'koji' || '%');

-- 4. Upcoming showtimes for one movie, grouped by cinema
SELECT c.name AS cinema, c.area, h.name AS hall, h.hall_type,
       sh.starts_at, sh.base_price
FROM shows sh
JOIN movies  m ON m.id = sh.movie_id
JOIN halls   h ON h.id = sh.hall_id
JOIN cinemas c ON c.id = h.cinema_id
WHERE m.slug = 'clayface'
  AND sh.status = 'scheduled'
  AND sh.starts_at > now()
ORDER BY c.area, sh.starts_at;

-- 5. Seat map for a show: free vs taken, per row
SELECT row_label,
       string_agg(seat_number || CASE WHEN is_booked THEN 'x' ELSE '' END, ' '
                  ORDER BY seat_number) AS seats   -- 'x' = taken
FROM v_show_seat_availability
WHERE show_id = (SELECT b.show_id FROM bookings b WHERE b.booking_ref = 'MB6C1V4M')
GROUP BY row_label
ORDER BY row_label;

-- 6. Seats left per show
SELECT show_id,
       COUNT(*) FILTER (WHERE NOT is_booked) AS seats_left,
       COUNT(*)                              AS capacity
FROM v_show_seat_availability
GROUP BY show_id
ORDER BY show_id;

-- 7. A user's booking history (e-ticket view)
SELECT b.booking_ref, b.status, m.title, c.name AS cinema, h.name AS hall,
       sh.starts_at, b.total_amount,
       string_agg(se.row_label || se.seat_number, ', ' ORDER BY se.row_label, se.seat_number) AS seats
FROM bookings b
JOIN users   u  ON u.id = b.user_id
JOIN shows   sh ON sh.id = b.show_id
JOIN movies  m  ON m.id = sh.movie_id
JOIN halls   h  ON h.id = sh.hall_id
JOIN cinemas c  ON c.id = h.cinema_id
JOIN booking_seats bs ON bs.booking_id = b.id
JOIN seats   se ON se.id = bs.seat_id
WHERE u.email = 'ayesha.khan@example.com'
GROUP BY b.id, m.title, c.name, h.name, sh.starts_at
ORDER BY sh.starts_at;

-- 8. Revenue per movie from confirmed bookings
SELECT m.title, COUNT(DISTINCT b.id) AS bookings, SUM(b.total_amount) AS revenue
FROM bookings b
JOIN shows  sh ON sh.id = b.show_id
JOIN movies m  ON m.id = sh.movie_id
WHERE b.status = 'confirmed'
GROUP BY m.title
ORDER BY revenue DESC;

-- 9. Housekeeping job: cancel pending bookings whose seat hold has expired.
--    The release trigger frees their seats. The backend should run this every minute.
-- UPDATE bookings
--    SET status = 'cancelled', cancelled_at = now()
--  WHERE status = 'pending' AND expires_at < now();
