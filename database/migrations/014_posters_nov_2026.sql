-- =============================================================================
-- Migration 014: posters for the films that had none (or a broken link).
--
-- Official theatrical posters from each film's Wikipedia page; Inherit has none
-- there, so its poster comes from Nueplex's own listing (nueplex.com).
-- Behemoth's Cinepax poster link stopped working (404), so it is replaced.
-- Only fills a missing poster, except Behemoth's broken one. Safe to run again.
--
--   psql -U postgres -d moviebuddy -f migrations/014_posters_nov_2026.sql
-- =============================================================================

BEGIN;

-- coming soon
UPDATE movies SET poster_url = 'https://upload.wikimedia.org/wikipedia/en/b/b6/Shrek_5_film_poster.jpg'
 WHERE slug = 'shrek-5' AND poster_url IS NULL;
UPDATE movies SET poster_url = 'https://nueplex.com/assets/uploads/movie/1794231828-09-11-2026-1.jpg'
 WHERE slug = 'inherit' AND poster_url IS NULL;
UPDATE movies SET poster_url = 'https://upload.wikimedia.org/wikipedia/en/9/95/Behemoth%21_poster.jpg'
 WHERE slug = 'behemoth'
   AND (poster_url IS NULL OR poster_url = 'https://cinepax.com/CDN/media/entity/get/FilmPosterGraphic/HO00002550');

-- older films (still shown on customers' past bookings)
UPDATE movies SET poster_url = 'https://upload.wikimedia.org/wikipedia/en/4/45/Deemak.png'
 WHERE slug = 'deemak' AND poster_url IS NULL;
UPDATE movies SET poster_url = 'https://upload.wikimedia.org/wikipedia/en/c/c6/Love_Guru_2025.png'
 WHERE slug = 'love-guru' AND poster_url IS NULL;
UPDATE movies SET poster_url = 'https://upload.wikimedia.org/wikipedia/en/5/53/Neelofar.png'
 WHERE slug = 'neelofar' AND poster_url IS NULL;
UPDATE movies SET poster_url = 'https://upload.wikimedia.org/wikipedia/en/6/62/The_Legend_of_Maula_Jatt.jpeg'
 WHERE slug = 'the-legend-of-maula-jatt' AND poster_url IS NULL;

SELECT slug, status FROM movies WHERE poster_url IS NULL ORDER BY status, slug;

COMMIT;
