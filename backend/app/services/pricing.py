"""Ticket pricing. Delegates to the polymorphic SeatCategory classes."""

from decimal import Decimal

from app.domain.seat_categories import category_for


def seat_price(base_price: Decimal, seat_type: str) -> Decimal:
    return category_for(seat_type).price(base_price)
