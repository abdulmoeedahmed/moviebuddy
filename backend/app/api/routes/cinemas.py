"""Cinema and hall endpoints. Reading is public; changes need an admin token."""

from typing import Annotated

from fastapi import APIRouter, Path, Query, Response, status

from app.api.deps import AdminUser, DbSession, OptionalUser
from app.core.exceptions import PermissionDeniedError
from app.schemas.cinema import (
    CinemaCreate,
    CinemaOut,
    CinemaUpdate,
    HallCreate,
    HallOut,
    HallUpdate,
    SeatBlockIn,
    SeatBlockOut,
    SeatOut,
    SeatUpdate,
)
from app.schemas.common import ErrorResponse
from app.services import cinema_service

router = APIRouter(tags=["Cinemas & halls"])

Id = Annotated[int, Path(ge=1)]
_ADMIN = {401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}}
_404 = {404: {"model": ErrorResponse}}
_409 = {409: {"model": ErrorResponse}}


# ------------------------------------------------------------------ cinemas --
@router.get("/cinemas", response_model=list[CinemaOut], summary="List active cinemas (admins: include_inactive)")
def list_cinemas(
    db: DbSession,
    user: OptionalUser,
    city: Annotated[str | None, Query(max_length=100, examples=["Karachi"])] = None,
    area: Annotated[str | None, Query(max_length=100, examples=["Clifton"])] = None,
    include_inactive: bool = False,
):
    if include_inactive and not (user and user.is_admin):
        raise PermissionDeniedError("Only administrators can list closed cinemas.")
    return cinema_service.list_cinemas(db, city=city, area=area, include_inactive=include_inactive)


@router.get("/cinemas/cities", response_model=list[str], summary="Cities that have a cinema")
def list_cities(db: DbSession):
    return cinema_service.list_cities(db)


@router.get("/cinemas/areas", response_model=list[str], summary="Areas (neighbourhoods) that have a cinema")
def list_areas(db: DbSession, city: Annotated[str | None, Query(max_length=100)] = None):
    return cinema_service.list_areas(db, city=city)


@router.get("/cinemas/{cinema_id}", response_model=CinemaOut, responses=_404, summary="One cinema with its halls")
def get_cinema(cinema_id: Id, db: DbSession):
    return cinema_service.get_cinema(db, cinema_id)


@router.post(
    "/cinemas",
    response_model=CinemaOut,
    status_code=status.HTTP_201_CREATED,
    responses={**_ADMIN, **_409},
    summary="Add a cinema (admin)",
)
def create_cinema(data: CinemaCreate, db: DbSession, _: AdminUser):
    return cinema_service.create_cinema(db, data)


@router.patch(
    "/cinemas/{cinema_id}",
    response_model=CinemaOut,
    responses={**_ADMIN, **_404, **_409},
    summary="Update a cinema (admin)",
)
def update_cinema(cinema_id: Id, data: CinemaUpdate, db: DbSession, _: AdminUser):
    return cinema_service.update_cinema(db, cinema_id, data)


@router.delete(
    "/cinemas/{cinema_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={**_ADMIN, **_404, **_409},
    summary="Delete a cinema and its halls (admin); 409 if any hall has shows",
)
def delete_cinema(cinema_id: Id, db: DbSession, _: AdminUser):
    cinema_service.delete_cinema(db, cinema_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# -------------------------------------------------------------------- halls --
@router.post(
    "/cinemas/{cinema_id}/halls",
    response_model=HallOut,
    status_code=status.HTTP_201_CREATED,
    responses={**_ADMIN, **_404, **_409},
    summary="Add a hall and generate its seats (admin)",
)
def create_hall(cinema_id: Id, data: HallCreate, db: DbSession, _: AdminUser):
    return cinema_service.create_hall(db, cinema_id, data)


@router.get("/halls/{hall_id}", response_model=HallOut, responses=_404, summary="One hall with its seat layout")
def get_hall(hall_id: Id, db: DbSession):
    return cinema_service.get_hall(db, hall_id)


@router.patch(
    "/halls/{hall_id}",
    response_model=HallOut,
    responses={**_ADMIN, **_404, **_409},
    summary="Rename, retype or (de)activate a hall (admin)",
)
def update_hall(hall_id: Id, data: HallUpdate, db: DbSession, _: AdminUser):
    return cinema_service.update_hall(db, hall_id, data)


@router.delete(
    "/halls/{hall_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={**_ADMIN, **_404, **_409},
    summary="Delete a hall (admin); 409 if it has shows",
)
def delete_hall(hall_id: Id, db: DbSession, _: AdminUser):
    cinema_service.delete_hall(db, hall_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.patch(
    "/halls/{hall_id}/seats/{seat_id}",
    response_model=SeatOut,
    responses={**_ADMIN, **_404},
    summary="Change a seat's type or take it out of service (admin)",
)
def update_seat(hall_id: Id, seat_id: Id, data: SeatUpdate, db: DbSession, _: AdminUser):
    return cinema_service.update_seat(db, hall_id, seat_id, data)


@router.get(
    "/halls/{hall_id}/seat-block",
    response_model=SeatBlockOut,
    responses={**_ADMIN, **_404},
    summary="Rows the cinema sets aside for MovieBuddy in this hall (admin)",
)
def get_seat_block(hall_id: Id, db: DbSession, _: AdminUser):
    return cinema_service.get_seat_block(db, hall_id)


@router.put(
    "/halls/{hall_id}/seat-block",
    response_model=SeatBlockOut,
    responses={**_ADMIN, **_404, **_409},
    summary="Set the hall's seat block: only these rows are sold online (admin); no rows = whole hall",
)
def set_seat_block(hall_id: Id, data: SeatBlockIn, db: DbSession, _: AdminUser):
    return cinema_service.set_seat_block(db, hall_id, data)
