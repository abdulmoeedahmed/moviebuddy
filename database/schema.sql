-- =============================================================================
-- MovieBuddy - PostgreSQL schema
-- Target: PostgreSQL 14+
--
-- Run:   psql -U postgres -d moviebuddy -f schema.sql
--
-- WARNING: this script DROPS and recreates every MovieBuddy table.
-- =============================================================================

BEGIN;

-- btree_gist lets us use "=" on plain columns inside an EXCLUDE constraint,
-- which is how we stop two shows overlapping in the same hall.
CREATE EXTENSION IF NOT EXISTS btree_gist;

DROP VIEW  IF EXISTS v_show_seat_availability;
DROP TABLE IF EXISTS listing_titles CASCADE;
DROP TABLE IF EXISTS listing_runs CASCADE;
DROP TABLE IF EXISTS movie_alerts CASCADE;
DROP TABLE IF EXISTS advance_bookings CASCADE;
DROP TABLE IF EXISTS waitlist CASCADE;
DROP TABLE IF EXISTS hall_online_seats CASCADE;
DROP TABLE IF EXISTS cinema_sold_seats CASCADE;
DROP TABLE IF EXISTS booking_seats CASCADE;
DROP TABLE IF EXISTS payment_accounts CASCADE;
DROP TABLE IF EXISTS bookings      CASCADE;
DROP TABLE IF EXISTS shows         CASCADE;
DROP TABLE IF EXISTS seats         CASCADE;
DROP TABLE IF EXISTS halls         CASCADE;
DROP TABLE IF EXISTS cinemas       CASCADE;
DROP TABLE IF EXISTS movies        CASCADE;
DROP TABLE IF EXISTS password_resets CASCADE;
DROP TABLE IF EXISTS users         CASCADE;

-- -----------------------------------------------------------------------------
-- Shared trigger: keep updated_at current on every UPDATE
-- -----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION set_updated_at() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
  NEW.updated_at := now();
  RETURN NEW;
END;
$$;

-- =============================================================================
-- USERS - customers and administrators
-- =============================================================================
CREATE TABLE users (
  id             BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  full_name      VARCHAR(100) NOT NULL CHECK (length(trim(full_name)) > 0),
  email          VARCHAR(255) NOT NULL
                 CHECK (email ~* '^[^@\s]+@[^@\s]+\.[^@\s]+$'),
  phone          VARCHAR(20)
                 CHECK (phone IS NULL OR phone ~ '^\+?[0-9 \-]{7,20}$'),
  password_hash  VARCHAR(255) NOT NULL,           -- bcrypt/argon2 hash, never plain text
  role           VARCHAR(20)  NOT NULL DEFAULT 'customer'
                 CHECK (role IN ('customer', 'admin', 'staff')),   -- staff: door ticket checks only
  is_active      BOOLEAN      NOT NULL DEFAULT TRUE,
  created_at     TIMESTAMPTZ  NOT NULL DEFAULT now(),
  updated_at     TIMESTAMPTZ  NOT NULL DEFAULT now()
);

-- Emails are unique regardless of letter case (Ali@x.com == ali@x.com).
CREATE UNIQUE INDEX uq_users_email_lower ON users (lower(email));

CREATE TRIGGER trg_users_updated_at
  BEFORE UPDATE ON users FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- "Forgot password" links (migration 019): only a hash of the token is stored;
