"""Test setup.

Tests run against a separate database (TEST_DATABASE_URL, e.g. moviebuddy_test).
It is created if missing, gets the real schema from database/schema.sql once per
run, and every table is emptied before each test. The main `moviebuddy`
database is never touched.
"""

import os
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import psycopg
import pytest
from tests.dotenv_shim import load_env_file

SCHEMA_SQL = Path(__file__).resolve().parents[2] / "database" / "schema.sql"

# --- Point the app at the test database BEFORE any app module is imported ----
_env = load_env_file(Path(__file__).resolve().parents[1] / ".env")
TEST_DB_URL = os.environ.get("TEST_DATABASE_URL") or _env.get("TEST_DATABASE_URL")
if not TEST_DB_URL:
    raise RuntimeError("Set TEST_DATABASE_URL in backend/.env to run the tests.")
if urlsplit(TEST_DB_URL).path.lstrip("/") == urlsplit(
    os.environ.get("DATABASE_URL") or _env.get("DATABASE_URL", "")
).path.lstrip("/"):
    raise RuntimeError("TEST_DATABASE_URL must point at a different database than DATABASE_URL.")
os.environ["DATABASE_URL"] = TEST_DB_URL
os.environ["HOLD_SWEEP_INTERVAL_SECONDS"] = "0"   # tests trigger expiry explicitly
os.environ["LISTINGS_DAILY"] = "false"             # never read the real cinema websites in tests

from fastapi.testclient import TestClient  # noqa: E402

from app.core.security import hash_password  # noqa: E402
from app.main import app  # noqa: E402

PG_TEST_URL = TEST_DB_URL.replace("+psycopg", "")


def _admin_url(url: str) -> str:
    """Same server, but the always-present 'postgres' maintenance DB."""
    parts = urlsplit(url)
    return urlunsplit(parts._replace(path="/postgres"))


@pytest.fixture(scope="session", autouse=True)
def test_database():
    db_name = urlsplit(PG_TEST_URL).path.lstrip("/")
    with psycopg.connect(_admin_url(PG_TEST_URL), autocommit=True) as conn:
        exists = conn.execute("SELECT 1 FROM pg_database WHERE datname = %s", (db_name,)).fetchone()
        if not exists:
            conn.execute(f'CREATE DATABASE "{db_name}" ENCODING \'UTF8\'')

    with psycopg.connect(PG_TEST_URL, autocommit=True) as conn:
        conn.execute(SCHEMA_SQL.read_text(encoding="utf-8"))
    yield


@pytest.fixture(autouse=True)
def clean_tables(test_database):
    with psycopg.connect(PG_TEST_URL, autocommit=True) as conn:
        conn.execute(
            "TRUNCATE waitlist, payment_accounts, booking_seats, bookings, shows, seats, halls, cinemas, movies, users "
            "RESTART IDENTITY CASCADE"
        )
    yield


@pytest.fixture(autouse=True)
def reset_rate_limits():
    """Each test starts with fresh sign-in / sign-up counters."""
    from app.core import rate_limit
    rate_limit.reset_all()
    yield


@pytest.fixture
def db_conn():
    """Raw connection for arranging data the API doesn't create yet (cinemas, shows...)."""
    with psycopg.connect(PG_TEST_URL, autocommit=True) as conn:
        yield conn


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


API = "/api/v1"
# the admin reserved the seats with the cinema before approving
CINEMA_OK = {"seats_confirmed_with_cinema": True}


def _insert_user(conn, email: str, password: str, role: str, is_active: bool = True) -> int:
    return conn.execute(
        "INSERT INTO users (full_name, email, password_hash, role, is_active) "
        "VALUES (%s, %s, %s, %s, %s) RETURNING id",
        ("Test " + role.title(), email, hash_password(password), role, is_active),
    ).fetchone()[0]


def _login(client, email: str, password: str) -> str:
    res = client.post(f"{API}/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


@pytest.fixture
def admin_headers(client, db_conn):
    _insert_user(db_conn, "admin@example.com", "AdminPass1", "admin")
    return {"Authorization": f"Bearer {_login(client, 'admin@example.com', 'AdminPass1')}"}


@pytest.fixture
def customer_headers(client, db_conn):
    _insert_user(db_conn, "user@example.com", "UserPass1", "customer")
    return {"Authorization": f"Bearer {_login(client, 'user@example.com', 'UserPass1')}"}


@pytest.fixture
def customer2_headers(client, db_conn):
    _insert_user(db_conn, "other@example.com", "OtherPass1", "customer")
    return {"Authorization": f"Bearer {_login(client, 'other@example.com', 'OtherPass1')}"}


# --- Building blocks for cinema / show / booking tests ------------------------
from datetime import datetime, timedelta, timezone  # noqa: E402


def future(days: int = 2, hour: int = 14) -> datetime:
    """A fixed, timezone-aware time `days` from today (UTC)."""
    d = datetime.now(timezone.utc) + timedelta(days=days)
    return d.replace(hour=hour, minute=0, second=0, microsecond=0)


@pytest.fixture
def world(client, admin_headers):
    """A movie, a cinema with a 3x4 hall (row C premium, A1 wheelchair) and one show."""
    movie = client.post(
        f"{API}/movies",
        headers=admin_headers,
        json={"title": "Dune: Part Two", "duration_minutes": 166, "certificate": "PG-13",
              "genres": ["Sci-Fi"], "rating": 8.5, "release_date": "2024-03-01", "status": "now_showing"},
    ).json()
    cinema = client.post(
        f"{API}/cinemas", headers=admin_headers,
        json={"name": "Nueplex Cinemas DHA", "address": "The Place, Khayaban-e-Shaheen, Phase VIII, DHA", "area": "DHA"},
    ).json()
    hall = client.post(
        f"{API}/cinemas/{cinema['id']}/halls", headers=admin_headers,
        json={"name": "Hall 1", "hall_type": "standard",
              "layout": {"rows": 3, "seats_per_row": 4, "premium_rows": ["C"], "wheelchair_seats": ["A1"]}},
    ).json()
    show = client.post(
        f"{API}/shows", headers=admin_headers,
        json={"movie_slug": movie["slug"], "hall_id": hall["id"],
              "starts_at": future().isoformat(), "base_price": 1000},
    ).json()
    seats = {s["label"]: s["id"] for s in hall["seats"]}
    return {"movie": movie, "cinema": cinema, "hall": hall, "show": show, "seats": seats, "admin": admin_headers}


@pytest.fixture
def insert_user(db_conn):
    return lambda email, password, role="customer", is_active=True: _insert_user(
        db_conn, email, password, role, is_active
    )


_tid_counter = iter(range(100000, 10**9))


def pay(client, admin_headers, headers, ref, method="jazzcash"):
    """Full manual payment: MovieBuddy's wallet exists, the customer reports a
    transaction, an admin approves it. Returns the approve response."""
    client.put(f"{API}/admin/payment-accounts/{method}", headers=admin_headers,
               json={"account_number": "03009998887", "account_title": "MovieBuddy"})
    client.post(f"{API}/bookings/{ref}/payment", headers=headers,
                json={"payment_method": method, "payer_account": "03001234567",
                      "transaction_id": f"TX{next(_tid_counter)}"})
    return client.post(f"{API}/bookings/{ref}/approve", json=CINEMA_OK, headers=admin_headers)
