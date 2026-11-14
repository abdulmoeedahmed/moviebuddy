# MovieBuddy

Cinema browsing and ticket booking for Karachi: showtimes, a live seat map, seat holds,
mobile-wallet payments (Easypaisa / JazzCash, checked by an admin), e-tickets and an admin dashboard.

**Live:**

- <https://moviebuddypk.vercel.app> (Vercel): the website, served instantly; it uses the Render server below for data.
- <https://moviebuddy-q17t.onrender.com> (Render): the full app, with the database on Neon.

Both share the same accounts, films and bookings, and both update on every push to `main`.
Render's free plan sleeps after 15 minutes without visitors, so the first film or seat lookup
after that can take up to a minute.

| Folder | What it is |
|---|---|
| `frontend/` | React + Vite website ([README](frontend/README.md)) |
| `backend/` | FastAPI API, with OOP/DSA domain layer ([README](backend/README.md), [OOP & DSA](backend/docs/OOP_DSA.md)) |
| `database/` | PostgreSQL schema, Karachi data, migrations and setup scripts ([README](database/README.md)) |

- **Run on this PC:** double-click `start-moviebuddy.cmd`, then open <http://localhost:5173>.
- **Put it online:** see [DEPLOY.md](DEPLOY.md) (GitHub + Neon + Render). Vercel builds the `frontend/` folder (settings in `frontend/vercel.json`).
