"""Aggregate numbers for the admin dashboard.

Revenue and tickets count confirmed bookings only, dated by when they were
confirmed (in the cinema time zone).
"""

from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.booking import Booking, BookingSeat
from app.models.cinema import Cinema, Hall
from app.models.movie import Movie
from app.models.show import Show
from app.models.user import User
from app.schemas.admin import DailyRevenue, StatsOut, TopMovie
from app.services.booking_holds import expire_stale_holds


def get_stats(db: Session, days: int = 7) -> StatsOut:
    expire_stale_holds(db)
    now = datetime.now(timezone.utc)
    tz = get_settings().timezone

    def count(stmt) -> int:
        return db.scalar(stmt) or 0

    movie_counts = dict(db.execute(select(Movie.status, func.count()).group_by(Movie.status)).all())
    booking_counts = dict(db.execute(select(Booking.status, func.count()).group_by(Booking.status)).all())

    confirmed = Booking.status == "confirmed"
    tickets_sold = count(
        select(func.count()).select_from(BookingSeat).join(Booking, Booking.id == BookingSeat.booking_id).where(confirmed)
    )
    revenue_total = db.scalar(select(func.coalesce(func.sum(Booking.total_amount), 0)).where(confirmed))

    seats_per_booking = (
        select(BookingSeat.booking_id, func.count().label("n")).group_by(BookingSeat.booking_id).subquery()
    )

    # Daily revenue for the last `days` local days (including today), zero-filled.
    today = now.astimezone(ZoneInfo(tz)).date()
    first_day = today - timedelta(days=days - 1)
    local_day = func.date(func.timezone(tz, Booking.confirmed_at))
    rows = db.execute(
        select(local_day.label("day"), func.sum(Booking.total_amount), func.sum(seats_per_booking.c.n))
        .join(seats_per_booking, seats_per_booking.c.booking_id == Booking.id)
        .where(confirmed, local_day >= first_day)
        .group_by(local_day)
    ).all()
    by_day: dict[date, tuple[Decimal, int]] = {r[0]: (r[1] or Decimal(0), int(r[2] or 0)) for r in rows}
    daily = [
        DailyRevenue(date=d, revenue=by_day.get(d, (Decimal(0), 0))[0], tickets=by_day.get(d, (Decimal(0), 0))[1])
        for d in (first_day + timedelta(days=i) for i in range(days))
    ]

    top = db.execute(
        select(Movie.slug, Movie.title, func.sum(seats_per_booking.c.n), func.sum(Booking.total_amount))
        .select_from(Booking)
        .join(Show, Show.id == Booking.show_id)
        .join(Movie, Movie.id == Show.movie_id)
        .join(seats_per_booking, seats_per_booking.c.booking_id == Booking.id)
        .where(confirmed)
        .group_by(Movie.slug, Movie.title)
        .order_by(func.sum(Booking.total_amount).desc())
        .limit(5)
    ).all()

    return StatsOut(
        movies_now_showing=movie_counts.get("now_showing", 0),
        movies_coming_soon=movie_counts.get("coming_soon", 0),
        cinemas=count(select(func.count()).select_from(Cinema).where(Cinema.is_active.is_(True))),
        halls=count(select(func.count()).select_from(Hall).where(Hall.is_active.is_(True))),
        upcoming_shows=count(
            select(func.count()).select_from(Show).where(Show.status == "scheduled", Show.starts_at > now)
        ),
        bookings_confirmed=booking_counts.get("confirmed", 0),
        bookings_pending=booking_counts.get("pending", 0),
        payments_to_check=db.scalar(
            select(func.count()).where(Booking.status == "pending", Booking.payment_submitted_at.is_not(None))
        ) or 0,
        bookings_cancelled=booking_counts.get("cancelled", 0),
        bookings_refunded=booking_counts.get("refunded", 0),
        tickets_sold=tickets_sold,
        revenue_total=revenue_total,
        revenue_last_7_days=sum((d.revenue for d in daily[-7:]), Decimal(0)),
        customers=count(select(func.count()).select_from(User).where(User.role == "customer")),
        daily_revenue=daily,
        top_movies=[TopMovie(slug=s, title=t, tickets=int(n), revenue=r) for s, t, n, r in top],
    )
