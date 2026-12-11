"""Generate migrations/020_lineup_dec_11_2026.sql: films and showtimes for 11 - 18 Dec 2026.

Gathered on 11 Dec 2026 from the cinemas' own websites:
  * Nueplex (nueplex.com): DHA and Askari IV showtimes for 11-13 Dec and the
    Avengers: Doomsday / Dune: Part Three opening day, 18 Dec
  * Cinepax (web.cinepax.com, Ocean Mall): showtimes 11, 12 and 14 Dec, a few
    sessions for 15-17 Dec, the 18 Dec opening day, runtimes, ratings, posters
    and upcoming releases
  * Raiha CineGold Plex (cinegoldplex.com, Karachi): Red and Gold Lounge
    showtimes for 11-17 Dec (18 Dec, the opening day, is left until they publish it)

What the migration does:
  * moves the films released on 4 and 11 Dec (Violent Night 2, The Surrender,
    Inherit, Curse of Crom 2) to "now showing", adds the newly announced films to
    "coming soon" and archives films no cinema of ours is playing any more
  * clears our own future shows that nobody has booked, then schedules
    11 - 18 Dec as the cinemas publish it (only shows that haven't started yet).
    Where a cinema has not published a day, it repeats a published one:
    Nueplex 14-17 Dec repeat Saturday 12 Dec; Cinepax Sunday 13 repeats Saturday,
    15-17 Dec repeat Monday 14. CineGold's 18 Dec is not guessed.
    Times after midnight belong to the next calendar day.
  * every slot is skipped if it would overlap a show already in that hall

Left out: Cinepax's "Silver" screen, which is not on MovieBuddy yet (no seat layout).

    python database/tools/build_lineup_dec11.py
"""

from datetime import date, datetime, timedelta
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "migrations" / "020_lineup_dec_11_2026.sql"
CINEPAX = "https://cinepax.com/CDN/media/entity/get/FilmPosterGraphic/"
CLEANING = 20  # minutes between shows, as everywhere else on MovieBuddy
FIRST_DAY = date(2026, 12, 11)
DAYS = [FIRST_DAY + timedelta(days=i) for i in range(8)]  # Fri 11 Dec - Fri 18 Dec

# ------------------------------------------------------------------ films --
# New films (all coming soon), from Cinepax's upcoming list
# slug: (title, synopsis, minutes, certificate, language, genres, cast, release, poster)
NEW_FILMS = {
    "munafik-fighting-devil": (
        "Munafik: Fighting Devil",
        "A healer is drawn into a supernatural case linked to the hypocrisy behind religious appearances, and must choose between surrendering to the darkness or saving lives. Shown Urdu dubbed.",
        100, "R", "Indonesian", ["Horror"], [], "2027-01-01", CINEPAX + "HO00002557"),
    "dar-e-nijaat": (
        "Dar-e-Nijaat",
        "Zaryab, a carefree, rich young woman, sees her life turned upside down by heartbreak and betrayal from her childhood best friend and lover, Zamil.",
        90, "PG", "Urdu", ["Drama"], [], "2027-01-01", CINEPAX + "HO00002560"),
    "the-angry-birds-movie-3": (
        "The Angry Birds Movie 3",
        "Red faces his greatest challenge yet, which is being a dad - and also saving the world.",
        100, "PG", "English", ["Animation", "Comedy"], [], "2027-01-01", CINEPAX + "HO00002564"),
    "artificial": (
        "Artificial",
        "When scientists make an AI breakthrough, prominent figures in Silicon Valley race to be part of their vision. As AI becomes more powerful, a battle rages over who should control it.",
        140, "PG", "English", ["Drama"], [], "2027-01-08", CINEPAX + "HO00002565"),
    "bunker": (
        "Bunker",
        "When an architect accepts a controversial project to build a survivalist bunker for a tech billionaire, his wife starts to question their 17-year marriage.",
        120, "PG-13", "English", ["Drama", "Thriller"], [], "2027-01-15", CINEPAX + "HO00002567"),
    "the-beekeeper-2": (
        "The Beekeeper 2",
        "Now a wanted man, former government assassin Adam Clay continues his vendetta against those who wronged him.",
        120, "PG-13", "English", ["Action", "Thriller"], [], "2027-01-15", CINEPAX + "HO00002566"),
    "whispers-of-sindhura": (
        "Whispers of Sindhura",
        "From the magical valleys of Sindh, where waterfalls whisper and ancient forests glow, a fierce and loyal dragon rises to protect Sindhura.",
        120, "PG", "Urdu", ["Animation", "Fantasy"], [], "2027-01-15", CINEPAX + "HO00002568"),
    "godzilla-x-kong-supernova": (
        "Godzilla x Kong: Supernova",
        "Godzilla and Kong face off against a cataclysmic threat.",
        120, "PG", "English", ["Action", "Sci-Fi"], [], "2027-03-26", CINEPAX + "HO00002561"),
    "panic-carefully": (
        "Panic Carefully",
        "The hunt for a cyberterrorist.",
        120, "PG-13", "English", ["Thriller"], [], "2027-04-09", CINEPAX + "HO00002562"),
    "star-wars-starfighter": (
        "Star Wars: Starfighter",
        "A new Star Wars adventure in a previously unexplored period of time.",
        120, "PG", "English", ["Action", "Adventure", "Sci-Fi"], [], "2027-05-28", CINEPAX + "HO00002563"),
}

