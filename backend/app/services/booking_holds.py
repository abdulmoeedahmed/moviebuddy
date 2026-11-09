"""Releasing seat holds that were never paid for.

A 'pending' booking holds its seats until `expires_at`. Expired holds are
cancelled here; the database trigger then releases their seats. This runs:
  - lazily, before seat maps are shown and before new bookings are made, and
  - periodically, from a background task started in app.main.
"""

from datetime import datetime, timezone

from sqlalchemy import update
from sqlalchemy.orm import Session

from app.models.booking import Booking


def expire_stale_holds(db: Session, show_id: int | None = None) -> int:
    now = datetime.now(timezone.utc)
    stmt = (
        update(Booking)
        .where(Booking.status == "pending", Booking.expires_at < now)
        .values(status="cancelled", cancelled_at=now)
    )
    if show_id is not None:
        stmt = stmt.where(Booking.show_id == show_id)
    count = db.execute(stmt).rowcount
    db.commit()
    return count
