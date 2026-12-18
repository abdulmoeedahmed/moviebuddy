"""ORM model for the `movies` table (defined in database/schema.sql)."""

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import BigInteger, Date, DateTime, ForeignKey, Numeric, SmallInteger, String, Text, func
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.schema import FetchedValue

from app.db.session import Base
from app.models.cinema import Cinema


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

    # cinemas that opened advance booking for this film while it is coming soon (migration 024)
    advance_bookings: Mapped[list["AdvanceBooking"]] = relationship(
        lazy="selectin", cascade="all, delete-orphan", passive_deletes=True
    )

    @property
    def advance_cinemas(self) -> list[str]:
        """Names of the open cinemas taking advance bookings (empty unless coming soon)."""
        if self.status != "coming_soon":
            return []
        return sorted(a.cinema.name for a in self.advance_bookings if a.cinema.is_active)


class AdvanceBooking(Base):
    """A cinema has opened advance booking for a coming-soon film (migration 024)."""

    __tablename__ = "advance_bookings"
    __mapper_args__ = {"eager_defaults": True}

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    movie_id: Mapped[int] = mapped_column(ForeignKey("movies.id", ondelete="CASCADE"))
    cinema_id: Mapped[int] = mapped_column(ForeignKey("cinemas.id", ondelete="CASCADE"))
    opened_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    cinema: Mapped[Cinema] = relationship(lazy="joined")


class MovieAlert(Base):
    """Someone pressed "Notify me" on a coming-soon film (migration 025).
    E-mailed once (`sent_at`) when the film opens for booking somewhere."""

    __tablename__ = "movie_alerts"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    movie_id: Mapped[int] = mapped_column(ForeignKey("movies.id", ondelete="CASCADE"))
    email: Mapped[str] = mapped_column(String(255))
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    movie: Mapped[Movie] = relationship(lazy="joined")
