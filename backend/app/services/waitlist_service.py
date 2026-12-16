"""The waitlist: people waiting for MovieBuddy to open (migration 022)."""

import csv
import io
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.waitlist import WaitlistEntry
from app.schemas.waitlist import CountBy, WaitlistAdminOut, WaitlistEntryOut, WaitlistJoin, WaitlistJoined


def _position(db: Session, entry: WaitlistEntry) -> int:
    return db.scalar(select(func.count()).select_from(WaitlistEntry).where(WaitlistEntry.id <= entry.id))


def join(db: Session, data: WaitlistJoin) -> WaitlistJoined:
    """Add someone; joining twice with the same number keeps their first place."""
    existing = db.scalar(select(WaitlistEntry).where(WaitlistEntry.phone == data.phone))
    if existing is None:
        entry = WaitlistEntry(**data.model_dump())
        db.add(entry)
        try:
            db.commit()
        except IntegrityError:  # the same number sent twice at the same moment
            db.rollback()
            existing = db.scalar(select(WaitlistEntry).where(WaitlistEntry.phone == data.phone))
        else:
            return WaitlistJoined(position=_position(db, entry), already_joined=False)
    return WaitlistJoined(position=_position(db, existing), already_joined=True)


def count(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(WaitlistEntry))


def _count_by(db: Session, column) -> list[CountBy]:
    label = func.coalesce(column, "Not given")
    rows = db.execute(select(label, func.count()).group_by(label).order_by(func.count().desc(), label)).all()
    return [CountBy(label=l, count=c) for l, c in rows]


def admin_overview(db: Session) -> WaitlistAdminOut:
    week_ago = datetime.now(timezone.utc) - timedelta(days=7)
    entries = db.scalars(select(WaitlistEntry).order_by(WaitlistEntry.id.desc())).all()
    return WaitlistAdminOut(
        total=len(entries),
        last_7_days=sum(1 for e in entries if e.created_at >= week_ago),
        by_cinema=_count_by(db, WaitlistEntry.favourite_cinema),
        by_source=_count_by(db, WaitlistEntry.source),
        entries=[WaitlistEntryOut.model_validate(e) for e in entries],
    )


def as_csv(db: Session) -> str:
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["#", "Name", "Mobile", "E-mail", "Favourite cinema", "Came from", "Joined (UTC)"])
    for e in db.scalars(select(WaitlistEntry).order_by(WaitlistEntry.id)):
        w.writerow([e.id, e.name, e.phone, e.email or "", e.favourite_cinema or "", e.source or "",
                    e.created_at.strftime("%Y-%m-%d %H:%M")])
    return out.getvalue()