# Existing films: what the cinemas publish now (None = leave as it is)
# slug: (status, release_date, duration_minutes, poster_url)
UPDATES = {
    "violent-night-2": ("now_showing", "2026-12-04", 110, CINEPAX + "HO00002549"),
    "the-surrender": ("now_showing", "2026-12-04", 95, None),
    "inherit": ("now_showing", "2026-12-04", 125, CINEPAX + "HO00002553"),
    "curse-of-crom-2": ("now_showing", "2026-12-11", 100, CINEPAX + "HO00002545"),
    "avengers-doomsday": ("coming_soon", "2026-12-18", 150, CINEPAX + "HO00002078"),
    "dune-part-three": ("coming_soon", "2026-12-18", 150, CINEPAX + "HO00002454"),
    "musa-kalimullah": ("coming_soon", "2026-12-18", 140, None),
    "jumanji-open-world": ("coming_soon", "2026-12-25", 125, None),
    "the-doll-ghawiah": ("coming_soon", "2027-01-15", 110, None),
    # no longer showing at any of our cinemas
    "other-mommy": ("archived", None, None, None),
    "street-fighter": ("archived", None, None, None),
    "clayface": ("archived", None, None, None),
    "i-play-rocky": ("archived", None, None, None),
    "ebenezer": ("archived", None, None, None),
    "the-canvas": ("archived", None, None, None),
    "ghost-soldier": ("archived", None, None, None),
    "focker-in-law": ("archived", None, None, None),
    "hershey": ("archived", None, None, None),
    "paper-tiger": ("archived", None, None, None),
    "rinrada": ("archived", None, None, None),
    "behemoth": ("archived", None, None, None),
}

# Runtime used to work out when each show ends
RUNTIME = {
    "belkis": 85, "godzilla-minus-zero": 135, "the-hunger-games-sunrise-on-the-reaping": 158,
    "spider-man-brand-new-day": 150, "resident-evil": 90, "victorian-psycho": 100, "hexed": 100,
    "babilin-laneti": 80, "violent-night-2": 110, "the-surrender": 95, "inherit": 125,
    "curse-of-crom-2": 100, "avengers-doomsday": 150, "dune-part-three": 150,
}

# The cinemas' own titles -> our films (None = not on MovieBuddy)
NAMES = {
    "18+babil in laneti (urdu dubbed)": "babilin-laneti", "babil'in laneti (urdu dubbed)": "babilin-laneti",
    "18+belkis (turkish urdu dubbed)": "belkis", "belkis (urdu dubbed)": "belkis",
    "18+inherit (thai english subtitles)": "inherit", "inherit (thai with english subtitles)": "inherit",
    "inherit (urdu dubbed)": "inherit",
    "18+victorian psycho": "victorian-psycho", "victorian psycho": "victorian-psycho",
    "avengers: doomsday": "avengers-doomsday", "avengers: doomsday (2d english)": "avengers-doomsday",
    "avengers: doomsday (3d english)": "avengers-doomsday", "avengers: doomsday (urdu dubbed)": "avengers-doomsday",
    "curse of crom 2: crom's fury": "curse-of-crom-2", "curse of crom 2: croms fury": "curse-of-crom-2",
    "dune: part three": "dune-part-three", "dune: part three (english)": "dune-part-three",
    "dune: part three (urdu dubbed)": "dune-part-three",
    "godzilla minus zero (japanes with eng subtitles)": "godzilla-minus-zero",
    "godzilla minus zero (japanese with english subtitles)": "godzilla-minus-zero",
    "hexed": "hexed", "hexed (3d eng)": "hexed", "resident evil": "resident-evil",
    "spider-man: brand new day": "spider-man-brand-new-day",
    "spider-man: brand new day (2d eng)": "spider-man-brand-new-day",
    "the hunger games: sunrise on the reaping": "the-hunger-games-sunrise-on-the-reaping",
    "the surrender": "the-surrender", "violent night 2": "violent-night-2",
}

