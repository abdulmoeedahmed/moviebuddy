"""ORM model for the `movies` table (defined in database/schema.sql)."""

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import BigInteger, Date, DateTime, Numeric, SmallInteger, String, Text, func
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.schema import FetchedValue

from app.db.session import Base


class Movie(Base):
    __tablename__ = "movies"
    __mapper_args__ = {"eager_defaults": True}

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    slug: Mapped[str] = mapped_column(String(120), unique=True)
    title: Mapped[str] = mapped_column(String(200))
    tagline: Mapped[str | None] = mapped_column(String(255))
    synopsis: Mapped[str | None] = mapped_column(Text)
    duration_minutes: Mapped[int | None] = mapped_column(SmallInteger)  # None = not announced yet
    certificate: Mapped[str] = mapped_column(String(10))
    language: Mapped[str] = mapped_column(String(50), server_default="English")
    genres: Mapped[list[str]] = mapped_column(ARRAY(Text), server_default="{}")
    director: Mapped[str | None] = mapped_column(String(150))
    cast_members: Mapped[list[str]] = mapped_column(ARRAY(Text), server_default="{}")
    rating: Mapped[Decimal | None] = mapped_column(Numeric(3, 1))
    release_date: Mapped[date] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(20), server_default="coming_soon")
    poster_url: Mapped[str | None] = mapped_column(Text)
    trailer_url: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), server_onupdate=FetchedValue()
    )
