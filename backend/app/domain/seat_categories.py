"""Seat categories - inheritance and polymorphism.

    SeatCategory (abstract base)
      ├── StandardSeat
      ├── PremiumSeat      better rows, same price (cinemas charge one price per hall)
      ├── ReclinerSeat     VIP halls; base price is already high
      ├── GallerySeat      price × 2 (e.g. CineGold's Red Lounge gallery)
      └── WheelchairSeat   never auto-assigned unless asked for

Callers only ever talk to the SeatCategory interface:

    category_for(seat.seat_type).price(show.base_price)
    category_for(seat.seat_type).auto_assignable(accessible=False)

so adding a new kind of seat (e.g. a 'couple' seat) means adding one subclass
and registering it - no if/elif chains to update elsewhere.
"""

from abc import ABC, abstractmethod
from decimal import ROUND_HALF_UP, Decimal
from typing import ClassVar

_CENTS = Decimal("0.01")


class SeatCategory(ABC):
    """Behaviour shared by every kind of seat."""

    code: ClassVar[str]          # value stored in seats.seat_type
    display_name: ClassVar[str]

    def price(self, base_price: Decimal) -> Decimal:
        """Ticket price for this seat at a show with the given base price."""
        return (Decimal(base_price) * self.multiplier()).quantize(_CENTS, rounding=ROUND_HALF_UP)

    @abstractmethod
    def multiplier(self) -> Decimal:
        """How this category's price relates to the show's base price."""

    def auto_assignable(self, accessible: bool = False) -> bool:
        """May the 'best seats' finder pick this seat on the customer's behalf?"""
        return True

    def __repr__(self) -> str:
        return f"<{type(self).__name__}>"


class StandardSeat(SeatCategory):
    code = "standard"
    display_name = "Standard"

    def multiplier(self) -> Decimal:
        return Decimal("1.00")


class PremiumSeat(SeatCategory):
    code = "premium"
    display_name = "Premium"

    def multiplier(self) -> Decimal:
        # Karachi cinemas charge one price per hall (Nueplex: Rs 1,200 for every seat)
        return Decimal("1.00")


class ReclinerSeat(SeatCategory):
    code = "recliner"
    display_name = "Recliner"

    def multiplier(self) -> Decimal:
        return Decimal("1.00")  # VIP halls already charge a higher base price


class WheelchairSeat(SeatCategory):
    code = "wheelchair"
    display_name = "Wheelchair space"

    def multiplier(self) -> Decimal:
        return Decimal("1.00")

    def auto_assignable(self, accessible: bool = False) -> bool:
        # Kept free for customers who need it: only suggested when they ask.
        return accessible


class GallerySeat(SeatCategory):
    """A gallery seat sold at twice the hall's ticket (CineGold Red Lounge: Rs 2,000 vs Rs 1,000)."""

    code = "gallery"
    display_name = "Gallery"

    def multiplier(self) -> Decimal:
        return Decimal("2.00")


# Registry: one shared (stateless) instance per category.
_REGISTRY: dict[str, SeatCategory] = {
    cls.code: cls() for cls in (StandardSeat, PremiumSeat, ReclinerSeat, GallerySeat, WheelchairSeat)
}


def category_for(code: str) -> SeatCategory:
    try:
        return _REGISTRY[code]
    except KeyError:
        raise ValueError(f"Unknown seat type: {code!r}") from None


def all_categories() -> list[SeatCategory]:
    return list(_REGISTRY.values())
