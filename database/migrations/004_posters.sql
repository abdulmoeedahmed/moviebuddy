-- =============================================================================
-- Migration 004: official posters for films that have one published.
-- Images are the studios' posters as hosted on Wikipedia (upload.wikimedia.org).
-- Films without a poster yet keep the site's designed placeholder poster.
--
--   psql -U postgres -d moviebuddy -f migrations/004_posters.sql
-- =============================================================================

BEGIN;

UPDATE movies AS m
SET poster_url = p.url
FROM (VALUES
  ('the-cat-in-the-hat', 'https://upload.wikimedia.org/wikipedia/en/e/e4/The_Cat_in_the_Hat_%282026_film_poster%29.png'),
  ('clayface', 'https://upload.wikimedia.org/wikipedia/en/4/4f/Clayface_%28film%29_poster.jpg'),
  ('street-fighter', 'https://upload.wikimedia.org/wikipedia/en/d/d4/Street_Fighter_2026_film_poster.jpeg'),
  ('hexed', 'https://upload.wikimedia.org/wikipedia/en/7/72/Hexed_poster.jpg'),
  ('avengers-doomsday', 'https://upload.wikimedia.org/wikipedia/en/e/ee/Avengers_Doomsday_poster.jpg'),
  ('the-hunger-games-sunrise-on-the-reaping', 'https://upload.wikimedia.org/wikipedia/en/d/da/The_Hunger_Games_-_Sunrise_on_the_Reaping_poster.jpg')
) AS p(slug, url)
WHERE m.slug = p.slug;

COMMIT;
