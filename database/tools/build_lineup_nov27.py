"""Generate migrations/016_lineup_nov_27_2026.sql: films and showtimes for 26 Nov - 3 Dec 2026.

Gathered on 25 Nov 2026 (about 9-10 pm) from the cinemas' own websites:
  * Nueplex (nueplex.com): DHA showtimes 26-29 Nov, Askari IV 26 Nov
  * Cinepax (web.cinepax.com, Ocean Mall): showtimes 26-30 Nov (Sunday 29 not
    published yet), runtimes, ratings, posters, upcoming releases
  * Raiha CineGold Plex (cinegoldplex.com, Karachi): Red and Gold Lounge
    showtimes for 26 Nov (later days not published yet)

What the migration does:
  * moves this Friday's releases (Paper Tiger, Hexed, Hershey, Focker-in-Law,
    Babil'in Laneti) to "now showing", adds the newly announced films to
    "coming soon" and archives films no cinema of ours is playing any more
  * clears our own guessed future shows from 26 Nov on that nobody has booked,
    then schedules 26 Nov - 3 Dec exactly as the cinemas publish it. Where a
    cinema has not published a day yet, it repeats its latest published
    programme (Cinepax: Sunday repeats Saturday, Tuesday-Thursday repeat Monday;
    Nueplex DHA: Monday-Thursday repeat Friday; Askari IV and CineGold repeat
    Thursday 26 Nov). Times after midnight belong to the next calendar day.
  * every slot is skipped if it would overlap a show already in that hall

Left out: Kafirun (Urdu dubbed) at Askari IV, because no runtime is published.

    python database/tools/build_lineup_nov27.py
"""

from datetime import date, datetime, timedelta
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "migrations" / "016_lineup_nov_27_2026.sql"
CINEPAX = "https://cinepax.com/CDN/media/entity/get/FilmPosterGraphic/"
CLEANING = 20  # minutes between shows, as everywhere else on MovieBuddy
FIRST_DAY = date(2026, 11, 26)
DAYS = [FIRST_DAY + timedelta(days=i) for i in range(8)]  # Thu 26 Nov - Thu 3 Dec

# ------------------------------------------------------------------ films --
# New films (all coming soon), from Cinepax's upcoming list
# slug: (title, synopsis, minutes, certificate, language, genres, cast, release, poster)
NEW_FILMS = {
    "rinrada": (
        "Rinrada",
        "Before the final flower of the afterlife withers, a vengeful spirit hunts her victims across every platform. Thai horror, shown with English subtitles and Urdu dubbed.",
        120, "R", "Thai", ["Horror"], [], "2026-12-04", CINEPAX + "HO00002547"),
    "curse-of-crom-2": (
        "Curse of Crom 2: Crom's Fury",
        "A man must save his step-daughter from an ancient Irish monster with the help of her deadbeat boyfriend, while battling an army of slimy creatures running amok.",
        100, "R", "English", ["Horror", "Comedy"],
        ["Colin Cunningham", "Tanner Gillman", "Monica Moore Smith", "Halem Medina", "Ariana Bagley"],
        "2026-12-11", CINEPAX + "HO00002545"),
    "daudaak": (
        "Daudaak",
        "An aspiring 400-metre athlete dreams of becoming a national champion, until he is accused of murder and must fight to prove his innocence and make a comeback.",
        115, "PG", "Punjabi", ["Drama", "Sport"], [], "2026-12-18", CINEPAX + "HO00002511"),
    "musa-kalimullah": (
        "Musa Kalimullah: Be Vaght-e Tolue",
        "The pharaoh dreams of a destroyer gathering up his kingdom, and is warned that a baby about to be born must be stopped. Persian, also shown Urdu dubbed.",
        140, "PG-13", "Persian", ["Drama", "History"], [], "2026-12-18", CINEPAX + "HO00002327"),
    "the-doll-ghawiah": (
        "The Doll: Ghawiah",
        "A family moves from Jakarta to Bandung in 1988 and faces supernatural terror from a haunted doll named Ghawiah.",
        110, "R", "Indonesian", ["Horror"], [], "2026-12-25", CINEPAX + "HO00002515"),
    "jumanji-open-world": (
        "Jumanji: Open World",
        "The players have escaped the ever-changing jungles of Jumanji, but this time the game breaks free of its console and unleashes chaos into our world.",
        120, "PG", "English", ["Action", "Adventure", "Comedy"], [], "2026-12-25", CINEPAX + "HO00002555"),
    "saraab": (
        "Saraab",
        "A drama about the stigma around men's mental health: as one man's emotional turmoil grows, he must confront the pain he has buried for years.",
        115, "PG", "Persian", ["Drama"],
        ["Naser Malek Motiee", "Marjan", "Garshasb Raoufi", "Shahla Riahi", "Ali Miri"],
        "2027-01-08", CINEPAX + "HO00002546"),
}

