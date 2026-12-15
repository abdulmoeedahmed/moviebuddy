"""ORM models for `cinemas`, `halls` and `seats` (defined in database/schema.sql)."""

from datetime import datetime

from sqlalchemy import BigInteger, Boolean, DateTime, ForeignKey, SmallInteger, String, func, select
from sqlalchemy.orm import Mapped, column_property, mapped_column, relationship
from sqlalchemy.schema import FetchedValue

from app.db.session import Base


class Cinema(Base):
    __tablename__ = "cinemas"
    __mapper_args__ = {"eager_defaults": True}

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    name: Mapped[str] = mapped_column(String(150))
    address: Mapped[str] = mapped_column(String(255))
    area: Mapped[str] = mapped_column(String(100))   # Karachi neighbourhood, e.g. 'Clifton'
    city: Mapped[str] = mapped_column(String(100), server_default="Karachi")
    phone: Mapped[str | None] = mapped_column(String(20))
    is_active: Mapped[bool] = mapped_column(Boolean, server_default="true")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), server_onupdate=FetchedValue()
    )

    halls: Mapped[list["Hall"]] = relationship(
        back_populates="cinema", order_by="Hall.name", cascade="all, delete-orphan", passive_deletes=True
    )


class Hall(Base):
    __tablename__ = "halls"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    cinema_id: Mapped[int] = mapped_column(ForeignKey("cinemas.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(50))
    hall_type: Mapped[str] = mapped_column(String(20), server_default="standard")
    is_active: Mapped[bool] = mapped_column(Boolean, server_default="true")
    # seat block only: online booking closes this many minutes before a show (migration 021)
    online_cutoff_minutes: Mapped[int] = mapped_column(SmallInteger, server_default="0")

    cinema: Mapped[Cinema] = relationship(back_populates="halls")
    seats: Mapped[list["Seat"]] = relationship(
        back_populates="hall",
        # 'A'..'Z' then 'AA'..: order by label length first
        order_by=lambda: [func.length(Seat.row_label), Seat.row_label, Seat.seat_number],
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class Seat(Base):
    __tablename__ = "seats"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    hall_id: Mapped[int] = mapped_column(ForeignKey("halls.id", ondelete="CASCADE"))
    row_label: Mapped[str] = mapped_column(String(2))
    seat_number: Mapped[int] = mapped_column(SmallInteger)
    seat_type: Mapped[str] = mapped_column(String(20), server_default="standard")
    is_active: Mapped[bool] = mapped_column(Boolean, server_default="true")
    # Grid column on the seat map (aisles are empty columns). NULL = seat retired
    # from the layout; kept only because old bookings reference it.
    col: Mapped[int | None] = mapped_column(SmallInteger)

    hall: Mapped[Hall] = relationship(back_populates="seats")

    @property
    def label(self) -> str:
        return f"{self.row_label}{self.seat_number}"


# Hall.capacity = number of active seats, loaded with every Hall query.
Hall.capacity = column_property(
    select(func.count(Seat.id))
    .where(Seat.hall_id == Hall.id, Seat.is_active.is_(True))
    .correlate_except(Seat)
    .scalar_subquery()
)


class HallOnlineSeat(Base):
    """A seat the cinema sets aside for MovieBuddy in this hall (migration 021).
    When a hall has any, only these seats are sold online."""

    __tablename__ = "hall_online_seats"

    hall_id: Mapped[int] = mapped_column(ForeignKey("halls.id", ondelete="CASCADE"), primary_key=True)
    seat_id: Mapped[int] = mapped_column(ForeignKey("seats.id", ondelete="CASCADE"), primary_key=True)
