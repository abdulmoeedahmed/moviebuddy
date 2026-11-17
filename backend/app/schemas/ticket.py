"""Schemas for checking e-tickets at the cinema door."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.booking import BookingOut

# valid        real, confirmed, not used yet (preview only)
# admitted     just marked as used by this request
# already_used scanned before: a copy, or the same person twice
# not_confirmed / show_over   real code, but do not admit
# invalid      fake, edited or unknown code
TicketResult = Literal["valid", "admitted", "already_used", "not_confirmed", "show_over", "invalid"]


class TicketScan(BaseModel):
    code: str = Field(min_length=3, max_length=300, description="Code from the QR, or the link it opens")


class TicketCheckOut(BaseModel):
    result: TicketResult
    message: str
    booking: BookingOut | None = Field(description="The booking, unless the code is invalid")
    checked_in_at: datetime | None = Field(description="When the ticket was first scanned in")
