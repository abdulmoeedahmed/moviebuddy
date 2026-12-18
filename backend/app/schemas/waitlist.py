"""Request/response schemas for the waitlist."""

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator


class WaitlistJoin(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: EmailStr
    favourite_cinema: str | None = Field(None, max_length=100)
    source: str | None = Field(None, max_length=40, pattern=r"^[A-Za-z0-9_-]*$")

    @field_validator("name")
    @classmethod
    def clean_name(cls, v: str) -> str:
        v = " ".join(v.split())
        if len(v) < 2:
            raise ValueError("Enter your name")
        return v

    @field_validator("email", mode="before")
    @classmethod
    def clean_email(cls, v):
        return v.strip().lower() if isinstance(v, str) else v

    @field_validator("favourite_cinema", "source", mode="before")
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
    email: str
    favourite_cinema: str | None
    source: str | None
    created_at: datetime
    launch_emailed_at: datetime | None = None


class CountBy(BaseModel):
    label: str
    count: int


class WaitlistAdminOut(BaseModel):
    total: int
    last_7_days: int
    by_cinema: list[CountBy]
    by_source: list[CountBy]
    launch_emailed: int = 0
    entries: list[WaitlistEntryOut]


class LaunchEmailResult(BaseModel):
    sent: int = Field(description="E-mails sent now")
    left: int = Field(description="Still to e-mail (sent in batches; press again tomorrow)")
