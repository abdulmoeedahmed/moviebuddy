"""Keep MovieBuddy's shows in step with what the cinemas publish (migration 026).

Once a day (6 am Karachi or the first minute after it that the server is awake) and
whenever an admin presses "Check now", `run()`:

  1. reads every cinema's website (app.services.cinema_sites)
  2. matches their titles to our films: by a normalised title ('18+', '(Urdu Dubbed)',
     '3D English' and punctuation dropped), or a link an admin made. Titles we don't
     know wait in Admin -> Cinema listings to be added as a film, linked, or ignored
  3. per hall, for every day it could read: adds the shows the cinema lists and we
     don't have, and removes our shows the cinema no longer lists (unless someone has
     booked them: those stay and are reported). A day it couldn't read is left alone.
  4. fills in what Cinepax publishes for coming-soon films we have: poster and runtime
     when ours are missing, and a changed release date
  5. records what it did in listing_runs (Admin -> Cinema listings shows it)

It never opens advance booking itself: Admin -> Advance booking shows "On sale at the
cinema" next to cinemas that list a coming-soon film, and the admin opens it.
"""

from __future__ import annotations

import logging
import re
import threading
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import SessionLocal
from app.models.booking import Booking
from app.models.cinema import Cinema, Hall
from app.models.listing import ListingRun, ListingTitle
from app.models.movie import Movie
from app.models.show import Show
from app.services import cinema_sites
from app.services.cinema_sites import KARACHI, LATE_NIGHT_UNTIL, Film, Listing, SiteResult

logger = logging.getLogger("moviebuddy.listings")

DAILY_HOUR = 6            # Karachi time
LIST_LIMIT = 60           # how many shows of each kind the summary keeps by name
_running = threading.Lock()

_EXTRA_WORDS = {"2d", "3d", "4dx", "imax", "english", "eng", "urdu", "hindi", "dubbed", "subtitles", "subbed", "atmos"}


# ------------------------------------------------------------------ titles --
def title_key(title: str) -> str:
    """'18+Belkis (Turkish Urdu Dubbed)' -> 'belkis'; "Curse of Crom 2: Croms Fury" and
    "Curse of Crom 2: Crom's Fury" -> the same key."""
    t = title.lower()
    t = re.sub(r"^\s*\d{1,2}\s*\+\s*", "", t)            # 18+ / 15+
    t = re.sub(r"\(.*?\)|\[.*?\]", " ", t)                # (Urdu Dubbed), (The Movie)
    t = t.replace("&", " and ")
    t = re.sub(r"['’`]", "", t)
    words = re.sub(r"[^a-z0-9]+", " ", t).split()
    while words and words[-1] in _EXTRA_WORDS:            # trailing '3D English'
        words.pop()
    return " ".join(words)[:200]


def clean_title(title: str) -> str:
    """A cinema's title made presentable for a new film: no '18+', no '(Urdu Dubbed)'."""
    t = re.sub(r"^\s*\d{1,2}\s*\+\s*", "", title)
    t = re.sub(r"\s*\(.*?\)\s*", " ", t).strip()
    t = re.sub(r"\s*:\s*", ": ", t)
    return t.title() if t.isupper() else t


def _matcher(db: Session) -> dict[str, Movie]:
    by_key: dict[str, Movie] = {}
    for movie in db.scalars(select(Movie)):
        by_key.setdefault(title_key(movie.title), movie)
    for alias in db.scalars(select(ListingTitle).where(ListingTitle.movie_id.is_not(None))):
        movie = db.get(Movie, alias.movie_id)
        if movie is not None:
            by_key[alias.title_key] = movie
    return by_key


# ------------------------------------------------------------------- helpers --
def karachi_now() -> datetime:
    return datetime.now(timezone.utc).astimezone(KARACHI)


def listed_day(starts_at: datetime) -> date:
    """The day a cinema would list a show under (a 1 am show belongs to the evening before)."""
    local = starts_at.astimezone(KARACHI)
    return local.date() - timedelta(days=1) if local.hour < LATE_NIGHT_UNTIL else local.date()


def _hall_prices(db: Session) -> dict[int, object]:
    """Each hall's latest ticket price (new shows copy it)."""
    latest = (
        select(Show.hall_id, Show.base_price, func.row_number().over(
            partition_by=Show.hall_id, order_by=Show.created_at.desc()).label("n"))
        .subquery()
    )
    return {hall_id: price for hall_id, price, _ in db.execute(select(latest).where(latest.c.n == 1))}


