"""Generate migrations/013_lineup_nov_20_2026.sql: films and showtimes for 20-26 Nov 2026.

Gathered on 18 Nov 2026 from the cinemas' own websites:
  * Nueplex (nueplex.com): DHA and Askari IV showtimes 18-22 Nov, coming soon list
  * Cinepax (web.cinepax.com, Ocean Mall): showtimes 18-26 Nov, runtimes, ratings,
    posters, upcoming releases
  * Raiha CineGold Plex (cinegoldplex.com, Karachi): Red and Gold Lounge showtimes
    18-19 Nov (its Platinum Lounge is not on MovieBuddy)

What the migration does:
  * adds the new films and moves released ones from "coming soon" to "now showing"
  * fixes release dates/runtimes the cinemas now publish; archives films no
    longer playing at any of our cinemas
  * schedules 20-26 Nov exactly as published where a cinema has published it.
    Nueplex and CineGold only publish a few days ahead and only the newest
    releases for later days, so screens they have not published yet repeat
    their last published day (weekdays repeat Friday's times). Times after
    midnight belong to the next day.
  * every slot is skipped if it would overlap a show already in that hall

Left out: Kafirun (Urdu dubbed) at Askari IV, because no runtime is published
anywhere; small titles without details (Rinrada, Sanjog, Saraab, Daudaak...).

    python database/tools/build_lineup_nov20.py
"""

from datetime import date, datetime, timedelta
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "migrations" / "013_lineup_nov_20_2026.sql"
CINEPAX = "https://cinepax.com/CDN/media/entity/get/FilmPosterGraphic/"
CLEANING = 20  # minutes between shows, as everywhere else on MovieBuddy

