"""Showtimes read from the cinemas' websites (migration 026). No real website is called:
the readers get saved-style pages and `sync` gets ready-made results."""

from datetime import date, datetime, timedelta

import pytest

from app.db.session import SessionLocal
from app.services import cinema_sites, listings
from app.services.cinema_sites import KARACHI, Film, Listing, SiteResult
from tests.conftest import API, pay


# ------------------------------------------------------------------ titles --
@pytest.mark.parametrize("a, b", [
    ("18+Belkis (Turkish Urdu Dubbed)", "Belkis"),
    ("Avengers: Doomsday (3D English)", "Avengers: Doomsday"),
    ("Avengers: Doomsday 3D English", "Avengers: Doomsday"),
    ("Curse of Crom 2: Croms Fury", "Curse of Crom 2: Crom's Fury"),
    ("Dar-e-Nijaat (The Movie)", "Dar-e-Nijaat"),
    ("WHISPERS OF SINDHURA", "Whispers of Sindhura"),
])
def test_same_film_under_different_names(a, b):
    assert listings.title_key(a) == listings.title_key(b)


def test_clean_title_for_a_new_film():
    assert listings.clean_title("18+Munafik:Fighting Devil (Indonesian Urdu Dubbed)") == "Munafik: Fighting Devil"
    assert listings.clean_title("WHISPERS OF SINDHURA") == "Whispers Of Sindhura"


# ----------------------------------------------------------------- readers --
NUEPLEX_PAGE = """
<div class="cinema-heading"><h5>Cinema 3</h5></div>
<li class="show-time-li"><span class="time"> 11:35 AM<span class="ast"></span></span>
  <h4 class="eq-height"> <a href="javascript:;" >  Avengers: Doomsday</a></h4></li>
<li class="show-time-li"><span class="time"> 01:10 AM</span>
  <h4 class="eq-height"> <a href="javascript:;" > Dune: Part Three (Urdu Dubbed)</a></h4></li>
<div class="cinema-heading"><h5>Royal Cinema</h5></div>
<li class="show-time-li"><span class="time"> 8:00 PM</span>
  <h4 class="eq-height"> <a href="javascript:;" >Hexed</a></h4></li>
"""

CINEGOLD_PAGE = (
    '<div class="row align-items-center movie-section"><div class="show-popup-title"><p>Avengers: Doomsday '
    '<span class="watch-lang">3D English</span></p></div><ul><li><a href="x">02:00 pm</a></li>'
    '<li><a href="x">02:00 am</a></li></ul></div>'
)


def test_read_nueplex_page():
    got = cinema_sites.parse_nueplex(NUEPLEX_PAGE, "Nueplex Cinemas DHA", date(2026, 12, 19))
    assert [(l.hall, l.title, l.starts_at.isoformat()) for l in got] == [
        ("Screen 3", "Avengers: Doomsday", "2026-12-19T11:35:00+05:00"),
        ("Screen 3", "Dune: Part Three (Urdu Dubbed)", "2026-12-20T01:10:00+05:00"),   # after midnight
        ("Royal Cinema", "Hexed", "2026-12-19T20:00:00+05:00"),
    ]


def test_read_cinegold_page():
    got = cinema_sites.parse_cinegold(CINEGOLD_PAGE, "Red Lounge", date(2026, 12, 19))
    assert [(l.title, l.starts_at.isoformat()) for l in got] == [
        ("Avengers: Doomsday (3D English)", "2026-12-19T14:00:00+05:00"),
        ("Avengers: Doomsday (3D English)", "2026-12-20T02:00:00+05:00"),
    ]


