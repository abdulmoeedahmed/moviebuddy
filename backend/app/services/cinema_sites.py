"""Reading the showtimes each cinema publishes on its own website.

Public listing pages only, the same ones anyone sees in a browser, read once a day:
  * Cinepax (web.cinepax.com/api): Ocean Mall's films with every session's exact time,
    plus its advance-booking and upcoming lists (posters, runtimes, release dates)
  * Nueplex (nueplex.com): pick the branch (DHA / Askari IV), then one page per day
  * Raiha CineGold Plex (cinegoldplex.com): one page per lounge per day

Every reader returns `Listing`s in MovieBuddy's own words (our cinema and hall names,
times in Karachi). A screen that isn't on MovieBuddy keeps `hall=None`. The parsing
functions take the page text, so tests can feed them saved pages.
"""

from __future__ import annotations

import html
import logging
import re
import time
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone

import httpx

logger = logging.getLogger("moviebuddy.cinema_sites")

KARACHI = timezone(timedelta(hours=5))
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131 Safari/537.36"
LATE_NIGHT_UNTIL = 7          # a time before 7 am belongs to the night after the listed day
PAUSE = 0.6                   # seconds between page requests: be gentle with their sites


@dataclass
class Listing:
    cinema: str                       # our cinema name
    hall: str | None                  # our hall name (None = their screen isn't on MovieBuddy)
    screen: str                       # their name for the screen
    title: str                        # their title, e.g. 'Avengers: Doomsday (Urdu Dubbed)'
    starts_at: datetime               # aware, Karachi
    day: date                         # the day they listed it under
    details: dict = field(default_factory=dict)   # poster / runtime / release date, if published


@dataclass
class Film:
    """A film a cinema announced (no showtimes needed): used to suggest new films."""
    title: str
    source: str
    details: dict


@dataclass
class SiteResult:
    source: str
    cinemas: list[str]                # our cinemas this site covers
    listings: list[Listing] = field(default_factory=list)
    films: list[Film] = field(default_factory=list)
    days: set[tuple[str, date]] = field(default_factory=set)   # (cinema, day) actually read
    error: str | None = None


