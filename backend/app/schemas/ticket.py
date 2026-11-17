"""Schemas for checking e-tickets at the cinema door."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

# valid        real, confirmed, not used yet (preview only)
# admitted     just marked as used by this request
# already_used scanned before: a copy, or the same person twice
# not_confirmed / show_over   real code, but do not admit
# invalid      fake, edited or unknown code
TicketResult = Literal["valid", "admitted", "already_used", "not_confirmed", "show_over", "invalid"]


class TicketScan(BaseModel):
    code: str = Field(min_length=3, max_length=300, description="Code from the QR, or the link it opens")


class DoorBooking(BaseModel):
    """What door staff need to let someone in, and nothing more:
    no e-mail, phone or payment details."""
    booking_ref: str
    status: str
    customer_name: str
    movie_title: str
    starts_at: datetime
    cinema_name: str
    hall_name: str
    seats: list[str]


class TicketCheckOut(BaseModel):
    result: TicketResult
    message: str
    booking: DoorBooking | None = Field(description="The booking, unless the code is invalid")
    checked_in_at: datetime | None = Field(description="When the ticket was first scanned in")
