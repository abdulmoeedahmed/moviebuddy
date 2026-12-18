"""Request/response schemas for shows and seat maps."""

from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_serializer, model_validator

from app.schemas.cinema import CinemaBrief, HallType, SeatType
from app.schemas.movie import Slug

Price = Annotated[Decimal, Field(ge=0, le=100000, max_digits=8, decimal_places=2)]
ShowStatus = Literal["scheduled", "cancelled", "completed"]


class ShowCreate(BaseModel):
    movie_slug: Slug = Field(examples=["dune-part-two"])
    hall_id: int = Field(ge=1)
    starts_at: AwareDatetime = Field(
        description="Must include a time zone, e.g. 2026-11-20T19:30:00+05:00",
        examples=["2026-11-20T19:30:00+05:00"],
    )
    base_price: Price = Field(description="Price of a standard seat", examples=[1000])


class ShowUpdate(BaseModel):
    starts_at: AwareDatetime | None = None
    base_price: Price | None = None

    @model_validator(mode="after")
    def check(self):
        if not self.model_fields_set:
            raise ValueError("Provide at least one field to update")
        nulled = sorted(f for f in self.model_fields_set if getattr(self, f) is None)
        if nulled:
            raise ValueError(f"These fields cannot be null: {', '.join(nulled)}")
        return self


class MovieBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    slug: str
    title: str
    duration_minutes: int | None
    certificate: str
    genres: list[str]
    poster_url: str | None
    status: str = Field(description="coming_soon while it's booked in advance, then now_showing")


class HallBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    hall_type: HallType


class ShowOut(BaseModel):
    id: int
    starts_at: datetime
    ends_at: datetime
    base_price: Decimal
    status: ShowStatus
    movie: MovieBrief
    cinema: CinemaBrief
    hall: HallBrief
    capacity: int
    seats_left: int

    @field_serializer("base_price")
    def money(self, v: Decimal) -> float:
        return float(v)


class SeatMapSeat(BaseModel):
    id: int
    label: str
    seat_number: int
    col: int = Field(description="Grid column on the seat map; aisles are empty columns")
    seat_type: SeatType
    price: Decimal
    status: Literal["available", "taken", "unavailable"]

    @field_serializer("price")
    def money(self, v: Decimal) -> float:
        return float(v)


class SeatMapRow(BaseModel):
    row_label: str
    seats: list[SeatMapSeat]


class SeatMapOut(BaseModel):
    show: ShowOut
    col_count: int = Field(description="Width of the seat map grid, aisles included")
    rows: list[SeatMapRow]


class SeatOption(BaseModel):
    seats: list[SeatMapSeat]
    total: Decimal
    score: float = Field(description="Lower is better: distance from the ideal row and the centre")

    @field_serializer("total")
    def money(self, v: Decimal) -> float:
        return float(v)


class BestSeatsOut(BaseModel):
    show_id: int
    count: int
    options: list[SeatOption] = Field(description="Best first; empty if no run of that many free seats exists")
