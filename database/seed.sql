-- =============================================================================
-- MovieBuddy - sample data for Karachi, week of 8 November 2026
-- Run AFTER schema.sql:   psql -U postgres -d moviebuddy -f seed.sql
--
-- Safe to re-run: it empties all tables first.
--
-- REAL (from public sources, checked 8 Nov 2026 - see database/README.md):
--   * the three Karachi multiplexes reported operating, with published
--     addresses, areas, screen counts and phone numbers
--   * the films: what Karachi cinemas list as now showing / coming soon,
--     with published directors, cast, release dates and running times
--   * runtime = NULL where it hasn't been announced (shown as "Runtime TBA")
--
-- SAMPLE / APPROXIMATE (not published by the cinemas):
--   * per-screen seat layouts (sized to the documented total capacity)
--   * the show schedule and ticket prices (near reported Karachi prices)
--   * age certificates use the app's G/PG/PG-13/R scale, not censor-board ratings
--   * customers and bookings (placeholder people and @example.com addresses)
--
-- Shows cover the next 7 days, counted from the day this script runs (Karachi time).
-- To roll the schedule forward later, run refresh-shows.sql.
-- =============================================================================

BEGIN;

TRUNCATE booking_seats, bookings, shows, seats, halls, cinemas, movies, users
  RESTART IDENTITY CASCADE;

