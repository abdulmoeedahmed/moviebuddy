"""Advance booking per cinema (migration 024).

A film that is still coming soon can be booked only at the cinemas that opened
advance booking for it. The admin opens or closes it here, cinema by cinema,
after the cinema starts selling (or tells us it has). Once the film is now
showing, these switches no longer matter: it's bookable everywhere it has shows."""

from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import BusinessRuleError, NotFoundError
from app.models.cinema import Cinema, Hall
from app.models.movie import AdvanceBooking, Movie
from app.models.show import Show
from app.schemas.advance_booking import AdvanceCinema, AdvanceFilm


def _coming_soon(db: Session, slug: str) -> Movie:
    movie = db.scalar(select(Movie).where(Movie.slug == slug))
    if movie is None:
        raise NotFoundError(f"Movie '{slug}' was not found.")
    if movie.status != "coming_soon":
        raise BusinessRuleError("Advance booking is only for films that are coming soon. This one is already showing (or archived).")
    return movie


def _cinema(db: Session, cinema_id: int) -> Cinema:
    cinema = db.get(Cinema, cinema_id)
    if cinema is None:
        raise NotFoundError(f"Cinema {cinema_id} was not found.")
    return cinema


def list_films(db: Session) -> list[AdvanceFilm]:
    films = db.scalars(
        select(Movie).where(Movie.status == "coming_soon").order_by(Movie.release_date, Movie.title)
    ).all()
    cinemas = db.scalars(select(Cinema).where(Cinema.is_active.is_(True)).order_by(Cinema.name)).all()
    shows = dict(
        ((m, c), n)
        for m, c, n in db.execute(
            select(Show.movie_id, Hall.cinema_id, func.count())
            .join(Hall, Hall.id == Show.hall_id)
            .join(Movie, Movie.id == Show.movie_id)
            .where(Movie.status == "coming_soon", Show.status == "scheduled",
                   Show.starts_at > datetime.now(timezone.utc))
            .group_by(Show.movie_id, Hall.cinema_id)
        ).all()
    )
    out = []
    for film in films:
        opened = {a.cinema_id: a.opened_at for a in film.advance_bookings}
        out.append(AdvanceFilm(
            slug=film.slug,
            title=film.title,
            release_date=film.release_date,
            poster_url=film.poster_url,
            has_runtime=film.duration_minutes is not None,
            cinemas=[
                AdvanceCinema(
                    cinema_id=c.id, name=c.name, area=c.area,
                    is_open=c.id in opened, opened_at=opened.get(c.id),
                    upcoming_shows=shows.get((film.id, c.id), 0),
                )
                for c in cinemas
            ],
        ))
    return out


def open_advance(db: Session, slug: str, cinema_id: int) -> None:
    movie = _coming_soon(db, slug)
    _cinema(db, cinema_id)
    if not any(a.cinema_id == cinema_id for a in movie.advance_bookings):
        movie.advance_bookings.append(AdvanceBooking(cinema_id=cinema_id))
        db.commit()


def close_advance(db: Session, slug: str, cinema_id: int) -> None:
    movie = _coming_soon(db, slug)
    _cinema(db, cinema_id)
    movie.advance_bookings[:] = [a for a in movie.advance_bookings if a.cinema_id != cinema_id]
    db.commit()
