# MovieBuddy – Backend (FastAPI)

REST API for MovieBuddy. Modules: **authentication**, **movies**, **cinemas & halls**,
**shows** and **bookings**.

## Setup

Requires Python 3.12+ and the PostgreSQL database from `../database` (run `setup.sql` first).

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env        # then fill in DATABASE_URL, TEST_DATABASE_URL, JWT_SECRET_KEY
```

## Run

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

- Interactive docs: http://localhost:8000/docs (use **Authorize** to log in)
- Health check: http://localhost:8000/health

### Create an admin

Seed users have placeholder passwords and cannot log in. Create a real admin
(you'll be prompted for the password):

```powershell
.\.venv\Scripts\python.exe -m app.scripts.create_admin --email admin@example.com
```

## Test

```powershell
.\.venv\Scripts\python.exe -m pytest
```

Tests use a separate database (`TEST_DATABASE_URL`, created automatically) whose
tables are wiped before every test. The main database is never touched.

## Architecture

```
app/
  main.py              app factory: CORS, error handlers, routers, /health
  core/
    config.py          settings from .env (pydantic-settings)
    security.py        bcrypt password hashing, JWT create/decode
    exceptions.py      AppError hierarchy + handlers -> one JSON error format
  db/session.py        SQLAlchemy engine, session factory, get_db dependency
  models/              ORM classes mapped onto the tables from database/schema.sql
  schemas/             Pydantic request/response models + validation rules
  services/            business logic (no HTTP); raises AppError subclasses
  api/
    deps.py            get_current_user, require_admin
    router.py          mounts every module router under /api/v1
    routes/            thin HTTP layer: auth.py, movies.py
  scripts/create_admin.py
  algorithms/          merge/insertion sort, binary search, prefix range (hand-written)
  domain/              SeatMatrix (2D), SeatCategory hierarchy, IntervalSchedule, MovieTitleIndex