# Existing films: what the cinemas publish now (None = leave as it is)
# slug: (status, release_date, duration_minutes, poster_url)
UPDATES = {
    "paper-tiger": ("now_showing", "2026-11-27", 115, None),
    "hexed": ("now_showing", "2026-11-27", 100, CINEPAX + "HO00002551"),
    "hershey": ("now_showing", "2026-11-27", 110, CINEPAX + "HO00002521"),
    "focker-in-law": ("now_showing", "2026-11-27", 105, CINEPAX + "HO00002524"),
    "babilin-laneti": ("now_showing", "2026-11-27", 80, None),
    "inherit": ("coming_soon", "2026-12-04", 125, CINEPAX + "HO00002553"),
    "the-surrender": ("coming_soon", "2026-12-04", 95, None),
    "avengers-doomsday": ("coming_soon", "2026-12-18", 150, None),
    "dune-part-three": ("coming_soon", "2026-12-18", 150, None),
    # no longer showing at any of our cinemas
    "hope": ("archived", None, None, None),
    "how-to-rob-a-bank": ("archived", None, None, None),
    "soy": ("archived", None, None, None),
    "the-cat-in-the-hat": ("archived", None, None, None),
    "wildwood": ("archived", None, None, None),
}

# Runtime used to work out when each show ends
RUNTIME = {
    "belkis": 85, "godzilla-minus-zero": 135, "the-hunger-games-sunrise-on-the-reaping": 158,
    "clayface": 120, "i-play-rocky": 128, "ebenezer": 116, "the-canvas": 80, "ghost-soldier": 90,
    "spider-man-brand-new-day": 150, "street-fighter": 119, "resident-evil": 90,
    "victorian-psycho": 100, "paper-tiger": 115, "hexed": 100, "hershey": 110,
    "focker-in-law": 105, "babilin-laneti": 80,
}

# The cinemas' own titles -> our films (None = not on MovieBuddy)
NAMES = {
    "the hunger games: sunrise on the reaping": "the-hunger-games-sunrise-on-the-reaping",
    "godzilla minus zero (japanese with english subtitles)": "godzilla-minus-zero",
    "godzilla minus zero (japanes with eng subtitles)": "godzilla-minus-zero",
    "belkis (urdu dubbed)": "belkis", "18+belkis (turkish urdu dubbed)": "belkis",
    "babil'in laneti (urdu dubbed)": "babilin-laneti", "18+babil in laneti (urdu dubbed)": "babilin-laneti",
    "i play rocky": "i-play-rocky", "ebenezer": "ebenezer", "clayface": "clayface",
    "18+clayface (english)": "clayface", "the canvas": "the-canvas", "paper tiger": "paper-tiger",
    "hexed": "hexed", "hexed (3d eng)": "hexed", "hershey": "hershey", "focker-in-law": "focker-in-law",
    "victorian psycho": "victorian-psycho", "18+victorian psycho": "victorian-psycho",
    "ghost soldier": "ghost-soldier", "spider-man: brand new day (2d eng)": "spider-man-brand-new-day",
    "street fighter (english)": "street-fighter", "18+resident evil (english)": "resident-evil",
    "kafirun (urdu dubbed)": None,
}