def _short(show_or_listing, film: str, cinema: str, hall: str) -> dict:
    starts = show_or_listing.starts_at.astimezone(KARACHI)
    return {"film": film, "cinema": cinema, "hall": hall, "starts_at": starts.isoformat()}


class Summary:
    def __init__(self) -> None:
        self.counts: dict[str, int] = defaultdict(int)
        self.lists: dict[str, list] = defaultdict(list)
        self.sites: list[dict] = []
        self.films_updated: list[str] = []

    def add(self, kind: str, item: dict) -> None:
        self.counts[kind] += 1
        if len(self.lists[kind]) < LIST_LIMIT:
            self.lists[kind].append(item)

    def as_json(self) -> dict:
        return {"sites": self.sites, "counts": dict(self.counts), "lists": dict(self.lists),
                "films_updated": self.films_updated}


# ------------------------------------------------------------------- titles --
def _remember_titles(db: Session, titles: dict[str, tuple[str, set[str], dict]], now: datetime) -> None:
    """Upsert every title we couldn't match, so an admin can deal with it."""
    for key, (sample, sources, details) in titles.items():
        stmt = pg_insert(ListingTitle).values(
            title_key=key, sample_title=sample[:255], sources=sorted(sources), details=details,
            first_seen=now, last_seen=now,
        )
        stmt = stmt.on_conflict_do_update(
            index_elements=[ListingTitle.title_key],
            set_={"last_seen": now, "sources": sorted(sources),
                  "details": ListingTitle.details.op("||")(stmt.excluded.details)},
        )
        db.execute(stmt)


def _update_films(db: Session, films: list[Film], matched: dict[str, Movie], summary: Summary) -> None:
    """What Cinepax publishes about coming-soon films we already have."""
    for film in films:
        movie = matched.get(title_key(film.title))
        if movie is None or movie.status != "coming_soon":
            continue
        d, changes = film.details, []
        if d.get("poster_url") and not movie.poster_url:
            movie.poster_url = d["poster_url"]
            changes.append("poster")
        if d.get("duration_minutes") and not movie.duration_minutes:
            movie.duration_minutes = d["duration_minutes"]
            changes.append("runtime")
        if d.get("release_date"):
            released = date.fromisoformat(d["release_date"])
            if released != movie.release_date and released >= karachi_now().date():
                movie.release_date = released
                changes.append(f"release date {released:%d %b %Y}")
        if changes and movie.title not in [f.split(":")[0] for f in summary.films_updated]:
            summary.films_updated.append(f"{movie.title}: {', '.join(changes)}")


# --------------------------------------------------------------------- sync --
def sync(db: Session, results: list[SiteResult], now: datetime | None = None) -> Summary:
    """Make our shows match the listings read. Safe to run again: it only changes the difference."""
    now = now or datetime.now(timezone.utc)
    summary = Summary()
    matched = _matcher(db)
    unknown: dict[str, tuple[str, set[str], dict]] = {}
    cleaning = timedelta(minutes=get_settings().cleaning_minutes)
    prices = _hall_prices(db)
    halls = {(h.cinema.name, h.name): h for h in db.scalars(select(Hall).join(Cinema))}

    for site in results:
        summary.sites.append({"source": site.source, "error": site.error, "shows_listed": len(site.listings),
                              "days_read": len({d for _, d in site.days})})

    # films matched to their titles: what Cinepax says about them
    films = [f for site in results for f in site.films]
    _update_films(db, films, matched, summary)
    for film in films:
        key = title_key(film.title)
        if key and key not in matched:
            sample, sources, details = unknown.get(key, (film.title, set(), {}))
            unknown[key] = (sample, sources | {film.source}, {**details, **{k: v for k, v in film.details.items() if v}})

    for site in results:
        if site.error:
            continue           # a site we couldn't read completely: change nothing there
        by_hall: dict[int, list[tuple[Listing, Movie | None]]] = defaultdict(list)
        for listing in site.listings:
            key = title_key(listing.title)
            movie = matched.get(key)
            if movie is None and key:
                sample, sources, details = unknown.get(key, (listing.title, set(), {}))
                unknown[key] = (sample, sources | {listing.cinema}, {**listing.details, **details})
            hall = halls.get((listing.cinema, listing.hall)) if listing.hall else None
            if hall is not None:
                by_hall[hall.id].append((listing, movie))

        read_days = defaultdict(set)
        for cinema, day in site.days:
            read_days[cinema].add(day)

        for cinema_name in site.cinemas:
            days = read_days.get(cinema_name, set())
            if not days:
                continue
            for hall in [h for (c, _), h in halls.items() if c == cinema_name and h.is_active]:
                _sync_hall(db, hall, by_hall.get(hall.id, []), days, prices.get(hall.id), cleaning, now, summary)

    _remember_titles(db, unknown, now)
    db.commit()
    return summary


