"""Schemas for MovieBuddy's own wallet accounts (where customers send money)."""

from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.schemas.booking import PaymentMethod, _wallet_number


class PaymentAccountIn(BaseModel):
    account_number: str = Field(examples=["03001234567"])
    account_title: str = Field(min_length=2, max_length=100, examples=["MovieBuddy"])
    is_active: bool = True

    @field_validator("account_number")
    @classmethod
    def clean_number(cls, v: str) -> str:
        return _wallet_number(v)

    @field_validator("account_title")
    @classmethod
    def clean_title(cls, v: str) -> str:
        v = " ".join(v.split())
        if len(v) < 2:
            raise ValueError("enter the name shown on the wallet account")
        return v


class PaymentAccountOut(BaseModel):
    model_config = {"from_attributes": True}

    method: PaymentMethod
    account_number: str
    account_title: str
    is_active: bool
    updated_at: datetime | None = None