# ------------------------------------------------------------- showtimes --
# Cinepax Ocean Mall: business day | start | their screen | film (None = screen not on MovieBuddy)
CINEPAX_SCREENS = {"GOLD-1": "The Gold 1", "GOLD-2": "The Gold 2", "PLATINUM": "The Platinum", "SILVER": None}
CINEPAX_OCEAN = """
2026-12-11|2026-12-11T22:15|GOLD-2|18+Belkis (Turkish Urdu Dubbed)
2026-12-11|2026-12-11T23:30|PLATINUM|Godzilla Minus Zero (Japanes With Eng Subtitles)
2026-12-11|2026-12-12T00:00|GOLD-2|18+Babil in Laneti (Urdu Dubbed)
2026-12-11|2026-12-12T00:15|GOLD-1|Curse of Crom 2: Croms Fury
2026-12-12|2026-12-12T13:00|PLATINUM|Spider-Man: Brand New Day (2D Eng)
2026-12-12|2026-12-12T13:15|GOLD-2|18+Belkis (Turkish Urdu Dubbed)
2026-12-12|2026-12-12T13:45|GOLD-1|Hexed (3D Eng)
2026-12-12|2026-12-12T15:00|GOLD-2|18+Inherit (Thai English Subtitles)
2026-12-12|2026-12-12T15:45|GOLD-1|Hexed (3D Eng)
2026-12-12|2026-12-12T16:00|PLATINUM|The Hunger Games: Sunrise on the Reaping
2026-12-12|2026-12-12T17:30|GOLD-2|18+Belkis (Turkish Urdu Dubbed)
2026-12-12|2026-12-12T18:00|GOLD-1|Godzilla Minus Zero (Japanes With Eng Subtitles)
2026-12-12|2026-12-12T19:00|PLATINUM|18+Victorian Psycho
2026-12-12|2026-12-12T19:30|GOLD-2|18+Inherit (Thai English Subtitles)
2026-12-12|2026-12-12T20:45|GOLD-1|The Hunger Games: Sunrise on the Reaping
2026-12-12|2026-12-12T21:15|PLATINUM|Violent Night 2
2026-12-12|2026-12-12T22:00|GOLD-2|18+Belkis (Turkish Urdu Dubbed)
2026-12-12|2026-12-12T23:45|GOLD-1|Curse of Crom 2: Croms Fury
2026-12-14|2026-12-14T12:45|PLATINUM|Spider-Man: Brand New Day (2D Eng)
2026-12-14|2026-12-14T13:00|GOLD-2|18+Belkis (Turkish Urdu Dubbed)
2026-12-14|2026-12-14T13:30|GOLD-1|Hexed (3D Eng)
2026-12-14|2026-12-14T14:45|GOLD-2|18+Inherit (Thai English Subtitles)
2026-12-14|2026-12-14T15:30|GOLD-1|Hexed (3D Eng)
2026-12-14|2026-12-14T15:45|PLATINUM|The Hunger Games: Sunrise on the Reaping
2026-12-14|2026-12-14T17:15|GOLD-2|18+Belkis (Turkish Urdu Dubbed)
2026-12-14|2026-12-14T17:30|GOLD-1|The Hunger Games: Sunrise on the Reaping
2026-12-14|2026-12-14T18:45|PLATINUM|18+Victorian Psycho
2026-12-14|2026-12-14T19:15|GOLD-2|18+Inherit (Thai English Subtitles)
2026-12-14|2026-12-14T20:30|GOLD-1|The Hunger Games: Sunrise on the Reaping
2026-12-14|2026-12-14T20:45|PLATINUM|Violent Night 2
2026-12-14|2026-12-14T21:45|GOLD-2|18+Belkis (Turkish Urdu Dubbed)
2026-12-14|2026-12-14T23:00|PLATINUM|Godzilla Minus Zero (Japanes With Eng Subtitles)
2026-12-14|2026-12-14T23:30|GOLD-1|Curse of Crom 2: Croms Fury
2026-12-14|2026-12-14T23:45|GOLD-2|18+Babil in Laneti (Urdu Dubbed)
2026-12-15|2026-12-15T14:30|GOLD-1|Hexed (3D Eng)
2026-12-15|2026-12-15T16:30|GOLD-1|Hexed (3D Eng)
2026-12-16|2026-12-16T13:00|GOLD-1|Hexed (3D Eng)
2026-12-16|2026-12-16T15:00|GOLD-1|Hexed (3D Eng)
2026-12-16|2026-12-16T15:15|GOLD-2|18+Belkis (Turkish Urdu Dubbed)
2026-12-16|2026-12-16T17:00|GOLD-1|The Hunger Games: Sunrise on the Reaping
2026-12-17|2026-12-17T13:15|GOLD-1|Hexed (3D Eng)
2026-12-17|2026-12-17T15:15|GOLD-1|Hexed (3D Eng)
2026-12-17|2026-12-17T23:15|GOLD-1|Curse of Crom 2: Croms Fury
2026-12-18|2026-12-18T10:00|GOLD-1|Avengers: Doomsday (3D English)
2026-12-18|2026-12-18T10:05|SILVER|Avengers: Doomsday (3D English)
2026-12-18|2026-12-18T10:10|PLATINUM|Avengers: Doomsday (2D English)
2026-12-18|2026-12-18T14:00|GOLD-2|Avengers: Doomsday (2D English)
2026-12-18|2026-12-18T14:30|GOLD-1|Avengers: Doomsday (3D English)
2026-12-18|2026-12-18T14:45|PLATINUM|Avengers: Doomsday (2D English)
2026-12-18|2026-12-18T15:00|SILVER|Avengers: Doomsday (3D English)
2026-12-18|2026-12-18T17:00|GOLD-2|Avengers: Doomsday (2D English)
2026-12-18|2026-12-18T17:30|GOLD-1|Avengers: Doomsday (3D English)
2026-12-18|2026-12-18T17:45|PLATINUM|Dune: Part Three (English)
2026-12-18|2026-12-18T18:00|SILVER|Avengers: Doomsday (3D English)
2026-12-18|2026-12-18T20:00|GOLD-2|Avengers: Doomsday (2D English)
2026-12-18|2026-12-18T20:30|GOLD-1|Avengers: Doomsday (3D English)
2026-12-18|2026-12-18T20:45|PLATINUM|Avengers: Doomsday (2D English)
2026-12-18|2026-12-18T21:00|SILVER|Avengers: Doomsday (3D English)
2026-12-18|2026-12-18T23:00|GOLD-2|Avengers: Doomsday (2D English)
2026-12-18|2026-12-18T23:30|GOLD-1|Avengers: Doomsday (3D English)
2026-12-18|2026-12-18T23:45|PLATINUM|Dune: Part Three (English)
2026-12-18|2026-12-19T00:00|SILVER|Avengers: Doomsday (3D English)
2026-12-18|2026-12-19T02:00|GOLD-2|Avengers: Doomsday (2D English)
2026-12-18|2026-12-19T02:30|GOLD-1|Avengers: Doomsday (3D English)
2026-12-18|2026-12-19T02:45|PLATINUM|Avengers: Doomsday (2D English)
"""

