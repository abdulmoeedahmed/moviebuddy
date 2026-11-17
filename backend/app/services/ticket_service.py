"""Checking e-tickets at the door (door staff and admins only).

`check` previews a scanned code without changing anything; `admit` marks the
booking as used. Admitting locks the booking row, so two phones scanning the
same code at the same moment cannot both get "admitted".
"""

from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.core.tickets import read_ticket_code
from app.models.user import User
from app.schemas.ticket import DoorBooking, TicketCheckOut
from app.services import booking_service

# A ticket stops being valid this long after its show ends.
SHOW_OVER_GRACE = timedelta(minutes=30)


def _door_view(booking) -> DoorBooking:
    show = booking.show
    return DoorBooking(
        booking_ref=booking.booking_ref,
        status=booking.status,
        customer_name=booking.user.full_name,
        movie_title=show.movie.title,
        starts_at=show.starts_at,
        cinema_name=show.hall.cinema.name,
        hall_name=show.hall.name,
        seats=[bs.seat.label for bs in booking.seats if bs.released_at is None],
    )


def _result(result, message, booking=None) -> TicketCheckOut:
    return TicketCheckOut(
        result=result,
        message=message,
        booking=_door_view(booking) if booking is not None else None,
        checked_in_at=booking.checked_in_at if booking is not None else None,
    )


def check(db: Session, code: str, staff: User, *, admit: bool) -> TicketCheckOut:
    ref = read_ticket_code(code)
    booking = booking_service._load(db, ref, lock=admit) if ref else None
    if booking is None:
        return _result("invalid", "Not a MovieBuddy ticket: this code is fake or damaged. Do not admit.")

    now = datetime.now(timezone.utc)
    if booking.status != "confirmed":
        return _result(
            "not_confirmed", f"This booking is {booking.status}, not confirmed. Do not admit.", booking
        )
    if booking.checked_in_at is not None:
        return _result("already_used", "Already used: this ticket was scanned in before.", booking)
    if booking.show.ends_at + SHOW_OVER_GRACE < now:
        return _result("show_over", "This show has already finished. Do not admit.", booking)
    if not admit:
        return _result("valid", "Valid ticket, not used yet.", booking)

    booking.checked_in_at = now
    booking.checked_in_by = staff.id
    db.commit()
    db.refresh(booking)
    return _result("admitted", "Admitted. Enjoy the show!", booking)
