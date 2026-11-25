-- =============================================================================
-- Migration 017: real ticket prices for upcoming shows (25 Nov 2026).
--
--   Nueplex (DHA, Askari IV): Rs 1,200 per ticket, Royal Cinema Rs 1,500
--     (the prices on nueplex.com's showtime listings)
--   Raiha CineGold Plex: Red Lounge Rs 1,000, Gold Lounge Rs 1,400
--     (non-member prices in cinegoldplex.com's FAQ)
--   Cinepax Ocean Mall: unchanged (it only shows prices after signing in)
--
-- Only scheduled shows that haven't started change; seats already booked keep
-- the price they were booked at. New line-ups copy each hall's latest price, so
-- later weeks keep these. Safe to run again.
--
--   psql -U postgres -d moviebuddy -f migrations/017_ticket_prices.sql
-- =============================================================================

BEGIN;

UPDATE shows s
   SET base_price = p.price
  FROM (VALUES
          ('Nueplex Cinemas DHA',       NULL,           1200),
          ('Nueplex Cinemas DHA',       'Royal Cinema', 1500),
          ('Nueplex Cinemas Askari IV', NULL,           1200),
          ('Raiha CineGold Plex',       'Red Lounge',   1000),
          ('Raiha CineGold Plex',       'Gold Lounge',  1400)
       ) AS p(cinema_name, hall_name, price),
       halls h
  JOIN cinemas c ON c.id = h.cinema_id
 WHERE s.hall_id = h.id
   AND c.name = p.cinema_name
   -- a hall named in the list gets its own price; the cinema-wide price covers the rest
   AND (h.name = p.hall_name
        OR (p.hall_name IS NULL AND NOT EXISTS (
              SELECT 1 FROM (VALUES ('Nueplex Cinemas DHA', 'Royal Cinema')) AS own(cinema_name, hall_name)
               WHERE own.cinema_name = c.name AND own.hall_name = h.name)))
   AND s.status = 'scheduled'
   AND s.starts_at > now();

SELECT c.name AS cinema, h.name AS hall, min(s.base_price) AS price, count(*) AS upcoming_shows
  FROM shows s JOIN halls h ON h.id = s.hall_id JOIN cinemas c ON c.id = h.cinema_id
 WHERE s.status = 'scheduled' AND s.starts_at > now()
 GROUP BY c.name, h.name ORDER BY c.name, h.name;

COMMIT;