# Nueplex: (site, business day, their hall) -> 'HH:MM film, ...' (after midnight = next day)
NUEPLEX = {
    ('DHA', '2026-12-11', 'Cinema 3'): '19:00 The Hunger Games: Sunrise on the Reaping, 22:05 The Hunger Games: Sunrise on the Reaping',
    ('DHA', '2026-12-11', 'Cinema 4'): "15:00 The Hunger Games: Sunrise on the Reaping, 18:05 Hexed, 20:15 Curse of Crom 2: Crom's Fury, 22:25 The Surrender, 00:25 Inherit (Urdu Dubbed)",
    ('DHA', '2026-12-11', 'Royal Cinema'): "15:15 Hexed, 17:20 The Hunger Games: Sunrise on the Reaping, 20:20 Hexed, 22:25 Curse of Crom 2: Crom's Fury, 00:25 The Surrender",
    ('DHA', '2026-12-12', 'Cinema 3'): '15:30 The Hunger Games: Sunrise on the Reaping, 18:35 The Hunger Games: Sunrise on the Reaping, 21:40 The Hunger Games: Sunrise on the Reaping',
    ('DHA', '2026-12-12', 'Cinema 4'): "12:50 The Hunger Games: Sunrise on the Reaping, 15:55 Hexed, 18:05 The Surrender, 20:05 Hexed, 22:15 Curse of Crom 2: Crom's Fury, 00:25 Inherit (Urdu Dubbed)",
    ('DHA', '2026-12-12', 'Royal Cinema'): "12:45 Hexed, 14:50 Curse of Crom 2: Crom's Fury, 16:50 Hexed, 18:55 Inherit (Thai with English Subtitles), 21:25 The Surrender, 23:25 The Hunger Games: Sunrise on the Reaping",
    ('DHA', '2026-12-13', 'Cinema 3'): '15:20 The Hunger Games: Sunrise on the Reaping, 18:25 The Hunger Games: Sunrise on the Reaping, 21:30 The Hunger Games: Sunrise on the Reaping',
    ('DHA', '2026-12-13', 'Cinema 4'): "12:40 The Hunger Games: Sunrise on the Reaping, 15:45 Hexed, 17:55 The Surrender, 19:55 Hexed, 22:05 Curse of Crom 2: Crom's Fury, 00:15 Inherit (Urdu Dubbed)",
    ('DHA', '2026-12-13', 'Royal Cinema'): "12:35 Hexed, 14:40 Curse of Crom 2: Crom's Fury, 16:40 Hexed, 18:45 Inherit (Thai with English Subtitles), 21:15 The Surrender, 23:15 The Hunger Games: Sunrise on the Reaping",
    ('DHA', '2026-12-18', 'Cinema 1'): '14:55 Avengers: Doomsday, 17:55 Avengers: Doomsday, 20:55 Avengers: Doomsday, 23:55 Avengers: Doomsday, 02:50 Avengers: Doomsday, 05:45 Avengers: Doomsday',
    ('DHA', '2026-12-18', 'Cinema 2'): '14:45 Avengers: Doomsday, 17:45 Avengers: Doomsday, 20:45 Avengers: Doomsday, 23:45 Avengers: Doomsday, 02:40 Avengers: Doomsday, 05:35 Avengers: Doomsday',
    ('DHA', '2026-12-18', 'Cinema 3'): '15:05 Avengers: Doomsday, 18:05 Avengers: Doomsday, 21:05 Avengers: Doomsday, 00:05 Avengers: Doomsday, 03:00 Avengers: Doomsday, 06:05 Avengers: Doomsday',
    ('DHA', '2026-12-18', 'Cinema 4'): '15:15 Dune: Part Three, 18:15 Avengers: Doomsday, 21:15 Avengers: Doomsday, 00:15 Dune: Part Three, 03:10 Avengers: Doomsday (Urdu Dubbed), 06:10 Avengers: Doomsday (Urdu Dubbed)',
    ('DHA', '2026-12-18', 'Royal Cinema'): '14:40 Avengers: Doomsday, 17:35 Avengers: Doomsday, 20:30 Dune: Part Three, 23:25 Avengers: Doomsday, 02:20 Dune: Part Three, 05:15 Avengers: Doomsday',
    ('Askari IV', '2026-12-11', 'Cinema 2'): "15:15 Belkis (Urdu Dubbed), 17:05 The Hunger Games: Sunrise on the Reaping, 20:10 Curse of Crom 2: Crom's Fury, 22:30 Inherit (Urdu Dubbed)",
    ('Askari IV', '2026-12-11', 'Cinema 3'): '15:05 The Hunger Games: Sunrise on the Reaping, 18:10 Belkis (Urdu Dubbed), 20:00 The Hunger Games: Sunrise on the Reaping, 23:05 Belkis (Urdu Dubbed)',
    ('Askari IV', '2026-12-11', 'Cinema 4'): "15:25 Inherit (Urdu Dubbed), 18:00 Babil'in Laneti (Urdu Dubbed), 19:45 Inherit (Urdu Dubbed), 22:20 The Hunger Games: Sunrise on the Reaping",
    ('Askari IV', '2026-12-11', 'Cinema 10'): "15:00 Curse of Crom 2: Crom's Fury, 17:10 The Surrender, 19:10 Godzilla Minus Zero (Japanese with English Subtitles), 21:50 The Surrender, 23:50 Curse of Crom 2: Crom's Fury",
    ('Askari IV', '2026-12-11', 'Cinema 11'): "15:20 Babil'in Laneti (Urdu Dubbed), 17:05 Hexed, 19:15 The Surrender, 21:15 Belkis (Urdu Dubbed), 23:05 Godzilla Minus Zero (Japanese with English Subtitles)",
    ('Askari IV', '2026-12-12', 'Cinema 2'): "12:30 The Hunger Games: Sunrise on the Reaping, 15:35 Belkis (Urdu Dubbed), 17:25 The Hunger Games: Sunrise on the Reaping, 20:30 Curse of Crom 2: Crom's Fury, 22:40 Belkis (Urdu Dubbed)",
    ('Askari IV', '2026-12-12', 'Cinema 3'): '12:40 Belkis (Urdu Dubbed), 14:30 The Hunger Games: Sunrise on the Reaping, 17:35 Belkis (Urdu Dubbed), 19:25 The Hunger Games: Sunrise on the Reaping, 22:30 Inherit (Urdu Dubbed)',
    ('Askari IV', '2026-12-12', 'Cinema 4'): "12:50 Inherit (Urdu Dubbed), 15:25 Inherit (Urdu Dubbed), 18:00 Babil'in Laneti (Urdu Dubbed), 19:45 Inherit (Urdu Dubbed), 22:20 The Hunger Games: Sunrise on the Reaping",
    ('Askari IV', '2026-12-12', 'Cinema 10'): "14:40 Curse of Crom 2: Crom's Fury, 16:50 The Surrender, 18:50 Godzilla Minus Zero (Japanese with English Subtitles), 21:30 The Surrender, 23:30 Curse of Crom 2: Crom's Fury",
    ('Askari IV', '2026-12-12', 'Cinema 11'): "15:20 Babil'in Laneti (Urdu Dubbed), 17:05 Hexed, 19:15 The Surrender, 21:15 Belkis (Urdu Dubbed), 23:05 Godzilla Minus Zero (Japanese with English Subtitles)",
    ('Askari IV', '2026-12-13', 'Cinema 2'): "12:30 The Hunger Games: Sunrise on the Reaping, 15:35 Belkis (Urdu Dubbed), 17:25 The Hunger Games: Sunrise on the Reaping, 20:30 Curse of Crom 2: Crom's Fury, 22:40 Belkis (Urdu Dubbed)",
    ('Askari IV', '2026-12-13', 'Cinema 3'): '12:40 Belkis (Urdu Dubbed), 14:30 The Hunger Games: Sunrise on the Reaping, 17:35 Belkis (Urdu Dubbed), 19:25 The Hunger Games: Sunrise on the Reaping, 22:30 Inherit (Urdu Dubbed)',
    ('Askari IV', '2026-12-13', 'Cinema 4'): "12:50 Inherit (Urdu Dubbed), 15:25 Inherit (Urdu Dubbed), 18:00 Babil'in Laneti (Urdu Dubbed), 19:45 Inherit (Urdu Dubbed), 22:20 The Hunger Games: Sunrise on the Reaping",
    ('Askari IV', '2026-12-13', 'Cinema 10'): "14:40 Curse of Crom 2: Crom's Fury, 16:50 The Surrender, 18:50 Godzilla Minus Zero (Japanese with English Subtitles), 21:30 The Surrender, 23:30 Curse of Crom 2: Crom's Fury",
    ('Askari IV', '2026-12-13', 'Cinema 11'): "15:20 Babil'in Laneti (Urdu Dubbed), 17:05 Hexed, 19:15 The Surrender, 21:15 Belkis (Urdu Dubbed), 23:05 Godzilla Minus Zero (Japanese with English Subtitles)",
    ('Askari IV', '2026-12-18', 'Cinema 1'): '15:05 Avengers: Doomsday, 18:05 Avengers: Doomsday, 21:05 Avengers: Doomsday, 00:05 Avengers: Doomsday, 03:00 Avengers: Doomsday, 06:10 Avengers: Doomsday',
    ('Askari IV', '2026-12-18', 'Cinema 2'): '15:25 Dune: Part Three, 18:25 Avengers: Doomsday, 21:25 Dune: Part Three, 00:25 Avengers: Doomsday, 03:20 Dune: Part Three',
    ('Askari IV', '2026-12-18', 'Cinema 3'): '15:35 Avengers: Doomsday, 18:35 Avengers: Doomsday, 21:35 Avengers: Doomsday, 00:35 Avengers: Doomsday, 03:30 Avengers: Doomsday (Urdu Dubbed)',
    ('Askari IV', '2026-12-18', 'Cinema 4'): '15:15 Avengers: Doomsday (Urdu Dubbed), 18:15 Avengers: Doomsday, 21:15 Avengers: Doomsday (Urdu Dubbed), 00:15 Dune: Part Three (Urdu Dubbed), 03:10 Avengers: Doomsday (Urdu Dubbed)',
    ('Askari IV', '2026-12-18', 'Cinema 5'): '14:55 Avengers: Doomsday (Urdu Dubbed), 17:55 Avengers: Doomsday (Urdu Dubbed), 20:55 Avengers: Doomsday (Urdu Dubbed), 23:55 Avengers: Doomsday (Urdu Dubbed), 02:50 Avengers: Doomsday (Urdu Dubbed)',
    ('Askari IV', '2026-12-18', 'Cinema 6'): '14:45 Avengers: Doomsday, 17:45 Avengers: Doomsday, 20:45 Avengers: Doomsday, 23:45 Avengers: Doomsday, 02:40 Avengers: Doomsday, 05:40 Avengers: Doomsday',
    ('Askari IV', '2026-12-18', 'Cinema 7'): '15:55 Avengers: Doomsday (Urdu Dubbed), 18:55 Avengers: Doomsday (Urdu Dubbed), 21:55 Avengers: Doomsday (Urdu Dubbed), 00:55 Avengers: Doomsday (Urdu Dubbed), 03:50 Avengers: Doomsday (Urdu Dubbed), 06:50 Avengers: Doomsday (Urdu Dubbed)',
    ('Askari IV', '2026-12-18', 'Cinema 8'): '14:35 Avengers: Doomsday, 17:35 Avengers: Doomsday, 20:35 Avengers: Doomsday, 23:35 Avengers: Doomsday, 02:30 Avengers: Doomsday, 05:30 Avengers: Doomsday',
    ('Askari IV', '2026-12-18', 'Cinema 9'): '15:45 Avengers: Doomsday, 18:45 Avengers: Doomsday, 21:45 Avengers: Doomsday, 00:45 Avengers: Doomsday, 03:40 Avengers: Doomsday, 06:40 Avengers: Doomsday (Urdu Dubbed)',
    ('Askari IV', '2026-12-18', 'Cinema 10'): '15:00 Avengers: Doomsday (Urdu Dubbed), 18:00 Avengers: Doomsday, 21:00 Avengers: Doomsday, 23:55 Dune: Part Three, 02:55 Dune: Part Three (Urdu Dubbed), 06:10 Avengers: Doomsday (Urdu Dubbed)',
    ('Askari IV', '2026-12-18', 'Cinema 11'): '15:10 Avengers: Doomsday, 18:10 Avengers: Doomsday, 21:10 Avengers: Doomsday, 00:10 Avengers: Doomsday (Urdu Dubbed), 03:05 Avengers: Doomsday (Urdu Dubbed), 06:05 Avengers: Doomsday (Urdu Dubbed)',
}