# ------------------------------------------------------------------ films --
# slug: (title, synopsis, minutes, certificate, language, genres, director, cast, release, status, poster)
NEW_FILMS = {
    "ghost-soldier": (
        "Ghost Soldier",
        "A weapon systems engineer and former Green Beret protects his Wyoming neighbours against a ruthless corporation threatening their rural community.",
        90, "PG-13", "English", ["Action", "Thriller"], "William Eubank",
        ["Jim Caviezel", "Garret Dillahunt", "Olivia Thirlby", "Shea Whigham", "Beau Knapp"],
        "2026-11-13", "now_showing", CINEPAX + "HO00002518"),
    "godzilla-minus-zero": (
        "Godzilla Minus Zero",
        "Set in 1949, the Shikishima family faces a new catastrophe two years after surviving their first ordeal with the legendary monster. Japanese with English subtitles.",
        135, "PG-13", "Japanese", ["Action", "Drama", "Sci-Fi", "Thriller"], "Takashi Yamazaki",
        ["Minami Hamabe", "Ryunosuke Kamiki"],
        "2026-11-20", "now_showing", CINEPAX + "HO00002539"),
    "belkis": (
        "Belkis",
        "Left homeless after a dark tragedy, three orphaned sisters seek shelter with a mysterious witch named Belkis, only to bring a malevolent force into her home. Turkish horror, dubbed in Urdu.",
        85, "R", "Urdu (dubbed)", ["Horror"], "Mert Uzunmehmet",
        ["Elif Sayrac", "Ecem Dogru", "Ilayda Ciloglu"],
        "2026-11-20", "now_showing", CINEPAX + "HO00002514"),
    "victorian-psycho": (
        "Victorian Psycho",
        "In 1858 an eccentric young governess, Winifred Notty, arrives at the remote gothic manor Ensor House. Soon the staff begin to disappear.",
        100, "R", "English", ["Comedy", "Horror", "Thriller"], "Zachary Wigon",
        ["Maika Monroe", "Thomasin McKenzie", "Jason Isaacs"],
        "2026-11-20", "now_showing", CINEPAX + "HO00002469"),
    "resident-evil": (
        "Resident Evil",
        "A hapless courier delivering a package to a remote hospital is caught in an outbreak and must fight through hordes of mutated creatures to survive.",
        90, "R", "English", ["Action", "Horror"], None, [],
        "2026-09-18", "now_showing", CINEPAX + "HO00002450"),
    "other-mommy": (
        "Other Mommy",
        "Bela, an 8-year-old girl in a home with marital problems, confronts a sinister entity from her closet that she calls Other Mommy.",
        93, "R", "English", ["Horror"], None, [],
        "2026-10-09", "now_showing", CINEPAX + "HO00002495"),
    "soy": (
        "Soy",
        "Sixty years after a tomb raid in Egypt unleashed an ancient curse, a dying man summons his grandson to the dark Istanbul mansion where it imprisoned him. Turkish with English subtitles.",
        95, "R", "Turkish", ["Horror"], None, [],
        "2026-11-06", "now_showing", CINEPAX + "HO00002499"),
    "spider-man-brand-new-day": (
        "Spider-Man: Brand New Day",
        "A forgotten Peter Parker lives alone as a full-time Spider-Man until mounting pressure triggers a dangerous change and a powerful new enemy emerges.",
        150, "PG-13", "English", ["Action", "Adventure"], None, [],
        "2026-07-31", "now_showing", CINEPAX + "HO00002257"),
    # coming soon
    "paper-tiger": (
        "Paper Tiger",
        "Two brothers chasing the American Dream get entangled in a dangerous Russian mafia scheme that terrorises their family.",
        115, "R", "English", ["Crime", "Drama", "Thriller"], "James Gray",
        ["Adam Driver", "Scarlett Johansson", "Miles Teller"],
        "2026-11-27", "coming_soon", CINEPAX + "HO00002522"),
    "behemoth": (
        "Behemoth",
        "A musician from a family of musicians returns to Los Angeles: a love letter to film music and the people who make it.",
        120, "R", "English", ["Drama", "Music"], "Tony Gilroy",
        ["Pedro Pascal", "Olivia Wilde", "Eva Victor"],
        "2026-12-04", "coming_soon", CINEPAX + "HO00002550"),
    "the-surrender": (
        "The Surrender",
        "After a family patriarch dies, a grieving mother and her sceptical daughter perform a brutal resurrection ritual that unleashes horrors inside their home.",
        96, "R", "English", ["Drama", "Horror", "Thriller"], "Julia Max",
        ["Colby Minifie", "Kate Burton", "Chelsea Alden"],
        "2026-12-04", "coming_soon", CINEPAX + "HO00002544"),
    "violent-night-2": (
        "Violent Night 2",
        "Trapped in a collapsing New Jersey mall and cut off from the North Pole, Santa Claus deals out violent justice to a ruthless crime lord.",
        110, "R", "English", ["Action", "Comedy"], "Tommy Wirkola",
        ["David Harbour", "Kristen Bell", "Jared Harris"],
        "2026-12-04", "coming_soon", CINEPAX + "HO00002549"),
    "inherit": (
        "Inherit",
        "A wealthy family's polished exterior crumbles when an ancient centipede spirit infiltrates their bloodline.",
        None, "R", "Thai", ["Horror", "Thriller"], "Banjong Pisanthanakun",
        ["Davika Hoorne", "Thitiya Jirapornsilp"],
        "2026-12-04", "coming_soon", None),
    "dune-part-three": (
        "Dune: Part Three",
        "Emperor Paul Atreides faces the fallout of his rise to power as political plots and a galaxy-wide holy war endanger the future only he can see.",
        140, "PG-13", "English", ["Action", "Drama", "Sci-Fi"], "Denis Villeneuve",
        ["Timothee Chalamet", "Zendaya", "Rebecca Ferguson"],
        "2026-12-18", "coming_soon", CINEPAX + "HO00002454"),
    "shrek-5": (
        "Shrek 5",
        "Shrek, Fiona and Donkey are back in the next chapter of the fairy-tale comedy.",
        None, "PG", "English", ["Animation", "Adventure", "Comedy"], "Walt Dohrn, Conrad Vernon",
        ["Mike Myers", "Cameron Diaz", "Eddie Murphy"],
        "2026-12-25", "coming_soon", None),
}

