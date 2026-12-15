"""Business logic for cinemas, halls and their seat layouts."""

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import ConflictError, NotFoundError
from app.db.errors import is_reference_violation
from app.domain.seat_matrix import row_order_key
from app.models.cinema import Cinema, Hall, HallOnlineSeat, Seat
from app.schemas.cinema import (
    CinemaCreate,
    CinemaUpdate,
    HallCreate,
    HallUpdate,
    SeatBlockIn,
    SeatBlockOut,
    SeatUpdate,
)


# ------------------------------------------------------------------ cinemas --
def list_cinemas(
    db: Session, city: str | None = None, area: str | None = None, include_inactive: bool = False
) -> list[Cinema]:
    stmt = select(Cinema).options(selectinload(Cinema.halls)).order_by(Cinema.city, Cinema.area, Cinema.name)
    if city:
        stmt = stmt.where(func.lower(Cinema.city) == city.strip().lower())
    if area:
        stmt = stmt.where(func.lower(Cinema.area) == area.strip().lower())
    if not include_inactive:
        stmt = stmt.where(Cinema.is_active.is_(True))
    return list(db.scalars(stmt).all())


def list_cities(db: Session) -> list[str]:
    stmt = select(Cinema.city).where(Cinema.is_active.is_(True)).distinct().order_by(Cinema.city)
    return list(db.scalars(stmt).all())


def list_areas(db: Session, city: str | None = None) -> list[str]:
    """Neighbourhoods that have an open cinema (e.g. Clifton, DHA in Karachi)."""
    stmt = select(Cinema.area).where(Cinema.is_active.is_(True))
    if city:
        stmt = stmt.where(func.lower(Cinema.city) == city.strip().lower())
    return list(db.scalars(stmt.distinct().order_by(Cinema.area)).all())


def get_cinema(db: Session, cinema_id: int) -> Cinema:
    cinema = db.scalar(
        select(Cinema).options(selectinload(Cinema.halls)).where(Cinema.id == cinema_id)
    )
    if cinema is None:
        raise NotFoundError(f"Cinema {cinema_id} was not found.")
    return cinema


def _name_taken(db: Session, name: str, city: str, exclude_id: int | None = None) -> bool:
    stmt = select(Cinema.id).where(func.lower(Cinema.name) == name.lower(), func.lower(Cinema.city) == city.lower())
    if exclude_id is not None:
        stmt = stmt.where(Cinema.id != exclude_id)
    return db.scalar(stmt) is not None


def create_cinema(db: Session, data: CinemaCreate) -> Cinema:
    if _name_taken(db, data.name, data.city):
        raise ConflictError(f"A cinema called '{data.name}' already exists in {data.city}.")
    cinema = Cinema(**data.model_dump())
    db.add(cinema)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise ConflictError(f"A cinema called '{data.name}' already exists in {data.city}.")
    return get_cinema(db, cinema.id)


def update_cinema(db: Session, cinema_id: int, data: CinemaUpdate) -> Cinema:
    cinema = get_cinema(db, cinema_id)
    changes = data.model_dump(exclude_unset=True)
    name, city = changes.get("name", cinema.name), changes.get("city", cinema.city)
    if ("name" in changes or "city" in changes) and _name_taken(db, name, city, cinema.id):
        raise ConflictError(f"A cinema called '{name}' already exists in {city}.")
    for field, value in changes.items():
        setattr(cinema, field, value)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise ConflictError("The update conflicts with existing data.")
    db.expire_all()
    return get_cinema(db, cinema_id)


def delete_cinema(db: Session, cinema_id: int) -> None:
    cinema = get_cinema(db, cinema_id)
    db.delete(cinema)  # halls and seats go with it (ON DELETE CASCADE)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if is_reference_violation(exc):
            raise ConflictError(
                "This cinema's halls have shows, so it cannot be deleted. "
                "Set is_active to false instead."
            )
        raise


# -------------------------------------------------------------------- halls --
def get_hall(db: Session, hall_id: int) -> Hall:
    hall = db.scalar(
        select(Hall)
        .options(selectinload(Hall.seats), selectinload(Hall.cinema))
        .where(Hall.id == hall_id)
    )
    if hall is None:
        raise NotFoundError(f"Hall {hall_id} was not found.")
    return hall


