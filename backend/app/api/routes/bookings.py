"""Booking endpoints. Every route needs a logged-in user."""

from typing import Annotated

from fastapi import APIRouter, Path, Query, Response, status

from app.api.deps import CurrentUser, DbSession
from app.core.config import get_settings
from app.schemas.booking import BOOKING_REF_PATTERN, BookingConfirm, BookingCreate, BookingOut, BookingStatus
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
    """Seats are held for a few minutes (see `expires_at`). Call `/confirm` before then."""
    booking = booking_service.create_booking(db, user, data)
    response.headers["Location"] = f"{get_settings().api_prefix}/bookings/{booking.booking_ref}"
    return booking_service.booking_out(db, booking)


@router.get("", response_model=Page[BookingOut], responses=_AUTH, summary="My bookings (admins: all_users=true)")
def list_bookings(
    db: DbSession,
    user: CurrentUser,
    status_: Annotated[BookingStatus | None, Query(alias="status")] = None,
    all_users: bool = False,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> Page[BookingOut]:
    expire_stale_holds(db)  # so lists never show a hold that has already run out as 'pending'
    items, total, pages = booking_service.list_bookings(
        db, user, status=status_, all_users=all_users, page=page, page_size=page_size
    )
    return Page[BookingOut](items=items, total=total, page=page, page_size=page_size, pages=pages)


@router.get("/{ref}", response_model=BookingOut, responses={**_AUTH, **_404}, summary="One booking (e-ticket)")
def get_booking(ref: Ref, db: DbSession, user: CurrentUser):
    expire_stale_holds(db)
    return booking_service.booking_out(db, booking_service.get_booking(db, ref, user))


@router.post(
    "/{ref}/confirm",
    response_model=BookingOut,
    responses={**_AUTH, **_404, **_409, 402: {"model": ErrorResponse}},
    summary="Pay for a pending booking (demo wallet gateway: no real money moves)",
)
def confirm_booking(ref: Ref, data: BookingConfirm, db: DbSession, user: CurrentUser):
    booking = booking_service.confirm_booking(db, ref, user, data.payment_method, data.wallet_number)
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
