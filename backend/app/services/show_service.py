"""Business logic for shows (screenings) and their seat maps."""

import math
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from zoneinfo import ZoneInfo

from sqlalchemy import exists, func, or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.db.errors import EXCLUSION_VIOLATION, is_reference_violation, sqlstate
from app.models.booking import Booking, BookingSeat, CinemaSoldSeat
from app.models.cinema import Cinema, Hall, HallOnlineSeat, Seat
from app.models.movie import AdvanceBooking, Movie
from app.models.show import Show
from app.schemas.cinema import CinemaBrief
from app.domain.schedule import HallSchedule, Interval
from app.domain.seat_matrix import SeatCell, SeatMatrix
from app.schemas.show import (
    BestSeatsOut,
    HallBrief,
    MovieBrief,
    SeatMapOut,
    SeatMapRow,
    SeatMapSeat,
    SeatOption,
    ShowCreate,
    ShowOut,
    ShowUpdate,
)
from app.services import cinema_link
from app.services.booking_holds import expire_stale_holds


def _now() -> datetime:
    return datetime.now(timezone.utc)


# -------------------------------------------------------------- read models --
def seat_counts(db: Session, shows: list[Show]) -> dict[int, tuple[int, int]]:
    """{show_id: (capacity, booked)} for many shows in two queries."""
    if not shows:
        return {}
    hall_ids = {s.hall_id for s in shows}
    capacity = dict(
        db.execute(
            select(Seat.hall_id, func.count())
            .where(Seat.hall_id.in_(hall_ids), Seat.is_active.is_(True))
            .group_by(Seat.hall_id)
        ).all()
    )
    booked = dict(
        db.execute(
            select(BookingSeat.show_id, func.count())
            .where(BookingSeat.show_id.in_([s.id for s in shows]), BookingSeat.released_at.is_(None))
            .group_by(BookingSeat.show_id)
        ).all()
    )
    sold_at_cinema = dict(
        db.execute(
            select(CinemaSoldSeat.show_id, func.count())
            .where(CinemaSoldSeat.show_id.in_([s.id for s in shows]))
            .group_by(CinemaSoldSeat.show_id)
        ).all()
    )
    # halls with a seat block (migration 021) only sell the block
    block = dict(
        db.execute(
            select(HallOnlineSeat.hall_id, func.count())
            .join(Seat, Seat.id == HallOnlineSeat.seat_id)
            .where(HallOnlineSeat.hall_id.in_(hall_ids), Seat.is_active.is_(True))
            .group_by(HallOnlineSeat.hall_id)
        ).all()
    )
    capacity.update(block)
    return {
        s.id: (capacity.get(s.hall_id, 0), booked.get(s.id, 0) + sold_at_cinema.get(s.id, 0)) for s in shows
    }


def to_show_out(show: Show, counts: tuple[int, int]) -> ShowOut:
    capacity, booked = counts
    return ShowOut(
        id=show.id,
        starts_at=show.starts_at,
        ends_at=show.ends_at,
        base_price=show.base_price,
        status=show.status,
        movie=MovieBrief.model_validate(show.movie),
        cinema=CinemaBrief.model_validate(show.hall.cinema),
        hall=HallBrief.model_validate(show.hall),
        capacity=capacity,
        seats_left=max(capacity - booked, 0),
    )


def show_out(db: Session, show: Show) -> ShowOut:
    return to_show_out(show, seat_counts(db, [show])[show.id])


# ---------------------------------------------------------- advance booking --
def open_for_booking():
    """SQL condition: customers may see and book this show. A coming-soon film is only
    open at the cinemas that opened advance booking for it (migration 024).
    Needs Show, Movie and Hall in the query."""
    return or_(
        Movie.status != "coming_soon",
        exists().where(AdvanceBooking.movie_id == Show.movie_id, AdvanceBooking.cinema_id == Hall.cinema_id),
    )


def advance_booking_open(db: Session, show: Show) -> bool:
    if show.movie.status != "coming_soon":
        return True
    return db.scalar(
        select(AdvanceBooking.id).where(
            AdvanceBooking.movie_id == show.movie_id, AdvanceBooking.cinema_id == show.hall.cinema_id
        )
    ) is not None


