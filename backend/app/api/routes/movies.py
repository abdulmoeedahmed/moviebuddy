"""Movie endpoints. Reading is public; creating/updating/deleting needs an admin token."""

from typing import Annotated

from fastapi import APIRouter, Path, Query, Request, Response, status
from pydantic import BaseModel

from app.api.deps import AdminUser, DbSession, OptionalUser
from app.core import rate_limit
from app.core.config import get_settings
from app.schemas.common import ErrorResponse, Page
from app.schemas.movie import SLUG_PATTERN, MovieAlertIn, MovieAlertOut, MovieCreate, MovieOut, MovieStatus, MovieUpdate
from app.services import movie_service
from app.services.movie_service import MovieSort

router = APIRouter(prefix="/movies", tags=["Movies"])

SlugPath = Annotated[str, Path(pattern=SLUG_PATTERN, max_length=120, examples=["dune-part-two"])]

_ADMIN_ERRORS = {
    401: {"model": ErrorResponse, "description": "Missing or invalid token"},
    403: {"model": ErrorResponse, "description": "Not an administrator"},
}


@router.get("", response_model=Page[MovieOut], summary="List and search movies")
def list_movies(
    db: DbSession,
    status_: Annotated[
        MovieStatus | None, Query(alias="status", description="Default: everything except archived")
    ] = None,
    genre: Annotated[str | None, Query(max_length=60, examples=["Animation"])] = None,
    q: Annotated[
        str | None, Query(max_length=100, description="Search title, director, cast and genres")
    ] = None,
    sort: MovieSort = MovieSort.rating,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> Page[MovieOut]:
    items, total, pages = movie_service.list_movies(
        db, status=status_, genre=genre, q=q, sort=sort, page=page, page_size=page_size
    )
    return Page[MovieOut](
        items=[MovieOut.model_validate(m) for m in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
    )


class TitleSuggestion(BaseModel):
    slug: str
    title: str


@router.get(
    "/suggest",
    response_model=list[TitleSuggestion],
    summary="Autocomplete movie titles (binary search on a sorted title index)",
)
def suggest(
    db: DbSession,
    q: Annotated[str, Query(min_length=1, max_length=100, examples=["dun"])],
    limit: Annotated[int, Query(ge=1, le=20)] = 8,
):
    return [TitleSuggestion(slug=m.slug, title=m.title) for m in movie_service.suggest_titles(db, q, limit)]


@router.get("/genres", response_model=list[str], summary="All genres in use")
def list_genres(db: DbSession) -> list[str]:
    return movie_service.list_genres(db)


@router.get(
    "/{slug}",
    response_model=MovieOut,
    summary="One movie by slug",
    responses={404: {"model": ErrorResponse}},
)
def get_movie(slug: SlugPath, db: DbSession) -> MovieOut:
    return MovieOut.model_validate(movie_service.get_movie(db, slug))


@router.post(
    "",
    response_model=MovieOut,
    status_code=status.HTTP_201_CREATED,
    summary="Add a movie (admin)",
    responses={**_ADMIN_ERRORS, 409: {"model": ErrorResponse, "description": "Slug already used"}},
)
def create_movie(data: MovieCreate, db: DbSession, _: AdminUser, response: Response) -> MovieOut:
    movie = movie_service.create_movie(db, data)
    response.headers["Location"] = f"{get_settings().api_prefix}{router.prefix}/{movie.slug}"
    return MovieOut.model_validate(movie)


@router.patch(
    "/{slug}",
    response_model=MovieOut,
    summary="Update some fields of a movie (admin)",
    responses={**_ADMIN_ERRORS, 404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
)
def update_movie(slug: SlugPath, data: MovieUpdate, db: DbSession, _: AdminUser) -> MovieOut:
    return MovieOut.model_validate(movie_service.update_movie(db, slug, data))


@router.delete(
    "/{slug}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a movie (admin)",
    responses={
        **_ADMIN_ERRORS,
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse, "description": "Movie has shows - archive it instead"},
    },
)
def delete_movie(slug: SlugPath, db: DbSession, _: AdminUser) -> Response:
    movie_service.delete_movie(db, slug)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{slug}/notify",
    response_model=MovieAlertOut,
    status_code=status.HTTP_201_CREATED,
    responses={404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}, 429: {"model": ErrorResponse}},
    summary="Notify me: e-mail this address once the film can be booked",
)
def notify_me(slug: SlugPath, data: MovieAlertIn, request: Request, db: DbSession, user: OptionalUser) -> MovieAlertOut:
    rate_limit.check_alert_allowed(request)
    return movie_service.add_alert(db, slug, data.email, user)