-- -----------------------------------------------------------------------------
-- USERS (placeholder customers; password hashes are not real, so these can't log in)
-- -----------------------------------------------------------------------------
INSERT INTO users (full_name, email, phone, password_hash, role) VALUES
  ('MovieBuddy Admin', 'admin@example.com',       '+92 300 0000000', '$2b$12$SAMPLEONLY.notarealhash.admin000000000000000000000', 'admin'),
  ('Ayesha Khan',      'ayesha.khan@example.com', '+92 301 2345678', '$2b$12$SAMPLEONLY.notarealhash.user01000000000000000000000', 'customer'),
  ('Bilal Ahmed',      'bilal.ahmed@example.com', '+92 302 3456789', '$2b$12$SAMPLEONLY.notarealhash.user02000000000000000000000', 'customer'),
  ('Sara Malik',       'sara.malik@example.com',  '+92 303 4567890', '$2b$12$SAMPLEONLY.notarealhash.user03000000000000000000000', 'customer'),
  ('Hamza Raza',       'hamza.raza@example.com',  NULL,              '$2b$12$SAMPLEONLY.notarealhash.user04000000000000000000000', 'customer');

-- -----------------------------------------------------------------------------
-- MOVIES
-- rating is NULL throughout: no audience rating is recorded for these yet.
-- -----------------------------------------------------------------------------
INSERT INTO movies
  (slug, title, tagline, synopsis, duration_minutes, certificate, language, genres,
   director, cast_members, rating, release_date, status)
VALUES
  -- ---------------------------------------------------------- now showing --
  ('the-cat-in-the-hat', 'The Cat in the Hat', NULL,
   'Warner Bros. Pictures Animation''s film of the Dr. Seuss classic, with Bill Hader voicing the Cat. Screening in English and Urdu-dubbed versions.',
   100, 'PG', 'English', '{Animation,Family,Comedy}', 'Alessandro Carloni, Erica Rivinoja',
   '{"Bill Hader","Quinta Brunson","Bowen Yang","Xochitl Gomez"}', NULL, '2026-11-06', 'now_showing'),

  ('aashiq-rang-rangeelay', 'Aashiq Rang Rangeelay', NULL,
   'A Punjabi comedy musical directed and produced by Riaz Malik, written by Tariq Sahili.',
   128, 'PG', 'Punjabi', '{Comedy,Musical}', 'Riaz Malik',
   '{"Vicky Kodu","Iftikhar Thakur","Naseem Vicky","Qaiser Piya"}', NULL, '2026-11-06', 'now_showing'),

  ('ghost-school', 'Ghost School', NULL,
   'Seemab Gul''s debut feature, following ten-year-old Rabia. It premiered at the Toronto International Film Festival in 2025.',
   88, 'PG', 'Urdu', '{Drama}', 'Seemab Gul',
   '{"Nazualiya Arsalan","Samina Seher","Adnan Shah Tipu"}', NULL, '2026-10-30', 'now_showing'),

  ('clayface', 'Clayface', NULL,
   'A DC Studios horror thriller starring Tom Rhys Harries as Clayface, written by Mike Flanagan and Hossein Amini.',
   120, 'R', 'English', '{Horror,Thriller}', 'James Watkins',
   '{"Tom Rhys Harries","Naomi Ackie","David Dencik","Max Minghella"}', NULL, '2026-10-23', 'now_showing'),

  ('street-fighter', 'Street Fighter', NULL,
   'Legendary and Capcom''s live-action film of the fighting game, with Andrew Koji as Ryu and Noah Centineo as Ken.',
   119, 'PG-13', 'English', '{Action,Adventure}', 'Kitao Sakurai',
   '{"Andrew Koji","Noah Centineo","Callina Liang","Jason Momoa"}', NULL, '2026-10-16', 'now_showing'),

  -- ---------------------------------------------------------- coming soon --
  ('the-hunger-games-sunrise-on-the-reaping', 'The Hunger Games: Sunrise on the Reaping', NULL,
   'A prequel set in Panem twenty-four years before the events of The Hunger Games.',
   NULL, 'PG-13', 'English', '{Action,Adventure,Drama}', 'Francis Lawrence',
   '{}', NULL, '2026-11-20', 'coming_soon'),

  ('hexed', 'Hexed', NULL,
   'Walt Disney Animation Studios'' mother-daughter magical adventure.',
   NULL, 'PG', 'English', '{Animation,Family,Fantasy}', 'Jason Hand, Josie Trinidad',
   '{"Hailee Steinfeld","Rashida Jones"}', NULL, '2026-11-25', 'coming_soon'),

  ('babilin-laneti', 'Babil''in Laneti', NULL,
   'A Turkish horror thriller about a grimoire with origins in ancient Mesopotamia. Screening dubbed in Urdu.',
   77, 'R', 'Urdu (dubbed)', '{Horror,Thriller}', 'Mazlum Yiğit',
   '{"Sefa Zengin","Yaşar Gündem","Şirin Yıldırım"}', NULL, '2026-11-27', 'coming_soon'),

  ('avengers-doomsday', 'Avengers: Doomsday', NULL,
   'The next Avengers film from Marvel Studios.',
   NULL, 'PG-13', 'English', '{Action,Sci-Fi,Adventure}', 'Anthony Russo, Joe Russo',
   '{"Robert Downey Jr."}', NULL, '2026-12-18', 'coming_soon'),

  ('frozen-iii', 'Frozen III', NULL,
   'Elsa and Anna return in the third Frozen film from Walt Disney Animation Studios.',
   NULL, 'PG', 'English', '{Animation,Musical,Family}', 'Jennifer Lee',
   '{"Idina Menzel","Kristen Bell","Josh Gad"}', NULL, '2027-11-24', 'coming_soon'),

  -- --------------------------------------------- past releases (archived) --
  -- Kept for history; hidden from customers, visible to admins.
  ('neelofar', 'Neelofar', NULL,
   'A romantic drama about Neelofar, a visually impaired woman, and Mansoor Ali Khan.',
   118, 'PG', 'Urdu', '{Romance,Drama}', 'Ammar Rasool',
   '{"Fawad Khan","Mahira Khan"}', NULL, '2025-11-28', 'archived'),

  ('love-guru', 'Love Guru', NULL,
   'A romantic comedy starring Humayun Saeed as Adil and Mahira Khan as Sophia Khan, an architect.',
   151, 'PG-13', 'Urdu', '{Romance,Comedy}', 'Nadeem Baig',
   '{"Humayun Saeed","Mahira Khan","Ahmad Ali Butt","Ramsha Khan","Javed Sheikh"}', NULL, '2025-06-06', 'archived'),

  ('deemak', 'Deemak', NULL,
   'A horror family drama directed by Rafay Rashdi from a screenplay by Ayesha Muzaffar.',
   113, 'PG-13', 'Urdu', '{Horror,Drama}', 'Rafay Rashdi',
   '{"Faysal Quraishi","Sonya Hussyn","Samina Peerzada","Javed Sheikh","Bushra Ansari"}', NULL, '2025-06-06', 'archived'),

  ('the-legend-of-maula-jatt', 'The Legend of Maula Jatt', NULL,
   'A soft reboot of the 1979 Punjabi classic Maula Jatt, directed by Bilal Lashari.',
   153, 'PG-13', 'Punjabi', '{Action,Drama}', 'Bilal Lashari',
   '{"Fawad Khan","Mahira Khan","Hamza Ali Abbasi","Humaima Malik","Gohar Rasheed"}', NULL, '2022-10-13', 'archived');

-- -----------------------------------------------------------------------------
-- CINEMAS - Karachi multiplexes reported operating
-- -----------------------------------------------------------------------------
INSERT INTO cinemas (name, address, area, city, phone) VALUES
  ('Nueplex Cinemas DHA',       'The Place, Khayaban-e-Shaheen, Phase VIII, DHA',          'DHA',       'Karachi', '021-111-683-683'),
  ('Nueplex Cinemas Askari IV', 'Main Rashid Minhas Road, Askari IV',                      'Askari IV', 'Karachi', '021-111-683-683'),
  ('Cinepax Ocean Mall',        '4th Floor, Ocean Mall, Khayaban-e-Jami, Block 9, Clifton', 'Clifton',   'Karachi', '021-35140898');

-- -----------------------------------------------------------------------------
-- HALLS + SEATS
-- Screen counts are as published (Nueplex DHA: 5 theatres / ~1,200 seats;
-- Nueplex Askari IV: 9 screens / ~1,600 seats; Cinepax Ocean Mall: The Gold,
-- The Platinum and The CMAXX). Row/seat layouts are approximations.
-- -----------------------------------------------------------------------------
CREATE TEMP TABLE seed_layout (
  cinema_name TEXT, hall_name TEXT, hall_type TEXT,
  row_count INT, seats_per_row INT, premium_from_row INT
) ON COMMIT DROP;

INSERT INTO seed_layout
SELECT 'Nueplex Cinemas DHA', 'Screen ' || n, 'standard', 12, 20, 11 FROM generate_series(1, 5) AS n   -- 5 x 240 = 1,200
UNION ALL
SELECT 'Nueplex Cinemas Askari IV', 'Screen ' || n, 'standard', 10, 18, 10 FROM generate_series(1, 9) AS n -- 9 x 180 = 1,620
UNION ALL
VALUES
  ('Cinepax Ocean Mall', 'The CMAXX',    'standard', 14, 22, 13),
  ('Cinepax Ocean Mall', 'The Gold',     'standard', 10, 16, 99),
  ('Cinepax Ocean Mall', 'The Platinum', 'vip',       4, 10, 99);

INSERT INTO halls (cinema_id, name, hall_type)
SELECT c.id, l.hall_name, l.hall_type
FROM seed_layout l JOIN cinemas c ON c.name = l.cinema_name;

INSERT INTO seats (hall_id, row_label, seat_number, seat_type, col)
SELECT
  h.id,
  chr(64 + r),
  n,
  CASE
    WHEN l.hall_type = 'vip'                            THEN 'recliner'
    WHEN r >= l.premium_from_row                        THEN 'premium'
    WHEN l.hall_type = 'standard' AND r = 1 AND n <= 2  THEN 'wheelchair'
    ELSE 'standard'
  END,
  n
FROM seed_layout l
JOIN cinemas c ON c.name = l.cinema_name
JOIN halls   h ON h.cinema_id = c.id AND h.name = l.hall_name
CROSS JOIN LATERAL generate_series(1, l.row_count)     AS r
CROSS JOIN LATERAL generate_series(1, l.seats_per_row) AS n;

-- -----------------------------------------------------------------------------
-- SHOWS (sample schedule, cinema local time = Asia/Karachi)
-- ends_at = start + runtime + 20 min (ads, trailers, cleaning).
-- -----------------------------------------------------------------------------
CREATE TEMP TABLE seed_shows (
  key          TEXT PRIMARY KEY,
  cinema_name  TEXT,
  hall_name    TEXT,
  movie_slug   TEXT,
  day_offset   INT,
  starts_at    TIMESTAMPTZ,
  base_price   NUMERIC(10,2)
) ON COMMIT DROP;

-- "Today" in Karachi, so the schedule is right whatever time zone the server uses.
INSERT INTO seed_shows (key, cinema_name, hall_name, movie_slug, day_offset, starts_at, base_price)
SELECT key, cinema_name, hall_name, movie_slug, day_offset,
       (((now() AT TIME ZONE 'Asia/Karachi')::date + day_offset) + start_time::time) AT TIME ZONE 'Asia/Karachi',
       base_price
FROM (VALUES
  -- Nueplex Cinemas DHA
  ('ND-S1-CAT',        'Nueplex Cinemas DHA',       'Screen 1',     'the-cat-in-the-hat',    1, '13:00',  900),
  ('ND-S1-CAT-EVE',    'Nueplex Cinemas DHA',       'Screen 1',     'the-cat-in-the-hat',    1, '16:00',  900),
  ('ND-S2-AASHIQ',     'Nueplex Cinemas DHA',       'Screen 2',     'aashiq-rang-rangeelay', 1, '14:00',  900),
  ('ND-S2-AASHIQ-EVE', 'Nueplex Cinemas DHA',       'Screen 2',     'aashiq-rang-rangeelay', 1, '19:30',  900),
  ('ND-S3-CLAY',       'Nueplex Cinemas DHA',       'Screen 3',     'clayface',              1, '21:30',  900),
  ('ND-S3-CLAY-D2',    'Nueplex Cinemas DHA',       'Screen 3',     'clayface',              2, '21:30',  900),
  ('ND-S4-SF',         'Nueplex Cinemas DHA',       'Screen 4',     'street-fighter',        1, '18:00',  900),
  ('ND-S5-GHOST',      'Nueplex Cinemas DHA',       'Screen 5',     'ghost-school',          1, '17:00',  900),
  -- Nueplex Cinemas Askari IV
  ('NA-S1-AASHIQ',     'Nueplex Cinemas Askari IV', 'Screen 1',     'aashiq-rang-rangeelay', 1, '13:30',  900),
  ('NA-S1-AASHIQ-D2',  'Nueplex Cinemas Askari IV', 'Screen 1',     'aashiq-rang-rangeelay', 2, '19:00',  900),
  ('NA-S2-CAT',        'Nueplex Cinemas Askari IV', 'Screen 2',     'the-cat-in-the-hat',    1, '11:30',  900),
  ('NA-S3-CLAY',       'Nueplex Cinemas Askari IV', 'Screen 3',     'clayface',              1, '20:00',  900),
  ('NA-S4-SF',         'Nueplex Cinemas Askari IV', 'Screen 4',     'street-fighter',        1, '12:00',  900),
  ('NA-S5-CAT',        'Nueplex Cinemas Askari IV', 'Screen 5',     'the-cat-in-the-hat',    1, '15:00',  900),
  ('NA-S6-GHOST',      'Nueplex Cinemas Askari IV', 'Screen 6',     'ghost-school',          1, '18:30',  900),
  ('NA-S7-SF',         'Nueplex Cinemas Askari IV', 'Screen 7',     'street-fighter',        2, '21:00',  900),
  ('NA-S8-CAT',        'Nueplex Cinemas Askari IV', 'Screen 8',     'the-cat-in-the-hat',    2, '11:30',  900),
  ('NA-S9-CLAY',       'Nueplex Cinemas Askari IV', 'Screen 9',     'clayface',              2, '22:00',  900),
  -- Cinepax Ocean Mall
  ('CO-CMAXX-SF',      'Cinepax Ocean Mall',        'The CMAXX',    'street-fighter',        1, '16:30', 1000),
  ('CO-CMAXX-CLAY',    'Cinepax Ocean Mall',        'The CMAXX',    'clayface',              1, '20:30', 1000),
  ('CO-CMAXX-CAT',     'Cinepax Ocean Mall',        'The CMAXX',    'the-cat-in-the-hat',    2, '14:00', 1000),
  ('CO-GOLD-GHOST',    'Cinepax Ocean Mall',        'The Gold',     'ghost-school',          1, '18:00',  900),
  ('CO-GOLD-AASHIQ',   'Cinepax Ocean Mall',        'The Gold',     'aashiq-rang-rangeelay', 2, '16:00',  900),
  ('CO-PLAT-AASHIQ',   'Cinepax Ocean Mall',        'The Platinum', 'aashiq-rang-rangeelay', 1, '21:00', 1800),
  ('CO-PLAT-CLAY',     'Cinepax Ocean Mall',        'The Platinum', 'clayface',              2, '19:00', 1800)
) AS v(key, cinema_name, hall_name, movie_slug, day_offset, start_time, base_price);

-- Repeat tomorrow's programme on days 3-7, so a deployed demo has a full week of shows.
INSERT INTO seed_shows (key, cinema_name, hall_name, movie_slug, day_offset, starts_at, base_price)
SELECT s.key || '-D' || d, s.cinema_name, s.hall_name, s.movie_slug, d,
       s.starts_at + make_interval(days => d - 1), s.base_price
FROM seed_shows s
CROSS JOIN generate_series(3, 7) AS d
WHERE s.day_offset = 1;

INSERT INTO shows (movie_id, hall_id, starts_at, ends_at, base_price)
SELECT m.id, h.id, s.starts_at,
       s.starts_at + make_interval(mins => m.duration_minutes + 20),
       s.base_price
FROM seed_shows s
JOIN movies  m ON m.slug = s.movie_slug
JOIN cinemas c ON c.name = s.cinema_name
JOIN halls   h ON h.cinema_id = c.id AND h.name = s.hall_name;

CREATE TEMP TABLE seed_show_ids ON COMMIT DROP AS
SELECT s.key, sh.id AS show_id, sh.hall_id, sh.base_price
FROM seed_shows s
JOIN cinemas c  ON c.name = s.cinema_name
JOIN halls   h  ON h.cinema_id = c.id AND h.name = s.hall_name
JOIN shows   sh ON sh.hall_id = h.id AND sh.starts_at = s.starts_at;

-- -----------------------------------------------------------------------------
-- BOOKINGS (placeholder customers)
-- -----------------------------------------------------------------------------
INSERT INTO bookings (booking_ref, user_id, show_id, status, payment_method, expires_at, confirmed_at)
SELECT b.ref, u.id, k.show_id, b.status, b.payment_method,
       CASE WHEN b.status = 'pending'   THEN now() + interval '10 minutes' END,
       CASE WHEN b.status = 'confirmed' THEN now() - interval '1 hour'     END
FROM (VALUES
  ('MB7K2Q9X', 'ayesha.khan@example.com', 'ND-S3-CLAY',      'confirmed', 'jazzcash'),
  ('MB4H8N2P', 'bilal.ahmed@example.com', 'NA-S5-CAT',       'confirmed', 'easypaisa'),
  ('MB9T3W6R', 'sara.malik@example.com',  'CO-PLAT-AASHIQ',  'confirmed', 'jazzcash'),
  ('MB2D5F8L', 'hamza.raza@example.com',  'NA-S4-SF',        'pending',   NULL),
  ('MB6C1V4M', 'ayesha.khan@example.com', 'NA-S1-AASHIQ-D2', 'confirmed', 'jazzcash')
) AS b(ref, email, show_key, status, payment_method)
JOIN users u         ON u.email = b.email
JOIN seed_show_ids k ON k.key = b.show_key;

-- price = base x 1.25 for premium seats, base otherwise (see app/domain/seat_categories.py)
CREATE TEMP TABLE seed_booking_seats (booking_ref TEXT, row_label TEXT, seat_number INT) ON COMMIT DROP;
INSERT INTO seed_booking_seats VALUES
  ('MB7K2Q9X', 'K', 10), ('MB7K2Q9X', 'K', 11),                                          -- 2 premium seats
  ('MB4H8N2P', 'E', 5), ('MB4H8N2P', 'E', 6), ('MB4H8N2P', 'E', 7), ('MB4H8N2P', 'E', 8), -- family of 4
  ('MB9T3W6R', 'B', 4), ('MB9T3W6R', 'B', 5),                                            -- 2 Platinum recliners
  ('MB2D5F8L', 'F', 7),                                                                  -- seat on hold
  ('MB6C1V4M', 'D', 6), ('MB6C1V4M', 'D', 7);                                            -- will be cancelled

INSERT INTO booking_seats (booking_id, show_id, seat_id, price)
SELECT b.id, b.show_id, se.id,
       ROUND(k.base_price * CASE se.seat_type WHEN 'premium' THEN 1.25 ELSE 1.00 END, 2)
FROM seed_booking_seats x
JOIN bookings      b  ON b.booking_ref = x.booking_ref
JOIN seed_show_ids k  ON k.show_id = b.show_id
JOIN seats         se ON se.hall_id = k.hall_id
                     AND se.row_label = x.row_label
                     AND se.seat_number = x.seat_number;

-- Ayesha cancels her Aashiq Rang Rangeelay booking -> trigger releases D6 and D7.
UPDATE bookings SET status = 'cancelled', cancelled_at = now() WHERE booking_ref = 'MB6C1V4M';

-- Bilal then books one of the released seats (D6) for the same show.
INSERT INTO bookings (booking_ref, user_id, show_id, status, payment_method, confirmed_at)
SELECT 'MB8P5Q2Z', u.id, k.show_id, 'confirmed', 'easypaisa', now()
FROM users u, seed_show_ids k
WHERE u.email = 'bilal.ahmed@example.com' AND k.key = 'NA-S1-AASHIQ-D2';

INSERT INTO booking_seats (booking_id, show_id, seat_id, price)
SELECT b.id, b.show_id, se.id, k.base_price
FROM bookings b
JOIN seed_show_ids k ON k.show_id = b.show_id
JOIN seats se        ON se.hall_id = k.hall_id AND se.row_label = 'D' AND se.seat_number = 6
WHERE b.booking_ref = 'MB8P5Q2Z';

COMMIT;