# -------------------------------------------------------------------- reads --
def list_shows(
    db: Session,
    *,
    movie_slug: str | None = None,
    cinema_id: int | None = None,
    city: str | None = None,
    area: str | None = None,
    on_date: date | None = None,
    include_past: bool = False,
    status: str = "scheduled",
    newest_first: bool = False,
    customer_view: bool = True,
    page: int = 1,
    page_size: int = 50,
) -> tuple[list[ShowOut], int, int]:
    """Public default: upcoming scheduled shows at open cinemas.
    Admin views pass status='all' and/or include_past=True to see everything."""
    stmt = select(Show).join(Show.movie).join(Show.hall).join(Hall.cinema)
    if status != "all":
        stmt = stmt.where(Show.status == status)
    if status == "scheduled" and not include_past:
        stmt = stmt.where(Cinema.is_active.is_(True), Hall.is_active.is_(True))
    if customer_view:                       # admins also see coming-soon shows not open yet
        stmt = stmt.where(open_for_booking())
    if movie_slug:
        stmt = stmt.where(Movie.slug == movie_slug)
    if cinema_id:
        stmt = stmt.where(Cinema.id == cinema_id)
    if city:
        stmt = stmt.where(func.lower(Cinema.city) == city.strip().lower())
    if area:
        stmt = stmt.where(func.lower(Cinema.area) == area.strip().lower())
    if on_date:
        tz = ZoneInfo(get_settings().timezone)
        day_start = datetime.combine(on_date, time.min, tzinfo=tz)
        stmt = stmt.where(Show.starts_at >= day_start, Show.starts_at < day_start + timedelta(days=1))
    if not include_past:
        stmt = stmt.where(Show.starts_at > _now())

    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    shows = list(
        db.scalars(
            stmt.order_by(Show.starts_at.desc() if newest_first else Show.starts_at, Cinema.name, Hall.name)
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).unique().all()
    )
    counts = seat_counts(db, shows)
    return [to_show_out(s, counts[s.id]) for s in shows], total, math.ceil(total / page_size) if total else 0


def get_show(db: Session, show_id: int) -> Show:
    show = db.get(Show, show_id)
    if show is None:
        raise NotFoundError(f"Show {show_id} was not found.")
    return show


def build_seat_matrix(db: Session, show: Show) -> SeatMatrix:
    """Load the hall's seats, this show's live holds and the seats sold at the cinema's
    own counter into a 2D SeatMatrix (both kinds count as taken)."""
    # Retired seats (col NULL, kept for old bookings) are not part of the layout.
    seats = db.scalars(
        select(Seat).where(Seat.hall_id == show.hall_id, ~(Seat.col.is_(None) & Seat.is_active.is_(False)))
    ).all()
    taken = db.scalars(
        select(BookingSeat.seat_id).where(BookingSeat.show_id == show.id, BookingSeat.released_at.is_(None))
    ).all()
    # The cinema link says which seats are gone at the cinema and which MovieBuddy may sell
    # (seat block: seats outside it show as "Not sold online").
    link = cinema_link.link_for(db, show)
    sellable = link.sellable_seat_ids(show)
    return SeatMatrix(
        (
            SeatCell(s.id, s.row_label, s.seat_number, s.seat_type,
                     s.is_active and (sellable is None or s.id in sellable), s.col)
            for s in seats
        ),
        taken_ids=[*taken, *link.taken_seat_ids(db, show)],
    )


def _map_seat(matrix: SeatMatrix, cell: SeatCell, base_price) -> SeatMapSeat:
    return SeatMapSeat(
        id=cell.id,
        label=cell.label,
        seat_number=cell.seat_number,
        col=cell.column,
        seat_type=cell.seat_type,
        price=cell.category.price(base_price),   # polymorphic: each seat class prices itself
        status=matrix.status(cell.id).value,
    )


def seat_map(db: Session, show_id: int) -> SeatMapOut:
    show = get_show(db, show_id)
    expire_stale_holds(db, show_id=show.id)
    matrix = build_seat_matrix(db, show)
    return SeatMapOut(
        show=show_out(db, show),
        col_count=matrix.col_count,
        rows=[
            SeatMapRow(row_label=label, seats=[_map_seat(matrix, c, show.base_price) for c in cells])
            for label, cells in matrix.rows()
        ],
    )


def best_seats(
    db: Session, show_id: int, count: int, *, accessible: bool = False, seat_type: str | None = None
) -> BestSeatsOut:
    """Suggest the best `count` side-by-side free seats (2D matrix sliding-window search)."""
    show = get_show(db, show_id)
    expire_stale_holds(db, show_id=show.id)
    matrix = build_seat_matrix(db, show)
    blocks = matrix.best_blocks(count, accessible=accessible, seat_type=seat_type, limit=3)
    options = []
    for block in blocks:
        seats = [_map_seat(matrix, c, show.base_price) for c in block.seats]
        options.append(SeatOption(seats=seats, total=sum((s.price for s in seats), Decimal(0)), score=block.score))
    return BestSeatsOut(show_id=show.id, count=count, options=options)


# ------------------------------------------------------------------- writes --
def _hall_schedule(db: Session, hall_id: int, around_start: datetime, around_end: datetime) -> HallSchedule:
    """Non-cancelled shows in a hall within a day either side of the requested slot."""
    window = timedelta(days=1)
    shows = db.scalars(
        select(Show).where(
            Show.hall_id == hall_id,
            Show.status != "cancelled",
            Show.ends_at > around_start - window,
            Show.starts_at < around_end + window,
        )
    ).all()
    return HallSchedule(
        (Interval(s.starts_at, s.ends_at, s.id, s.movie.title) for s in shows),
        tz=ZoneInfo(get_settings().timezone),
    )


def _check_hall_free(db: Session, hall_id: int, starts_at: datetime, ends_at: datetime, ignore: int | None) -> None:
    schedule = _hall_schedule(db, hall_id, starts_at, ends_at)
    clash = schedule.find_conflict(starts_at, ends_at, ignore=ignore)
    if clash is not None:
        raise ConflictError(schedule.conflict_message(clash))


