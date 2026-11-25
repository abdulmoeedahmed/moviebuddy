-- =============================================================================
-- Migration 018: CineGold Red Lounge seats priced as CineGold sells them.
--
-- CineGold's own price list (25 Nov 2026, non-member):
--   Red Lounge  standard Rs 1,000 | gallery Rs 2,000 per person |
--               VIP box (7/8 seats) Rs 12,000 per box
--   Gold Lounge recliner Rs 1,400
--
--   * rows I-J were marked "premium" (x1.25 = Rs 1,250): they are normal seats
--   * row K is the gallery: new seat type 'gallery' (x2 = Rs 2,000)
--   * row L is the two VIP boxes, sold only as a whole box: taken off MovieBuddy
--     (kept, inactive, so the seat map still shows where they are)
-- MovieBuddy adds nothing on top of the cinema's price. Safe to run again.
--
--   psql -U postgres -d moviebuddy -f migrations/018_cinegold_seat_prices.sql
-- =============================================================================

BEGIN;

ALTER TABLE seats DROP CONSTRAINT IF EXISTS seats_seat_type_check;
ALTER TABLE seats ADD CONSTRAINT seats_seat_type_check
  CHECK (seat_type IN ('standard', 'premium', 'recliner', 'gallery', 'wheelchair'));

UPDATE seats se
   SET seat_type = CASE se.row_label WHEN 'K' THEN 'gallery' WHEN 'L' THEN 'recliner' ELSE 'standard' END,
       is_active = (se.row_label <> 'L')
  FROM halls h JOIN cinemas c ON c.id = h.cinema_id
 WHERE se.hall_id = h.id
   AND c.name = 'Raiha CineGold Plex' AND h.name = 'Red Lounge'
   AND se.row_label IN ('I', 'J', 'K', 'L');

SELECT se.row_label, se.seat_type, se.is_active, count(*) AS seats
  FROM seats se JOIN halls h ON h.id = se.hall_id JOIN cinemas c ON c.id = h.cinema_id
 WHERE c.name = 'Raiha CineGold Plex' AND h.name = 'Red Lounge' AND se.row_label IN ('H', 'I', 'J', 'K', 'L')
 GROUP BY 1, 2, 3 ORDER BY 1;

COMMIT;
