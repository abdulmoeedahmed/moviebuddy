"""Request/response schemas for users and authentication."""

import re
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.core.security import BCRYPT_MAX_BYTES

PHONE_RE = re.compile(r"^\+?[0-9 \-]{7,20}$")  # same rule as the DB CHECK constraint


def _validate_password(value: str) -> str:
    if len(value.encode("utf-8")) > BCRYPT_MAX_BYTES:
        raise ValueError(f"must be at most {BCRYPT_MAX_BYTES} bytes")
    if not re.search(r"[A-Za-z]", value) or not re.search(r"\d", value):
        raise ValueError("must contain at least one letter and one number")
    return value


class UserRegister(BaseModel):
    full_name: str = Field(min_length=2, max_length=100, examples=["Ayesha Khan"])
    email: EmailStr = Field(examples=["ayesha@example.com"])
    phone: str | None = Field(default=None, examples=["+92 301 2345678"])
    password: str = Field(min_length=8, examples=["Secret123"])

    @field_validator("full_name")
    @classmethod
    def strip_name(cls, v: str) -> str:
        v = " ".join(v.split())
        if len(v) < 2:
            raise ValueError("must be at least 2 characters")
        return v

    @field_validator("email")
    @classmethod
    def lower_email(cls, v: str) -> str:
        return v.lower()

    @field_validator("phone")
    @classmethod
    def check_phone(cls, v: str | None) -> str | None:
        if v is None or not v.strip():
            return None
        v = v.strip()
        if not PHONE_RE.match(v):
            raise ValueError("must be 7-20 digits, may start with + and contain spaces or dashes")
        return v

    @field_validator("password")
    @classmethod
    def check_password(cls, v: str) -> str:
        return _validate_password(v)


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def lower_email(cls, v: str) -> str:
        return v.lower()


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: str
    phone: str | None
    role: Literal["customer", "admin", "staff"]
    is_active: bool
    created_at: datetime


class TokenOut(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int = Field(description="Lifetime in seconds")
    user: UserOut


class StaffCreate(BaseModel):
    """Admin creates a door-staff account (ticket checks only)."""
    full_name: str = Field(min_length=2, max_length=100, examples=["Gate staff - Nueplex DHA"])
    email: EmailStr
    password: str = Field(min_length=8, description="Temporary password the admin gives to the staff member")

    @field_validator("full_name")
    @classmethod
    def strip_name(cls, v: str) -> str:
        v = " ".join(v.split())
        if len(v) < 2:
            raise ValueError("must be at least 2 characters")
        return v

    @field_validator("email")
    @classmethod
    def lower_email(cls, v: str) -> str:
        return v.lower()

    @field_validator("password")
    @classmethod
    def check_password(cls, v: str) -> str:
        return _validate_password(v)


class StaffUpdate(BaseModel):
    is_active: bool
