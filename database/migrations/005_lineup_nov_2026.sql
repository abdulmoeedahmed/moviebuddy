-- =============================================================================
-- Migration 005: line-up for the week of 10 Nov 2026, following what Nueplex
-- Karachi is screening and advertising (nueplex.com, 9 Nov 2026).
--
--   * adds the new films (details from their Wikipedia pages)
--   * archives films no longer playing / too far off
--   * schedules a week of showtimes (tomorrow + 6 days) for every film now
--     showing, skipping any slot that would overlap an existing show
--
-- Release dates: the international date where it is still ahead; films whose
-- Pakistani date has not been announced use Friday 13 Nov 2026. Certificates
-- follow Nueplex where it lists one, otherwise the nearest MPA-style rating.
-- Kafirun (Urdu dubbed) is screening too but is left out: no reliable credits
-- or running time could be found for it.
--
--   psql -U postgres -d moviebuddy -f migrations/005_lineup_nov_2026.sql
-- =============================================================================

BEGIN;

-- ---------------------------------------------------------------- new films --
INSERT INTO movies
  (slug, title, synopsis, duration_minutes, certificate, language, genres,
   director, cast_members, release_date, status, poster_url)
VALUES
  -- now showing
  ('hope', 'Hope',
   'Na Hong-jin''s science-fiction monster epic: a village police chief and his rookie deputy face a threat from beyond. Screening dubbed in Urdu.',
   156, 'R', 'Urdu (dubbed)', '{Sci-Fi,Action,Thriller}', 'Na Hong-jin',
   '{"Hwang Jung-min","Zo In-sung","Jung Ho-yeon","Taylor Russell","Alicia Vikander","Michael Fassbender"}',
   '2026-11-06', 'now_showing',
   'https://upload.wikimedia.org/wikipedia/en/0/03/Hope_%282026_film%29_poster.png'),

  ('drummer-boy', 'Drummer Boy',
   'A historical musical drama from Angel Studios, with Joel David Smallbone in the title role.',
   122, 'G', 'English', '{Drama,Musical}', 'Ben Smallbone, Joel David Smallbone',
   '{"Joel David Smallbone","Lucas Leach","India Brown","Ioan Gruffudd","Iain Glen"}',
   '2026-11-06', 'now_showing',
   'https://upload.wikimedia.org/wikipedia/en/0/08/DrummerBoy.jpeg'),

  -- coming soon
  ('ebenezer', 'Ebenezer',
   'A ghost story set in Dickens'' London: one man''s supernatural journey through his past, present and future as he fights for a second chance.',
   116, 'R', 'English', '{Fantasy,Thriller}', 'Ti West',
   '{"Johnny Depp","Rupert Grint","Andrea Riseborough","Sam Claflin","Daisy Ridley","Ian McKellen"}',
   '2026-11-13', 'coming_soon',
   'https://upload.wikimedia.org/wikipedia/en/c/ca/Ebenezer_poster.jpg'),

  ('how-to-rob-a-bank', 'How to Rob a Bank',
   'Bank robbers post their heists on social media while the police give chase. An action comedy from David Leitch.',
   122, 'R', 'English', '{Action,Comedy}', 'David Leitch',
   '{"Nicholas Hoult","Zoë Kravitz","Anna Sawai","Pete Davidson","John C. Reilly"}',
   '2026-11-13', 'coming_soon',
   'https://upload.wikimedia.org/wikipedia/en/9/92/How_to_Rob_a_Bank_poster.jpg'),

  ('i-play-rocky', 'I Play Rocky',
   'Sylvester Stallone, then a failing actor, writes the ultimate underdog story and fights for the chance to play Rocky Balboa.',
   128, 'PG-13', 'English', '{Drama,Biography}', 'Peter Farrelly',
   '{"Anthony Ippolito","AnnaSophia Robb","Toby Kebbell","Matt Dillon"}',
   '2026-11-13', 'coming_soon',
   'https://upload.wikimedia.org/wikipedia/en/5/5e/I_Play_Rocky_poster.png'),

  ('wildwood', 'Wildwood',
   'Laika''s stop-motion fantasy: Prue McKeel heads into the forests outside Portland to find her kidnapped brother.',
   132, 'PG', 'English', '{Animation,Fantasy,Family}', 'Travis Knight',
   '{"Carey Mulligan","Peyton Elizabeth Lee","Jacob Tremblay","Richard E. Grant","Awkwafina","Mahershala Ali"}',
   '2026-11-13', 'coming_soon',
   'https://upload.wikimedia.org/wikipedia/en/a/aa/Wildwood_2026_poster.jpg'),

  ('the-canvas', 'The Canvas',
   'In an isolated house, a father and son discover a painting that seems alive, and their nightmares begin bleeding into reality.',
   80, 'R', 'English', '{Horror}', 'John Real',
   '{"Angus Macfadyen"}',
   '2026-11-13', 'coming_soon', NULL),

  ('the-colour-of-my-heart', 'The Colour of My Heart',
   'Zia Mohyeddin, Pakistan''s most venerated actor, devotes his final years to reviving Urdu poetry for a new generation. Also titled Rung Hai Dil Ka Mere.',
   100, 'G', 'Urdu', '{Documentary}', 'Umar Riaz',
   '{"Zia Mohyeddin"}',
   '2026-11-13', 'coming_soon', NULL),

  ('hershey', 'Hershey',
   'Milton Hershey climbs from bankruptcy to candy-making success, and his wife inspires an even bolder dream: a lasting legacy.',
   107, 'PG', 'English', '{Drama,Biography}', 'Mark Waters',
   '{"Finn Wittrock","Alexandra Daddario","Alan Ruck","Richard Kind"}',
   '2026-11-25', 'coming_soon',
   'https://upload.wikimedia.org/wikipedia/en/8/88/Hershey_poster.jpg'),

  ('focker-in-law', 'Focker-in-Law',
   'Henry, son of Greg and Pam Focker, faces family chaos when he decides to marry a woman who seems his complete mismatch.',
   105, 'PG-13', 'English', '{Comedy}', 'John Hamburg',
   '{"Robert De Niro","Ben Stiller","Ariana Grande","Owen Wilson","Blythe Danner","Teri Polo"}',
   '2026-11-25', 'coming_soon',
   'https://upload.wikimedia.org/wikipedia/en/3/33/Focker_In-Law_poster.jpg')
