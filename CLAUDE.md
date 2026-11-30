# MovieBuddy: notes for Claude

Cinema browsing and ticket booking for Karachi. Owners: Ayan Siddiqui and Abdul Moeed
(FAST-NUCES Karachi CEP project). The owner works on this from two Windows machines
(desktop PC and laptop) that stay in sync through GitHub.

- **Live site:** https://moviebuddy-q17t.onrender.com (Render, Docker, free plan: sleeps after 15 min)
- **Also on Vercel:** https://moviebuddypk.vercel.app (website only; Vercel project `moviebuddy`, root directory `frontend`, connected to GitHub so every push to `main` redeploys it too). Both addresses share one backend and database: on `*.vercel.app` the browser calls the Render API directly (`RENDER_API` in `frontend/src/api/client.js`; the backend always allows that origin in CORS, `VERCEL_SITE` in `app/core/config.py`, and `vercel.json`'s CSP `connect-src` lists Render), because Render's Cloudflare started answering Vercel's `/api` rewrite with a "Just a moment" challenge (HTTP 429). The rewrite in `frontend/vercel.json` is still there but no longer used. moviebuddy.vercel.app belongs to someone else. Vercel CLI here: use `npx.cmd vercel@latest ...` (PowerShell blocks `npx.ps1`); in Git Bash prefix API paths with `MSYS_NO_PATHCONV=1`.
- **Repo:** github.com/abdulmoeedahmed/moviebuddy (private), branch `main`
- **Database:** Neon Postgres (cloud) for the live site; local PostgreSQL 18 for development
- **Admin e-mail:** moviebuddy18@gmail.com

## Layout

| Folder | What |
|---|---|
| `frontend/` | React 18 + Vite 5, react-router 6. Dev server on :5173 proxies `/api` to :8000 |
| `backend/` | FastAPI + SQLAlchemy 2 + psycopg 3. `app/domain/` is the OOP/DSA layer (seat matrix, schedule, sorting) |
| `database/` | `schema.sql` (final state), `seed.sql`, `migrations/00N_*.sql`, `setup.sql` (all of it, one step), `*-cloud.cmd` (apply one migration to Neon) |
| `CLAUDE.md`, `setup-laptop.ps1` | these notes; one-command setup for a new machine |
| `docker-compose.yml` | three separate containers (web nginx :8080 / api / db) on private networks, secrets in a root `.env` (copy `.env.example`); `backend/Dockerfile`, `frontend/Dockerfile` + `nginx.conf`, `database/docker-init/` (builds the DB, creates the limited `moviebuddy_app` login). Render still uses the root `Dockerfile`. A new migration also needs `GRANT`s for `moviebuddy_app` if it adds tables. |

## Run, test, build

```powershell
.\start-moviebuddy.cmd                                   # API :8000 + website :5173 in two windows
cd backend;  .\.venv\Scripts\python.exe -m pytest -q     # ~200 tests, ~2 min, uses TEST_DATABASE_URL (wiped)
cd frontend; npx vite build                              # must succeed before pushing
```
- New machine: `powershell -ExecutionPolicy Bypass -File .\setup-laptop.ps1`
- Admin account on a local database: `cd backend; .\.venv\Scripts\python.exe -m app.scripts.create_admin --email <email>` (prompts for the password; seed users cannot log in).

## Deploying (push = deploy)

Render rebuilds the live site on every push to `main` (~3 min).

**If a change needs a database change, order matters:**
1. Add `database/migrations/00N_name.sql` (idempotent: `IF NOT EXISTS`, inside `BEGIN/COMMIT`), update `schema.sql` to the final state and add the migration to `setup.sql`.
2. Apply it locally, run the tests.
3. Apply it to **Neon first**, with a `database/<name>-cloud.cmd` script (copy an existing one; it reads `DATABASE_URL_UNPOOLED` from `.env.local`). Run it in the user's terminal **only after the user explicitly says yes** for that migration.
4. Only then `git push`. Pushing code that expects a column Neon doesn't have breaks the live site.

## Rules (from the owner)

- **Never print, echo or paste connection strings or passwords** (`.env`, `.env.local`). Read them inside scripts only.
- Never commit `.env` / `.env.local`. The root `.gitignore` is an **allowlist**: new top-level files must be added to it to be tracked.
- Every write to the live (Neon) database needs the user's explicit go-ahead each time.
- Don't type passwords into the live website.
- Commit messages end with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- Before starting work: `git pull`. When done: commit and push (so the other machine gets it).
- The owner writes casually and briefly; keep replies plain, short and non-technical.

## Design

