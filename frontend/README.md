# MovieBuddy – Frontend

React + Vite frontend for MovieBuddy, connected to the FastAPI backend in `../backend`.

## Run locally

Requires Node.js 18+ and the backend running on port 8000
(`..\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --reload` from the backend folder).

```bash
npm install
npm run dev      # http://localhost:5173
npm run build    # production build into dist/
```

### API contract check

With the backend running:

```bash
npm run check:api                         # read-only: request schemas + every response shape the UI reads
npm run check:api -- --with-booking       # also registers a throw-away customer and books, pays, cancels
```

It compares the frontend's requests against the backend's OpenAPI schema and checks
every field the pages read (types included) on live responses. `--with-booking`
leaves one test user (`contract.check.*@example.com`) with a refunded booking.

In development, Vite forwards every `/api` request to `http://127.0.0.1:8000`
(see `vite.config.js`), so no CORS setup is needed. For a production build, set
`VITE_API_URL` (see `.env.example`).

## Pages

| URL | Page | Data |
|---|---|---|
| `/` | Home: featured movie, Now Showing, Coming Soon, genre filter | `GET /movies`, `GET /movies/genres` |
| `/` (search box) | Server-side search over title, director, cast and genres (300 ms debounce); "Jump to" title suggestions | `GET /movies?q=&genre=`, `GET /movies/suggest` |
| `/cinemas` | Karachi cinema selection, filtered by area (choice remembered in this browser) | `GET /cinemas/areas`, `GET /cinemas?area=` |
| `/cinemas/:id` | One cinema's showtimes by day, grouped by movie | `GET /cinemas/{id}`, `GET /shows?cinema_id=` |
| `/movies/:slug` | Movie details + showtimes by day and cinema, filtered by Karachi area | `GET /movies/{slug}`, `GET /shows?movie=&area=` |
| `/shows/:showId` | Seat map, "Pick best seats", price total; seats picked before signing in are kept | `GET /shows/{id}/seats`, `GET /shows/{id}/seats/best`, `POST /bookings` |
| `/bookings/:ref` | Pay for a held booking (countdown), e-ticket, cancel | `GET/POST /bookings/{ref}[/confirm,/cancel]` |
| `/bookings` | My bookings with status filter | `GET /bookings` |
| `/login` | Sign in / create account (`?next=` returns you afterwards) | `POST /auth/login`, `/auth/register` |

`/bookings*` require sign-in; other pages send you to `/login` only when you try to book.

### Admin dashboard (`/admin`, admin accounts only)

| URL | What admins can do |
|---|---|
| `/admin` | KPI tiles (revenue, tickets, bookings, shows, movies, customers), 7-day revenue chart, top movies |
| `/admin/movies` | Search/filter the catalogue; add, edit, archive, delete movies |
| `/admin/cinemas` | Add/edit/close/reopen/delete cinemas; add halls from a seat layout; close/delete halls |
| `/admin/shows` | Schedule shows (times in cinema time), change price/time, cancel (refunds), delete |
| `/admin/bookings` | Every booking with customer, show and seats; cancel or refund |

Create an admin account from the backend folder (you'll be asked for the password):

```bash
.\.venv\Scripts\python.exe -m app.scripts.create_admin --email you@example.com --name "Your Name"
```

An "Admin" link then appears in the navbar when you sign in with that account.

## Structure

```
src/
  main.jsx, App.jsx        entry point; router, auth provider, page routes, scroll handling
  index.css                design tokens and base styles
  api/
    client.js              fetch wrapper: JSON, bearer token, ApiError from the API's error format
    moviebuddy.js          one function per endpoint + mappers (API shape -> UI shape)
    admin.js               admin endpoints (raw API objects, used by the admin forms)
  context/AuthContext.jsx  signed-in user + token (localStorage); auto sign-out on 401
  hooks/
    useApi.js              { data, error, loading, reload } for any async loader
    useMovieSearch.js      client-side search/genre filtering
    useCountdown.js        seconds left until a deadline (seat hold timer)
  components/              reusable UI: Button, Poster, MovieCard, MovieGrid, SearchBar,
                           GenreFilter, SectionHeader, HeroBanner, FeatureCard, Navbar,
                           Footer, Toast, SeatMap, StatusBadge, LoadingState/ErrorState,
                           RequireAuth, RequireAdmin, Modal, FormField
  pages/                   Home, MovieDetails, SeatSelection, BookingDetails, MyBookings,
                           Login, NotFound
  pages/admin/             AdminLayout (section nav + toast), AdminOverview, AdminMovies,
                           AdminCinemas, AdminShows, AdminBookings, Admin.css
  utils/format.js          durations, dates, cinema-local times, money (Rs)
```

Showtimes are always shown in the cinemas' time zone (`VITE_CINEMA_TIMEZONE`,
default `Asia/Karachi`), whatever time zone the viewer's device uses.
Payment is simulated by the backend for now.
