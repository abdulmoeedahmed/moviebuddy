"""Admin-only endpoints for the dashboard."""

from typing import Annotated

from fastapi import APIRouter, Path, Query, Response, status

from app.api.deps import AdminUser, DbSession
from app.schemas.admin import StatsOut
from app.schemas.advance_booking import AdvanceFilm
from app.schemas.movie import SLUG_PATTERN
from app.schemas.common import ErrorResponse
from app.services import admin_service, advance_booking_service

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get(
    "/stats",
    response_model=StatsOut,
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}},
    summary="Dashboard numbers: catalogue, bookings, revenue, daily revenue, top movies",
)
def stats(db: DbSession, _: AdminUser, days: Annotated[int, Query(ge=1, le=90)] = 7):
    return admin_service.get_stats(db, days=days)


# ------------------------------------------------------------ advance booking --
_ERRS = {401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse},
         422: {"model": ErrorResponse}}
Slug = Annotated[str, Path(pattern=SLUG_PATTERN, max_length=120)]
CinemaId = Annotated[int, Path(ge=1)]


@router.get(
    "/advance-booking",
    response_model=list[AdvanceFilm],
    responses=_ERRS,
    summary="Coming-soon films and, per cinema, whether advance booking is open",
)
def advance_booking(db: DbSession, _: AdminUser):
    return advance_booking_service.list_films(db)


@router.put(
    "/advance-booking/{slug}/{cinema_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=_ERRS,
    summary="Open advance booking for a coming-soon film at one cinema",
)
def open_advance_booking(slug: Slug, cinema_id: CinemaId, db: DbSession, _: AdminUser):
    advance_booking_service.open_advance(db, slug, cinema_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete(
    "/advance-booking/{slug}/{cinema_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=_ERRS,
    summary="Close advance booking for a coming-soon film at one cinema",
)
def close_advance_booking(slug: Slug, cinema_id: CinemaId, db: DbSession, _: AdminUser):
    advance_booking_service.close_advance(db, slug, cinema_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