# Existing films: what the cinemas publish now (None = leave as it is)
# slug: (status, release_date, duration_minutes, poster_url)
UPDATES = {
    "ebenezer": ("now_showing", "2026-11-13", None, None),
    "i-play-rocky": ("now_showing", "2026-11-13", None, None),
    "how-to-rob-a-bank": ("now_showing", "2026-11-13", None, None),
    "wildwood": ("now_showing", "2026-11-13", None, None),
    "the-canvas": ("now_showing", "2026-11-13", None, None),
    "the-hunger-games-sunrise-on-the-reaping": ("now_showing", "2026-11-20", 158, None),
    "focker-in-law": ("coming_soon", "2026-11-27", 105, None),
    "hershey": ("coming_soon", "2026-11-27", 110, None),
    "hexed": ("coming_soon", "2026-11-27", 100, None),
    "babilin-laneti": ("coming_soon", "2026-11-27", 80, CINEPAX + "HO00002543"),
    "avengers-doomsday": ("coming_soon", "2026-12-18", 165, None),
    # no longer showing at any of our cinemas
    "drummer-boy": ("archived", None, None, None),
    "ghost-school": ("archived", None, None, None),
    "the-colour-of-my-heart": ("archived", None, None, None),
}

# Runtime used to work out when each show ends
RUNTIME = {
    "ebenezer": 116, "i-play-rocky": 128, "how-to-rob-a-bank": 122, "wildwood": 132,
    "the-canvas": 80, "clayface": 120, "street-fighter": 119, "the-cat-in-the-hat": 100,
    "the-hunger-games-sunrise-on-the-reaping": 158,
    **{slug: f[2] for slug, f in NEW_FILMS.items() if f[2]},
}

# ------------------------------------------------------------- showtimes --
NAMES = {
    "Ebenezer": "ebenezer", "I Play Rocky": "i-play-rocky", "How to Rob a Bank": "how-to-rob-a-bank",
    "Wildwood": "wildwood", "The Canvas": "the-canvas", "Clayface": "clayface",
    "Street Fighter": "street-fighter", "The Cat in the Hat": "the-cat-in-the-hat",
    "The Hunger Games: Sunrise on the Reaping": "the-hunger-games-sunrise-on-the-reaping",
    "Ghost Soldier": "ghost-soldier", "Godzilla Minus Zero": "godzilla-minus-zero", "Belkis": "belkis",
    "Victorian Psycho": "victorian-psycho", "Resident Evil": "resident-evil", "Other Mommy": "other-mommy",
    "Soy": "soy", "Spider-Man: Brand New Day": "spider-man-brand-new-day",
}

DAYS = [date(2026, 11, 20) + timedelta(days=i) for i in range(7)]  # Fri 20 - Thu 26 Nov


def slots(text):
    """'15:00 Godzilla Minus Zero, 17:40 ...' -> [('15:00', slug), ...]"""
    out = []
    for item in text.split(","):
        time, title = item.strip().split(" ", 1)
        out.append((time, NAMES[title.strip()]))
    return out