# ----------------------------------------------------------------- helpers --
def _clean(text: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", text)).split())


def _clock(day: date, text: str) -> datetime:
    """'11:35 AM' / '02:00 am' on `day` -> aware datetime; early-morning times are the next day."""
    t = datetime.strptime(text.strip().upper(), "%I:%M %p").time()
    d = day + timedelta(days=1) if t.hour < LATE_NIGHT_UNTIL else day
    return datetime.combine(d, t, tzinfo=KARACHI)


def _client() -> httpx.Client:
    return httpx.Client(headers={"User-Agent": UA}, timeout=30, follow_redirects=True)


# ----------------------------------------------------------------- Cinepax --
CINEPAX_API = "https://web.cinepax.com/api"
CINEPAX_SITES = {"0000000002": "Cinepax Ocean Mall"}
CINEPAX_SCREENS = {"GOLD-1": "The Gold 1", "GOLD-2": "The Gold 2", "PLATINUM": "The Platinum", "CMAXX": "The CMAXX"}


def _cinepax_details(film: dict) -> dict:
    minutes = re.match(r"\s*(\d+)", film.get("duration") or "")
    return {
        "poster_url": film.get("poster") or None,
        "duration_minutes": int(minutes.group(1)) if minutes and int(minutes.group(1)) > 30 else None,
        "release_date": (film.get("releaseDate") or "")[:10] or None,
        "synopsis": (film.get("description") or "").strip() or None,
        "genres": [g.strip() for g in (film.get("genre") or "").split(",") if g.strip()],
    }


def parse_cinepax(films: list[dict], cinema: str) -> list[Listing]:
    out = []
    for film in films:
        details = _cinepax_details(film)
        for screen, info in (film.get("screens") or {}).items():
            for s in info.get("sessions") or []:
                starts = datetime.fromisoformat(s["showtime"]).replace(tzinfo=KARACHI)
                out.append(Listing(cinema, CINEPAX_SCREENS.get(screen), screen, film["title"], starts,
                                   date.fromisoformat(s.get("businessDate") or s["showtime"][:10]), details))
    return out


def read_cinepax() -> SiteResult:
    result = SiteResult("Cinepax", list(CINEPAX_SITES.values()))
    try:
        with _client() as http:
            for cinema_id, cinema in CINEPAX_SITES.items():
                for path in ("movies", "advance-booking"):
                    res = http.get(f"{CINEPAX_API}/{path}", params={"cinemaId": cinema_id})
                    res.raise_for_status()
                    films = [f for f in res.json() if f.get("cinemaId") in (None, cinema_id)]
                    listings = parse_cinepax(films, cinema)
                    result.listings += listings
                    result.days |= {(cinema, l.day) for l in listings}
                    result.films += [Film(f["title"], "Cinepax", _cinepax_details(f)) for f in films]
                    time.sleep(PAUSE)
            res = http.get(f"{CINEPAX_API}/upcoming")
            res.raise_for_status()
            result.films += [Film(f["title"], "Cinepax", _cinepax_details(f)) for f in res.json()]
    except Exception as exc:  # noqa: BLE001 - one site failing mustn't stop the others
        logger.exception("Reading Cinepax failed")
        result.error = f"{type(exc).__name__}: {exc}"[:300]
    return result


# ----------------------------------------------------------------- Nueplex --
NUEPLEX = "https://nueplex.com"
NUEPLEX_BRANCHES = {"1": "Nueplex Cinemas DHA", "2": "Nueplex Cinemas Askari IV"}
_NP_TOKEN = re.compile(
    r"<h5>(?P<hall>.*?)</h5>|<span class=\"time\">\s*(?P<time>\d{1,2}:\d{2}\s*[AP]M)"
    r"|<h4 class=\"eq-height\">\s*<a[^>]*>(?P<title>.*?)</a>", re.S | re.I)


def nueplex_hall(name: str) -> str:
    """Their 'Cinema 3' is our 'Screen 3'; 'Royal Cinema' keeps its name."""
    m = re.fullmatch(r"cinema\s+(\d+)", name.strip(), re.I)
    return f"Screen {m.group(1)}" if m else name.strip()


def parse_nueplex(page: str, cinema: str, day: date) -> list[Listing]:
    out, hall, when = [], None, None
    for m in _NP_TOKEN.finditer(page):
        if m.group("hall"):
            hall, when = _clean(m.group("hall")), None
        elif m.group("time"):
            when = _clock(day, m.group("time"))
        elif m.group("title") and hall and when:
            out.append(Listing(cinema, nueplex_hall(hall), hall, _clean(m.group("title")), when, day))
            when = None
    return out


def read_nueplex(days: list[date]) -> SiteResult:
    result = SiteResult("Nueplex", list(NUEPLEX_BRANCHES.values()))
    try:
        for branch, cinema in NUEPLEX_BRANCHES.items():
            with _client() as http:            # a fresh cookie jar per branch
                http.get(f"{NUEPLEX}/").raise_for_status()
                ajax = {"X-Requested-With": "XMLHttpRequest"}
                http.post(f"{NUEPLEX}//branch", data={"branch": branch}, headers=ajax).raise_for_status()
                for day in days:
                    time.sleep(PAUSE)
                    res = http.post(f"{NUEPLEX}/showtime.html", headers=ajax,
                                    data={"showDateTime": day.isoformat(), "showMovie": "All", "showCinema": "All"})
                    res.raise_for_status()
                    listings = parse_nueplex(res.text, cinema, day)
                    result.listings += listings
                    if listings:
                        result.days.add((cinema, day))
    except Exception as exc:  # noqa: BLE001
        logger.exception("Reading Nueplex failed")
        result.error = f"{type(exc).__name__}: {exc}"[:300]
    return result


# ---------------------------------------------------------------- CineGold --
CINEGOLD = "https://www.cinegoldplex.com/api/get_schedules"
CINEGOLD_CINEMA = "Raiha CineGold Plex"
CINEGOLD_LOUNGES = {"6": "Gold Lounge", "7": "Red Lounge"}
_CG_SECTION = re.compile(r'<div class="row align-items-center movie-section">(.*?)(?=<div class="row align-items-center movie-section">|$)', re.S)
_CG_TITLE = re.compile(r'<div class="show-popup-title"><p>(.*?)<span class="watch-lang">(.*?)</span>', re.S)
_CG_TIME = re.compile(r"<a[^>]*>\s*(\d{1,2}:\d{2}\s*[ap]m)\s*</a>", re.I)


def parse_cinegold(page: str, lounge: str, day: date) -> list[Listing]:
    out = []
    for section in _CG_SECTION.findall(page):
        m = _CG_TITLE.search(section)
        if not m:
            continue
        title, lang = _clean(m.group(1)), _clean(m.group(2))
        full = f"{title} ({lang})" if lang else title
        for t in _CG_TIME.findall(section):
            out.append(Listing(CINEGOLD_CINEMA, lounge, lounge, full, _clock(day, t), day))
    return out


def read_cinegold(days: list[date]) -> SiteResult:
    result = SiteResult("CineGold", [CINEGOLD_CINEMA])
    try:
        with _client() as http:
            for lounge_id, lounge in CINEGOLD_LOUNGES.items():
                for day in days:
                    time.sleep(PAUSE)
                    res = http.post(CINEGOLD, headers={"X-Requested-With": "XMLHttpRequest"},
                                    data={"branchId": "3", "loungeId": lounge_id, "showDate": day.isoformat()})
                    res.raise_for_status()
                    body = res.json()
                    if body.get("status") != "success":
                        continue
                    listings = parse_cinegold(body.get("message") or "", lounge, day)
                    result.listings += listings
                    if listings:
                        result.days.add((CINEGOLD_CINEMA, day))
    except Exception as exc:  # noqa: BLE001
        logger.exception("Reading CineGold failed")
        result.error = f"{type(exc).__name__}: {exc}"[:300]
    return result


def read_all(today: date, days_ahead: int = 7) -> list[SiteResult]:
    days = [today + timedelta(days=i) for i in range(days_ahead + 1)]
    return [read_cinepax(), read_nueplex(days), read_cinegold(days)]