# ------------------------------------------------------------- showtimes --
# Cinepax Ocean Mall: business day | start | their screen | film
CINEPAX_SCREENS = {"GOLD-1": "The Gold 1", "GOLD-2": "The Gold 2", "PLATINUM": "The Platinum"}
CINEPAX_OCEAN = """
2026-11-26|2026-11-26T12:45|GOLD-1|Godzilla Minus Zero (Japanes With Eng Subtitles)
2026-11-26|2026-11-26T13:00|PLATINUM|Spider-Man: Brand New Day (2D Eng)
2026-11-26|2026-11-26T13:15|GOLD-2|18+Belkis (Turkish Urdu Dubbed)
2026-11-26|2026-11-26T15:00|GOLD-2|The Hunger Games: Sunrise on the Reaping
2026-11-26|2026-11-26T15:30|GOLD-1|18+Resident Evil (English)
2026-11-26|2026-11-26T15:45|PLATINUM|Street Fighter (English)
2026-11-26|2026-11-26T17:45|GOLD-1|The Hunger Games: Sunrise on the Reaping
2026-11-26|2026-11-26T18:00|GOLD-2|18+Belkis (Turkish Urdu Dubbed)
2026-11-26|2026-11-26T18:15|PLATINUM|Ghost Soldier
2026-11-26|2026-11-26T20:00|GOLD-2|The Hunger Games: Sunrise on the Reaping
2026-11-26|2026-11-26T20:15|PLATINUM|Godzilla Minus Zero (Japanes With Eng Subtitles)
2026-11-27|2026-11-27T15:00|GOLD-1|Hexed (3D Eng)
2026-11-27|2026-11-27T15:30|GOLD-2|Focker-in-Law
2026-11-27|2026-11-27T16:00|PLATINUM|The Hunger Games: Sunrise on the Reaping
2026-11-27|2026-11-27T17:00|GOLD-1|Hexed (3D Eng)
2026-11-27|2026-11-27T19:00|GOLD-1|Hershey
2026-11-27|2026-11-27T19:15|PLATINUM|18+Clayface (English)
2026-11-27|2026-11-27T20:00|GOLD-2|Paper Tiger
2026-11-27|2026-11-27T21:15|GOLD-1|The Hunger Games: Sunrise on the Reaping
2026-11-27|2026-11-27T21:30|PLATINUM|18+Victorian Psycho
2026-11-27|2026-11-27T22:30|GOLD-2|18+Belkis (Turkish Urdu Dubbed)
2026-11-27|2026-11-27T23:45|PLATINUM|Godzilla Minus Zero (Japanes With Eng Subtitles)
2026-11-27|2026-11-28T00:15|GOLD-1|18+Resident Evil (English)
2026-11-27|2026-11-28T00:30|GOLD-2|18+Babil in Laneti (Urdu Dubbed)
2026-11-28|2026-11-28T13:00|PLATINUM|Godzilla Minus Zero (Japanes With Eng Subtitles)
2026-11-28|2026-11-28T13:30|GOLD-1|Hexed (3D Eng)
2026-11-28|2026-11-28T15:15|GOLD-2|18+Victorian Psycho
2026-11-28|2026-11-28T15:45|GOLD-1|Hexed (3D Eng)
2026-11-28|2026-11-28T17:30|GOLD-2|18+Belkis (Turkish Urdu Dubbed)
2026-11-28|2026-11-28T18:00|GOLD-1|Hershey
2026-11-28|2026-11-28T19:00|PLATINUM|Focker-in-Law
2026-11-28|2026-11-28T19:30|GOLD-2|Paper Tiger
2026-11-28|2026-11-28T20:30|GOLD-1|The Hunger Games: Sunrise on the Reaping
2026-11-28|2026-11-28T21:15|PLATINUM|18+Victorian Psycho
2026-11-28|2026-11-28T22:00|GOLD-2|18+Belkis (Turkish Urdu Dubbed)
2026-11-28|2026-11-28T23:30|PLATINUM|Godzilla Minus Zero (Japanes With Eng Subtitles)
2026-11-28|2026-11-28T23:45|GOLD-1|18+Resident Evil (English)
2026-11-28|2026-11-29T00:00|GOLD-2|18+Babil in Laneti (Urdu Dubbed)
2026-11-30|2026-11-30T12:45|PLATINUM|Godzilla Minus Zero (Japanes With Eng Subtitles)
2026-11-30|2026-11-30T13:00|GOLD-2|18+Belkis (Turkish Urdu Dubbed)
2026-11-30|2026-11-30T14:00|GOLD-1|Hexed (3D Eng)
2026-11-30|2026-11-30T15:00|GOLD-2|18+Babil in Laneti (Urdu Dubbed)
2026-11-30|2026-11-30T15:30|PLATINUM|The Hunger Games: Sunrise on the Reaping
2026-11-30|2026-11-30T16:15|GOLD-1|Hexed (3D Eng)
2026-11-30|2026-11-30T17:00|GOLD-2|18+Belkis (Turkish Urdu Dubbed)
2026-11-30|2026-11-30T18:30|PLATINUM|Focker-in-Law
2026-11-30|2026-11-30T18:45|GOLD-1|Hershey
2026-11-30|2026-11-30T19:00|GOLD-2|Paper Tiger
2026-11-30|2026-11-30T20:45|PLATINUM|18+Victorian Psycho
2026-11-30|2026-11-30T21:30|GOLD-2|18+Belkis (Turkish Urdu Dubbed)
2026-11-30|2026-11-30T22:45|PLATINUM|Godzilla Minus Zero (Japanes With Eng Subtitles)
2026-11-30|2026-11-30T23:15|GOLD-1|18+Resident Evil (English)
2026-11-30|2026-11-30T23:30|GOLD-2|18+Babil in Laneti (Urdu Dubbed)
"""

