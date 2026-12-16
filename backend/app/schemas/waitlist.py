"""Request/response schemas for the waitlist."""

import re
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator


def normalise_mobile(value: str) -> str:
    """'0300-1234567', '+92 300 1234567', '923001234567' -> '03001234567'."""
    digits = re.sub(r"\D", "", value or "")
    if digits.startswith("92") and len(digits) == 12:
        digits = "0" + digits[2:]
    elif digits.startswith("3") and len(digits) == 10:
        digits = "0" + digits
    if not re.fullmatch(r"03\d{9}", digits):
        raise ValueError("Enter a Pakistani mobile number, like 0300 1234567")
    return digits


class WaitlistJoin(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    phone: str = Field(max_length=20)
    email: EmailStr | None = None
    favourite_cinema: str | None = Field(None, max_length=100)
    source: str | None = Field(None, max_length=40, pattern=r"^[A-Za-z0-9_-]*$")

    @field_validator("name")
    @classmethod
    def clean_name(cls, v: str) -> str:
        v = " ".join(v.split())
        if len(v) < 2:
            raise ValueError("Enter your name")
        return v

    @field_validator("phone")
    @classmethod
    def clean_phone(cls, v: str) -> str:
        return normalise_mobile(v)

    @field_validator("email", "favourite_cinema", "source", mode="before")
    @classmethod
    def blank_is_none(cls, v):
        return v.strip() or None if isinstance(v, str) else v


class WaitlistJoined(BaseModel):
    position: int = Field(description="Their place in the queue (1 = first to join)")
    already_joined: bool


class WaitlistCount(BaseModel):
    count: int


class WaitlistEntryOut(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    name: str
    phone: str
    email: str | None
    favourite_cinema: str | None
    source: str | None
    created_at: datetime


class CountBy(BaseModel):
    label: str
    count: int


class WaitlistAdminOut(BaseModel):
    total: int
    last_7_days: int
    by_cinema: list[CountBy]
    by_source: list[CountBy]
    entries: list[WaitlistEntryOut]