def test_read_cinepax_sessions():
    films = [{"title": "Avengers: Doomsday (2D English)", "duration": "150 min", "releaseDate": "2026-12-18T00:00:00",
              "poster": "https://cinepax.com/p.jpg", "genre": "Action, Adventure", "description": "Heroes.",
              "screens": {"GOLD-2": {"sessions": [{"showtime": "2026-12-19T23:00:00", "businessDate": "2026-12-19"}]},
                          "SILVER": {"sessions": [{"showtime": "2026-12-20T01:00:00", "businessDate": "2026-12-19"}]}}}]
    got = cinema_sites.parse_cinepax(films, "Cinepax Ocean Mall")
    assert [(l.hall, l.screen, l.day.isoformat()) for l in got] == [
        ("The Gold 2", "GOLD-2", "2026-12-19"), (None, "SILVER", "2026-12-19")]   # Silver isn't on MovieBuddy
    assert got[0].details["duration_minutes"] == 150 and got[0].details["genres"] == ["Action", "Adventure"]


# -------------------------------------------------------------------- sync --
def day_after(days):
    return (datetime.now(KARACHI) + timedelta(days=days)).date()


def at(day, hhmm):
    h, m = map(int, hhmm.split(":"))
    return datetime(day.year, day.month, day.day, h, m, tzinfo=KARACHI)


def nueplex(*shows, day, error=None):
    """A Nueplex result for `day`: shows = (hall, 'HH:MM', title)."""
    res = SiteResult("Nueplex", ["Nueplex Cinemas DHA"], error=error)
    res.listings = [Listing("Nueplex Cinemas DHA", hall, hall, title, at(day, t), day) for hall, t, title in shows]
    res.days = {("Nueplex Cinemas DHA", day)}
    return res


def sync(*results):
    with SessionLocal() as db:
        return listings.sync(db, list(results)).as_json()


def hall_shows(client, world, day):
    items = client.get(f"{API}/shows", params={"date": day.isoformat(), "page_size": 100}).json()["items"]
    return sorted(datetime.fromisoformat(s["starts_at"]).astimezone(KARACHI).strftime("%H:%M") for s in items)


def test_adds_and_removes_to_match_the_cinema(client, world):
    day = day_after(3)
    hall = world["hall"]["name"]               # 'Hall 1' at Nueplex Cinemas DHA, Rs 1,000 a ticket
    first = sync(nueplex((hall, "14:00", "Dune: Part Two (2D English)"), (hall, "18:30", "Dune: Part Two"), day=day))
    assert first["counts"] == {"added": 2}
    assert hall_shows(client, world, day) == ["14:00", "18:30"]

    assert sync(nueplex((hall, "14:00", "Dune: Part Two"), (hall, "18:30", "Dune: Part Two"), day=day))["counts"] == {}
    # the cinema moved the evening show
    again = sync(nueplex((hall, "14:00", "Dune: Part Two"), (hall, "19:00", "Dune: Part Two"), day=day))
    assert again["counts"] == {"added": 1, "removed": 1}
    assert hall_shows(client, world, day) == ["14:00", "19:00"]


def test_a_booked_show_is_never_removed(client, world, customer_headers):
    day = day_after(3)
    hall = world["hall"]["name"]
    sync(nueplex((hall, "14:00", "Dune: Part Two"), day=day))
    show = client.get(f"{API}/shows", params={"date": day.isoformat()}).json()["items"][0]
    res = client.post(f"{API}/bookings", headers=customer_headers,
                      json={"show_id": show["id"], "seat_ids": [world["seats"]["B2"]]})
    pay(client, world["admin"], customer_headers, res.json()["booking_ref"])

    out = sync(nueplex((hall, "20:00", "Dune: Part Two"), day=day))   # the cinema dropped 14:00
    assert out["counts"] == {"added": 1, "kept_booked": 1}
    assert hall_shows(client, world, day) == ["14:00", "20:00"]


def test_a_site_that_failed_changes_nothing(client, world):
    day = day_after(3)
    hall = world["hall"]["name"]
    sync(nueplex((hall, "14:00", "Dune: Part Two"), day=day))
    assert sync(nueplex(day=day, error="ReadTimeout"))["counts"] == {}
    assert hall_shows(client, world, day) == ["14:00"]


