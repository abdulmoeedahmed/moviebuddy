"""SQLAlchemy engine, session factory and the per-request `get_db` dependency.

The table structure is owned by database/schema.sql (constraints, triggers,
views). The ORM models map onto those tables; we never call create_all().
"""

from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings


class Base(DeclarativeBase):
    pass


def _connect_args(database_url: str) -> dict:
    """Driver options, depending on how we reach Postgres.

    Neon's pooled endpoint (host contains '-pooler') runs PgBouncer in
    transaction mode, which rejects session-level startup options and can't
    keep server-side prepared statements between transactions. Neon computes
    already run in UTC, so nothing is lost by skipping the time-zone option.

    Direct connections (local PostgreSQL, Neon's unpooled endpoint) force UTC so
    API timestamps never depend on the server's own time zone.
    """
    host = make_url(database_url).host or ""
    if "-pooler" in host:
        return {"prepare_threshold": None}
    return {"options": "-c timezone=UTC"}


_url = get_settings().database_url
engine = create_engine(
    _url,
    pool_pre_ping=True,   # Neon computes scale to zero; re-check idle connections before use
    pool_recycle=300,
    connect_args=_connect_args(_url),
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    """One session per request; rolled back automatically if the request fails."""
    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
