"""Business logic for booking seats.

Lifecycle:
    create  -> 'pending'  (seats held for SEAT_HOLD_MINUTES)
    payment -> customer sends money to MovieBuddy's wallet and reports the
               transaction ID; the booking stays 'pending' (seats held until
               the show starts) while an admin checks the wallet
    approve -> 'confirmed' (admin saw the money arrive)
    reject  -> 'cancelled' with a note (admin found no such payment)
    cancel  -> 'cancelled' (from pending) or 'refunded' (from confirmed)
    expiry  -> 'cancelled' (pending hold ran out; see booking_holds.py)

Double-selling is impossible: the database's partial unique index on
booking_seats(show_id, seat_id) rejects a second live hold on the same seat,
even if two requests arrive at the same moment.
"""

import math
import secrets
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core.config import get_settings
from app.core.exceptions import (
    BusinessRuleError,
    ConflictError,
    NotFoundError,
    PermissionDeniedError,
)
from app.db.errors import constraint_name
from app.models.booking import Booking, BookingSeat, CinemaSoldSeat
from app.domain.schedule import CustomerTimeline, Interval
from app.models.movie import Movie
from app.models.payment import PaymentAccount
from app.models.show import Show
from app.models.user import User
from app.schemas.booking import BookedSeat, BookingCreate, BookingOut, Customer, PaymentSubmit
from app.services import cinema_link, notifications, show_service
from app.services.booking_holds import expire_stale_holds

_REF_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # no 0/O or 1/I, easy to read out
LIVE_SEAT_INDEX = "uq_booking_seats_show_seat_live"



def _now() -> datetime:
    return datetime.now(timezone.utc)


def _new_ref() -> str:
    return "MB" + "".join(secrets.choice(_REF_ALPHABET) for _ in range(8))


# What the customer reads when a seat they paid for was already sold at the cinema's counter
SOLD_AT_CINEMA_NOTE = (
    "A seat you chose was already sold at the cinema. Your money will be sent back; please choose other seats."
)


# ---------------------------------------------------------------- read model --
def payment_status(booking: Booking) -> str:
    if booking.status == "confirmed":
        return "paid"
    if booking.status == "refunded":
        return "refunded"
    if booking.status == "cancelled" and booking.payment_reference and booking.payment_note:
        return "rejected"
    if booking.status == "pending" and booking.payment_submitted_at:
        return "submitted"
    return "unpaid"


def can_cancel(booking: Booking, now: datetime | None = None) -> bool:
    now = now or _now()
    if booking.status == "pending":
        # once money has been sent, only an admin can settle it (approve or reject)
        return booking.payment_submitted_at is None
    # Paid tickets are non-refundable (cinemas don't refund), so customers can't
    # cancel a confirmed booking. Admins still can, e.g. when a show is called off.
    return False


def to_booking_out(booking: Booking, show_counts: tuple[int, int]) -> BookingOut:
    return BookingOut(
        booking_ref=booking.booking_ref,
        customer=Customer(id=booking.user.id, full_name=booking.user.full_name, email=booking.user.email),
        status=booking.status,
        total_amount=booking.total_amount,
        payment_method=booking.payment_method,
        payment_status=payment_status(booking),
        transaction_id=booking.payment_reference,
        payer_account=booking.payer_account,
        payment_submitted_at=booking.payment_submitted_at,
        payment_note=booking.payment_note,
        seats_sold_at_cinema=booking.status == "cancelled" and booking.payment_note == SOLD_AT_CINEMA_NOTE,
        payment_group=booking.payment_group,
        seats=[
            BookedSeat(seat_id=bs.seat_id, label=bs.seat.label, seat_type=bs.seat.seat_type, price=bs.price)
            for bs in booking.seats
        ],
        show=show_service.to_show_out(booking.show, show_counts),
        expires_at=booking.expires_at if booking.status == "pending" else None,
        confirmed_at=booking.confirmed_at,
        cancelled_at=booking.cancelled_at,
        created_at=booking.created_at,
        can_cancel=can_cancel(booking),
    )


def booking_out(db: Session, booking: Booking) -> BookingOut:
    return to_booking_out(booking, show_service.seat_counts(db, [booking.show])[booking.show_id])


# --------------------------------------------------------------------- reads --
def _load(db: Session, ref: str, *, lock: bool = False) -> Booking | None:
    stmt = select(Booking).options(selectinload(Booking.seats)).where(Booking.booking_ref == ref)
    if lock:
        stmt = stmt.with_for_update(of=Booking)
    return db.scalar(stmt)