# (cinema, our hall) -> {weekday pattern}: Nueplex/CineGold publish only a few days
NUEPLEX_DHA = {
    "Screen 2": {
        "fri": "15:00 Godzilla Minus Zero, 17:40 Godzilla Minus Zero, 20:20 Godzilla Minus Zero, 23:00 Godzilla Minus Zero",
        "sat": "12:30 Godzilla Minus Zero, 15:10 Godzilla Minus Zero, 17:50 Godzilla Minus Zero, 20:30 Godzilla Minus Zero, 23:10 Godzilla Minus Zero",
    },
    "Screen 3": {
        "fri": "15:10 The Hunger Games: Sunrise on the Reaping, 18:15 Ebenezer, 20:35 The Hunger Games: Sunrise on the Reaping",
        "sat": "12:40 The Hunger Games: Sunrise on the Reaping, 15:45 I Play Rocky, 18:20 The Hunger Games: Sunrise on the Reaping",
        "sun": "12:40 The Hunger Games: Sunrise on the Reaping, 15:45 Ebenezer, 18:05 The Hunger Games: Sunrise on the Reaping",
    },
    "Screen 4": {
        "fri": "15:20 Victorian Psycho, 17:30 Belkis, 19:20 I Play Rocky",
        "sat": "12:50 Victorian Psycho, 15:00 Belkis, 16:50 Ebenezer",
        "sun": "12:50 Victorian Psycho, 15:00 Belkis, 16:50 I Play Rocky",
    },
    # not published past 19 Nov: its 19 Nov programme continues
    "Royal Cinema": {
        "all": "15:00 Clayface, 17:10 The Cat in the Hat, 19:20 Ghost Soldier, 21:10 The Canvas, 22:50 Ebenezer",
    },
}
NUEPLEX_ASKARI = {
    "Screen 1": {
        "fri": "15:10 The Hunger Games: Sunrise on the Reaping, 18:15 Belkis, 20:05 The Hunger Games: Sunrise on the Reaping",
        "sat": "12:40 The Hunger Games: Sunrise on the Reaping, 15:45 Belkis, 17:35 The Hunger Games: Sunrise on the Reaping",
    },
    "Screen 3": {
        "fri": "15:20 Belkis, 17:10 Victorian Psycho",
        "sat": "12:50 Belkis, 14:40 Victorian Psycho",
    },
    "Screen 6": {
        "fri": "15:00 Godzilla Minus Zero, 17:40 Godzilla Minus Zero, 20:20 Godzilla Minus Zero, 23:00 Godzilla Minus Zero",
        "sat": "12:30 Godzilla Minus Zero, 15:10 Godzilla Minus Zero, 17:50 Godzilla Minus Zero, 20:30 Godzilla Minus Zero, 23:10 Godzilla Minus Zero",
    },
    # 19 Nov programmes continue (Kafirun slots left out)
    "Screen 7": {"all": "17:00 Wildwood, 19:35 Ebenezer, 21:55 Clayface"},
    "Screen 10": {"all": "15:00 Clayface, 17:15 Street Fighter, 19:40 Ghost Soldier, 21:35 Wildwood, 00:10 Ebenezer"},
    "Screen 11": {"all": "15:05 The Canvas, 16:50 I Play Rocky, 19:20 The Canvas, 23:05 I Play Rocky"},
}
CINEGOLD = {
    "Gold Lounge": {"all": "11:30 I Play Rocky, 14:00 Ebenezer, 16:15 I Play Rocky, 18:45 Ghost Soldier, 20:30 I Play Rocky, 23:00 Ebenezer, 01:15 I Play Rocky"},
    "Red Lounge": {"all": "11:15 Ghost Soldier, 13:00 I Play Rocky, 15:30 Wildwood, 18:00 Ebenezer, 20:15 I Play Rocky, 22:45 How to Rob a Bank, 01:00 Ebenezer"},
}

