# MovieBuddy

Cinema browsing and ticket booking for Karachi: showtimes, a live seat map, seat holds,
payment (simulated), e-tickets and an admin dashboard.

**Live:** <https://moviebuddy-q17t.onrender.com>. Hosted on Render, with the database on Neon.
The free plan sleeps after 15 minutes without visitors, so the first visit after that takes
up to a minute to load.

| Folder | What it is |
|---|---|
| `frontend/` | React + Vite website ([README](frontend/README.md)) |
| `backend/` | FastAPI API, with OOP/DSA domain layer ([README](backend/README.md), [OOP & DSA](backend/docs/OOP_DSA.md)) |
| `database/` | PostgreSQL schema, Karachi data, migrations and setup scripts ([README](database/README.md)) |

- **Run on this PC:** double-click `start-moviebuddy.cmd`, then open <http://localhost:5173>.
- **Put it online:** see [DEPLOY.md](DEPLOY.md) (GitHub + Neon + Render).