tests/                 pytest suite (178 tests)
docs/OOP_DSA.md        how the OOP & DSA concepts are implemented, with complexities
```

Services: `auth_service`, `movie_service`, `cinema_service`, `show_service`,
`booking_service`, plus `pricing` (seat-type multipliers) and `booking_holds`
(releases expired seat holds; runs before seat maps/bookings and every
`HOLD_SWEEP_INTERVAL_SECONDS` in the background).

Request flow: **route** (HTTP, status codes) → **schema** (validates input) →
**service** (rules, DB work) → **model** (table) → **schema** (shapes output).

## Endpoints

| Method | Path | Auth | Description |
|---|---|---|---|
| POST | `/api/v1/auth/register` | – | Create customer account, returns token |
| POST | `/api/v1/auth/login` | – | JSON login, returns token |
| POST | `/api/v1/auth/token` | – | Form login (for Swagger's Authorize button) |
| GET | `/api/v1/auth/me` | user | Current user's profile |
| GET | `/api/v1/movies` | – | List/search: `status`, `genre`, `q`, `sort`, `page`, `page_size` |
| GET | `/api/v1/movies/genres` | – | All genres in use |
| GET | `/api/v1/movies/suggest` | – | Title autocomplete (`?q=`), binary search on a cached sorted index |
| GET | `/api/v1/movies/{slug}` | – | One movie |
| POST | `/api/v1/movies` | admin | Create (slug generated from title if omitted) |
| PATCH | `/api/v1/movies/{slug}` | admin | Partial update |
| DELETE | `/api/v1/movies/{slug}` | admin | Delete; 409 if the movie has shows (archive instead) |
| GET | `/api/v1/admin/stats` | admin | Dashboard numbers: revenue, tickets, bookings by status, daily revenue (`?days=`), top movies |
| GET | `/api/v1/cinemas` | – | Active cinemas with their halls (`?area=`, `?city=`; admins `?include_inactive=true`) |
| GET | `/api/v1/cinemas/areas` | – | Karachi areas that have a cinema (e.g. Askari IV, Clifton, DHA) |
| GET | `/api/v1/cinemas/cities` | – | Cities that have a cinema |
| GET | `/api/v1/cinemas/{id}` | – | One cinema |
| POST / PATCH / DELETE | `/api/v1/cinemas[/{id}]` | admin | Manage cinemas; delete is 409 if any hall has shows |
| POST | `/api/v1/cinemas/{id}/halls` | admin | Add a hall and generate its seats from a layout |
| GET | `/api/v1/halls/{id}` | – | Hall with its full seat layout |
| PATCH / DELETE | `/api/v1/halls/{id}` | admin | Rename / retype / deactivate; delete is 409 if it has shows |
| PATCH | `/api/v1/halls/{id}/seats/{seat_id}` | admin | Change seat type or take a seat out of service |
| GET | `/api/v1/shows` | – | Upcoming shows: `movie`, `cinema_id`, `area`, `city`, `date` (local date); `status=cancelled\|all`, `include_past=true` for admin views |
| GET | `/api/v1/shows/{id}` | – | One show with seats left |
| GET | `/api/v1/shows/{id}/seats` | – | Seat map: price and available / taken / unavailable per seat |
| GET | `/api/v1/shows/{id}/seats/best` | – | Best N side-by-side free seats (`count`, `accessible`, `seat_type`), up to 3 options |
| POST | `/api/v1/shows` | admin | Schedule; end = start + runtime + cleaning; 409 on hall clash |
| PATCH | `/api/v1/shows/{id}` | admin | Change price, or start time if there are no bookings |
| POST | `/api/v1/shows/{id}/cancel` | admin | Cancel: holds cancelled, confirmed tickets refunded |
| DELETE | `/api/v1/shows/{id}` | admin | Delete a show that has no bookings |
| POST | `/api/v1/bookings` | user | Hold seats → `pending` booking with `expires_at` |
| GET | `/api/v1/bookings` | user | My bookings (`?status=`; admins `?all_users=true`) |
| GET | `/api/v1/bookings/{ref}` | owner/admin | One booking (e-ticket) |
| POST | `/api/v1/bookings/{ref}/confirm` | owner | Pay (simulated) → `confirmed` |
| POST | `/api/v1/bookings/{ref}/cancel` | owner/admin | `pending` → `cancelled`, `confirmed` → `refunded` |

## Booking rules

- Seats are held for `SEAT_HOLD_MINUTES` (10) after `POST /bookings`; unpaid holds are released automatically.
- At most `MAX_SEATS_PER_BOOKING` (10) seats per booking; all must be active seats in the show's hall.
- A seat can never be sold twice for a show — enforced by a unique index, so it holds even for simultaneous requests.
- A customer can't hold tickets for two shows whose times overlap (other seats for the same show are fine).
- Prices are frozen at booking time: base price × 1.25 for premium seats, × 1.00 otherwise.
- Customers can cancel a confirmed booking until `CANCELLATION_CUTOFF_MINUTES` (120) before the show; admins any time before it starts.
- Payment is **simulated**: `/confirm` always succeeds. A real payment gateway plugs in at `booking_service.confirm_booking`.
- All timestamps are returned in UTC (`...Z`). The `date` filter on `/shows` uses `TIMEZONE` (Asia/Karachi).

## Error format

Every error has the same shape:

```json
{ "error": { "code": "VALIDATION_ERROR", "message": "Request validation failed",
             "details": [{ "field": "password", "message": "...", "type": "value_error" }] } }
```

| Status | code | When |
|---|---|---|
| 401 | `UNAUTHORIZED` | missing/invalid/expired token, wrong login |
| 403 | `FORBIDDEN` | not an admin, disabled account |
| 404 | `NOT_FOUND` | unknown movie or route |
| 409 | `CONFLICT` | duplicate e-mail/slug, deleting a movie with shows |
| 422 | `VALIDATION_ERROR` | invalid input or broken business rule |
| 500 | `INTERNAL_ERROR` | unexpected error (details logged, not returned) |
