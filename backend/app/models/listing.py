"""ORM models for the cinema listings check (migration 026, app.services.listings)."""

from datetime import datetime

from sqlalchemy import BigInteger, Boolean, DateTime, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class ListingRun(Base):
    """One check of the cinemas' websites and what it changed."""

    __tablename__ = "listing_runs"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    trigger: Mapped[str] = mapped_column(String(10), server_default="daily")
    ok: Mapped[bool | None] = mapped_column(Boolean)
    summary: Mapped[dict] = mapped_column(JSONB, server_default="{}")


class ListingTitle(Base):
    """A title a cinema used: matched to our film, waiting for an admin, or ignored."""

    __tablename__ = "listing_titles"

    title_key: Mapped[str] = mapped_column(String(200), primary_key=True)
    sample_title: Mapped[str] = mapped_column(String(255))
    movie_id: Mapped[int | None] = mapped_column(ForeignKey("movies.id", ondelete="SET NULL"))
    ignored: Mapped[bool] = mapped_column(Boolean, server_default="false")
    sources: Mapped[list[str]] = mapped_column(ARRAY(Text), server_default="{}")
    details: Mapped[dict] = mapped_column(JSONB, server_default="{}")
    first_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    last_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
