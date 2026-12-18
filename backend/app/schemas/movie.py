"""Request/response schemas for movies."""

import re
from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    HttpUrl,
    StringConstraints,
    field_serializer,
    field_validator,
    model_validator,
)

SLUG_PATTERN = r"^[a-z0-9]+(-[a-z0-9]+)*$"

Certificate = Literal["G", "PG", "PG-13", "R", "NC-17"]


class MovieStatus(str, Enum):
    coming_soon = "coming_soon"
    now_showing = "now_showing"
    archived = "archived"


Slug = Annotated[str, StringConstraints(pattern=SLUG_PATTERN, max_length=120)]
ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)]
Rating = Annotated[Decimal, Field(ge=0, le=10, max_digits=3, decimal_places=1)]


def slugify(text: str) -> str:
    """'Dune: Part Two' -> 'dune-part-two'"""
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug[:120].rstrip("-")


def _clean_list(values: list[str]) -> list[str]:
    """Strip, drop blanks and remove duplicates (case-insensitive) while keeping order."""
    seen, out = set(), []
    for v in values:
        key = v.strip().lower()
        if key and key not in seen:
            seen.add(key)
            out.append(v.strip())
    return out


class _MovieFields(BaseModel):
    """Validation rules shared by create and update."""

    @field_validator("genres", "cast_members", mode="after", check_fields=False)
    @classmethod
    def clean_lists(cls, v: list[str] | None) -> list[str] | None:
        return None if v is None else _clean_list(v)

    @field_validator("poster_url", "trailer_url", mode="after", check_fields=False)
    @classmethod
    def url_to_str(cls, v: HttpUrl | None) -> str | None:
        return None if v is None else str(v)


class MovieCreate(_MovieFields):
    slug: Slug | None = Field(default=None, description="Generated from the title when omitted")
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
    tagline: Annotated[str, StringConstraints(strip_whitespace=True, max_length=255)] | None = None
    synopsis: Annotated[str, StringConstraints(strip_whitespace=True, max_length=5000)] | None = None
    duration_minutes: int | None = Field(
        default=None, ge=1, le=600, description="Leave empty only for coming-soon films whose runtime isn't announced"
    )
    certificate: Certificate
    language: ShortText = "English"
    genres: list[ShortText] = Field(default_factory=list, max_length=10)
    director: Annotated[str, StringConstraints(strip_whitespace=True, max_length=150)] | None = None
    cast_members: list[ShortText] = Field(default_factory=list, max_length=30)
    rating: Rating | None = None
    release_date: date
    status: MovieStatus = MovieStatus.coming_soon
    poster_url: HttpUrl | None = None
    trailer_url: HttpUrl | None = None

    @model_validator(mode="after")
    def fill_slug_and_check_rating(self):
        if self.slug is None:
            self.slug = slugify(self.title)
            if not self.slug:
                raise ValueError("Cannot build a slug from this title; please provide one")
        if self.status == MovieStatus.coming_soon and self.rating is not None:
            raise ValueError("A movie that is coming soon cannot have a rating yet")
        if self.status != MovieStatus.coming_soon and self.duration_minutes is None:
            raise ValueError("A released movie needs its runtime (duration_minutes)")
        return self


class MovieUpdate(_MovieFields):
    """Partial update: only the fields sent are changed. `null` clears optional fields."""

    slug: Slug | None = None
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)] | None = None
    tagline: Annotated[str, StringConstraints(strip_whitespace=True, max_length=255)] | None = None
    synopsis: Annotated[str, StringConstraints(strip_whitespace=True, max_length=5000)] | None = None
    duration_minutes: int | None = Field(default=None, ge=1, le=600)
    certificate: Certificate | None = None
    language: ShortText | None = None
    genres: list[ShortText] | None = Field(default=None, max_length=10)
    director: Annotated[str, StringConstraints(strip_whitespace=True, max_length=150)] | None = None
    cast_members: list[ShortText] | None = Field(default=None, max_length=30)
    rating: Rating | None = None
    release_date: date | None = None
    status: MovieStatus | None = None
    poster_url: HttpUrl | None = None
    trailer_url: HttpUrl | None = None

    @model_validator(mode="after")
    def reject_nulls_for_required(self):
        required = {
            "slug", "title", "certificate", "language",
            "genres", "cast_members", "release_date", "status",
        }
        nulled = sorted(f for f in self.model_fields_set & required if getattr(self, f) is None)
        if nulled:
            raise ValueError(f"These fields cannot be null: {', '.join(nulled)}")
        if not self.model_fields_set:
            raise ValueError("Provide at least one field to update")
        return self


class MovieOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    slug: str
    title: str
    tagline: str | None
    synopsis: str | None
    duration_minutes: int | None
    certificate: str
    language: str
    genres: list[str]
    director: str | None
    cast_members: list[str]
    rating: Decimal | None
    release_date: date
    status: MovieStatus
    poster_url: str | None
    trailer_url: str | None
    # coming soon only: cinemas where it can already be booked (advance booking)
    advance_cinemas: list[str] = []
    created_at: datetime
    updated_at: datetime

    @field_serializer("rating")
    def rating_as_float(self, v: Decimal | None) -> float | None:
        return None if v is None else float(v)


class MovieAlertIn(BaseModel):
    """'Notify me': signed-in customers can leave the e-mail out (their account's is used)."""

    email: EmailStr | None = None

    @field_validator("email", mode="before")
    @classmethod
    def clean_email(cls, v):
        return (v.strip().lower() or None) if isinstance(v, str) else v


class MovieAlertOut(BaseModel):
    email: str
    already: bool = Field(description="This e-mail had already asked about this film")
