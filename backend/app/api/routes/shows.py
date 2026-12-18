"""Show endpoints. Browsing and seat maps are public; scheduling needs an admin token."""

from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Path, Query, Response, status

from app.api.deps import AdminUser, DbSession, OptionalUser
from app.schemas.common import ErrorResponse, Page
from app.schemas.movie import SLUG_PATTERN
from app.schemas.cinema import SeatType
from app.schemas.show import BestSeatsOut, SeatMapOut, ShowCreate, ShowOut, ShowUpdate
from app.services import show_service

router = APIRouter(prefix="/shows", tags=["Shows"])

Id = Annotated[int, Path(ge=1)]
_ADMIN = {401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}}
_404 = {404: {"model": ErrorResponse}}
_409 = {409: {"model": ErrorResponse}}


@router.get("", response_model=Page[ShowOut], summary="Upcoming showtimes")
def list_shows(
    db: DbSession,
    user: OptionalUser,
    movie: Annotated[str | None, Query(pattern=SLUG_PATTERN, max_length=120, description="Movie slug")] = None,
    cinema_id: Annotated[int | None, Query(ge=1)] = None,
    city: Annotated[str | None, Query(max_length=100)] = None,
    area: Annotated[str | None, Query(max_length=100, description="Neighbourhood, e.g. Clifton")] = None,
    on_date: Annotated[date | None, Query(alias="date", description="Local date, YYYY-MM-DD")] = None,
    status_: Annotated[
        Literal["scheduled", "cancelled", "completed", "all"], Query(alias="status")
    ] = "scheduled",
    include_past: bool = False,
    all_cinemas: Annotated[
        bool, Query(description="Admins: also coming-soon shows at cinemas that haven't opened advance booking")
    ] = False,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 50,
) -> Page[ShowOut]:
    items, total, pages = show_service.list_shows(
        db,
        movie_slug=movie,
        cinema_id=cinema_id,
        city=city,
        area=area,
        on_date=on_date,
        status=status_,
        include_past=include_past,
        newest_first=include_past,
        customer_view=not (all_cinemas and user is not None and user.role == "admin"),
        page=page,
        page_size=page_size,
    )
    return Page[ShowOut](items=items, total=total, page=page, page_size=page_size, pages=pages)


@router.get("/{show_id}", response_model=ShowOut, responses=_404, summary="One show")
def get_show(show_id: Id, db: DbSession):
    return show_service.show_out(db, show_service.get_show(db, show_id))


@router.get(
    "/{show_id}/seats",
    response_model=SeatMapOut,
    responses=_404,
    summary="Seat map: every seat with price and status (available / taken / unavailable)",
)
def seat_map(show_id: Id, db: DbSession):
    return show_service.seat_map(db, show_id)


@router.get(
    "/{show_id}/seats/best",
    response_model=BestSeatsOut,
    responses=_404,
    summary="Suggest the best N side-by-side free seats (up to 3 options, best first)",
)
def best_seats(
    show_id: Id,
    db: DbSession,
    count: Annotated[int, Query(ge=1, le=10)] = 2,
    accessible: Annotated[bool, Query(description="Include wheelchair spaces")] = False,
    seat_type: Annotated[SeatType | None, Query(description="Only this seat type")] = None,
):
    return show_service.best_seats(db, show_id, count, accessible=accessible, seat_type=seat_type)


@router.post(
    "",
    response_model=ShowOut,
    status_code=status.HTTP_201_CREATED,
    responses={**_ADMIN, **_409, 422: {"model": ErrorResponse}},
    summary="Schedule a show (admin). End time = start + runtime + cleaning time",
)
def create_show(data: ShowCreate, db: DbSession, _: AdminUser):
    return show_service.create_show(db, data)


@router.patch(
    "/{show_id}",
    response_model=ShowOut,
    responses={**_ADMIN, **_404, **_409},
    summary="Change start time (only without bookings) or price (admin)",
)
def update_show(show_id: Id, data: ShowUpdate, db: DbSession, _: AdminUser):
    return show_service.update_show(db, show_id, data)


@router.post(
    "/{show_id}/cancel",
    response_model=ShowOut,
    responses={**_ADMIN, **_404, **_409},
    summary="Cancel a show (admin): holds are released, confirmed tickets refunded",
)
def cancel_show(show_id: Id, db: DbSession, _: AdminUser):
    return show_service.cancel_show(db, show_id)


@router.delete(
    "/{show_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={**_ADMIN, **_404, **_409},
    summary="Delete a show with no bookings (admin)",
)
def delete_show(show_id: Id, db: DbSession, _: AdminUser):
    show_service.delete_show(db, show_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