ON CONFLICT (slug) DO NOTHING;

-- ------------------------------------------------------- retire old films --
-- Not playing in Karachi this week.
UPDATE movies SET status = 'archived'
WHERE slug IN ('aashiq-rang-rangeelay', 'babilin-laneti')
  AND status <> 'archived';

-- Their future shows go too, unless someone has booked them.
DELETE FROM shows s
USING movies m
WHERE m.id = s.movie_id
  AND m.status = 'archived'
  AND s.starts_at > now()
  AND NOT EXISTS (SELECT 1 FROM bookings b WHERE b.show_id = s.id);

-- ----------------------------------------------------- a week of showtimes --
-- Daily slots per hall (Karachi time), repeated for the next 7 days.
CREATE TEMP TABLE lineup_slots (cinema_name TEXT, hall_name TEXT, movie_slug TEXT, start_time TIME)
  ON COMMIT DROP;
INSERT INTO lineup_slots VALUES
  -- Nueplex Cinemas DHA
  ('Nueplex Cinemas DHA', 'Screen 1', 'the-cat-in-the-hat', '12:30'),
  ('Nueplex Cinemas DHA', 'Screen 1', 'the-cat-in-the-hat', '15:15'),
  ('Nueplex Cinemas DHA', 'Screen 1', 'drummer-boy',        '18:00'),
  ('Nueplex Cinemas DHA', 'Screen 1', 'drummer-boy',        '21:00'),
  ('Nueplex Cinemas DHA', 'Screen 2', 'hope',               '13:00'),
  ('Nueplex Cinemas DHA', 'Screen 2', 'hope',               '17:00'),
  ('Nueplex Cinemas DHA', 'Screen 2', 'hope',               '21:00'),
  ('Nueplex Cinemas DHA', 'Screen 3', 'clayface',           '14:00'),
  ('Nueplex Cinemas DHA', 'Screen 3', 'clayface',           '17:30'),
  ('Nueplex Cinemas DHA', 'Screen 3', 'clayface',           '21:30'),
  ('Nueplex Cinemas DHA', 'Screen 4', 'street-fighter',     '13:30'),
  ('Nueplex Cinemas DHA', 'Screen 4', 'street-fighter',     '16:30'),
  ('Nueplex Cinemas DHA', 'Screen 4', 'street-fighter',     '19:30'),
  ('Nueplex Cinemas DHA', 'Screen 4', 'street-fighter',     '22:30'),
  ('Nueplex Cinemas DHA', 'Screen 5', 'ghost-school',       '15:00'),
  ('Nueplex Cinemas DHA', 'Screen 5', 'ghost-school',       '17:30'),
  ('Nueplex Cinemas DHA', 'Screen 5', 'the-cat-in-the-hat', '20:00'),
  -- Nueplex Cinemas Askari IV
  ('Nueplex Cinemas Askari IV', 'Screen 1', 'hope',               '12:00'),
  ('Nueplex Cinemas Askari IV', 'Screen 1', 'hope',               '16:00'),
  ('Nueplex Cinemas Askari IV', 'Screen 1', 'hope',               '20:00'),
  ('Nueplex Cinemas Askari IV', 'Screen 2', 'the-cat-in-the-hat', '11:30'),
  ('Nueplex Cinemas Askari IV', 'Screen 2', 'the-cat-in-the-hat', '14:00'),
  ('Nueplex Cinemas Askari IV', 'Screen 2', 'drummer-boy',        '17:00'),
  ('Nueplex Cinemas Askari IV', 'Screen 2', 'drummer-boy',        '20:00'),
  ('Nueplex Cinemas Askari IV', 'Screen 3', 'clayface',           '13:00'),
  ('Nueplex Cinemas Askari IV', 'Screen 3', 'clayface',           '16:00'),
  ('Nueplex Cinemas Askari IV', 'Screen 3', 'clayface',           '19:30'),
  ('Nueplex Cinemas Askari IV', 'Screen 3', 'clayface',           '22:30'),
  ('Nueplex Cinemas Askari IV', 'Screen 4', 'street-fighter',     '12:00'),
  ('Nueplex Cinemas Askari IV', 'Screen 4', 'street-fighter',     '15:00'),
  ('Nueplex Cinemas Askari IV', 'Screen 4', 'street-fighter',     '18:00'),
  ('Nueplex Cinemas Askari IV', 'Screen 4', 'street-fighter',     '21:00'),
  ('Nueplex Cinemas Askari IV', 'Screen 5', 'ghost-school',       '14:30'),
  ('Nueplex Cinemas Askari IV', 'Screen 5', 'ghost-school',       '17:00'),
  ('Nueplex Cinemas Askari IV', 'Screen 5', 'clayface',           '20:00'),
  ('Nueplex Cinemas Askari IV', 'Screen 6', 'drummer-boy',        '13:30'),
  ('Nueplex Cinemas Askari IV', 'Screen 6', 'drummer-boy',        '16:30'),
  ('Nueplex Cinemas Askari IV', 'Screen 6', 'ghost-school',       '19:30'),
  ('Nueplex Cinemas Askari IV', 'Screen 7', 'hope',               '14:00'),
  ('Nueplex Cinemas Askari IV', 'Screen 7', 'hope',               '18:00'),
  ('Nueplex Cinemas Askari IV', 'Screen 7', 'hope',               '22:00'),
  ('Nueplex Cinemas Askari IV', 'Screen 8', 'the-cat-in-the-hat', '11:30'),
  ('Nueplex Cinemas Askari IV', 'Screen 8', 'the-cat-in-the-hat', '14:00'),
  ('Nueplex Cinemas Askari IV', 'Screen 8', 'the-cat-in-the-hat', '16:30'),
  ('Nueplex Cinemas Askari IV', 'Screen 8', 'street-fighter',     '19:00'),
  ('Nueplex Cinemas Askari IV', 'Screen 9', 'clayface',           '14:30'),
  ('Nueplex Cinemas Askari IV', 'Screen 9', 'clayface',           '18:00'),
  ('Nueplex Cinemas Askari IV', 'Screen 9', 'clayface',           '21:30'),
  -- Cinepax Ocean Mall
  ('Cinepax Ocean Mall', 'The CMAXX',    'street-fighter',     '13:00'),
  ('Cinepax Ocean Mall', 'The CMAXX',    'street-fighter',     '16:00'),
  ('Cinepax Ocean Mall', 'The CMAXX',    'clayface',           '19:00'),
  ('Cinepax Ocean Mall', 'The CMAXX',    'clayface',           '22:00'),
  ('Cinepax Ocean Mall', 'The Gold',     'the-cat-in-the-hat', '12:00'),
  ('Cinepax Ocean Mall', 'The Gold',     'hope',               '15:00'),
  ('Cinepax Ocean Mall', 'The Gold',     'hope',               '19:00'),
  ('Cinepax Ocean Mall', 'The Platinum', 'drummer-boy',        '14:00'),
  ('Cinepax Ocean Mall', 'The Platinum', 'hope',               '18:00'),
  ('Cinepax Ocean Mall', 'The Platinum', 'clayface',           '22:00');

