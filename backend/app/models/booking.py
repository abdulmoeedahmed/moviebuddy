"""ORM models for `bookings` and `booking_seats` (defined in database/schema.sql).

In the database, booking_seats(booking_id, show_id) is a composite foreign key to
bookings(id, show_id). The ORM only needs booking_id to join; the service always
copies the booking's show_id onto each seat row.
"""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import BigInteger, DateTime, ForeignKey, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.schema import FetchedValue

from app.db.session import Base
from app.models.cinema import Seat
from app.models.show import Show
from app.models.user import User


class Booking(Base):
    __tablename__ = "bookings"
    __mapper_args__ = {"eager_defaults": True}

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    booking_ref: Mapped[str] = mapped_column(String(12), unique=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    show_id: Mapped[int] = mapped_column(ForeignKey("shows.id", ondelete="RESTRICT"))
    status: Mapped[str] = mapped_column(String(20), server_default="pending")
    # Maintained by a DB trigger from booking_seats; always read back after writes.
    total_amount: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), server_default="0", server_onupdate=FetchedValue()
    )
    payment_method: Mapped[str | None] = mapped_column(String(20))
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Manual wallet payment, checked by an admin
    payment_reference: Mapped[str | None] = mapped_column(String(30))
    payer_account: Mapped[str | None] = mapped_column(String(11))
    payment_submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    payment_note: Mapped[str | None] = mapped_column(String(200))
    # bookings paid with one wallet transfer share this (the first booking's ref)
    payment_group: Mapped[str | None] = mapped_column(String(12))
    reminder_sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))  # migration 025
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), server_onupdate=FetchedValue()
    )

    user: Mapped[User] = relationship()
    show: Mapped[Show] = relationship()
    seats: Mapped[list["BookingSeat"]] = relationship(
        back_populates="booking", cascade="all, delete-orphan", order_by="BookingSeat.id"
    )


class BookingSeat(Base):
    __tablename__ = "booking_seats"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    booking_id: Mapped[int] = mapped_column(ForeignKey("bookings.id", ondelete="CASCADE"))
    show_id: Mapped[int] = mapped_column(BigInteger)
    seat_id: Mapped[int] = mapped_column(ForeignKey("seats.id", ondelete="RESTRICT"))
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    released_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), server_onupdate=FetchedValue()
    )

    booking: Mapped[Booking] = relationship(back_populates="seats")
    seat: Mapped[Seat] = relationship(lazy="joined")


class CinemaSoldSeat(Base):
    """A seat sold at the cinema's own counter for one show (migration 015).
    The seat map shows it as taken and it can't be booked on MovieBuddy."""

    __tablename__ = "cinema_sold_seats"

    show_id: Mapped[int] = mapped_column(ForeignKey("shows.id", ondelete="CASCADE"), primary_key=True)
    seat_id: Mapped[int] = mapped_column(ForeignKey("seats.id", ondelete="CASCADE"), primary_key=True)
    booking_id: Mapped[int | None] = mapped_column(ForeignKey("bookings.id", ondelete="SET NULL"))
    marked_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