# Nueplex: (site, business day, their hall) -> 'HH:MM film, ...' (after midnight = next day)
NUEPLEX = {
    ('DHA', '2026-11-26', 'Cinema 3'): '15:00 The Hunger Games: Sunrise on the Reaping, 18:05 Godzilla Minus Zero (Japanese with English Subtitles), 20:45 The Hunger Games: Sunrise on the Reaping, 23:50 The Hunger Games: Sunrise on the Reaping',
    ('DHA', '2026-11-26', 'Royal Cinema'): '15:00 I Play Rocky, 17:30 The Hunger Games: Sunrise on the Reaping, 20:30 Godzilla Minus Zero (Japanese with English Subtitles), 23:05 Belkis (Urdu Dubbed), 00:50 Godzilla Minus Zero (Japanese with English Subtitles)',
    ('DHA', '2026-11-27', 'Cinema 1'): '15:30 Paper Tiger, 17:50 Hexed, 20:00 The Hunger Games: Sunrise on the Reaping, 23:05 The Hunger Games: Sunrise on the Reaping',
    ('DHA', '2026-11-27', 'Cinema 3'): '15:00 The Hunger Games: Sunrise on the Reaping, 18:05 The Hunger Games: Sunrise on the Reaping, 21:10 Paper Tiger, 23:30 Paper Tiger',
    ('DHA', '2026-11-27', 'Cinema 4'): "15:10 Hexed, 17:20 Victorian Psycho, 19:30 Godzilla Minus Zero (Japanese with English Subtitles), 22:10 Babil'in Laneti (Urdu Dubbed), 23:50 Godzilla Minus Zero (Japanese with English Subtitles)",
    ('DHA', '2026-11-27', 'Royal Cinema'): "15:00 Focker-in-Law, 17:05 Hershey, 19:15 Hexed, 21:20 The Hunger Games: Sunrise on the Reaping, 00:20 Babil'in Laneti (Urdu Dubbed)",
    ('DHA', '2026-11-28', 'Cinema 1'): '15:15 The Hunger Games: Sunrise on the Reaping, 18:20 Hexed, 20:30 The Hunger Games: Sunrise on the Reaping, 23:35 Paper Tiger',
    ('DHA', '2026-11-28', 'Cinema 3'): '12:45 The Hunger Games: Sunrise on the Reaping, 15:50 Hexed, 18:00 The Hunger Games: Sunrise on the Reaping, 21:05 Paper Tiger, 23:25 The Hunger Games: Sunrise on the Reaping',
    ('DHA', '2026-11-28', 'Cinema 4'): "12:55 Hexed, 15:05 Paper Tiger, 17:25 Godzilla Minus Zero (Japanese with English Subtitles), 20:05 Victorian Psycho, 22:15 Babil'in Laneti (Urdu Dubbed), 23:55 Godzilla Minus Zero (Japanese with English Subtitles)",
    ('DHA', '2026-11-28', 'Royal Cinema'): "12:50 Paper Tiger, 15:05 Hershey, 17:15 Focker-in-Law, 19:20 Hexed, 21:25 The Hunger Games: Sunrise on the Reaping, 00:25 Babil'in Laneti (Urdu Dubbed)",
    ('DHA', '2026-11-29', 'Cinema 1'): '14:55 The Hunger Games: Sunrise on the Reaping, 18:00 Hexed, 20:10 The Hunger Games: Sunrise on the Reaping, 23:15 Paper Tiger',
    ('DHA', '2026-11-29', 'Cinema 3'): '12:30 The Hunger Games: Sunrise on the Reaping, 15:35 Hexed, 17:45 The Hunger Games: Sunrise on the Reaping, 20:50 Paper Tiger, 23:10 The Hunger Games: Sunrise on the Reaping',
    ('DHA', '2026-11-29', 'Cinema 4'): "12:40 Hexed, 14:50 Paper Tiger, 17:10 Godzilla Minus Zero (Japanese with English Subtitles), 19:50 Victorian Psycho, 22:00 Babil'in Laneti (Urdu Dubbed), 23:40 Godzilla Minus Zero (Japanese with English Subtitles)",
    ('DHA', '2026-11-29', 'Royal Cinema'): "12:35 Paper Tiger, 14:50 Hershey, 17:00 Hexed, 19:05 Focker-in-Law, 21:10 The Hunger Games: Sunrise on the Reaping, 00:10 Babil'in Laneti (Urdu Dubbed)",
    ('Askari IV', '2026-11-26', 'Cinema 7'): '15:10 Belkis (Urdu Dubbed), 17:00 Godzilla Minus Zero (Japanese with English Subtitles), 19:40 Belkis (Urdu Dubbed), 21:30 Godzilla Minus Zero (Japanese with English Subtitles), 00:10 Belkis (Urdu Dubbed)',
    ('Askari IV', '2026-11-26', 'Cinema 8'): '15:00 The Hunger Games: Sunrise on the Reaping, 18:05 The Hunger Games: Sunrise on the Reaping, 21:10 The Hunger Games: Sunrise on the Reaping, 00:15 The Hunger Games: Sunrise on the Reaping',
    ('Askari IV', '2026-11-26', 'Cinema 10'): '15:00 Godzilla Minus Zero (Japanese with English Subtitles), 17:40 Belkis (Urdu Dubbed), 19:30 Godzilla Minus Zero (Japanese with English Subtitles), 22:10 Belkis (Urdu Dubbed), 00:05 Godzilla Minus Zero (Japanese with English Subtitles)',
    ('Askari IV', '2026-11-26', 'Cinema 11'): '15:30 Clayface, 17:45 Kafirun (Urdu dubbed), 19:45 The Canvas, 21:30 Kafirun (Urdu dubbed), 23:30 Kafirun (Urdu dubbed)',
}
NUEPLEX_SITES = {"DHA": "Nueplex Cinemas DHA", "Askari IV": "Nueplex Cinemas Askari IV"}