def _sync_hall(db, hall: Hall, listed: list[tuple[Listing, Movie | None]], days: set[date],
               price, cleaning: timedelta, now: datetime, summary: Summary) -> None:
    cinema = hall.cinema.name
    # what the cinema lists for this hall, in time order, for the days we read
    listed = sorted([(l, m) for l, m in listed if l.day in days and l.starts_at > now], key=lambda x: x[0].starts_at)

    # our upcoming shows in this hall on those days
    ours = [
        s for s in db.scalars(
            select(Show).where(Show.hall_id == hall.id, Show.status == "scheduled", Show.starts_at > now)
        )
        if listed_day(s.starts_at) in days
    ]
    wanted = {(m.id, l.starts_at) for l, m in listed if m is not None}

    # 1. remove what the cinema no longer lists
    for show in ours:
        if (show.movie_id, show.starts_at) in wanted:
            continue
        live = db.scalar(select(func.count()).select_from(Booking).where(
            Booking.show_id == show.id, Booking.status.in_(("pending", "confirmed"))))
        item = _short(show, show.movie.title, cinema, hall.name)
        if live:
            summary.add("kept_booked", item)       # people have tickets: the admin decides
            continue
        any_booking = db.scalar(select(func.count()).select_from(Booking).where(Booking.show_id == show.id))
        if any_booking:
            show.status = "cancelled"              # only old cancelled holds: keep the row for them
        else:
            db.delete(show)
        summary.add("removed", item)
    db.flush()

    # 2. add what we don't have
    have = {(s.movie_id, s.starts_at) for s in ours if s in db and s.status == "scheduled"}
    for i, (listing, movie) in enumerate(listed):
        if movie is None:
            continue                               # an unknown title: waiting for the admin
        item = _short(listing, movie.title, cinema, hall.name)
        if (movie.id, listing.starts_at) in have:
            continue
        if movie.status == "archived":
            summary.add("skipped", {**item, "reason": "Film is archived on MovieBuddy"})
            continue
        runtime = movie.duration_minutes or listing.details.get("duration_minutes")
        if not runtime:
            summary.add("skipped", {**item, "reason": "Runtime not known yet"})
            continue
        if movie.duration_minutes is None:
            movie.duration_minutes = runtime
        if price is None:
            summary.add("skipped", {**item, "reason": "No ticket price for this hall yet"})
            continue
        start = listing.starts_at
        end = start + timedelta(minutes=runtime) + cleaning
        nxt = next((l.starts_at for l, _ in listed[i + 1:] if l.starts_at > start), None)
        if nxt and nxt < end:                      # the cinema packs shows tighter than our 20 min
            end = max(start + timedelta(minutes=runtime), nxt)
        show = Show(movie_id=movie.id, hall_id=hall.id, starts_at=start, ends_at=end, base_price=price)
        try:
            with db.begin_nested():
                db.add(show)
                db.flush()
        except IntegrityError:
            summary.add("skipped", {**item, "reason": "Clashes with another show in this hall"})
            continue
        have.add((movie.id, start))
        summary.add("added", item)


# ---------------------------------------------------------------------- run --
def run(trigger: str = "daily") -> int | None:
    """Read every cinema and sync. Returns the run id, or None if a run is already going."""
    if not _running.acquire(blocking=False):
        return None
    try:
        with SessionLocal() as db:
            record = ListingRun(trigger=trigger)
            db.add(record)
            db.commit()
            run_id = record.id
        try:
            results = cinema_sites.read_all(karachi_now().date())
            with SessionLocal() as db:
                summary = sync(db, results)
                record = db.get(ListingRun, run_id)
                record.summary = summary.as_json()
                record.ok = not any(s.error for s in results)
                record.finished_at = datetime.now(timezone.utc)
                db.commit()
            logger.info("Cinema listings checked: %s", dict(summary.counts))
        except Exception as exc:  # noqa: BLE001
            logger.exception("Cinema listings run failed")
            with SessionLocal() as db:
                record = db.get(ListingRun, run_id)
                record.ok, record.finished_at = False, datetime.now(timezone.utc)
                record.summary = {"error": f"{type(exc).__name__}: {exc}"[:300]}
                db.commit()
        return run_id
    finally:
        _running.release()