def _hall_name_taken(db: Session, cinema_id: int, name: str, exclude_id: int | None = None) -> bool:
    stmt = select(Hall.id).where(Hall.cinema_id == cinema_id, func.lower(Hall.name) == name.lower())
    if exclude_id is not None:
        stmt = stmt.where(Hall.id != exclude_id)
    return db.scalar(stmt) is not None


def _seat_type(hall_type: str, row: str, number: int, premium_rows: set[str], wheelchair: set[str]) -> str:
    if f"{row}{number}" in wheelchair:
        return "wheelchair"
    if hall_type == "vip":
        return "recliner"
    if row in premium_rows:
        return "premium"
    return "standard"


def create_hall(db: Session, cinema_id: int, data: HallCreate) -> Hall:
    get_cinema(db, cinema_id)  # 404 if missing
    if _hall_name_taken(db, cinema_id, data.name):
        raise ConflictError(f"This cinema already has a hall called '{data.name}'.")

    hall = Hall(cinema_id=cinema_id, name=data.name, hall_type=data.hall_type)
    db.add(hall)
    db.flush()  # get hall.id

    layout = data.layout
    premium, wheelchair = set(layout.premium_rows), set(layout.wheelchair_seats)
    db.add_all(
        Seat(
            hall_id=hall.id,
            row_label=chr(64 + r),
            seat_number=n,
            col=n,
            seat_type=_seat_type(data.hall_type, chr(64 + r), n, premium, wheelchair),
        )
        for r in range(1, layout.rows + 1)
        for n in range(1, layout.seats_per_row + 1)
    )
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise ConflictError(f"This cinema already has a hall called '{data.name}'.")
    db.expire_all()
    return get_hall(db, hall.id)


def update_hall(db: Session, hall_id: int, data: HallUpdate) -> Hall:
    hall = get_hall(db, hall_id)
    changes = data.model_dump(exclude_unset=True)
    if "name" in changes and _hall_name_taken(db, hall.cinema_id, changes["name"], hall.id):
        raise ConflictError(f"This cinema already has a hall called '{changes['name']}'.")
    for field, value in changes.items():
        setattr(hall, field, value)
    db.commit()
    db.expire_all()
    return get_hall(db, hall_id)


def delete_hall(db: Session, hall_id: int) -> None:
    hall = get_hall(db, hall_id)
    db.delete(hall)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if is_reference_violation(exc):
            raise ConflictError(
                "This hall has shows, so it cannot be deleted. Set is_active to false instead."
            )
        raise


def update_seat(db: Session, hall_id: int, seat_id: int, data: SeatUpdate) -> Seat:
    seat = db.scalar(select(Seat).where(Seat.id == seat_id, Seat.hall_id == hall_id))
    if seat is None:
        raise NotFoundError(f"Seat {seat_id} was not found in hall {hall_id}.")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(seat, field, value)
    db.commit()
    db.refresh(seat)
    return seat


# --------------------------------------------------------------- seat block --
def get_seat_block(db: Session, hall_id: int) -> SeatBlockOut:
    """The rows a cinema set aside for MovieBuddy in this hall (empty = whole hall sold online)."""
    hall = get_hall(db, hall_id)
    rows = db.scalars(
        select(Seat.row_label)
        .join(HallOnlineSeat, HallOnlineSeat.seat_id == Seat.id)
        .where(HallOnlineSeat.hall_id == hall.id)
    ).all()
    return SeatBlockOut(
        hall_id=hall.id,
        rows=sorted(set(rows), key=row_order_key),
        seat_count=len(rows),
        cutoff_minutes=hall.online_cutoff_minutes,
    )


def set_seat_block(db: Session, hall_id: int, data: SeatBlockIn) -> SeatBlockOut:
    """Replace the hall's seat block with these whole rows (active seats on the layout only)."""
    hall = get_hall(db, hall_id)
    wanted = set(data.rows)
    seats = db.scalars(
        select(Seat).where(Seat.hall_id == hall.id, Seat.is_active.is_(True), Seat.col.is_not(None))
    ).all()
    unknown = sorted(wanted - {s.row_label for s in seats}, key=row_order_key)
    if unknown:
        raise ConflictError(f"This hall has no seats to sell in row {', '.join(unknown)}.")
    db.query(HallOnlineSeat).filter(HallOnlineSeat.hall_id == hall.id).delete()
    db.add_all(HallOnlineSeat(hall_id=hall.id, seat_id=s.id) for s in seats if s.row_label in wanted)
    hall.online_cutoff_minutes = data.cutoff_minutes
    db.commit()
    return get_seat_block(db, hall.id)
