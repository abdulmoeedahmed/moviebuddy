"""Advance booking per cinema (migration 024): admin views."""

from datetime import date, datetime

from pydantic import BaseModel


class AdvanceCinema(BaseModel):
    cinema_id: int
    name: str
    area: str
    is_open: bool                    # advance booking opened at this cinema
    opened_at: datetime | None
    upcoming_shows: int              # scheduled shows of this film there (shown to customers once open)


class AdvanceFilm(BaseModel):
    slug: str
    title: str
    release_date: date
    poster_url: str | None
    has_runtime: bool                # shows can only be scheduled once the runtime is known
    cinemas: list[AdvanceCinema]