def _end_time(starts_at: datetime, movie: Movie) -> datetime:
    return starts_at + timedelta(minutes=movie.duration_minutes + get_settings().cleaning_minutes)


def _commit_schedule(db: Session, show: Show, exclude_id: int | None) -> None:
    """Commit; the DB exclusion constraint is the final guard against a race
    where two admins schedule the same slot at the same moment."""
    hall_id, starts_at, ends_at = show.hall_id, show.starts_at, show.ends_at
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if sqlstate(exc) == EXCLUSION_VIOLATION:
            _check_hall_free(db, hall_id, starts_at, ends_at, exclude_id)  # raises with a friendly message
            raise ConflictError("This hall already has a show at that time.")
        raise


def create_show(db: Session, data: ShowCreate) -> ShowOut:
    movie = db.scalar(select(Movie).where(Movie.slug == data.movie_slug))
    if movie is None:
        raise BusinessRuleError(f"Movie '{data.movie_slug}' does not exist.")
    if movie.status == "archived":
        raise BusinessRuleError("Archived movies cannot be scheduled.")
    if movie.duration_minutes is None:
        raise BusinessRuleError("Add this movie's runtime before scheduling it (the end time depends on it).")

    hall = db.get(Hall, data.hall_id)
    if hall is None:
        raise BusinessRuleError(f"Hall {data.hall_id} does not exist.")
    if not hall.is_active or not hall.cinema.is_active:
        raise BusinessRuleError("This hall or its cinema is not active.")
    if hall.capacity == 0:
        raise BusinessRuleError("This hall has no active seats.")
    if data.starts_at <= _now():
        raise BusinessRuleError("A show must start in the future.")

    ends_at = _end_time(data.starts_at, movie)
    _check_hall_free(db, hall.id, data.starts_at, ends_at, ignore=None)

    show = Show(
        movie_id=movie.id,
        hall_id=hall.id,
        starts_at=data.starts_at,
        ends_at=ends_at,
        base_price=data.base_price,
    )
    db.add(show)
    _commit_schedule(db, show, exclude_id=None)
    db.refresh(show)
    return show_out(db, show)


def _live_booking_count(db: Session, show_id: int) -> int:
    return db.scalar(
        select(func.count()).select_from(Booking).where(
            Booking.show_id == show_id, Booking.status.in_(("pending", "confirmed"))
        )
    ) or 0


def update_show(db: Session, show_id: int, data: ShowUpdate) -> ShowOut:
    show = get_show(db, show_id)
    if show.status != "scheduled":
        raise ConflictError(f"Only scheduled shows can be changed (this one is {show.status}).")

    if data.starts_at is not None and data.starts_at != show.starts_at:
        if data.starts_at <= _now():
            raise BusinessRuleError("A show must start in the future.")
        if _live_booking_count(db, show.id):
            raise ConflictError(
                "This show already has bookings, so it cannot be rescheduled. "
                "Cancel it (bookings are refunded) and create a new show instead."
            )
        new_end = _end_time(data.starts_at, show.movie)
        _check_hall_free(db, show.hall_id, data.starts_at, new_end, ignore=show.id)
        show.starts_at = data.starts_at
        show.ends_at = new_end
    if data.base_price is not None:
        show.base_price = data.base_price  # existing tickets keep the price they were sold at

    _commit_schedule(db, show, exclude_id=show.id)
    db.refresh(show)
    return show_out(db, show)


def cancel_show(db: Session, show_id: int) -> ShowOut:
    """Cancel a show: pending holds are cancelled, confirmed tickets are refunded."""
    show = get_show(db, show_id)
    if show.status != "scheduled":
        raise ConflictError(f"This show is already {show.status}.")
    if show.ends_at <= _now():
        raise ConflictError("This show has already finished.")

    now = _now()
    # customers who paid, or reported a payment, hear about it by e-mail
    affected = db.scalars(
        select(Booking.id).where(
            Booking.show_id == show.id,
            or_(Booking.status == "confirmed",
                (Booking.status == "pending") & Booking.payment_submitted_at.is_not(None)),
        )
    ).all()
    db.execute(
        update(Booking)
        .where(Booking.show_id == show.id, Booking.status == "pending")
        .values(status="cancelled", cancelled_at=now)
    )
    db.execute(
        update(Booking)
        .where(Booking.show_id == show.id, Booking.status == "confirmed")
        .values(status="refunded", cancelled_at=now)
    )
    show.status = "cancelled"
    db.commit()
    db.refresh(show)
    if affected:
        from app.services import notifications  # local import: notifications imports the booking model

        db.expire_all()
        notifications.send([
            notifications.booking_cancelled(b, show_called_off=True)
            for b in db.scalars(select(Booking).where(Booking.id.in_(affected)))
        ])
    return show_out(db, show)


def delete_show(db: Session, show_id: int) -> None:
    show = get_show(db, show_id)
    db.delete(show)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if is_reference_violation(exc):
            raise ConflictError("This show has bookings, so it cannot be deleted. Cancel it instead.")
        raise