def get_booking(db: Session, ref: str, user: User, *, lock: bool = False) -> Booking:
    """Owner or admin only. Others get 404, so booking refs can't be probed."""
    booking = _load(db, ref, lock=lock)
    if booking is None or (booking.user_id != user.id and not user.is_admin):
        raise NotFoundError(f"Booking {ref} was not found.")
    return booking


def list_bookings(
    db: Session,
    user: User,
    *,
    status: str | None = None,
    payment: str | None = None,
    group: str | None = None,
    all_users: bool = False,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[BookingOut], int, int]:
    if all_users and not user.is_admin:
        raise PermissionDeniedError("Only administrators can list everyone's bookings.")

    stmt = select(Booking).options(selectinload(Booking.seats))
    if not all_users:
        stmt = stmt.where(Booking.user_id == user.id)
    if status:
        stmt = stmt.where(Booking.status == status)
    if payment == "submitted":   # admin queue: money sent, waiting to be checked
        stmt = stmt.where(Booking.status == "pending", Booking.payment_submitted_at.is_not(None))
    if group:                    # bookings paid with one transfer
        stmt = stmt.where(Booking.payment_group == group)
    if payment == "unpaid":      # the customer's basket: seats held, not paid yet
        stmt = stmt.where(
            Booking.status == "pending", Booking.payment_submitted_at.is_(None), Booking.expires_at > _now()
        )

    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    bookings = list(
        db.scalars(
            stmt.order_by(Booking.created_at.desc(), Booking.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).all()
    )
    counts = show_service.seat_counts(db, list({b.show_id: b.show for b in bookings}.values()))
    items = [to_booking_out(b, counts[b.show_id]) for b in bookings]
    return items, total, math.ceil(total / page_size) if total else 0


# -------------------------------------------------------------------- create --
def _customer_timeline(db: Session, user: User) -> CustomerTimeline:
    """Upcoming shows the customer holds live tickets for, as a sorted interval schedule."""
    rows = db.execute(
        select(Show.id, Show.starts_at, Show.ends_at, Movie.title)
        .join(Booking, Booking.show_id == Show.id)
        .join(Movie, Movie.id == Show.movie_id)
        .where(
            Booking.user_id == user.id,
            Booking.status.in_(("pending", "confirmed")),
            Show.status == "scheduled",
            Show.ends_at > _now(),
        )
        .distinct()
    ).all()
    return CustomerTimeline(
        (Interval(start, end, show_id, title) for show_id, start, end, title in rows),
        tz=ZoneInfo(get_settings().timezone),
    )


def create_booking(db: Session, user: User, data: BookingCreate) -> Booking:
    show = db.get(Show, data.show_id)
    if show is None:
        raise BusinessRuleError(f"Show {data.show_id} does not exist.")
    if show.status != "scheduled":
        raise ConflictError(f"This show is {show.status} and cannot be booked.")
    if show.starts_at <= _now():
        raise ConflictError("This show has already started.")
    link = cinema_link.link_for(db, show)
    if link.closes_at(show) <= _now():
        raise ConflictError("Online booking for this show has closed. Any seats left are sold at the cinema.")
    if not show.hall.is_active or not show.hall.cinema.is_active:
        raise ConflictError("This show's hall is currently closed.")
    if not show_service.advance_booking_open(db, show):
        raise ConflictError("Advance booking for this film hasn't opened at this cinema yet.")

    expire_stale_holds(db, show_id=show.id)

    # --- Seat conflicts, checked against the show's 2D seat matrix -------------
    matrix = show_service.build_seat_matrix(db, show)
    wrong_hall = matrix.unknown(data.seat_ids)
    if wrong_hall:
        raise BusinessRuleError(
            "Some seats are not in this show's hall.", details={"seat_ids": wrong_hall}
        )
    inactive = [s.label for s in matrix.out_of_service(data.seat_ids)]
    if inactive:
        raise BusinessRuleError(
            f"Seats out of service: {', '.join(inactive)}.", details={"seats": inactive}
        )
    taken = [s.label for s in matrix.conflicts(data.seat_ids)]
    if taken:
        raise ConflictError(f"Already taken: {', '.join(taken)}.", details={"seats": taken})

    # --- Time conflicts: warn when the customer already has a show at that time.
    # They can still go ahead (allow_overlap), e.g. when booking for someone else.
    timeline = _customer_timeline(db, user)
    clash = timeline.find_conflict(show.starts_at, show.ends_at, ignore=show.id)
    if clash is not None and not data.allow_overlap:
        raise ConflictError(timeline.conflict_message(clash), details={"overlap": True})

    def taken_labels() -> list[str]:
        fresh = show_service.build_seat_matrix(db, show)
        return [s.label for s in fresh.conflicts(data.seat_ids)]

    hold = timedelta(minutes=get_settings().seat_hold_minutes)
    for attempt in range(3):
        booking = Booking(
            booking_ref=_new_ref(),
            user_id=user.id,
            show_id=show.id,
            status="pending",
            expires_at=_now() + hold,
            seats=[
                BookingSeat(show_id=show.id, seat_id=sid, price=matrix.seat(sid).category.price(show.base_price))
                for sid in data.seat_ids
            ],
        )
        db.add(booking)
        try:
            db.commit()
            break
        except IntegrityError as exc:
            db.rollback()
            if constraint_name(exc) == LIVE_SEAT_INDEX:
                # Someone else grabbed a seat between our check and our insert.
                taken = taken_labels()
                raise ConflictError(
                    f"Just taken by someone else: {', '.join(taken) or 'one of these seats'}.",
                    details={"seats": taken},
                )
            if constraint_name(exc) == "bookings_booking_ref_key" and attempt < 2:
                continue  # astronomically rare reference collision: try a new one
            raise

    db.refresh(booking)  # picks up total_amount computed by the DB trigger

    # Hold the seats at the cinema too (a no-op until a cinema's system is linked).
    try:
        link.hold(db, booking)
    except cinema_link.SeatsGoneAtCinema as exc:
        booking.status, booking.cancelled_at = "cancelled", _now()
        db.commit()
        gone = [matrix.seat(sid).label for sid in exc.seat_ids if sid in matrix]
        raise ConflictError(
            f"Just sold at the cinema: {', '.join(gone) or 'one of these seats'}.", details={"seats": gone}
        )

    # Booking several films? Their unpaid holds share one timer (the newest),
    # so the customer can pay for all of them together.
    others = db.scalars(
        select(Booking).where(
            Booking.user_id == user.id,
            Booking.id != booking.id,
            Booking.status == "pending",
            Booking.payment_submitted_at.is_(None),
            Booking.expires_at > _now(),
        )
    ).all()
    if others:
        for other in others:
            other.expires_at = max(other.expires_at, booking.expires_at)
        db.commit()
        db.refresh(booking)
    return booking


# --------------------------------------------------------- confirm / cancel --
def _live_pending(db: Session, booking: Booking, now: datetime) -> None:
    if booking.status != "pending":
        raise ConflictError(f"This booking is already {booking.status}.")
    if booking.expires_at <= now:
        booking.status, booking.cancelled_at = "cancelled", now
        db.commit()
        raise ConflictError("Your seat hold has expired and the seats were released. Please book again.")


def submit_payment(db: Session, ref: str, user: User, data: PaymentSubmit) -> Booking:
    """Customer says: I sent the money from my wallet, here is the transaction ID."""
    return submit_payments(db, [ref], user, data)[0]


def submit_payments(db: Session, refs: list[str], user: User, data: PaymentSubmit) -> list[Booking]:
    """One wallet transfer for one or more of the customer's bookings (paid together).

    All of them get the same transaction ID and payment group; an admin then
    approves or rejects them together. Returns the bookings in the order given."""
    now = _now()
    # lock in a fixed order so two requests can't deadlock each other
    bookings = {}
    for ref in sorted(refs):
        booking = get_booking(db, ref, user, lock=True)
        if booking.user_id != user.id:
            raise PermissionDeniedError("Only the customer who made this booking can pay for it.")
        bookings[ref] = booking
    for ref in refs:
        booking = bookings[ref]
        _live_pending(db, booking, now)
        if booking.payment_submitted_at is not None:
            raise ConflictError(f"A payment for {ref} is already being checked.")
        if booking.show.status != "scheduled" or booking.show.starts_at <= now:
            raise ConflictError(f"The show for {ref} can no longer be booked.")
    account = db.get(PaymentAccount, data.payment_method)
    if account is None or not account.is_active:
        raise BusinessRuleError("MovieBuddy doesn't accept this wallet right now. Please choose another.")

    group = refs[0]
    for booking in bookings.values():
        booking.payment_method = data.payment_method
        booking.payment_reference = data.transaction_id
        booking.payer_account = data.payer_account
        booking.payment_group = group
        booking.payment_submitted_at = now
        booking.payment_note = None
        booking.expires_at = booking.show.starts_at   # seats stay held while an admin checks
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if constraint_name(exc) == "ex_bookings_payment_reference":
            raise ConflictError("This transaction ID has already been used for another booking.") from exc
        raise
    for booking in bookings.values():
        db.refresh(booking)
    ordered = [bookings[ref] for ref in refs]
    notifications.send([notifications.payment_received(ordered)])
    return ordered


def _payment_group(db: Session, booking: Booking) -> list[Booking]:
    """The booking plus any others paid with the same transfer and still waiting, locked."""
    if not booking.payment_group:
        return [booking]
    others = db.scalars(
        select(Booking)
        .where(
            Booking.payment_group == booking.payment_group,
            Booking.id != booking.id,
            Booking.status == "pending",
            Booking.payment_submitted_at.is_not(None),
        )
        .order_by(Booking.id)
        .with_for_update(of=Booking)
    ).all()
    return [booking, *others]


def approve_payment(db: Session, ref: str, admin: User) -> Booking:
    """Admin saw the money arrive in MovieBuddy's wallet."""
    booking = get_booking(db, ref, admin, lock=True)
    now = _now()
    _live_pending(db, booking, now)
    if booking.payment_submitted_at is None:
        raise ConflictError("The customer hasn't reported a payment for this booking yet.")
    group = _payment_group(db, booking)
    # turn the holds into sold tickets at the cinema (a no-op until a cinema's system is linked)
    for b in group:
        try:
            cinema_link.link_for(db, b.show).sell(db, b)
        except cinema_link.SeatsGoneAtCinema:
            raise ConflictError(
                f"The cinema no longer has the seats for booking {b.booking_ref}. Reject it as sold at the cinema."
            )
    # one transfer paid for the whole group, so every booking in it is confirmed
    for b in group:
        b.status = "confirmed"
        b.confirmed_at = now
        b.payment_note = None
    db.commit()
    db.refresh(booking)
    notifications.send([notifications.booking_confirmed(group)])
    return booking


def reject_payment(
    db: Session, ref: str, admin: User, reason: str | None, *, sold_seat_ids: list[int] | None = None
) -> Booking:
    """Admin found no matching payment, or seats were already sold at the cinema's counter:
    the booking is cancelled and its seats released. Seats sold at the cinema (`sold_seat_ids`)
    are recorded for their show, so the seat map shows them taken and nobody can book them."""
    sold_at_cinema = bool(sold_seat_ids)
    if sold_at_cinema:
        reason = SOLD_AT_CINEMA_NOTE
    booking = get_booking(db, ref, admin, lock=True)
    if booking.status != "pending" or booking.payment_submitted_at is None:
        raise ConflictError("Only a payment waiting to be checked can be rejected.")
    now = _now()
    group = _payment_group(db, booking)
    sold = []
    if sold_at_cinema:
        # which booking (and so which show) each chosen seat belongs to
        owner = {bs.seat_id: b for b in group for bs in b.seats if bs.released_at is None}
        unknown = [s for s in sold_seat_ids if s not in owner]
        if unknown:
            raise BusinessRuleError("Only seats in this booking can be marked as sold at the cinema.")
        sold = [(owner[s], s) for s in dict.fromkeys(sold_seat_ids)]
    for b in group:   # the whole transfer is settled together
        b.status = "cancelled"
        b.cancelled_at = now
        b.payment_note = reason.strip()
    db.flush()        # DB trigger releases the seats
    for b, seat_id in sold:
        if db.get(CinemaSoldSeat, (b.show_id, seat_id)) is None:
            db.add(CinemaSoldSeat(show_id=b.show_id, seat_id=seat_id, booking_id=b.id, marked_by=admin.id))
    db.commit()
    for b in group:
        cinema_link.release_quietly(db, b)
    db.refresh(booking)
    notifications.send([notifications.payment_rejected(group, booking.payment_note or "", sold_at_cinema=sold_at_cinema)])
    return booking


def cancel_booking(db: Session, ref: str, user: User) -> Booking:
    booking = get_booking(db, ref, user, lock=True)
    now = _now()

    if booking.status == "pending":
        if booking.payment_submitted_at is not None and not user.is_admin:
            raise ConflictError("Your payment is being checked. Please contact MovieBuddy to cancel.")
        booking.status = "cancelled"
    elif booking.status == "confirmed":
        if booking.show.starts_at <= now:
            raise ConflictError("This show has already started; the booking can't be cancelled.")
        if not user.is_admin:
            raise ConflictError("Tickets are non-refundable once paid, so this booking can't be cancelled.")
        booking.status = "refunded"
    else:
        raise ConflictError(f"This booking is already {booking.status}.")

    booking.cancelled_at = now
    db.commit()       # DB trigger releases the seats
    cinema_link.release_quietly(db, booking)
    db.refresh(booking)
    if user.is_admin and booking.user_id != user.id:   # the customer didn't do it: tell them
        notifications.send([notifications.booking_cancelled(booking, show_called_off=False)])
    return booking
