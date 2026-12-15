"""Request/response schemas for cinemas, halls and seats."""

import re
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator, model_validator

from app.schemas.user import PHONE_RE

HallType = Literal["standard", "imax", "3d", "vip"]
SeatType = Literal["standard", "premium", "recliner", "gallery", "wheelchair"]

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
RowLabel = Annotated[str, StringConstraints(strip_whitespace=True, to_upper=True, pattern=r"^[A-Z]$")]
SEAT_LABEL_RE = re.compile(r"^([A-Z])(\d{1,2})$")


def _check_phone(v: str | None) -> str | None:
    if v is None or not v.strip():
        return None
    v = v.strip()
    if not PHONE_RE.match(v):
        raise ValueError("must be 7-20 digits, may start with + and contain spaces or dashes")
    return v


# ------------------------------------------------------------------ cinemas --
Place = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class CinemaCreate(BaseModel):
    name: Name = Field(examples=["Nueplex Cinemas DHA"])
    address: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)] = Field(
        examples=["The Place, Khayaban-e-Shaheen, Phase VIII, DHA"]
    )
    area: Place = Field(description="Neighbourhood within the city", examples=["DHA"])
    city: Place = "Karachi"
    phone: str | None = None

    @field_validator("phone")
    @classmethod
    def check_phone(cls, v: str | None) -> str | None:
        return _check_phone(v)


class CinemaUpdate(BaseModel):
    name: Name | None = None
    address: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)] | None = None
    area: Place | None = None
    city: Place | None = None
    phone: str | None = None
    is_active: bool | None = None

    @field_validator("phone")
    @classmethod
    def check_phone(cls, v: str | None) -> str | None:
        return _check_phone(v)

    @model_validator(mode="after")
    def check(self):
        if not self.model_fields_set:
            raise ValueError("Provide at least one field to update")
        nulled = sorted(
            f for f in self.model_fields_set & {"name", "address", "area", "city", "is_active"}
            if getattr(self, f) is None
        )
        if nulled:
            raise ValueError(f"These fields cannot be null: {', '.join(nulled)}")
        return self


class HallSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    hall_type: HallType
    is_active: bool
    capacity: int


class CinemaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    address: str
    area: str
    city: str
    phone: str | None
    is_active: bool
    halls: list[HallSummary]


# -------------------------------------------------------------------- halls --
class HallLayout(BaseModel):
    """Rectangular seat layout. Rows are lettered A, B, C... from the screen."""

    rows: int = Field(ge=1, le=26, examples=[8])
    seats_per_row: int = Field(ge=1, le=50, examples=[12])
    premium_rows: list[RowLabel] = Field(default_factory=list, examples=[["G", "H"]])
    wheelchair_seats: list[str] = Field(default_factory=list, examples=[["A1", "A2"]])

    @field_validator("wheelchair_seats")
    @classmethod
    def normalise_labels(cls, v: list[str]) -> list[str]:
        out = []
        for label in v:
            label = label.strip().upper()
            if not SEAT_LABEL_RE.match(label):
                raise ValueError(f"'{label}' is not a seat label like 'A1'")
            out.append(label)
        return sorted(set(out))

    @model_validator(mode="after")
    def within_layout(self):
        last_row = chr(64 + self.rows)
        bad_rows = [r for r in self.premium_rows if r > last_row]
        if bad_rows:
            raise ValueError(f"premium_rows {bad_rows} are outside rows A-{last_row}")
        for label in self.wheelchair_seats:
            row, num = SEAT_LABEL_RE.match(label).groups()
            if row > last_row or not 1 <= int(num) <= self.seats_per_row:
                raise ValueError(f"wheelchair seat {label} is outside the layout")
        return self


class HallCreate(BaseModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)] = Field(
        examples=["Hall 1"]
    )
    hall_type: HallType = "standard"
    layout: HallLayout


class HallUpdate(BaseModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)] | None = None
    hall_type: HallType | None = None
    is_active: bool | None = None

    @model_validator(mode="after")
    def check(self):
        if not self.model_fields_set:
            raise ValueError("Provide at least one field to update")
        nulled = sorted(f for f in self.model_fields_set if getattr(self, f) is None)
        if nulled:
            raise ValueError(f"These fields cannot be null: {', '.join(nulled)}")
        return self


class SeatOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    label: str
    row_label: str
    seat_number: int
    seat_type: SeatType
    is_active: bool


class SeatUpdate(BaseModel):
    seat_type: SeatType | None = None
    is_active: bool | None = None

    @model_validator(mode="after")
    def check(self):
        if not self.model_fields_set:
            raise ValueError("Provide at least one field to update")
        nulled = sorted(f for f in self.model_fields_set if getattr(self, f) is None)
        if nulled:
            raise ValueError(f"These fields cannot be null: {', '.join(nulled)}")
        return self


class CinemaBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    area: str
    city: str


class HallOut(HallSummary):
    cinema: CinemaBrief
    seats: list[SeatOut]


# --------------------------------------------------------------- seat block --
BlockRow = Annotated[str, StringConstraints(strip_whitespace=True, to_upper=True, pattern=r"^[A-Za-z]{1,2}$")]


class SeatBlockIn(BaseModel):
    """Whole rows the cinema sets aside for MovieBuddy; no rows = sell the whole hall."""

    rows: list[BlockRow] = Field(default_factory=list, max_length=60)
    cutoff_minutes: int = Field(0, ge=0, le=1440, description="Online booking closes this long before a show")


class SeatBlockOut(BaseModel):
    hall_id: int
    rows: list[str]
    seat_count: int
    cutoff_minutes: int