# Raiha CineGold Plex: (lounge, business day) -> 'HH:MM film, ...'
CINEGOLD = {
    ('Gold Lounge', '2026-12-11'): '00:00 Belkis (Urdu Dubbed), 14:15 Violent Night 2, 16:15 The Hunger Games: Sunrise On The Reaping, 19:15 Resident Evil, 21:15 Spider-Man: Brand New Day',
    ('Gold Lounge', '2026-12-12'): '00:00 Belkis (Urdu Dubbed), 12:15 The Surrender, 14:15 Violent Night 2, 16:15 The Hunger Games: Sunrise On The Reaping, 19:15 Resident Evil, 21:15 Spider-Man: Brand New Day',
    ('Gold Lounge', '2026-12-13'): '00:00 Belkis (Urdu Dubbed), 12:15 The Surrender, 14:15 Violent Night 2, 16:15 The Hunger Games: Sunrise On The Reaping, 19:15 Resident Evil, 21:15 Spider-Man: Brand New Day',
    ('Gold Lounge', '2026-12-14'): '00:00 Belkis (Urdu Dubbed), 12:15 The Surrender, 14:15 Violent Night 2, 16:15 The Hunger Games: Sunrise On The Reaping, 19:15 Resident Evil, 21:15 Spider-Man: Brand New Day',
    ('Gold Lounge', '2026-12-15'): '00:00 Belkis (Urdu Dubbed), 12:15 The Surrender, 14:15 Violent Night 2, 16:15 The Hunger Games: Sunrise On The Reaping, 19:15 Resident Evil, 21:15 Spider-Man: Brand New Day',
    ('Gold Lounge', '2026-12-16'): '00:00 Belkis (Urdu Dubbed), 12:15 The Surrender, 14:15 Violent Night 2, 16:15 The Hunger Games: Sunrise On The Reaping, 19:15 Resident Evil, 21:15 Spider-Man: Brand New Day',
    ('Gold Lounge', '2026-12-17'): '00:00 Belkis (Urdu Dubbed), 12:15 The Surrender, 14:15 Violent Night 2, 16:15 The Hunger Games: Sunrise On The Reaping, 19:15 Resident Evil, 21:15 Spider-Man: Brand New Day',
    ('Red Lounge', '2026-12-11'): '14:15 Resident Evil, 16:30 Victorian Psycho, 18:30 Violent Night 2, 20:30 The Hunger Games: Sunrise On The Reaping, 23:30 Spider-Man: Brand New Day',
    ('Red Lounge', '2026-12-12'): '11:15 Violent Night 2, 14:15 Resident Evil, 16:30 Victorian Psycho, 18:30 Violent Night 2, 20:30 The Hunger Games: Sunrise On The Reaping, 23:30 Spider-Man: Brand New Day',
    ('Red Lounge', '2026-12-13'): '11:15 Violent Night 2, 14:15 Resident Evil, 16:30 Victorian Psycho, 18:30 Violent Night 2, 20:30 The Hunger Games: Sunrise On The Reaping, 23:30 Spider-Man: Brand New Day',
    ('Red Lounge', '2026-12-14'): '11:15 Violent Night 2, 14:15 Resident Evil, 16:30 Victorian Psycho, 18:30 Violent Night 2, 20:30 The Hunger Games: Sunrise On The Reaping, 23:30 Spider-Man: Brand New Day',
    ('Red Lounge', '2026-12-15'): '11:15 Violent Night 2, 14:15 Resident Evil, 16:30 Victorian Psycho, 18:30 Violent Night 2, 20:30 The Hunger Games: Sunrise On The Reaping, 23:30 Spider-Man: Brand New Day',
    ('Red Lounge', '2026-12-16'): '11:15 Violent Night 2, 14:15 Resident Evil, 16:30 Victorian Psycho, 18:30 Violent Night 2, 20:30 The Hunger Games: Sunrise On The Reaping, 23:30 Spider-Man: Brand New Day',
    ('Red Lounge', '2026-12-17'): '11:15 Violent Night 2, 14:15 Resident Evil, 16:30 Victorian Psycho, 18:30 Violent Night 2, 20:30 The Hunger Games: Sunrise On The Reaping, 23:30 Spider-Man: Brand New Day',
}