# Raiha CineGold Plex, 26 Nov: lounge -> 'HH:MM film, ...'
CINEGOLD = {
    "Gold Lounge": "11:45 Godzilla Minus Zero (Japanese with English Subtitles), 14:15 Belkis (Urdu Dubbed), "
                   "16:15 Godzilla Minus Zero (Japanese with English Subtitles), 18:45 The Hunger Games: Sunrise on the Reaping, "
                   "21:45 Belkis (Urdu Dubbed), 23:45 The Hunger Games: Sunrise on the Reaping",
    "Red Lounge": "11:45 Belkis (Urdu Dubbed), 13:30 The Hunger Games: Sunrise on the Reaping, 16:30 Ebenezer, "
                  "18:30 Godzilla Minus Zero (Japanese with English Subtitles), 21:00 The Hunger Games: Sunrise on the Reaping, "
                  "00:00 Godzilla Minus Zero (Japanese with English Subtitles)",
}


def film(title):
    return NAMES[title.strip().lower()]


def slots(text):
    """'15:00 Paper Tiger, 17:50 Hexed' -> [('15:00', slug), ...] (films not on MovieBuddy left out)"""
    out = []
    for item in text.split(", "):
        hhmm, title = item.strip().split(" ", 1)
        slug = film(title)
        if slug:
            out.append((hhmm, slug))
    return out


def at(day, hhmm):
    h, m = map(int, hhmm.split(":"))
    start = datetime(day.year, day.month, day.day, h, m)
    return start + timedelta(days=1) if h < 6 else start  # after midnight: next calendar day