# Cinepax Ocean Mall publishes the whole week: date time | their screen | film
CINEPAX_SCREENS = {"GOLD-1": "The Gold 1", "GOLD-2": "The Gold 2", "PLATINUM": "The Platinum"}
CINEPAX_OCEAN = """
2026-11-20T15:00|PLATINUM|Street Fighter
2026-11-20T15:15|GOLD-2|Soy
2026-11-20T15:45|GOLD-1|The Hunger Games: Sunrise on the Reaping
2026-11-20T17:15|GOLD-2|Belkis
2026-11-20T17:30|PLATINUM|Godzilla Minus Zero
2026-11-20T19:00|GOLD-1|Resident Evil
2026-11-20T19:15|GOLD-2|Ebenezer
2026-11-20T20:15|PLATINUM|The Hunger Games: Sunrise on the Reaping
2026-11-20T21:00|GOLD-1|Godzilla Minus Zero
2026-11-20T21:30|GOLD-2|Belkis
2026-11-20T23:15|PLATINUM|Clayface
2026-11-20T23:30|GOLD-2|Belkis
2026-11-20T23:45|GOLD-1|Other Mommy
2026-11-21T13:00|GOLD-2|Belkis
2026-11-21T13:15|GOLD-1|Godzilla Minus Zero
2026-11-21T15:00|GOLD-2|Soy
2026-11-21T15:30|PLATINUM|Street Fighter
2026-11-21T16:00|GOLD-1|The Hunger Games: Sunrise on the Reaping
2026-11-21T17:15|GOLD-2|Belkis
2026-11-21T18:00|PLATINUM|Godzilla Minus Zero
2026-11-21T19:00|GOLD-1|Resident Evil
2026-11-21T19:15|GOLD-2|Ebenezer
2026-11-21T20:45|PLATINUM|The Hunger Games: Sunrise on the Reaping
2026-11-21T21:00|GOLD-1|Godzilla Minus Zero
2026-11-21T21:30|GOLD-2|Belkis
2026-11-21T23:30|GOLD-2|Belkis
2026-11-21T23:45|GOLD-1|Other Mommy
2026-11-21T23:45|PLATINUM|Clayface
2026-11-22T12:45|PLATINUM|Spider-Man: Brand New Day
2026-11-22T13:00|GOLD-2|Belkis
2026-11-22T13:15|GOLD-1|Godzilla Minus Zero
2026-11-22T15:00|GOLD-2|Soy
2026-11-22T15:30|PLATINUM|Street Fighter
2026-11-22T16:00|GOLD-1|The Hunger Games: Sunrise on the Reaping
2026-11-22T17:15|GOLD-2|Belkis
2026-11-22T18:00|PLATINUM|Godzilla Minus Zero
2026-11-22T19:00|GOLD-1|Resident Evil
2026-11-22T19:15|GOLD-2|Ebenezer
2026-11-22T20:45|PLATINUM|The Hunger Games: Sunrise on the Reaping
2026-11-22T21:00|GOLD-1|Godzilla Minus Zero
2026-11-22T21:30|GOLD-2|Belkis
2026-11-22T23:30|GOLD-2|Belkis
2026-11-22T23:45|GOLD-1|Other Mommy
2026-11-22T23:45|PLATINUM|Clayface
2026-11-23T13:00|PLATINUM|Spider-Man: Brand New Day
2026-11-23T13:15|GOLD-2|Belkis
2026-11-23T13:45|GOLD-1|Godzilla Minus Zero
2026-11-23T15:00|GOLD-2|The Hunger Games: Sunrise on the Reaping
2026-11-23T15:45|PLATINUM|Street Fighter
2026-11-23T16:30|GOLD-1|Resident Evil
2026-11-23T18:00|GOLD-2|Belkis
2026-11-23T18:15|PLATINUM|Ghost Soldier
2026-11-23T18:30|GOLD-1|Godzilla Minus Zero
2026-11-23T20:00|GOLD-2|The Hunger Games: Sunrise on the Reaping
2026-11-23T20:15|PLATINUM|Godzilla Minus Zero
2026-11-23T23:00|PLATINUM|Clayface
2026-11-23T23:15|GOLD-2|Belkis
2026-11-23T23:30|GOLD-1|Other Mommy
2026-11-24T12:45|GOLD-1|Godzilla Minus Zero
2026-11-24T13:00|PLATINUM|Spider-Man: Brand New Day
2026-11-24T13:15|GOLD-2|Belkis
2026-11-24T15:00|GOLD-2|The Hunger Games: Sunrise on the Reaping
2026-11-24T15:30|GOLD-1|Resident Evil
2026-11-24T15:45|PLATINUM|Street Fighter
2026-11-24T17:45|GOLD-1|The Hunger Games: Sunrise on the Reaping
2026-11-24T18:00|GOLD-2|Belkis
2026-11-24T18:15|PLATINUM|Ghost Soldier
2026-11-24T20:00|GOLD-2|The Hunger Games: Sunrise on the Reaping
2026-11-24T20:15|PLATINUM|Godzilla Minus Zero
2026-11-24T23:00|PLATINUM|Clayface
2026-11-24T23:15|GOLD-2|Belkis
2026-11-24T23:30|GOLD-1|Other Mommy
2026-11-25T12:45|GOLD-1|Godzilla Minus Zero
2026-11-25T13:00|PLATINUM|Spider-Man: Brand New Day
2026-11-25T13:15|GOLD-2|Belkis
2026-11-25T15:00|GOLD-2|The Hunger Games: Sunrise on the Reaping
2026-11-25T15:30|GOLD-1|Resident Evil
2026-11-25T15:45|PLATINUM|Street Fighter
2026-11-25T17:45|GOLD-1|The Hunger Games: Sunrise on the Reaping
2026-11-25T18:00|GOLD-2|Belkis
2026-11-25T18:15|PLATINUM|Ghost Soldier
2026-11-25T20:00|GOLD-2|The Hunger Games: Sunrise on the Reaping
2026-11-25T20:15|PLATINUM|Godzilla Minus Zero
2026-11-25T23:00|PLATINUM|Clayface
2026-11-25T23:15|GOLD-2|Belkis
2026-11-25T23:30|GOLD-1|Other Mommy
2026-11-26T12:45|GOLD-1|Godzilla Minus Zero
2026-11-26T13:00|PLATINUM|Spider-Man: Brand New Day
2026-11-26T13:15|GOLD-2|Belkis
2026-11-26T15:00|GOLD-2|The Hunger Games: Sunrise on the Reaping
2026-11-26T15:30|GOLD-1|Resident Evil
2026-11-26T15:45|PLATINUM|Street Fighter
2026-11-26T17:45|GOLD-1|The Hunger Games: Sunrise on the Reaping
2026-11-26T18:00|GOLD-2|Belkis
2026-11-26T18:15|PLATINUM|Ghost Soldier
2026-11-26T20:00|GOLD-2|The Hunger Games: Sunrise on the Reaping
2026-11-26T20:15|PLATINUM|Godzilla Minus Zero
2026-11-26T23:00|PLATINUM|Clayface
2026-11-26T23:15|GOLD-2|Belkis
2026-11-26T23:30|GOLD-1|Other Mommy
"""


