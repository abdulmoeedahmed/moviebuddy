"""The one place MovieBuddy talks to a cinema about seats.

Every seat check and every booking step goes through a `CinemaLink`, so connecting
a cinema's own ticketing system later means adding one class here, not changing
the booking code. Three kinds of link:

- `OwnRecordsLink` (today, the default): MovieBuddy keeps track of seats itself.
  Seats sold at the cinema's counter are only known when an admin records them
  ("Sold at cinema", migration 015).
- `SeatBlockLink`: the cinema sets aside a block of seats in a hall for MovieBuddy
  (migration 021). Only those seats are sold online, and online booking closes
  `online_cutoff_minutes` before each show, when unsold block seats go back to
  the cinema.
- `TicketingSystemLink` (future): MovieBuddy reads seats live from the cinema's
  ticketing software and books straight into it. Needs the cinema's agreement and
  access from its software company; see the class for what to fill in.

Booking flow and the link methods it calls:
    seat map / seat check  -> taken_seat_ids(), sellable_seat_ids(), closes_at()
    booking created        -> hold()     (may refuse: the seat went at the cinema)
    payment approved       -> sell()
    cancelled / expired    -> release()
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.booking import Booking, CinemaSoldSeat
from app.models.cinema import HallOnlineSeat
from app.models.show import Show

log = logging.getLogger(__name__)


class SeatsGoneAtCinema(Exception):
    """The cinema's system says some of the seats are no longer free."""

    def __init__(self, seat_ids: list[int]):
        super().__init__(f"Seats no longer free at the cinema: {seat_ids}")
        self.seat_ids = seat_ids


class CinemaLink:
    """MovieBuddy's own records: the behaviour before any cinema is connected."""

    kind = "own_records"

    def taken_seat_ids(self, db: Session, show: Show) -> set[int]:
        """Seats gone for this show beyond MovieBuddy's own bookings."""
        return set(db.scalars(select(CinemaSoldSeat.seat_id).where(CinemaSoldSeat.show_id == show.id)).all())

    def sellable_seat_ids(self, show: Show) -> set[int] | None:
        """Seats MovieBuddy may sell for this show; None means every active seat."""
        return None

    def closes_at(self, show: Show) -> datetime:
        """When online booking for this show stops."""
        return show.starts_at

    def hold(self, db: Session, booking: Booking) -> None:
        """Hold the booking's seats at the cinema while the customer pays."""

    def sell(self, db: Session, booking: Booking) -> None:
        """Turn the held seats into sold tickets at the cinema."""

    def release(self, db: Session, booking: Booking) -> None:
        """Give the booking's seats back to the cinema. Must not raise."""


OwnRecordsLink = CinemaLink


class SeatBlockLink(CinemaLink):
    """Only the seats the cinema set aside for MovieBuddy in this hall are sold."""

    kind = "seat_block"

    def __init__(self, block: set[int], cutoff_minutes: int):
        self.block = block
        self.cutoff = timedelta(minutes=cutoff_minutes)

    def sellable_seat_ids(self, show: Show) -> set[int] | None:
        return self.block

    def closes_at(self, show: Show) -> datetime:
        return show.starts_at - self.cutoff


class TicketingSystemLink(CinemaLink):
    """A live link to a cinema's ticketing software (not connected to any cinema yet).

    To connect a cinema, subclass this for its software and fill in each method with
    the software's own calls, using the test system its maker provides:
      taken_seat_ids -> ask the cinema's system which seats are sold or held
      hold           -> place a temporary hold; raise SeatsGoneAtCinema if refused
      sell           -> complete the sale once the payment is approved
      release        -> cancel the hold or sale
    The cinema's show and seat codes will need matching to MovieBuddy's shows and
    seats (e.g. a column for the cinema's own show ID).
    """

    kind = "ticketing_system"

    def taken_seat_ids(self, db: Session, show: Show) -> set[int]:
        raise NotImplementedError

    def hold(self, db: Session, booking: Booking) -> None:
        raise NotImplementedError

    def sell(self, db: Session, booking: Booking) -> None:
        raise NotImplementedError


def link_for(db: Session, show: Show) -> CinemaLink:
    """The link used for this show's cinema and hall."""
    block = set(db.scalars(select(HallOnlineSeat.seat_id).where(HallOnlineSeat.hall_id == show.hall_id)).all())
    if block:
        return SeatBlockLink(block, show.hall.online_cutoff_minutes)
    return CinemaLink()


def release_quietly(db: Session, booking: Booking) -> None:
    """Release seats at the cinema; a failure is logged, never shown to the customer."""
    try:
        link_for(db, booking.show).release(db, booking)
    except Exception:  # noqa: BLE001 - the booking is already cancelled on our side
        log.exception("Could not release booking %s at the cinema", booking.booking_ref)
