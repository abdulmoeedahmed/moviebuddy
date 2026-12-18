"""The waitlist: people waiting for MovieBuddy to open (migration 022)."""

import csv
import io
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.waitlist import WaitlistEntry
from app.schemas.waitlist import CountBy, LaunchEmailResult, WaitlistAdminOut, WaitlistEntryOut, WaitlistJoin, WaitlistJoined


def _position(db: Session, entry: WaitlistEntry) -> int:
    return db.scalar(select(func.count()).select_from(WaitlistEntry).where(WaitlistEntry.id <= entry.id))


def join(db: Session, data: WaitlistJoin) -> WaitlistJoined:
    """Add someone; joining twice with the same e-mail keeps their first place."""
    existing = db.scalar(select(WaitlistEntry).where(WaitlistEntry.email == data.email))
    if existing is None:
        entry = WaitlistEntry(**data.model_dump())
        db.add(entry)
        try:
            db.commit()
        except IntegrityError:  # the same e-mail sent twice at the same moment
            db.rollback()
            existing = db.scalar(select(WaitlistEntry).where(WaitlistEntry.email == data.email))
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
        launch_emailed=sum(1 for e in entries if e.launch_emailed_at),
        entries=[WaitlistEntryOut.model_validate(e) for e in entries],
    )


def as_csv(db: Session) -> str:
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["#", "Name", "E-mail", "Favourite cinema", "Came from", "Joined (UTC)"])
    for n, e in enumerate(db.scalars(select(WaitlistEntry).order_by(WaitlistEntry.id)), 1):
        w.writerow([n, e.name, e.email, e.favourite_cinema or "", e.source or "",
                    e.created_at.strftime("%Y-%m-%d %H:%M")])
    return out.getvalue()


LAUNCH_BATCH = 400   # Gmail sends about 500 a day; the rest go when the admin presses again


def send_launch_emails(db: Session) -> LaunchEmailResult:
    """'MovieBuddy is open' to everyone on the waitlist not e-mailed yet, oldest first."""
    from app.services import notifications

    due = db.scalars(
        select(WaitlistEntry)
        .where(WaitlistEntry.launch_emailed_at.is_(None))
        .order_by(WaitlistEntry.id)
        .limit(LAUNCH_BATCH)
        .with_for_update(skip_locked=True)
    ).all()
    now = datetime.now(timezone.utc)
    messages = [notifications.launch(e.email, e.name) for e in due]
    for entry in due:
        entry.launch_emailed_at = now
    db.commit()
    notifications.send(messages)
    left = db.scalar(select(func.count()).select_from(WaitlistEntry).where(WaitlistEntry.launch_emailed_at.is_(None)))
    return LaunchEmailResult(sent=len(due), left=left or 0)