def pattern_for(patterns, day):
    """Saturday/Sunday use their own published days; weekdays repeat Friday."""
    if "all" in patterns:
        return patterns["all"]
    if day.weekday() == 5:
        return patterns.get("sat") or patterns["fri"]
    if day.weekday() == 6:
        return patterns.get("sun") or patterns.get("sat") or patterns["fri"]
    return patterns["fri"]


def build_shows():
    """-> list of (cinema, hall, slug, start datetime) in Karachi time."""
    shows = []
    for cinema, halls in (("Nueplex Cinemas DHA", NUEPLEX_DHA),
                          ("Nueplex Cinemas Askari IV", NUEPLEX_ASKARI),
                          ("Raiha CineGold Plex", CINEGOLD)):
        for hall, patterns in halls.items():
            for day in DAYS:
                for hhmm, slug in slots(pattern_for(patterns, day)):
                    h, m = map(int, hhmm.split(":"))
                    start = datetime(day.year, day.month, day.day, h, m)
                    if h < 6:  # after midnight: the next calendar day
                        start += timedelta(days=1)
                    shows.append((cinema, hall, slug, start))
    for line in CINEPAX_OCEAN.strip().splitlines():
        when, screen, title = line.split("|")
        shows.append(("Cinepax Ocean Mall", CINEPAX_SCREENS[screen], NAMES[title],
                      datetime.fromisoformat(when)))
    return shows


def with_end_times(shows):
    """Give every show an end time: runtime + cleaning, but never past the next
    show in the same hall. A show that would truly overlap the previous one is dropped."""
    out = []
    by_hall = {}
    for s in shows:
        by_hall.setdefault((s[0], s[1]), []).append(s)
    for key, items in by_hall.items():
        items.sort(key=lambda s: s[3])
        last_end = None
        for i, (cinema, hall, slug, start) in enumerate(items):
            runtime_end = start + timedelta(minutes=RUNTIME[slug])
            if last_end and start < last_end:
                print(f"  dropped {cinema} / {hall} {start:%d %b %H:%M} {slug}: overlaps the show before")
                continue
            end = start + timedelta(minutes=RUNTIME[slug] + CLEANING)
            nxt = items[i + 1][3] if i + 1 < len(items) else None
            if nxt and nxt < end:
                end = max(runtime_end, nxt)
            out.append((cinema, hall, slug, start, end))
            last_end = end
    return out


# ------------------------------------------------------------------- SQL --
def q(v):
    if v is None:
        return "NULL"
    if isinstance(v, int):
        return str(v)
    return "'" + str(v).replace("'", "''") + "'"


def arr(items):
    if not items:
        return "'{}'"
    return "'{" + ",".join('"' + x.replace('"', '') + '"' for x in items) + "}'"


def ts(dt):
    return f"'{dt:%Y-%m-%d %H:%M}+05'"


