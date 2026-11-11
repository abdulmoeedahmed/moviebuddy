"""Response schemas for the admin dashboard."""

from datetime import date
from decimal import Decimal

from pydantic import BaseModel, field_serializer


class Money(BaseModel):
    @field_serializer("*", check_fields=False)
    def _money(self, v):
        return float(v) if isinstance(v, Decimal) else v


class DailyRevenue(Money):
    date: date
    revenue: Decimal
    tickets: int


class TopMovie(Money):
    slug: str
    title: str
    tickets: int
    revenue: Decimal


class StatsOut(Money):
    movies_now_showing: int
    movies_coming_soon: int
    cinemas: int
    halls: int
    upcoming_shows: int
    bookings_confirmed: int
    bookings_pending: int
    payments_to_check: int = 0          # customers sent money; an admin must verify it
    bookings_cancelled: int
    bookings_refunded: int
    tickets_sold: int
    revenue_total: Decimal
    revenue_last_7_days: Decimal
    customers: int
    daily_revenue: list[DailyRevenue]
    top_movies: list[TopMovie]
