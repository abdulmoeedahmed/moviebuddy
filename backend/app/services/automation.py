"""Jobs that run by themselves every minute (started in app.main, next to the hold sweep).

  * release day: a coming-soon film moves to "now showing" on its release date (Karachi
    time), as long as its runtime is known (the database needs it for a released film)
  * show reminders: a confirmed booking gets a "your show is today" e-mail 3 hours before
    the show (not if it was only confirmed in those 3 hours: that e-mail just went out)
  * "Notify me": when a film can be booked somewhere (advance booking opened, or now
    showing with upcoming shows), everyone who asked is e-mailed once
  * cinema listings: once a day the cinemas' showtimes are read and our shows matched
    to them (app.services.listings, in its own thread)

Each job is safe to run again and again: it only touches what is still due.
"""

from __future__ import annotations

import logging
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models.booking import Booking
from app.models.cinema import Cinema, Hall
from app.models.movie import Movie, MovieAlert
from app.models.show import Show
from app.services import notifications
from app.services.show_service import open_for_booking

logger = logging.getLogger("moviebuddy.automation")

REMINDER_BEFORE = timedelta(hours=3)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def karachi_today(now: datetime | None = None) -> date:
    return (now or _now()).astimezone(notifications.KARACHI).date()


def release_due_films(db: Session, today: date | None = None) -> list[str]:
    """Coming-soon films whose release date has come -> now showing. Returns their titles."""
    today = today or karachi_today()
    titles = db.scalars(
        update(Movie)
        .where(Movie.status == "coming_soon", Movie.release_date <= today, Movie.duration_minutes.is_not(None))
        .values(status="now_showing")
        .returning(Movie.title)
    ).all()
    db.commit()
    return list(titles)


def send_show_reminders(db: Session, now: datetime | None = None) -> int:
    now = now or _now()
    due = db.scalars(
        select(Booking)
        .join(Show, Show.id == Booking.show_id)
        .where(
            Booking.status == "confirmed",
            Booking.reminder_sent_at.is_(None),
            Show.status == "scheduled",
            Show.starts_at > now,
            Show.starts_at <= now + REMINDER_BEFORE,
            Booking.confirmed_at <= Show.starts_at - REMINDER_BEFORE,
        )
        .with_for_update(of=Booking, skip_locked=True)
    ).all()
    if not due:
        return 0
    for booking in due:
        booking.reminder_sent_at = now
    messages = [notifications.show_reminder(b) for b in due]
    db.commit()
    notifications.send(messages)
    return len(due)


def send_movie_alerts(db: Session, now: datetime | None = None) -> int:
    now = now or _now()
    movie_ids = db.scalars(select(MovieAlert.movie_id).where(MovieAlert.sent_at.is_(None)).distinct()).all()
    sent = 0
    for movie_id in movie_ids:
        movie = db.get(Movie, movie_id)
        if movie is None or movie.status == "archived":
            continue
        cinemas = db.scalars(
            select(Cinema.name)
            .join(Hall, Hall.cinema_id == Cinema.id)
            .join(Show, Show.hall_id == Hall.id)
            .join(Movie, Movie.id == Show.movie_id)
            .where(Show.movie_id == movie_id, Show.status == "scheduled", Show.starts_at > now,
                   Cinema.is_active.is_(True), open_for_booking())
            .distinct()
            .order_by(Cinema.name)
        ).all()
        if not cinemas:
            continue     # nowhere to book it yet
        alerts = db.scalars(
            select(MovieAlert)
            .where(MovieAlert.movie_id == movie_id, MovieAlert.sent_at.is_(None))
            .with_for_update(of=MovieAlert, skip_locked=True)
        ).all()
        advance = movie.status == "coming_soon"
        messages = [notifications.booking_open(a.email, movie, list(cinemas), advance=advance) for a in alerts]
        for alert in alerts:
            alert.sent_at = now
        db.commit()
        notifications.send(messages)
        sent += len(alerts)
    return sent


def _daily_listings(db: Session) -> bool:
    from app.services import listings  # local import: listings imports a lot

    return listings.run_if_due(db)


def run_all(db: Session) -> None:
    """One round of every job. A failing job is logged and doesn't stop the others."""
    for job in (release_due_films, send_show_reminders, send_movie_alerts, _daily_listings):
        try:
            result = job(db)
            if result:
                logger.info("%s: %s", job.__name__, result)
        except Exception:  # noqa: BLE001
            db.rollback()
            logger.exception("Automatic job %s failed", job.__name__)