- Minimal, orange on dark grey: `--bg #1f1f1f`, `--surface #292929`, `--accent #ff5b1f`; the body has a warm orange glow, soft vignette and faint film grain (`body::after`) so the background isn't flat. Text font Manrope 500-700 (not thin); big headlines (hero, section titles, marquee, footer wordmark) in Inter Black 900 (`--font-display`). Tokens in `frontend/src/index.css`.
- Home hero (`HeroBanner.jsx`): a brand first impression, not a film list (films change; the hero must not). Layout from a perfume-site reference: a 35mm film reel (SVG flange tinted by `--tint`) turns in the centre with a film strip running behind it, stepping through the 4 booking steps on its label (Now showing, Select your movie, Pick your seat, Pay your way), each with its tint and a button bottom right. Brand line "Entertainment made easy" (Inter Black + Cormorant Garamond italic, `--font-serif`) bottom centre; counter and colour dots along the bottom; the other steps peek in from the edges as grey reels. No stats or film details in the hero (owner asked to remove them). Auto-advances every 7 s until the visitor interacts; arrow keys and swipe switch steps.
- Editorial sections: big orange index number + big uppercase title (`SectionHeader`), hairlines, subtle reveal-on-scroll (`Reveal`).
- No emoji in the UI: use `components/Icon.jsx` (line icons, `currentColor`).
- The owner dislikes "flashy" effects: keep glows faint, motion subtle.
- Homepage section 04 "Meet the Founders" (`components/Founders.jsx`): transparent cut-out portraits (`frontend/public/founders/*.webp`, made with rembg, never upscaled), Abdul Moeed left, Ayan right, story text between, no bios. The owner asked for it not to be mirrored.

## How things work (non-obvious)

