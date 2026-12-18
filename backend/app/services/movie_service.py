"""Business logic for the movie catalogue."""

import math
import threading
from enum import Enum

from sqlalchemy import func, or_, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.domain.title_index import MovieTitleIndex, TitleMatch
from app.models.movie import Movie, MovieAlert
from app.schemas.movie import MovieAlertOut, MovieCreate, MovieStatus, MovieUpdate


class MovieSort(str, Enum):
    rating = "-rating"
    title = "title"
    release_date = "release_date"
    newest = "-release_date"


_ORDER_BY = {
    MovieSort.rating: (Movie.rating.desc().nulls_last(), Movie.title),
    MovieSort.title: (Movie.title,),
    MovieSort.release_date: (Movie.release_date, Movie.title),
    MovieSort.newest: (Movie.release_date.desc(), Movie.title),
}


def _escape_like(text: str) -> str:
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def list_movies(
    db: Session,
    *,
    status: MovieStatus | None = None,
    genre: str | None = None,
    q: str | None = None,
    sort: MovieSort = MovieSort.rating,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[Movie], int, int]:
    """Return (movies on this page, total matches, number of pages)."""
    stmt = select(Movie)

    if status is not None:
        stmt = stmt.where(Movie.status == status.value)
    else:
        stmt = stmt.where(Movie.status != MovieStatus.archived.value)  # hide archived by default

    if genre:
        stmt = stmt.where(Movie.genres.contains([genre]))  # uses the GIN index

    if q and q.strip():
        pattern = f"%{_escape_like(q.strip())}%"
        stmt = stmt.where(
            or_(
                Movie.title.ilike(pattern, escape="\\"),
                Movie.director.ilike(pattern, escape="\\"),
                func.array_to_string(Movie.cast_members, " ").ilike(pattern, escape="\\"),
                func.array_to_string(Movie.genres, " ").ilike(pattern, escape="\\"),
            )
        )

    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    items = db.scalars(
        stmt.order_by(*_ORDER_BY[sort]).offset((page - 1) * page_size).limit(page_size)
    ).all()
    pages = math.ceil(total / page_size) if total else 0
    return list(items), total, pages


_title_index: tuple[tuple, MovieTitleIndex] | None = None
_title_index_lock = threading.Lock()


def _get_title_index(db: Session) -> MovieTitleIndex:
    """Build the sorted title index once; rebuild only when the catalogue changes.

    The fingerprint (count, latest update) changes on any insert, update or
    delete, so the O(n log n) build happens rarely and each search is O(log n).
    """
    global _title_index
    visible = Movie.status != MovieStatus.archived.value
    fingerprint = tuple(db.execute(select(func.count(), func.max(Movie.updated_at)).where(visible)).one())
    with _title_index_lock:
        if _title_index is None or _title_index[0] != fingerprint:
            pairs = db.execute(select(Movie.slug, Movie.title).where(visible)).all()
            _title_index = (fingerprint, MovieTitleIndex([(s, t) for s, t in pairs]))
        return _title_index[1]


def suggest_titles(db: Session, query: str, limit: int = 8) -> list[TitleMatch]:
    return _get_title_index(db).search(query, limit)


def list_genres(db: Session) -> list[str]:
    stmt = (
        select(func.unnest(Movie.genres).label("genre"))
        .where(Movie.status != MovieStatus.archived.value)
        .distinct()
        .order_by("genre")
    )
    return list(db.scalars(stmt).all())


def get_movie(db: Session, slug: str) -> Movie:
    movie = db.scalar(select(Movie).where(Movie.slug == slug))
    if movie is None:
        raise NotFoundError(f"Movie '{slug}' was not found.")
    return movie


def _slug_taken(db: Session, slug: str, exclude_id: int | None = None) -> bool:
    stmt = select(Movie.id).where(Movie.slug == slug)
    if exclude_id is not None:
        stmt = stmt.where(Movie.id != exclude_id)
    return db.scalar(stmt) is not None


def _check_rating_rule(status: str, rating, duration=0) -> None:
    if status == MovieStatus.coming_soon.value and rating is not None:
        raise BusinessRuleError("A movie that is coming soon cannot have a rating yet.")
    if status != MovieStatus.coming_soon.value and duration is None:
        raise BusinessRuleError("Add the runtime (duration_minutes) before marking the movie as released.")


def create_movie(db: Session, data: MovieCreate) -> Movie:
    if _slug_taken(db, data.slug):
        raise ConflictError(f"A movie with slug '{data.slug}' already exists.")

    values = data.model_dump()
    values["status"] = data.status.value
    movie = Movie(**values)
    db.add(movie)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise ConflictError(f"A movie with slug '{data.slug}' already exists.")
    db.refresh(movie)
    return movie


def update_movie(db: Session, slug: str, data: MovieUpdate) -> Movie:
    movie = get_movie(db, slug)
    changes = data.model_dump(exclude_unset=True)

    if "slug" in changes and changes["slug"] != movie.slug and _slug_taken(db, changes["slug"], movie.id):
        raise ConflictError(f"A movie with slug '{changes['slug']}' already exists.")
    if isinstance(changes.get("status"), Enum):
        changes["status"] = changes["status"].value

    for field, value in changes.items():
        setattr(movie, field, value)

    _check_rating_rule(movie.status, movie.rating, movie.duration_minutes)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise ConflictError("The update conflicts with existing data.")
    db.refresh(movie)
    return movie


def delete_movie(db: Session, slug: str) -> None:
    movie = get_movie(db, slug)
    db.delete(movie)
    try:
        db.commit()
    except IntegrityError:
        # shows.movie_id is ON DELETE RESTRICT
        db.rollback()
        raise ConflictError(
            "This movie has shows scheduled or in its history, so it cannot be deleted. "
            "Set its status to 'archived' instead."
        )


def add_alert(db: Session, slug: str, email: str | None, user) -> MovieAlertOut:
    """'Notify me' on a coming-soon film. The e-mail goes out once, from
    app.services.automation, when the film can be booked somewhere."""
    movie = get_movie(db, slug)
    if movie.status != "coming_soon":
        raise BusinessRuleError("This film is already out: you can book it now.")
    email = email or (user.email.lower() if user else None)
    if not email:
        raise BusinessRuleError("Enter your e-mail so we can tell you.")
    stmt = (
        pg_insert(MovieAlert)
        .values(movie_id=movie.id, email=email, user_id=user.id if user else None)
        .on_conflict_do_nothing(constraint="uq_movie_alerts")
        .returning(MovieAlert.id)
    )
    created = db.scalar(stmt) is not None
    db.commit()
    return MovieAlertOut(email=email, already=not created)