def is_running() -> bool:
    return _running.locked()


def start(trigger: str) -> bool:
    """Run in the background. False if one is already running."""
    if is_running():
        return False
    threading.Thread(target=run, args=(trigger,), name="moviebuddy-listings", daemon=True).start()
    return True


def run_if_due(db: Session) -> bool:
    """Called every minute: start the daily check once it's past 6 am and none ran today."""
    if not get_settings().listings_daily or is_running():
        return False
    local = karachi_now()
    if local.hour < DAILY_HOUR:
        return False
    since = datetime.combine(local.date(), datetime.min.time(), tzinfo=KARACHI).replace(hour=DAILY_HOUR)
    if db.scalar(select(ListingRun.id).where(ListingRun.started_at >= since).limit(1)) is not None:
        return False
    return start("daily")


# ------------------------------------------------------------------- admin --
def overview(db: Session):
    from app.schemas.listing import ListingRunOut, ListingsOverview, ListingTitleOut

    runs = db.scalars(select(ListingRun).order_by(ListingRun.started_at.desc()).limit(5)).all()
    month_ago = datetime.now(timezone.utc) - timedelta(days=30)
    titles = db.scalars(
        select(ListingTitle)
        .where(ListingTitle.movie_id.is_(None), ListingTitle.ignored.is_(False), ListingTitle.last_seen >= month_ago)
        .order_by(ListingTitle.last_seen.desc(), ListingTitle.sample_title)
    ).all()
    return ListingsOverview(
        running=is_running(),
        daily=get_settings().listings_daily,
        runs=[ListingRunOut.model_validate(r) for r in runs],
        titles=[ListingTitleOut(title_key=t.title_key, sample_title=t.sample_title,
                                suggested_title=clean_title(t.sample_title), sources=t.sources,
                                details=t.details, last_seen=t.last_seen) for t in titles],
    )


def _title(db: Session, key: str) -> ListingTitle:
    from app.core.exceptions import NotFoundError

    row = db.get(ListingTitle, key)
    if row is None:
        raise NotFoundError("That title isn't in the cinema listings.")
    return row


def link_title(db: Session, key: str, slug: str) -> None:
    """'Same film as …': the cinema's title is one of our films (e.g. CineGold's 'Dune')."""
    from app.core.exceptions import NotFoundError

    row = _title(db, key)
    movie = db.scalar(select(Movie).where(Movie.slug == slug))
    if movie is None:
        raise NotFoundError(f"Movie '{slug}' does not exist.")
    row.movie_id, row.ignored = movie.id, False
    db.commit()


def ignore_title(db: Session, key: str) -> None:
    row = _title(db, key)
    row.ignored = True
    db.commit()


def create_from_title(db: Session, key: str, title: str, certificate: str) -> Movie:
    """Add the cinema's film to MovieBuddy with what they published (poster, runtime,
    release date, synopsis, genres). Released already -> now showing (needs a runtime)."""
    from app.core.exceptions import BusinessRuleError
    from app.schemas.movie import MovieCreate, MovieStatus
    from app.services import movie_service

    row = _title(db, key)
    d = row.details or {}
    today = karachi_now().date()
    released = date.fromisoformat(d["release_date"]) if d.get("release_date") else today
    status = MovieStatus.coming_soon if released > today else MovieStatus.now_showing
    if status is MovieStatus.now_showing and not d.get("duration_minutes"):
        raise BusinessRuleError("The cinema hasn't published this film's runtime. Add it on the Movies page instead.")
    movie = movie_service.create_movie(db, MovieCreate(
        title=title.strip(), certificate=certificate, status=status, release_date=released,
        duration_minutes=d.get("duration_minutes"), poster_url=d.get("poster_url"),
        synopsis=d.get("synopsis"), genres=d.get("genres") or [],
    ))
    row = db.get(ListingTitle, key)
    row.movie_id = movie.id
    db.commit()
    return movie
