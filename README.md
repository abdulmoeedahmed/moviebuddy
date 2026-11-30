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

## Running it as separate containers

`docker-compose.yml` runs MovieBuddy as three containers, each with one job:

| Container | What it does | Who can reach it |
|---|---|---|
| `web` | nginx serving the website, forwarding `/api` to the API | anyone, on port 8080 (the only open port) |
| `api` | the FastAPI server | only `web`, on a private network |
| `db` | PostgreSQL | only `api`, on a second private network |

Every container runs as an unprivileged user; `web` and `api` have read-only
filesystems and no extra Linux permissions; the API logs in to the database with
its own account that can read and write rows but not change or drop tables.
Secrets live in a `.env` file that is never committed.

```
copy .env.example .env        # then put your own long random secrets in .env
docker compose up --build     # then open http://localhost:8080
```

CI builds all three on every push and checks that only `web` is reachable and
that the API's database account can't change the schema. The live site on
Render still uses the single root `Dockerfile`.