NUEPLEX_SITES = {"DHA": "Nueplex Cinemas DHA", "Askari IV": "Nueplex Cinemas Askari IV"}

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
    """Which published day a day uses: days not published (14-17 Dec) repeat Saturday 12 Dec."""
    published = {d for s, d, _ in NUEPLEX if s == site}
    return day.isoformat() if day.isoformat() in published else "2026-12-12"


def cinegold_source_day(lounge, day):
    """None for a day not published yet (18 Dec is the Doomsday/Dune opening, so no guessing)."""
    return day.isoformat() if (lounge, day.isoformat()) in CINEGOLD else None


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
        for lounge in sorted({l for l, _ in CINEGOLD}):
            src = cinegold_source_day(lounge, day)
            for hhmm, slug in slots(CINEGOLD[(lounge, src)]) if src else []:
                shows.append(("Raiha CineGold Plex", lounge, slug, at(day, hhmm)))

    cinepax = {}
    for line in CINEPAX_OCEAN.strip().splitlines():
        business, when, screen, title = line.split("|")
        cinepax.setdefault(business, []).append((datetime.fromisoformat(when), screen, title))
    for day in DAYS:
        key = day.isoformat()
        if key in ("2026-12-13", "2026-12-15", "2026-12-16", "2026-12-17"):
            # 13 Dec not published; 15-17 Dec only partly: Sunday repeats Saturday, Tue-Thu repeat Monday
            key = "2026-12-12" if day.weekday() == 6 else "2026-12-14"
        source_day = date.fromisoformat(key)
        for when, screen, title in cinepax[key]:
            slug = film(title)
            if slug and CINEPAX_SCREENS[screen]:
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
        "-- Migration 020: line-up and showtimes for 11 - 18 Dec 2026, from the cinemas'",
        "-- own websites (nueplex.com, web.cinepax.com, cinegoldplex.com) on 11 Dec 2026.",
        "-- GENERATED by database/tools/build_lineup_dec11.py - edit that, not this file.",
        "-- Safe to run again: films are upserted, unbooked shows that haven't started are",
        "-- replaced, and a show is only added if its hall has nothing else at that time.",
        "--",
        "--   psql -U postgres -d moviebuddy -f migrations/020_lineup_dec_11_2026.sql",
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
        "-- Shows that haven't started and that nobody has ever booked make way for the published",
        "-- times; shows with any booking (even a cancelled one) are kept.",
        "DELETE FROM shows s WHERE s.starts_at > now()",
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
        "WHERE ls.starts_at > now()",
        "  AND NOT EXISTS (",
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
