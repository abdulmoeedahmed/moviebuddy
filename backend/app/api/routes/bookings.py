"""Booking endpoints. Every route needs a logged-in user."""

from typing import Annotated, Literal

from fastapi import APIRouter, Path, Query, Response, status

from app.api.deps import AdminUser, CurrentUser, DbSession
from app.core.config import get_settings
from app.schemas.booking import (
    BOOKING_REF_PATTERN,
    BookingCreate,
    BookingOut,
    BookingStatus,
    PaymentApprove,
    PaymentReject,
    GroupPaymentSubmit,
    PaymentSubmit,
)
from app.schemas.common import ErrorResponse, Page
from app.services import booking_service
from app.services.booking_holds import expire_stale_holds

router = APIRouter(prefix="/bookings", tags=["Bookings"])

Ref = Annotated[str, Path(pattern=BOOKING_REF_PATTERN, examples=["MB7K2Q9X"])]
_AUTH = {401: {"model": ErrorResponse}}
_404 = {404: {"model": ErrorResponse}}
_409 = {409: {"model": ErrorResponse}}


@router.post(
    "",
    response_model=BookingOut,
    status_code=status.HTTP_201_CREATED,
    responses={**_AUTH, **_409, 422: {"model": ErrorResponse}},
    summary="Hold seats for a show (creates a pending booking)",
)
def create_booking(data: BookingCreate, db: DbSession, user: CurrentUser, response: Response):
    """Seats are held for a few minutes (see `expires_at`). Call `/payment` before then."""
    booking = booking_service.create_booking(db, user, data)
    response.headers["Location"] = f"{get_settings().api_prefix}/bookings/{booking.booking_ref}"
    return booking_service.booking_out(db, booking)


@router.get("", response_model=Page[BookingOut], responses=_AUTH, summary="My bookings (admins: all_users=true)")
def list_bookings(
    db: DbSession,
    user: CurrentUser,
    status_: Annotated[BookingStatus | None, Query(alias="status")] = None,
    payment: Annotated[
        Literal["submitted", "unpaid"] | None,
        Query(description="submitted = waiting for an admin to check; unpaid = seats held, not paid yet"),
    ] = None,
    group: Annotated[
        str | None,
        Query(pattern=BOOKING_REF_PATTERN, description="Bookings paid together (their payment_group)"),
    ] = None,
    all_users: bool = False,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> Page[BookingOut]:
    expire_stale_holds(db)  # so lists never show a hold that has already run out as 'pending'
    items, total, pages = booking_service.list_bookings(
        db, user, status=status_, payment=payment, group=group, all_users=all_users, page=page, page_size=page_size
    )
    return Page[BookingOut](items=items, total=total, page=page, page_size=page_size, pages=pages)


@router.get("/{ref}", response_model=BookingOut, responses={**_AUTH, **_404}, summary="One booking (e-ticket)")
def get_booking(ref: Ref, db: DbSession, user: CurrentUser):
    expire_stale_holds(db)
    return booking_service.booking_out(db, booking_service.get_booking(db, ref, user))


@router.post(
    "/payment",
    response_model=list[BookingOut],
    responses={**_AUTH, **_404, **_409, 422: {"model": ErrorResponse}},
    summary="Pay for several bookings with one wallet transfer",
)
def submit_group_payment(data: GroupPaymentSubmit, db: DbSession, user: CurrentUser):
    """The customer sent the combined total of these bookings in one transfer and
    reports its transaction ID once. An admin approves (or rejects) them together."""
    bookings = booking_service.submit_payments(db, data.booking_refs, user, data)
    return [booking_service.booking_out(db, b) for b in bookings]


@router.post(
    "/{ref}/payment",
    response_model=BookingOut,
    responses={**_AUTH, **_404, **_409, 422: {"model": ErrorResponse}},
    summary="Report a wallet payment (transaction ID); an admin then checks it",
)
def submit_payment(ref: Ref, data: PaymentSubmit, db: DbSession, user: CurrentUser):
    """The customer has sent the total from their wallet app to MovieBuddy's account
    (see `GET /payment-accounts`). Seats stay held until the show while an admin checks."""
    booking = booking_service.submit_payment(db, ref, user, data)
    return booking_service.booking_out(db, booking)


@router.post(
    "/{ref}/approve",
    response_model=BookingOut,
    responses={**_AUTH, **_404, **_409},
    summary="Admin: the payment arrived and the seats are reserved with the cinema -> confirmed",
)
def approve_payment(ref: Ref, data: PaymentApprove, db: DbSession, admin: AdminUser):
    """Before approving, the admin reserves these exact seats with the cinema (like a phone booking),
    so a seat sold at the cinema's own counter is caught before a ticket is issued."""
    return booking_service.booking_out(db, booking_service.approve_payment(db, ref, admin))


@router.post(
    "/{ref}/reject",
    response_model=BookingOut,
    responses={**_AUTH, **_404, **_409},
    summary="Admin: no matching payment, or a seat was sold at the cinema -> cancelled, seats released",
)
def reject_payment(ref: Ref, data: PaymentReject, db: DbSession, admin: AdminUser):
    booking = booking_service.reject_payment(
        db, ref, admin, data.reason, sold_seat_ids=data.sold_seat_ids if data.seats_sold_at_cinema else None
    )
    return booking_service.booking_out(db, booking)


@router.post(
    "/{ref}/cancel",
    response_model=BookingOut,
    responses={**_AUTH, **_404, **_409},
    summary="Cancel a booking: pending -> cancelled, confirmed -> refunded",
)
def cancel_booking(ref: Ref, db: DbSession, user: CurrentUser):
    booking = booking_service.cancel_booking(db, ref, user)
    return booking_service.booking_out(db, booking)