CREATE TEMP TABLE lineup_shows ON COMMIT DROP AS
SELECT m.id AS movie_id, h.id AS hall_id, st.starts_at,
       st.starts_at + make_interval(mins => m.duration_minutes + 20) AS ends_at,
       CASE h.name WHEN 'The Platinum' THEN 1800
                   WHEN 'The CMAXX'    THEN 1000
                   WHEN 'The Gold'     THEN 1000
                   ELSE 900 END::numeric(10,2) AS base_price
FROM lineup_slots ls
JOIN movies  m ON m.slug = ls.movie_slug AND m.status = 'now_showing'
JOIN cinemas c ON c.name = ls.cinema_name
JOIN halls   h ON h.cinema_id = c.id AND h.name = ls.hall_name
CROSS JOIN generate_series(1, 7) AS d(day_offset)
CROSS JOIN LATERAL (
  SELECT ((((now() AT TIME ZONE 'Asia/Karachi')::date + d.day_offset) + ls.start_time)
          AT TIME ZONE 'Asia/Karachi') AS starts_at
) st;

INSERT INTO shows (movie_id, hall_id, starts_at, ends_at, base_price)
SELECT n.movie_id, n.hall_id, n.starts_at, n.ends_at, n.base_price
FROM lineup_shows n
WHERE NOT EXISTS (
  SELECT 1 FROM shows s
  WHERE s.hall_id = n.hall_id
    AND s.status <> 'cancelled'
    AND tstzrange(s.starts_at, s.ends_at, '[)') && tstzrange(n.starts_at, n.ends_at, '[)')
);

SELECT status, count(*) AS films FROM movies GROUP BY status ORDER BY status;
SELECT count(*) AS upcoming_shows FROM shows WHERE status = 'scheduled' AND starts_at > now();

COMMIT;