- **Payments are real, verified by an admin** (migration 008). The admin sets MovieBuddy's receiving wallets in Admin -> Payments (`payment_accounts`). The customer sends money from their Easypaisa/JazzCash app, then reports the payer number + transaction ID (`POST /bookings/{ref}/payment`); the booking stays `pending` with `payment_submitted_at` set, seats held until the show. The admin approves (`/approve` -> confirmed) or rejects (`/reject` -> cancelled + note) under Admin -> Bookings -> "Payments to check". Customers cannot confirm their own booking. **Seats sold at the cinema's own counter:** MovieBuddy can't see them, so before approving the admin reserves the exact seats with the cinema (like a phone booking) and ticks "Seats confirmed with cinema"; `/approve` needs `{"seats_confirmed_with_cinema": true}` (422 otherwise). If seats were already sold there, Admin -> "Sold at cinema" asks which ones and calls `/reject` with `seats_sold_at_cinema: true, sold_seat_ids: [...]`: those seats go into `cinema_sold_seats` (migration 015) for that show, so the seat map shows them taken, `seats_left` drops and a trigger stops them being booked (reported as the live-seat index, i.e. "Just taken"); the booking is cancelled with `SOLD_AT_CINEMA_NOTE`, `BookingOut.seats_sold_at_cinema` is true (derived from that note, no column), the customer sees "Seat sold at cinema" and a "Choose other seats" button, and the admin sends the money back by hand. **Tickets are non-refundable** (cinemas don't refund): customers can't cancel a confirmed booking (`can_cancel` is False, the API returns 409); only an admin can, e.g. if a show is called off, and that money is sent back by hand. The payment form shows a no-refund warning and needs a tick before submitting; the seat page notes it too. While a payment is being checked, the booking page polls every 5 s and switches to the ticket by itself ("Verifying your payment" panel).
- **Paying for several films at once** (migration 012): a customer's unpaid bookings form a basket; creating a booking stretches the others' holds to the newest one so they share one timer (`create_booking`). The payment form lists them with tick boxes and one total, and `POST /bookings/payment` (`submit_payments`) gives them one transaction ID and `payment_group` (the first booking_ref). Approve/reject on any one of them applies to the whole group (`_payment_group`); Admin -> Bookings tags them "Paid together: N bookings · Rs total". A transaction ID can't be reused outside its group (exclusion constraint `ex_bookings_payment_reference`, replacing the old unique index). `GET /bookings?payment=unpaid` lists the basket. After holding seats the seat page asks "Proceed to checkout" or "Book another film" (dialogs are portalled to `document.body`). While seats are held, `components/BasketBar.jsx` floats a "N films · Rs · time left · Checkout" bar on other pages. With 2+ films (the unpaid basket, or after paying the bookings in the same `payment_group`, listed with `GET /bookings?group=`) the booking page shows `components/TicketStack.jsx`: the tickets stacked like a deck; tapping the ticket brings the next film forward, and small dots underneath are the only hint (the owner asked for no film boxes or extra text). The receipt and the pickup booking number follow the ticket in front.
- **Overlapping shows:** booking a show that clashes with one you already have returns 409 with `details.overlap`; the seat page asks "Book anyway" (e.g. for someone else) and resends with `allow_overlap: true`.
- **Seat layouts** are real per screen (migration 007, generated by `database/tools/build_layouts.py`; edit that, not the SQL). Bahria Town's Raiha CineGold Plex (Red Lounge ~202 seats, Gold Lounge 96 recliners; CineGold publishes no Karachi counts, so its lounge figures are used) is migration 009 from `database/tools/build_bahria.py`, which also schedules its first week of shows. `seats.col` is the grid column so aisles and centred rows render; NULL `col` + inactive = retired seat kept for old bookings.
- **Booking page** (`BookingDetails.jsx`): the booking is drawn as a dark perforated cinema ticket with a tear-off stub (`components/CinemaTicket.jsx/.css`: reel logo block, faint projector beam, booking number + decorative barcode on the stub, rubber stamp for pending/cancelled; the owner asked for it not to be white). Under it, "Your order" receipt and "Collect your tickets" panel side by side (`.booking-panels`, `.collect`).
- **Collecting tickets:** like a phone booking, the cinema prints the tickets ahead and marks them (or the envelope) with the booking number; the customer gives their name + booking number to collect them. The confirmed-booking page shows the number big with these steps (`BookingDetails.jsx`, `.pickup`). A QR door check and door-staff accounts were built and then removed at the owner's request (too much hassle for cinemas). Their migrations 010 (`bookings.checked_in_at/by`) and 011 (`staff` role) stay applied on Neon and in `schema.sql`, unused by the code.
- **Security:** failed logins are limited (10 per e-mail / 30 per address per 15 min) and sign-ups (10 per address per hour) in `app/core/rate_limit.py` (in memory; fine for one Render instance). Every response carries security headers incl. a Content-Security-Policy (`SECURITY_HEADERS` in `app/main.py`; the same set for the Vercel site in `frontend/vercel.json`). If you add a script, font or API host from another domain, add it to both CSPs. `/docs` is off when `ENVIRONMENT=production` (use it locally).
- **Forgot password** (migration 019): Login -> "Forgot password?" -> `/forgot-password` (POST `/auth/forgot-password`, same 202 answer whether or not the e-mail exists; 3 per e-mail / 10 per address per hour) e-mails a one-time link `/reset-password?token=` that works 30 min (`password_resets` stores only the token's sha256; a new link or a used one cancels the rest). The link points to the site the request came from (Origin, if ours) else `SITE_URL`. E-mail goes through SMTP (`app/core/email.py`, settings `SMTP_HOST/PORT/USER/PASSWORD`, `MAIL_FROM`); with no `SMTP_HOST` it's only logged and kept in `email.outbox` (dev/tests). The live site needs those SMTP variables on Render (e.g. Gmail + app password) or no e-mail goes out.
- **Holds:** a pending booking holds seats `seat_hold_minutes` (10); expired holds are released lazily and by a background sweep.
- **Ticket prices** (migration 017, 25 Nov 2026): Nueplex Rs 1,200 per ticket, Royal Cinema Rs 1,500 (from nueplex.com's listings); CineGold Red Lounge Rs 1,000, Gold Lounge Rs 1,400 (cinegoldplex.com FAQ, non-member); Cinepax unchanged (Gold 1,000, Platinum 1,800; its prices need a sign-in). Line-up migrations copy each hall's latest `base_price`. Seats cost exactly the cinema's price (MovieBuddy adds nothing): premium rows cost the same as standard (`PremiumSeat` ×1.00, since cinemas charge one price per hall), recliners ×1.00, and CineGold Red Lounge row K is a `gallery` seat ×2 = Rs 2,000 (migration 018 adds that seat type; rows I-J standard; row L = the two VIP boxes, sold only as whole boxes at Rs 12,000, inactive so they show as 'Not sold online').
- **Posters:** `poster_url` in the DB, with fallbacks in `frontend/src/api/posters.js`.
- **Shows** are generated by migrations for a week at a time; a gist EXCLUDE constraint stops overlapping shows in one hall. The latest line-up (migration 016, 26 Nov - 3 Dec 2026, via `database/tools/build_lineup_nov27.py`; before it 013 via `build_lineup_nov20.py`) comes from the cinemas' own websites. 016 also deletes future shows from 26 Nov that nobody has booked before adding the published ones, and repeats a cinema's latest published day where it hasn't published further ahead. Sources: Nueplex (`POST nueplex.com/showtime.html` with showDateTime/showMovie/showCinema; branch via `POST /branch`), Cinepax (`web.cinepax.com/api/movies|advance-booking|upcoming|showtimes?filmCode=&cinemaId=0000000002` for Ocean Mall) and CineGold (`POST cinegoldplex.com/api/get_schedules` branchId=3, loungeId 6 Gold / 7 Red). Copy that script for the next week.

## Gotchas on these machines

- Vite's file watcher misses edits on Windows here: **restart the dev server** after editing frontend files before checking the browser.
- After backend changes, restart uvicorn.
- `psql` lives at `C:\Program Files\PostgreSQL\18\bin\psql.exe` (not on PATH).
- In Bash, avoid writing `\0` sequences into `.cmd` files with sed (it garbles them); use Python with raw strings.
