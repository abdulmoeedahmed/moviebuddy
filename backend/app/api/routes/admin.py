"""Admin-only endpoints for the dashboard."""

from typing import Annotated

from fastapi import APIRouter, Path, Query, Response, status

from app.api.deps import AdminUser, DbSession
from app.schemas.admin import StatsOut
from app.schemas.advance_booking import AdvanceFilm
from app.schemas.listing import CreateFromTitle, IgnoreTitle, LinkTitle, ListingsOverview
from app.schemas.movie import SLUG_PATTERN
from app.schemas.common import ErrorResponse
from app.services import admin_service, advance_booking_service, listings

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


# ------------------------------------------------------------ cinema listings --
@router.get("/listings", response_model=ListingsOverview, summary="Cinema listings: last checks and unknown titles")
def listings_overview(db: DbSession, _: AdminUser):
    return listings.overview(db)


@router.post("/listings/run", status_code=status.HTTP_202_ACCEPTED, summary="Check the cinemas' websites now")
def listings_run(_: AdminUser):
    return {"started": listings.start("admin")}


@router.post("/listings/titles/link", status_code=status.HTTP_204_NO_CONTENT, summary="A cinema's title is one of our films")
def listings_link(data: LinkTitle, db: DbSession, _: AdminUser):
    listings.link_title(db, data.title_key, data.movie_slug)
    listings.start("admin")      # add its shows straight away
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/listings/titles/ignore", status_code=status.HTTP_204_NO_CONTENT, summary="Don't ask about this title again")
def listings_ignore(data: IgnoreTitle, db: DbSession, _: AdminUser):
    listings.ignore_title(db, data.title_key)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/listings/titles/create", status_code=status.HTTP_201_CREATED, summary="Add a cinema's film to MovieBuddy")
def listings_create(data: CreateFromTitle, db: DbSession, _: AdminUser):
    movie = listings.create_from_title(db, data.title_key, data.title, data.certificate)
    listings.start("admin")
    return {"slug": movie.slug}