def nueplex_source_day(site, day):
    """Which published day a day uses: DHA Mon-Thu repeat Friday; Askari IV repeats Thursday."""
    published = sorted({d for s, d, _ in NUEPLEX if s == site})
    if day.isoformat() in published:
        return day.isoformat()
    if site == "DHA" and day.weekday() in (0, 1, 2, 3) and "2026-11-27" in published:
        return "2026-11-27"
    return published[-1] if site == "DHA" else published[0]


def build_shows():
    """-> list of (cinema, hall, slug, start datetime) in Karachi time."""
    shows = []
    for day in DAYS:
        for site, cinema in NUEPLEX_SITES.items():
            src = nueplex_source_day(site, day)
            for (s, d, hall), text in NUEPLEX.items():
                if s == site and d == src:
                    for hhmm, slug in slots(text):
                        shows.append((cinema, hall.replace("Cinema ", "Screen "), slug, at(day, hhmm)))
        for lounge, text in CINEGOLD.items():
            for hhmm, slug in slots(text):
                shows.append(("Raiha CineGold Plex", lounge, slug, at(day, hhmm)))

    cinepax = {}
    for line in CINEPAX_OCEAN.strip().splitlines():
        business, when, screen, title = line.split("|")
        cinepax.setdefault(business, []).append((datetime.fromisoformat(when), screen, title))
    for day in DAYS:
        key = day.isoformat()
        if key not in cinepax:  # Sunday repeats Saturday; Tue-Thu repeat Monday
            key = "2026-11-28" if day.weekday() == 6 else "2026-11-30"
        source_day = date.fromisoformat(key)
        for when, screen, title in cinepax[key]:
            slug = film(title)
            if slug:
                shows.append(("Cinepax Ocean Mall", CINEPAX_SCREENS[screen], slug, when + (day - source_day)))
    return shows


def with_end_times(shows):
    """Give every show an end time: runtime + cleaning, but never past the next
    show in the same hall. A show that would truly overlap the previous one is dropped."""
    out = []
    by_hall = {}
    for s in shows:
        by_hall.setdefault((s[0], s[1]), []).append(s)
    for items in by_hall.values():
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
        "-- Migration 016: line-up and showtimes for 26 Nov - 3 Dec 2026, from the cinemas'",
        "-- own websites (nueplex.com, web.cinepax.com, cinegoldplex.com) on 25 Nov 2026.",
        "-- GENERATED by database/tools/build_lineup_nov27.py - edit that, not this file.",
        "-- Safe to run again: films are upserted, unbooked future shows from 26 Nov are",
        "-- replaced, and a show is only added if its hall has nothing else at that time.",
        "--",
        "--   psql -U postgres -d moviebuddy -f migrations/016_lineup_nov_27_2026.sql",
        "-- =============================================================================",
        "",
        "BEGIN;",
        "",
        "-- ---------------------------------------------------------------- new films --",
        "INSERT INTO movies (slug, title, synopsis, duration_minutes, certificate, language, genres,",
        "                    cast_members, release_date, status, poster_url)",
        "VALUES",
    ]
    values = []
    for slug, (title, syn, mins, cert, lang, genres, cast, rel, poster) in NEW_FILMS.items():
        values.append(
            f"  ({q(slug)}, {q(title)},\n   {q(syn)},\n   {q(mins)}, {q(cert)}, {q(lang)}, {arr(genres)}, "
            f"{arr(cast)}, {q(rel)}, 'coming_soon', {q(poster)})"
        )
    lines.append(",\n".join(values))
    lines += [
        "ON CONFLICT (slug) DO UPDATE SET",
        "  release_date = EXCLUDED.release_date,",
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
        "-- ------------------------------------------- replace unbooked guessed shows --",
        "-- Future shows from 26 Nov that nobody has ever booked make way for the published",
        "-- times; shows with any booking (even a cancelled one) are kept.",
        f"DELETE FROM shows s WHERE s.starts_at >= {ts(datetime(FIRST_DAY.year, FIRST_DAY.month, FIRST_DAY.day, 6, 0))}",
        "  AND NOT EXISTS (SELECT 1 FROM bookings b WHERE b.show_id = s.id);",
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