-- a link works once, for 15 minutes, and a newer link cancels older ones.
CREATE TABLE password_resets (
  id          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  user_id     BIGINT      NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  token_hash  CHAR(64)    NOT NULL UNIQUE,          -- sha256 hex of the token in the link
  expires_at  TIMESTAMPTZ NOT NULL,
  used_at     TIMESTAMPTZ,                          -- set when used, or cancelled by a newer link
  created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_password_resets_user ON password_resets (user_id);

-- =============================================================================
-- MOVIES - the catalogue (fields match the frontend's sample data)
-- =============================================================================
CREATE TABLE movies (
  id                BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  slug              VARCHAR(120) NOT NULL UNIQUE
                    CHECK (slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'),   -- URL-safe id, e.g. 'dune-part-two'
  title             VARCHAR(200) NOT NULL,
  tagline           VARCHAR(255),
  synopsis          TEXT,
  duration_minutes  SMALLINT     CHECK (duration_minutes BETWEEN 1 AND 600),  -- NULL = not announced yet
  certificate       VARCHAR(10)  NOT NULL
                    CHECK (certificate IN ('G', 'PG', 'PG-13', 'R', 'NC-17')),
  language          VARCHAR(50)  NOT NULL DEFAULT 'English',
  genres            TEXT[]       NOT NULL DEFAULT '{}',
  director          VARCHAR(150),
  cast_members      TEXT[]       NOT NULL DEFAULT '{}',
  rating            NUMERIC(3,1) CHECK (rating BETWEEN 0 AND 10),  -- NULL until released
  release_date      DATE         NOT NULL,
  status            VARCHAR(20)  NOT NULL DEFAULT 'coming_soon'
                    CHECK (status IN ('coming_soon', 'now_showing', 'archived')),
  poster_url        TEXT,
  trailer_url       TEXT,
  created_at        TIMESTAMPTZ  NOT NULL DEFAULT now(),
  updated_at        TIMESTAMPTZ  NOT NULL DEFAULT now(),
  -- A runtime may be unannounced only before release.
  CONSTRAINT chk_movies_runtime_known CHECK (status = 'coming_soon' OR duration_minutes IS NOT NULL)
);

CREATE INDEX idx_movies_status ON movies (status);
CREATE INDEX idx_movies_genres ON movies USING GIN (genres);     -- fast "genre = X" filters

CREATE TRIGGER trg_movies_updated_at
  BEFORE UPDATE ON movies FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- =============================================================================
-- CINEMAS - physical venues
-- =============================================================================
CREATE TABLE cinemas (
  id          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  name        VARCHAR(150) NOT NULL,
  address     VARCHAR(255) NOT NULL,
  area        VARCHAR(100) NOT NULL,                 -- neighbourhood, e.g. 'Clifton', 'DHA'
  city        VARCHAR(100) NOT NULL DEFAULT 'Karachi',
  phone       VARCHAR(20),
  is_active   BOOLEAN      NOT NULL DEFAULT TRUE,
  created_at  TIMESTAMPTZ  NOT NULL DEFAULT now(),
  updated_at  TIMESTAMPTZ  NOT NULL DEFAULT now(),
  CONSTRAINT uq_cinemas_name_city UNIQUE (name, city)
);

CREATE INDEX idx_cinemas_city_area ON cinemas (city, area);

CREATE TRIGGER trg_cinemas_updated_at
  BEFORE UPDATE ON cinemas FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- =============================================================================
-- HALLS - screens inside a cinema (1 cinema -> many halls)
-- =============================================================================
CREATE TABLE halls (
  id          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  cinema_id   BIGINT      NOT NULL REFERENCES cinemas (id) ON DELETE CASCADE,
  name        VARCHAR(50) NOT NULL,                -- e.g. 'Hall 1', 'IMAX'
  hall_type   VARCHAR(20) NOT NULL DEFAULT 'standard'
              CHECK (hall_type IN ('standard', 'imax', '3d', 'vip')),
  is_active   BOOLEAN     NOT NULL DEFAULT TRUE,
  -- seat block only: online booking closes this many minutes before a show
  online_cutoff_minutes SMALLINT NOT NULL DEFAULT 0,
  CONSTRAINT uq_halls_cinema_name UNIQUE (cinema_id, name),
  CONSTRAINT ck_halls_online_cutoff CHECK (online_cutoff_minutes BETWEEN 0 AND 1440)
);

CREATE INDEX idx_halls_cinema ON halls (cinema_id);

-- =============================================================================
-- SEATS - fixed seat map of a hall (1 hall -> many seats)
-- Capacity of a hall = COUNT(*) of its active seats.
-- =============================================================================
CREATE TABLE seats (
  id           BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  hall_id      BIGINT      NOT NULL REFERENCES halls (id) ON DELETE CASCADE,
  row_label    VARCHAR(2)  NOT NULL CHECK (row_label ~ '^[A-Z]{1,2}$'),
  seat_number  SMALLINT    NOT NULL CHECK (seat_number BETWEEN 1 AND 100),
  seat_type    VARCHAR(20) NOT NULL DEFAULT 'standard'
               CHECK (seat_type IN ('standard', 'premium', 'recliner', 'gallery', 'wheelchair')),
  is_active    BOOLEAN     NOT NULL DEFAULT TRUE,   -- FALSE = broken/removed, not bookable
  col          SMALLINT    CHECK (col BETWEEN 1 AND 100),  -- grid column on the seat map (aisles = gaps);
                                                          -- NULL = retired seat kept for old bookings
  CONSTRAINT uq_seats_position UNIQUE (hall_id, row_label, seat_number)
);

CREATE INDEX idx_seats_hall ON seats (hall_id);

-- =============================================================================
-- SHOWS - one screening of a movie in a hall at a time
-- (movie 1 -> many shows, hall 1 -> many shows)
-- =============================================================================
CREATE TABLE shows (
  id          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  movie_id    BIGINT        NOT NULL REFERENCES movies (id) ON DELETE RESTRICT,
  hall_id     BIGINT        NOT NULL REFERENCES halls  (id) ON DELETE RESTRICT,
  starts_at   TIMESTAMPTZ   NOT NULL,
  ends_at     TIMESTAMPTZ   NOT NULL,
  base_price  NUMERIC(10,2) NOT NULL CHECK (base_price >= 0),  -- price of a 'standard' seat
  status      VARCHAR(20)   NOT NULL DEFAULT 'scheduled'
              CHECK (status IN ('scheduled', 'cancelled', 'completed')),
  created_at  TIMESTAMPTZ   NOT NULL DEFAULT now(),
  updated_at  TIMESTAMPTZ   NOT NULL DEFAULT now(),
  CONSTRAINT chk_shows_time_order CHECK (ends_at > starts_at),
  -- A hall cannot run two (non-cancelled) shows whose time ranges overlap.
  CONSTRAINT ex_shows_no_overlap EXCLUDE USING gist (
    hall_id WITH =,
    tstzrange(starts_at, ends_at, '[)') WITH &&
  ) WHERE (status <> 'cancelled')
);

CREATE INDEX idx_shows_movie_time ON shows (movie_id, starts_at);
CREATE INDEX idx_shows_hall_time  ON shows (hall_id, starts_at);

CREATE TRIGGER trg_shows_updated_at
  BEFORE UPDATE ON shows FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- =============================================================================
-- BOOKINGS - one checkout by a user for one show (user 1 -> many bookings)
-- =============================================================================
CREATE TABLE bookings (
  id            BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  booking_ref   VARCHAR(12)   NOT NULL UNIQUE
                CHECK (booking_ref ~ '^MB[A-Z0-9]{6,10}$'),      -- shown on the e-ticket
  user_id       BIGINT        NOT NULL REFERENCES users (id) ON DELETE RESTRICT,
  show_id       BIGINT        NOT NULL REFERENCES shows (id) ON DELETE RESTRICT,
  status        VARCHAR(20)   NOT NULL DEFAULT 'pending'
                CHECK (status IN ('pending', 'confirmed', 'cancelled', 'refunded')),
  total_amount  NUMERIC(10,2) NOT NULL DEFAULT 0 CHECK (total_amount >= 0),  -- kept in sync by trigger
  payment_method VARCHAR(20)
                -- mobile wallets; card/wallet/cash only for bookings made before Nov 2026
                CHECK (payment_method IN ('easypaisa', 'jazzcash', 'nayapay', 'sadapay', 'card', 'wallet', 'cash')),
  expires_at    TIMESTAMPTZ,              -- seat hold deadline while 'pending'
  -- Manual wallet payment: the customer sends money to MovieBuddy's wallet and
  -- reports the transaction ID; an admin checks it arrived, then confirms.
  payment_reference    VARCHAR(30)
                       CHECK (payment_reference IS NULL OR payment_reference ~ '^[A-Za-z0-9]{6,30}$'),
  payer_account        VARCHAR(11)
                       CHECK (payer_account IS NULL OR payer_account ~ '^03[0-9]{9}$'),
  payment_submitted_at TIMESTAMPTZ,       -- set while the payment waits for an admin
  payment_note         VARCHAR(200),      -- e.g. why a payment was rejected
  payment_group        VARCHAR(12),       -- bookings paid with one transfer share this (first booking_ref)
  reminder_sent_at     TIMESTAMPTZ,       -- "your show is today" e-mail sent (migration 025)
  confirmed_at  TIMESTAMPTZ,
  cancelled_at  TIMESTAMPTZ,
  checked_in_at TIMESTAMPTZ,                -- first scan of the e-ticket QR at the door
  checked_in_by BIGINT REFERENCES users (id) ON DELETE SET NULL,
  created_at    TIMESTAMPTZ   NOT NULL DEFAULT now(),
  updated_at    TIMESTAMPTZ   NOT NULL DEFAULT now(),
  -- Lets booking_seats reference (id, show_id) so a seat row can't point at a different show.
  CONSTRAINT uq_bookings_id_show UNIQUE (id, show_id),
  CONSTRAINT chk_bookings_confirmed CHECK (status <> 'confirmed' OR confirmed_at IS NOT NULL),
  CONSTRAINT chk_bookings_cancelled CHECK (status NOT IN ('cancelled', 'refunded') OR cancelled_at IS NOT NULL),
  CONSTRAINT chk_bookings_pending   CHECK (status <> 'pending' OR expires_at IS NOT NULL),
  CONSTRAINT chk_bookings_payment_group CHECK (payment_reference IS NULL OR payment_group IS NOT NULL),
  -- One wallet transaction pays for one group of live bookings (several films can be paid together)
  CONSTRAINT ex_bookings_payment_reference
    EXCLUDE USING gist (payment_method WITH =, (upper(payment_reference)) WITH =, payment_group WITH <>)
    WHERE (payment_reference IS NOT NULL AND status IN ('pending', 'confirmed'))
);

CREATE INDEX idx_bookings_user ON bookings (user_id, created_at DESC);
CREATE INDEX idx_bookings_payment_group ON bookings (payment_group) WHERE payment_group IS NOT NULL;
CREATE INDEX idx_bookings_show ON bookings (show_id);

CREATE TRIGGER trg_bookings_updated_at
  BEFORE UPDATE ON bookings FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- =============================================================================
-- PAYMENT_ACCOUNTS - MovieBuddy's own wallets that customers pay into
-- (set by an admin; only active ones are offered at checkout)
-- =============================================================================
CREATE TABLE payment_accounts (
  method          VARCHAR(20)  PRIMARY KEY
                  CHECK (method IN ('easypaisa', 'jazzcash', 'nayapay', 'sadapay')),
  account_number  VARCHAR(11)  NOT NULL CHECK (account_number ~ '^03[0-9]{9}$'),
  account_title   VARCHAR(100) NOT NULL CHECK (length(trim(account_title)) > 0),
  is_active       BOOLEAN      NOT NULL DEFAULT TRUE,
  updated_at      TIMESTAMPTZ  NOT NULL DEFAULT now()
);

CREATE TRIGGER trg_payment_accounts_updated_at
  BEFORE UPDATE ON payment_accounts FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- =============================================================================
-- BOOKING_SEATS - the seats inside a booking (booking 1 -> many seats)
-- Junction between bookings and seats, scoped to a show.
-- =============================================================================
CREATE TABLE booking_seats (
  id           BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  booking_id   BIGINT        NOT NULL,
  show_id      BIGINT        NOT NULL,             -- copied from the booking; needed for the uniqueness rule
  seat_id      BIGINT        NOT NULL REFERENCES seats (id) ON DELETE RESTRICT,
  price        NUMERIC(10,2) NOT NULL CHECK (price >= 0),  -- price paid, frozen at booking time
  released_at  TIMESTAMPTZ,                        -- set when the booking is cancelled/refunded
  CONSTRAINT fk_booking_seats_booking
    FOREIGN KEY (booking_id, show_id) REFERENCES bookings (id, show_id) ON DELETE CASCADE,
  CONSTRAINT uq_booking_seats_booking_seat UNIQUE (booking_id, seat_id)
);

-- THE core business rule: a seat can be held by only one live booking per show.
-- Released rows (cancelled bookings) are ignored, so the seat can be re-sold.
CREATE UNIQUE INDEX uq_booking_seats_show_seat_live
  ON booking_seats (show_id, seat_id) WHERE released_at IS NULL;

CREATE INDEX idx_booking_seats_seat ON booking_seats (seat_id);

-- -----------------------------------------------------------------------------
-- Trigger: the seat must belong to the hall the show is playing in,
-- and must be active.
-- -----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION check_booking_seat_hall() RETURNS trigger
LANGUAGE plpgsql AS $$
DECLARE
  v_show_hall BIGINT;
  v_seat_hall BIGINT;
  v_seat_active BOOLEAN;
BEGIN
  SELECT hall_id INTO v_show_hall FROM shows WHERE id = NEW.show_id;
  SELECT hall_id, is_active INTO v_seat_hall, v_seat_active FROM seats WHERE id = NEW.seat_id;

  IF v_seat_hall IS DISTINCT FROM v_show_hall THEN
    RAISE EXCEPTION 'Seat % is not in the hall of show %', NEW.seat_id, NEW.show_id
      USING ERRCODE = 'check_violation';
  END IF;
  IF NOT v_seat_active THEN
    RAISE EXCEPTION 'Seat % is not available for booking', NEW.seat_id
      USING ERRCODE = 'check_violation';
  END IF;
  RETURN NEW;
END;
$$;

CREATE TRIGGER trg_booking_seats_hall
  BEFORE INSERT OR UPDATE OF seat_id, show_id ON booking_seats
  FOR EACH ROW EXECUTE FUNCTION check_booking_seat_hall();

-- -----------------------------------------------------------------------------
-- Trigger: keep bookings.total_amount = SUM(price) of its seats.
-- -----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION refresh_booking_total() RETURNS trigger
LANGUAGE plpgsql AS $$
DECLARE
  v_booking_id BIGINT := COALESCE(NEW.booking_id, OLD.booking_id);
BEGIN
  UPDATE bookings b
     SET total_amount = COALESCE(
           (SELECT SUM(price) FROM booking_seats WHERE booking_id = v_booking_id), 0)
   WHERE b.id = v_booking_id;
  RETURN NULL;
END;
$$;

CREATE TRIGGER trg_booking_seats_total
  AFTER INSERT OR UPDATE OF price OR DELETE ON booking_seats
  FOR EACH ROW EXECUTE FUNCTION refresh_booking_total();

-- -----------------------------------------------------------------------------
-- Trigger: when a booking is cancelled/refunded, release its seats so they
-- can be booked again (history is kept, not deleted).
-- -----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION release_seats_on_cancel() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
  IF NEW.status IN ('cancelled', 'refunded') AND OLD.status NOT IN ('cancelled', 'refunded') THEN
    UPDATE booking_seats SET released_at = now()
     WHERE booking_id = NEW.id AND released_at IS NULL;
  END IF;
  RETURN NEW;
END;
$$;

CREATE TRIGGER trg_bookings_release_seats
  AFTER UPDATE OF status ON bookings
  FOR EACH ROW EXECUTE FUNCTION release_seats_on_cancel();

-- =============================================================================
-- Seat blocks (migration 021): seats a cinema sets aside for MovieBuddy in a hall.
-- When a hall has rows here, only these seats are sold online.
-- =============================================================================
CREATE TABLE hall_online_seats (
  hall_id  BIGINT NOT NULL REFERENCES halls(id) ON DELETE CASCADE,
  seat_id  BIGINT NOT NULL REFERENCES seats(id) ON DELETE CASCADE,
  PRIMARY KEY (hall_id, seat_id)
);

-- =============================================================================
-- CINEMA_SOLD_SEATS - seats sold at the cinema's own counter (migration 015).
-- MovieBuddy can't see those sales; when the admin finds out, the seats are
-- recorded here so the seat map shows them taken and they can't be booked.
-- =============================================================================
CREATE TABLE cinema_sold_seats (
  show_id     BIGINT      NOT NULL REFERENCES shows(id) ON DELETE CASCADE,
  seat_id     BIGINT      NOT NULL REFERENCES seats(id) ON DELETE CASCADE,
  booking_id  BIGINT      REFERENCES bookings(id) ON DELETE SET NULL,  -- the MovieBuddy booking that found out
  marked_by   BIGINT      REFERENCES users(id) ON DELETE SET NULL,     -- the admin
  created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY (show_id, seat_id)
);

-- Final guard: a seat sold at the cinema can't be put in a live booking.
-- Reported like the live-seat unique index, so the API says "Just taken".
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

CREATE TRIGGER trg_booking_seats_not_sold_at_cinema
  BEFORE INSERT OR UPDATE OF seat_id, show_id ON booking_seats
  FOR EACH ROW EXECUTE FUNCTION check_seat_not_sold_at_cinema();

-- =============================================================================
-- VIEW: seat map for a show - which seats are free/taken.
-- Usage: SELECT * FROM v_show_seat_availability WHERE show_id = 1;
-- =============================================================================
CREATE VIEW v_show_seat_availability AS
SELECT
  sh.id          AS show_id,
  se.id          AS seat_id,
  se.row_label,
  se.seat_number,
  se.seat_type,
  (bs.id IS NOT NULL) AS is_booked
FROM shows sh
JOIN seats se
  ON se.hall_id = sh.hall_id AND se.is_active
LEFT JOIN booking_seats bs
  ON bs.show_id = sh.id AND bs.seat_id = se.id AND bs.released_at IS NULL;

COMMIT;

-- =============================================================================
-- Waitlist (migration 022): people waiting for MovieBuddy to open, one per mobile.
-- =============================================================================
CREATE TABLE waitlist (
  id               BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  name             VARCHAR(80)  NOT NULL,
  email            VARCHAR(255) NOT NULL,                          -- stored in lower case (migration 023)
  favourite_cinema VARCHAR(100),
  source           VARCHAR(40),
  created_at       TIMESTAMPTZ  NOT NULL DEFAULT now(),
  launch_emailed_at TIMESTAMPTZ,                                   -- "MovieBuddy is open" e-mail sent (migration 025)
  CONSTRAINT uq_waitlist_email UNIQUE (email),
  CONSTRAINT ck_waitlist_email_lower CHECK (email = lower(email))
);

-- =============================================================================
-- Advance booking (migration 024): a coming-soon film is bookable only at the
-- cinemas that opened advance booking for it (Admin -> Advance booking).
-- =============================================================================
CREATE TABLE advance_bookings (
  id         BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  movie_id   BIGINT      NOT NULL REFERENCES movies(id)  ON DELETE CASCADE,
  cinema_id  BIGINT      NOT NULL REFERENCES cinemas(id) ON DELETE CASCADE,
  opened_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT uq_advance_bookings UNIQUE (movie_id, cinema_id)
);
CREATE INDEX ix_advance_bookings_cinema ON advance_bookings (cinema_id);

-- =============================================================================
-- "Notify me" (migration 025): e-mailed once when the film opens for booking.
-- =============================================================================
CREATE TABLE movie_alerts (
  id          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  movie_id    BIGINT       NOT NULL REFERENCES movies(id) ON DELETE CASCADE,
  email       VARCHAR(255) NOT NULL,
  user_id     BIGINT       REFERENCES users(id) ON DELETE SET NULL,
  created_at  TIMESTAMPTZ  NOT NULL DEFAULT now(),
  sent_at     TIMESTAMPTZ,
  CONSTRAINT uq_movie_alerts UNIQUE (movie_id, email),
  CONSTRAINT ck_movie_alerts_email_lower CHECK (email = lower(email))
);
CREATE INDEX ix_movie_alerts_unsent ON movie_alerts (movie_id) WHERE sent_at IS NULL;

-- =============================================================================
-- Cinema listings (migration 026): showtimes read from the cinemas' websites.
-- =============================================================================
CREATE TABLE listing_runs (
  id           BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  started_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
  finished_at  TIMESTAMPTZ,
  trigger      VARCHAR(10) NOT NULL DEFAULT 'daily' CHECK (trigger IN ('daily', 'admin')),
  ok           BOOLEAN,
  summary      JSONB       NOT NULL DEFAULT '{}'
);
CREATE INDEX ix_listing_runs_started ON listing_runs (started_at DESC);

CREATE TABLE listing_titles (
  title_key    VARCHAR(200) PRIMARY KEY,              -- normalised title, e.g. 'avengers doomsday'
  sample_title VARCHAR(255) NOT NULL,                 -- as a cinema wrote it
  movie_id     BIGINT       REFERENCES movies(id) ON DELETE SET NULL,
  ignored      BOOLEAN      NOT NULL DEFAULT false,
  sources      TEXT[]       NOT NULL DEFAULT '{}',    -- which cinemas list it
  details      JSONB        NOT NULL DEFAULT '{}',    -- poster, runtime, release date... when published
  first_seen   TIMESTAMPTZ  NOT NULL DEFAULT now(),
  last_seen    TIMESTAMPTZ  NOT NULL DEFAULT now()
);