def test_days_not_read_are_left_alone(client, world):
    hall = world["hall"]["name"]
    d1, d2 = day_after(3), day_after(4)
    sync(nueplex((hall, "14:00", "Dune: Part Two"), day=d1))
    sync(nueplex((hall, "15:00", "Dune: Part Two"), day=d2))     # only day 2 read this time
    assert hall_shows(client, world, d1) == ["14:00"]


def test_back_to_back_shows_are_fitted(client, world):
    """Cinemas leave less than our 20 cleaning minutes: the first show ends when the next starts."""
    day = day_after(3)
    hall = world["hall"]["name"]                                   # Dune: Part Two runs 166 min
    out = sync(nueplex((hall, "12:00", "Dune: Part Two"), (hall, "14:50", "Dune: Part Two"),
                       (hall, "16:00", "Dune: Part Two"), day=day))
    assert out["counts"] == {"added": 2, "skipped": 1}             # 16:00 starts before 14:50 ends
    assert out["lists"]["skipped"][0]["reason"] == "Clashes with another show in this hall"


def test_unknown_titles_wait_for_the_admin(client, world, monkeypatch):
    monkeypatch.setattr(listings, "start", lambda trigger: True)  # don't read real websites
    day = day_after(3)
    hall = world["hall"]["name"]
    cinepax = SiteResult("Cinepax", ["Cinepax Ocean Mall"])
    cinepax.films = [Film("18+Munafik:Fighting Devil (Indonesian Urdu Dubbed)", "Cinepax",
                          {"release_date": (day + timedelta(days=10)).isoformat(), "duration_minutes": 100,
                           "poster_url": "https://cinepax.com/p.jpg", "genres": ["Horror"], "synopsis": "A healer."})]
    sync(nueplex((hall, "14:00", "Dune"), day=day), cinepax)

    admin = world["admin"]
    overview = client.get(f"{API}/admin/listings", headers=admin).json()
    titles = {t["sample_title"]: t for t in overview["titles"]}
    assert set(titles) == {"Dune", "18+Munafik:Fighting Devil (Indonesian Urdu Dubbed)"}
    assert titles["18+Munafik:Fighting Devil (Indonesian Urdu Dubbed)"]["suggested_title"] == "Munafik: Fighting Devil"

    # CineGold-style short title -> our film; its shows come with the next check
    res = client.post(f"{API}/admin/listings/titles/link", headers=admin,
                      json={"title_key": titles["Dune"]["title_key"], "movie_slug": world["movie"]["slug"]})
    assert res.status_code == 204
    assert sync(nueplex((hall, "14:00", "Dune"), day=day))["counts"] == {"added": 1}

    # a new film, with what Cinepax published
    res = client.post(f"{API}/admin/listings/titles/create", headers=admin,
                      json={"title_key": titles["18+Munafik:Fighting Devil (Indonesian Urdu Dubbed)"]["title_key"],
                            "title": "Munafik: Fighting Devil", "certificate": "R"})
    assert res.status_code == 201, res.text
    movie = client.get(f"{API}/movies/{res.json()['slug']}").json()
    assert (movie["status"], movie["duration_minutes"], movie["genres"]) == ("coming_soon", 100, ["Horror"])
    assert client.get(f"{API}/admin/listings", headers=admin).json()["titles"] == []


def test_ignore_a_title(client, world):
    sync(nueplex((world["hall"]["name"], "14:00", "Some Film Nobody Sells Online"), day=day_after(3)))
    key = client.get(f"{API}/admin/listings", headers=world["admin"]).json()["titles"][0]["title_key"]
    client.post(f"{API}/admin/listings/titles/ignore", headers=world["admin"], json={"title_key": key})
    assert client.get(f"{API}/admin/listings", headers=world["admin"]).json()["titles"] == []


def test_listings_are_admin_only(client, world, customer_headers):
    assert client.get(f"{API}/admin/listings", headers=customer_headers).status_code == 403
    assert client.post(f"{API}/admin/listings/run", headers=customer_headers).status_code == 403
