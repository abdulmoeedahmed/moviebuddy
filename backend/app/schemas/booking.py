"""Request/response schemas for bookings."""

from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, field_serializer, field_validator, model_validator

from app.core.config import get_settings
from app.schemas.cinema import SeatType
from app.schemas.show import ShowOut

BookingStatus = Literal["pending", "confirmed", "cancelled", "refunded"]
# Mobile wallets offered at checkout.
PaymentMethod = Literal["easypaisa", "jazzcash", "nayapay", "sadapay"]
# Methods no longer offered; kept so older bookings still read back.
LegacyPaymentMethod = Literal["card", "wallet", "cash"]
# unpaid -> submitted (money sent, waiting for an admin) -> paid / rejected
PaymentStatus = Literal["unpaid", "submitted", "paid", "rejected", "refunded"]
BOOKING_REF_PATTERN = r"^MB[A-Z0-9]{6,10}$"


class BookingCreate(BaseModel):
    show_id: int = Field(ge=1)
    seat_ids: list[int] = Field(min_length=1, examples=[[101, 102]])
    allow_overlap: bool = Field(
        default=False,
        description="Book even if it overlaps another of your shows (e.g. tickets for someone else)",
    )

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


def _wallet_number(v: str) -> str:
    """'0300-1234567', '+92 300 1234567' -> '03001234567'"""
    digits = "".join(ch for ch in v if ch.isdigit())
    if digits.startswith("92") and len(digits) == 12:
        digits = "0" + digits[2:]
    if len(digits) != 11 or not digits.startswith("03"):
        raise ValueError("enter an 11-digit mobile number starting with 03")
    return digits


class PaymentSubmit(BaseModel):
    """The customer has sent the money from their wallet app and reports it."""

    payment_method: PaymentMethod = Field(examples=["jazzcash"])
    payer_account: str = Field(examples=["03001234567"], description="Wallet number the money was sent from")
    transaction_id: str = Field(examples=["012345678901"], description="Transaction ID (TID) from the wallet SMS")

    @field_validator("payer_account")
    @classmethod
    def clean_number(cls, v: str) -> str:
        return _wallet_number(v)

    @field_validator("transaction_id")
    @classmethod
    def clean_tid(cls, v: str) -> str:
        tid = "".join(v.split()).upper()
        if not tid.isascii() or not tid.isalnum() or not 6 <= len(tid) <= 30:
            raise ValueError("enter the transaction ID from your wallet SMS (6-30 letters or digits)")
        return tid


class GroupPaymentSubmit(PaymentSubmit):
    """One wallet transfer that pays for several of the customer's bookings at once."""

    booking_refs: list[str] = Field(min_length=1, max_length=10, examples=[["MB7K2X9Q", "MB3HD82L"]])

    @field_validator("booking_refs")
    @classmethod
    def clean_refs(cls, v: list[str]) -> list[str]:
        refs = [r.strip().upper() for r in v]
        if len(set(refs)) != len(refs):
            raise ValueError("contains the same booking more than once")
        return refs


class PaymentApprove(BaseModel):
    seats_confirmed_with_cinema: bool = Field(
        description="The admin has reserved these exact seats with the cinema (they weren't sold at its counter)",
    )

    @field_validator("seats_confirmed_with_cinema")
    @classmethod
    def must_be_confirmed(cls, v: bool) -> bool:
        if not v:
            raise ValueError("confirm the seats with the cinema before approving")
        return v


class PaymentReject(BaseModel):
    reason: str | None = Field(
        default=None, min_length=3, max_length=200, examples=["No payment with this transaction ID was received."]
    )
    seats_sold_at_cinema: bool = Field(
        default=False,
        description="Seats were already sold at the cinema; the customer is asked to choose other seats",
    )
    sold_seat_ids: list[int] = Field(
        default_factory=list,
        max_length=50,
        description="With seats_sold_at_cinema: which of the booking's seats the cinema sold. "
        "They show as taken on the seat map from now on.",
    )

    @model_validator(mode="after")
    def need_reason(self):
        if self.seats_sold_at_cinema and not self.sold_seat_ids:
            raise ValueError("say which seats were sold at the cinema")
        if not self.seats_sold_at_cinema and self.sold_seat_ids:
            raise ValueError("sold_seat_ids needs seats_sold_at_cinema")
        if not self.seats_sold_at_cinema and not (self.reason and self.reason.strip()):
            raise ValueError("give a reason, or say the seats were sold at the cinema")
        return self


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
    payment_status: PaymentStatus
    transaction_id: str | None = Field(description="Wallet transaction ID reported by the customer")
    payer_account: str | None = Field(description="Wallet number the customer paid from")
    payment_submitted_at: datetime | None
    payment_note: str | None = Field(description="Message from MovieBuddy, e.g. why a payment was rejected")
    seats_sold_at_cinema: bool = Field(
        default=False, description="Rejected because a seat was already sold at the cinema; choose other seats"
    )
    payment_group: str | None = Field(
        default=None, description="Bookings paid with one transfer share this value"
    )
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