def main():
    shows = with_end_times(build_shows())
    lines = [
        "-- =============================================================================",
        "-- Migration 013: line-up and showtimes for 20-26 Nov 2026, from the cinemas'",
        "-- own websites (nueplex.com, web.cinepax.com, cinegoldplex.com) on 18 Nov 2026.",
        "-- GENERATED by database/tools/build_lineup_nov20.py - edit that, not this file.",
        "-- Safe to run again: films are upserted, and a show is only added if its hall",
        "-- has nothing else at that time.",
        "--",
        "--   psql -U postgres -d moviebuddy -f migrations/013_lineup_nov_20_2026.sql",
        "-- =============================================================================",
        "",
        "BEGIN;",
        "",
        "-- ---------------------------------------------------------------- new films --",
        "INSERT INTO movies (slug, title, synopsis, duration_minutes, certificate, language, genres,",
        "                    director, cast_members, release_date, status, poster_url)",
        "VALUES",
    ]
    values = []
    for slug, (title, syn, mins, cert, lang, genres, director, cast, rel, status, poster) in NEW_FILMS.items():
        values.append(
            f"  ({q(slug)}, {q(title)},\n   {q(syn)},\n   {q(mins)}, {q(cert)}, {q(lang)}, {arr(genres)}, "
            f"{q(director)}, {arr(cast)}, {q(rel)}, {q(status)}, {q(poster)})"
        )
    lines.append(",\n".join(values))
    lines += [
        "ON CONFLICT (slug) DO UPDATE SET",
        "  status = EXCLUDED.status, release_date = EXCLUDED.release_date,",
        "  duration_minutes = COALESCE(EXCLUDED.duration_minutes, movies.duration_minutes),",
        "  poster_url = COALESCE(movies.poster_url, EXCLUDED.poster_url);",
        "",
        "-- ------------------------------------------- films the cinemas have updated --",
    ]
    for slug, (status, rel, mins, poster) in UPDATES.items():
        sets = [f"status = {q(status)}"]
        if rel:
            sets.append(f"release_date = {q(rel)}")
        if mins:
            sets.append(f"duration_minutes = {mins}")
        if poster:
            sets.append(f"poster_url = COALESCE(poster_url, {q(poster)})")
        lines.append(f"UPDATE movies SET {', '.join(sets)} WHERE slug = {q(slug)};")
    lines += [
        "",
        "-- ---------------------------------------------------------------- showtimes --",
        "CREATE TEMP TABLE lineup_slots (cinema_name text, hall_name text, movie_slug text,",
        "                                 starts_at timestamptz, ends_at timestamptz) ON COMMIT DROP;",
        "INSERT INTO lineup_slots VALUES",
        ",\n".join(f"  ({q(c)}, {q(h)}, {q(s)}, {ts(a)}, {ts(b)})" for c, h, s, a, b in shows) + ";",
        "",
        "-- price: what that hall charged most recently (900 / 1000 for halls without shows yet)",
        "INSERT INTO shows (movie_id, hall_id, starts_at, ends_at, base_price)",
        "SELECT m.id, h.id, ls.starts_at, ls.ends_at,",
        "       COALESCE((SELECT s.base_price FROM shows s WHERE s.hall_id = h.id ORDER BY s.starts_at DESC LIMIT 1),",
        "                CASE h.hall_type WHEN 'vip' THEN 1000 ELSE 900 END)",
        "FROM lineup_slots ls",
        "JOIN movies  m ON m.slug = ls.movie_slug",
        "JOIN cinemas c ON c.name = ls.cinema_name",
        "JOIN halls   h ON h.cinema_id = c.id AND h.name = ls.hall_name",
        "WHERE NOT EXISTS (",
        "  SELECT 1 FROM shows s",
        "  WHERE s.hall_id = h.id AND s.status <> 'cancelled'",
        "    AND tstzrange(s.starts_at, s.ends_at, '[)') && tstzrange(ls.starts_at, ls.ends_at, '[)')",
        ");",
        "",
        "SELECT status, count(*) AS films FROM movies GROUP BY status ORDER BY status;",
        "SELECT count(*) AS upcoming_shows FROM shows WHERE status = 'scheduled' AND starts_at > now();",
        "",
        "COMMIT;",
        "",
    ]
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {OUT.name}: {len(NEW_FILMS)} new films, {len(UPDATES)} updated, {len(shows)} shows")


if __name__ == "__main__":
    main()
