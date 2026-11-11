"""Request/response schemas for bookings."""

from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, field_serializer, field_validator

from app.core.config import get_settings
from app.schemas.cinema import SeatType
from app.schemas.show import ShowOut

BookingStatus = Literal["pending", "confirmed", "cancelled", "refunded"]
# Mobile wallets offered at checkout.
PaymentMethod = Literal["easypaisa", "jazzcash", "nayapay", "sadapay"]
# Methods no longer offered; kept so older bookings still read back.
LegacyPaymentMethod = Literal["card", "wallet", "cash"]
BOOKING_REF_PATTERN = r"^MB[A-Z0-9]{6,10}$"


class BookingCreate(BaseModel):
    show_id: int = Field(ge=1)
    seat_ids: list[int] = Field(min_length=1, examples=[[101, 102]])

    @field_validator("seat_ids")
    @classmethod
    def check_seats(cls, v: list[int]) -> list[int]:
        if len(set(v)) != len(v):
            raise ValueError("contains the same seat more than once")
        limit = get_settings().max_seats_per_booking
        if len(v) > limit:
            raise ValueError(f"at most {limit} seats per booking")
        if any(s < 1 for s in v):
            raise ValueError("seat ids must be positive")
        return v


class BookingConfirm(BaseModel):
    payment_method: PaymentMethod = Field(examples=["easypaisa"])
    wallet_number: str | None = Field(
        default=None,
        examples=["03001234567"],
        description="Customer's wallet (mobile) number. Demo gateway: ending 0000 or 1111 is declined.",
    )

    @field_validator("wallet_number")
    @classmethod
    def clean_number(cls, v: str | None) -> str | None:
        if v is None:
            return None
        digits = "".join(ch for ch in v if ch.isdigit())
        if digits.startswith("92") and len(digits) == 12:
            digits = "0" + digits[2:]          # +92 3XX... -> 03XX...
        if len(digits) != 11 or not digits.startswith("03"):
            raise ValueError("enter an 11-digit mobile number starting with 03")
        return digits


class BookedSeat(BaseModel):
    seat_id: int
    label: str
    seat_type: SeatType
    price: Decimal

    @field_serializer("price")
    def money(self, v: Decimal) -> float:
        return float(v)


class Customer(BaseModel):
    id: int
    full_name: str
    email: str


class BookingOut(BaseModel):
    booking_ref: str
    customer: Customer
    status: BookingStatus
    total_amount: Decimal
    payment_method: PaymentMethod | LegacyPaymentMethod | None
    transaction_id: str | None = Field(default=None, description="Wallet transaction ID once paid")
    seats: list[BookedSeat]
    show: ShowOut
    expires_at: datetime | None = Field(description="Seat hold deadline while pending")
    confirmed_at: datetime | None
    cancelled_at: datetime | None
    created_at: datetime
    can_cancel: bool = Field(description="Whether the customer may still cancel this booking")

    @field_serializer("total_amount")
    def money(self, v: Decimal) -> float:
        return float(v)
