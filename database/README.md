# MovieBuddy – Database

PostgreSQL 14+ schema for the MovieBuddy cinema booking system.

| File | Purpose |
|---|---|
| `schema.sql` | Drops and recreates all tables, constraints, indexes, triggers and the seat-availability view |
| `seed.sql` | Karachi data for the week of 8 Nov 2026: 3 real cinemas (17 screens, 3,328 seats), 5 films now showing, 5 coming soon, 4 archived, 25 sample shows, 5 sample users, 6 bookings |
| `migrations/002_cinema_area.sql` | Adds `cinemas.area` to a database created before areas existed |
| `migrations/003_runtime_tba.sql` | Lets coming-soon films have no runtime yet ("Runtime TBA") |
| `queries.sql` | Example queries the backend will need (listings, search, seat map, booking history, revenue) |
| `constraint_tests.sql` | Tries 9 invalid operations and checks the database rejects each one (all changes rolled back) |

## Setup

```bash
psql -U postgres -c "CREATE DATABASE moviebuddy"
psql -U postgres -d moviebuddy -f schema.sql
psql -U postgres -d moviebuddy -f seed.sql
psql -U postgres -d moviebuddy -f constraint_tests.sql
```

`schema.sql` enables the `btree_gist` extension, which ships with standard PostgreSQL
installers but needs a superuser (or database owner on PG 13+) to create.

## Karachi data: what is real and what is sample

MovieBuddy is for Karachi, so cinemas carry an **area** (neighbourhood) and the
city defaults to Karachi.

**Real, from public sources (checked November 2026):**

| Cinema | Area | Address | Screens | Source |
|---|---|---|---|---|
| Nueplex Cinemas DHA | DHA | The Place, Khayaban-e-Shaheen, Phase VIII, DHA | 5 theatres, ~1,200 seats | [Wikipedia](https://en.wikipedia.org/wiki/Nueplex_Cinemas) |
| Nueplex Cinemas Askari IV | Askari IV | Main Rashid Minhas Road, Askari IV | 9 screens, ~1,600 seats | [ProPakistani, 2018](https://propakistani.pk/2018/06/14/nueplex-cinemas-launches-its-new-multiplex-with-9-screens-in-karachi/) |
| Cinepax Ocean Mall | Clifton | 4th Floor, Ocean Mall, Khayaban-e-Jami, Block 9, Clifton | The Gold, The Platinum, The CMAXX | [Express Tribune](https://tribune.com.pk/story/601186/cinema-wars-karachis-best-spots-for-a-movie-night) |

- A March 2025 report lists these (plus Arena on Tariq Road) as the only Karachi
  cinemas still operating ([PakistaniCinema.net](https://pakistanicinema.net/2025/03/17/what-should-pakistani-cinema-do-to-survive-and-thrive/)).
- Left out on purpose:
  - **Atrium** (Saddar): closed in 2024 ([Express Tribune](https://tribune.com.pk/story/2534873/entertainment)).
  - **Capri** (M.A. Jinnah Road): closed in June 2023 ([Dawn Images](https://images.dawn.com/news/1193019)).
  - **Prince, Nishat, Bambino, Mega Multiplex and Universe Cineplex:** all closed.
  - **Arena:** sources disagree on its location.
  - **Three DHA cinemas announced in April 2026:** not confirmed open.
- **Phone numbers:** Nueplex 021-111-683-683 is as published. Cinepax Ocean Mall 021-35140898 comes from a [2026 directory listing](https://blogpakistan.pk/cinemas-in-karachi/).

**Films: catalogue as of 8 November 2026**

Now showing, per Karachi cinema listings and release reports:

| Film | Released | Runtime | Notes / source |
|---|---|---|---|
| The Cat in the Hat | 6 Nov 2026 | 100 min* | Nueplex: 2D/3D, English + Urdu dubbed ([Nueplex on X](https://x.com/nueplexcinemas)) |
| Aashiq Rang Rangeelay | 6 Nov 2026 | 128 min | Punjabi, dir. Riaz Malik ([Cinepax listing](https://cinepax.com/Browsing/Movies/Details/f-F000003011)) |
| Ghost School | 30 Oct 2026 | 88 min | Urdu, dir. Seemab Gul ([Wikipedia](https://en.wikipedia.org/wiki/Ghost_School)) |
| Clayface | 21–23 Oct 2026 | 120 min* | dir. James Watkins ([DC](https://www.dc.com/movies/clayface-2026)) |
| Street Fighter | 16 Oct 2026 | 119 min* | dir. Kitao Sakurai ([Wikipedia](https://en.wikipedia.org/wiki/Street_Fighter_(2026_film))) |

Coming soon (runtime NULL = not announced, shown as "Runtime TBA"):

| Film | Release | Runtime | Notes / source |
|---|---|---|---|
| The Hunger Games: Sunrise on the Reaping | 20 Nov 2026 | TBA | dir. Francis Lawrence |
| Hexed | 25 Nov 2026 | TBA | Disney Animation ([Cartoon Brew](https://www.cartoonbrew.com/feature-film/disney-animation-unveils-new-original-film-hexed-coming-november-2026-253541.html)) |
| Babil'in Laneti | 27 Nov 2026 at Nueplex | 77 min | Turkish horror, Urdu dubbed ([Beyazperde](https://www.beyazperde.com/filmler/film-1000045205/)) |
| Avengers: Doomsday | 18 Dec 2026 | TBA | Marvel Studios |
| Frozen III | 24 Nov 2027 | TBA | Disney Animation |

\* Sources disagree on these runtimes:
- **The Cat in the Hat:** about 100 min vs 1h 54m.
- **Clayface:** 110 min vs 120 min.
- **Street Fighter:** 100 min vs 1h 59m.

The figure used is from a cinema listing where one exists. Correct them from the cinema's own listing in `/admin/movies`.

Past releases are kept as **archived**, so admins can see them but customers can't:
- Neelofar (2025)
- Love Guru (2025)
- Deemak (2025)
- The Legend of Maula Jatt (2022)

Indian films are not included, since they aren't screened in Pakistani cinemas.

**Sample / approximate:**
- **Seat layouts** are sized to the published total capacity; per-screen layouts aren't published.
- **Show schedule and ticket prices.** Prices are set near reported 2025–26 Karachi prices: about Rs 900 for a standard Nueplex ticket, more for Cinepax's Platinum recliners.
- **Age certificates** use the app's G/PG/PG-13/R scale, not Pakistani censor board ratings.
- **Customers and bookings** are placeholders using `@example.com` addresses.

Cinema status changes. Re-check these sources before relying on the list, and
update cinemas through the admin dashboard (`/admin/cinemas`).

## Entity–relationship diagram

```mermaid
erDiagram
  USERS    ||--o{ BOOKINGS      : places
  MOVIES   ||--o{ SHOWS         : "is screened in"
  CINEMAS  ||--o{ HALLS         : has
  HALLS    ||--o{ SEATS         : contains
  HALLS    ||--o{ SHOWS         : hosts
  SHOWS    ||--o{ BOOKINGS      : "is booked via"
  BOOKINGS ||--|{ BOOKING_SEATS : includes
  SEATS    ||--o{ BOOKING_SEATS : "is reserved in"
```

## Tables

| Table | One row is… | Key relationships |
|---|---|---|
| `users` | a customer or admin account | – |
| `movies` | a film in the catalogue | – |
| `cinemas` | a venue | – |
| `halls` | a screen inside a cinema | `cinema_id → cinemas` (cascade delete) |
| `seats` | a physical seat in a hall | `hall_id → halls` (cascade delete) |
| `shows` | one screening of a movie in a hall at a time | `movie_id → movies`, `hall_id → halls` (restrict) |
| `bookings` | one checkout by a user for one show | `user_id → users`, `show_id → shows` (restrict) |
| `booking_seats` | one seat inside a booking, with the price paid | `(booking_id, show_id) → bookings`, `seat_id → seats` |

**Why seats belong to halls, not shows:** the seat map is physical and never changes
between screenings. Whether a seat is *taken* is per show, and that is recorded in
`booking_seats`. The view `v_show_seat_availability` joins the two to produce the
seat map for any show.

**Why `booking_seats` stores `show_id`:** so a unique index can say "seat X for show Y
is held at most once". A composite foreign key `(booking_id, show_id) → bookings(id, show_id)`
guarantees the copy always matches the booking's real show.

**Why prices are copied into `booking_seats`:** if a show's price changes later,
existing tickets keep the amount the customer actually paid.

## Business rules enforced by the database

| Rule | How |
|---|---|
| A seat can't be sold twice for the same show | partial unique index `(show_id, seat_id) WHERE released_at IS NULL` |
| Cancelled seats can be re-sold; history is kept | trigger sets `released_at` when a booking becomes `cancelled`/`refunded` |
| A booked seat must be in the show's hall and active | `BEFORE INSERT` trigger `check_booking_seat_hall` |
| A hall can't run two overlapping shows | `EXCLUDE USING gist (hall_id =, tstzrange(starts_at, ends_at) &&)` ignoring cancelled shows |
| `bookings.total_amount` is always the sum of its seats | `AFTER` trigger on `booking_seats` |
| E-mail is unique regardless of case | unique index on `lower(email)` |
| Status/timestamp consistency | `CHECK`s: confirmed ⇒ `confirmed_at`, cancelled ⇒ `cancelled_at`, pending ⇒ `expires_at` |
| Valid values | `CHECK`s on roles, statuses, certificates, seat/hall types, rating 0–10, prices ≥ 0, email/phone/slug formats |
| Can't delete a movie, hall, user or show that has history | `ON DELETE RESTRICT` |
| Deleting a cinema removes its halls and seats | `ON DELETE CASCADE` (only possible when no shows reference them) |
| `updated_at` stays current | `set_updated_at` trigger |

## Booking lifecycle

```
pending (seats held until expires_at) ──pay──▶ confirmed ──▶ refunded
     │                                             │
     └──────── expired / abandoned ──▶ cancelled ◀─┘
```

Pending bookings hold their seats. The backend must run the expiry job in
`queries.sql` (#9) regularly so abandoned holds are cancelled and their seats freed.

## Notes

- Primary keys are `BIGINT GENERATED ALWAYS AS IDENTITY`; customers see `booking_ref`
  (e.g. `MB7K2Q9X`) instead of internal ids.
- Movie `slug`s match the `id`s in `frontend/src/data/movies.js`, so the frontend can
  switch to the API without changing its routes.
- Show times are stored as `TIMESTAMPTZ` (UTC internally); the seed schedules them
  in `Asia/Karachi` time relative to the day it is run.
- Sample users have placeholder password hashes and cannot log in.
- Money columns are `NUMERIC(10,2)` with no currency column; sample prices are written as PKR.
