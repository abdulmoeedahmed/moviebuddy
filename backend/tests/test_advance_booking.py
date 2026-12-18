"""Advance booking per cinema (migration 024): a coming-soon film is bookable only
at the cinemas that opened advance booking for it."""

import pytest

from tests.conftest import API, future


@pytest.fixture
def soon(client, world):
    """A coming-soon film with a show at the world's cinema and one at a second cinema."""
    admin = world["admin"]
    movie = client.post(
        f"{API}/movies", headers=admin,
        json={"title": "Avengers: Doomsday", "duration_minutes": 150, "certificate": "PG-13",
              "release_date": "2030-12-18", "status": "coming_soon"},
    ).json()
    other = client.post(
        f"{API}/cinemas", headers=admin,
        json={"name": "Cinepax Ocean Mall", "address": "Ocean Mall, Clifton Block 9", "area": "Clifton"},
    ).json()
    hall2 = client.post(
        f"{API}/cinemas/{other['id']}/halls", headers=admin,
        json={"name": "Gold", "hall_type": "standard", "layout": {"rows": 2, "seats_per_row": 3}},
    ).json()
    shows = []
    for hall_id in (world["hall"]["id"], hall2["id"]):
        res = client.post(f"{API}/shows", headers=admin,
                          json={"movie_slug": movie["slug"], "hall_id": hall_id,
                                "starts_at": future(days=6, hour=20).isoformat(), "base_price": 1200})
        assert res.status_code == 201, res.text
        shows.append(res.json())
    return {"movie": movie, "cinemas": (world["cinema"], other), "shows": shows, "hall2": hall2}


def public_shows(client, slug):
    return client.get(f"{API}/shows", params={"movie": slug}).json()["items"]


def test_hidden_until_a_cinema_opens_it(client, world, soon):
    slug = soon["movie"]["slug"]
    assert public_shows(client, slug) == []
    assert client.get(f"{API}/movies/{slug}").json()["advance_cinemas"] == []

    res = client.put(f"{API}/admin/advance-booking/{slug}/{soon['cinemas'][0]['id']}", headers=world["admin"])
    assert res.status_code == 204

    items = public_shows(client, slug)
    assert [s["cinema"]["name"] for s in items] == ["Nueplex Cinemas DHA"]   # only the cinema that opened it
    assert client.get(f"{API}/movies/{slug}").json()["advance_cinemas"] == ["Nueplex Cinemas DHA"]


def test_admin_still_sees_every_show(client, world, soon):
    params = {"movie": soon["movie"]["slug"]}
    assert len(client.get(f"{API}/shows", params=params, headers=world["admin"]).json()["items"]) == 0  # public page
    items = client.get(f"{API}/shows", params={**params, "all_cinemas": True}, headers=world["admin"]).json()["items"]
    assert len(items) == 2
    assert len(client.get(f"{API}/shows", params={**params, "all_cinemas": True}).json()["items"]) == 0  # not for customers


def test_booking_needs_advance_booking_open(client, world, soon, customer_headers):
    slug, show = soon["movie"]["slug"], soon["shows"][0]
    seat = world["seats"]["B2"]
    res = client.post(f"{API}/bookings", headers=customer_headers, json={"show_id": show["id"], "seat_ids": [seat]})
    assert res.status_code == 409 and "Advance booking" in res.json()["error"]["message"]

    client.put(f"{API}/admin/advance-booking/{slug}/{soon['cinemas'][0]['id']}", headers=world["admin"])
    res = client.post(f"{API}/bookings", headers=customer_headers, json={"show_id": show["id"], "seat_ids": [seat]})
    assert res.status_code == 201, res.text


def test_close_again(client, world, soon):
    slug, cid = soon["movie"]["slug"], soon["cinemas"][0]["id"]
    client.put(f"{API}/admin/advance-booking/{slug}/{cid}", headers=world["admin"])
    client.put(f"{API}/admin/advance-booking/{slug}/{cid}", headers=world["admin"])          # twice is fine
    assert client.delete(f"{API}/admin/advance-booking/{slug}/{cid}", headers=world["admin"]).status_code == 204
    assert public_shows(client, slug) == []


def test_admin_list(client, world, soon):
    slug = soon["movie"]["slug"]
    client.put(f"{API}/admin/advance-booking/{slug}/{soon['cinemas'][1]['id']}", headers=world["admin"])
    films = client.get(f"{API}/admin/advance-booking", headers=world["admin"]).json()
    assert [f["slug"] for f in films] == [slug]                 # only coming-soon films
    by_name = {c["name"]: c for c in films[0]["cinemas"]}
    assert by_name["Cinepax Ocean Mall"]["is_open"] and by_name["Cinepax Ocean Mall"]["upcoming_shows"] == 1
    assert not by_name["Nueplex Cinemas DHA"]["is_open"] and by_name["Nueplex Cinemas DHA"]["upcoming_shows"] == 1


def test_now_showing_films_are_unaffected(client, world):
    assert len(public_shows(client, world["movie"]["slug"])) == 1
    res = client.put(f"{API}/admin/advance-booking/{world['movie']['slug']}/{world['cinema']['id']}",
                     headers=world["admin"])
    assert res.status_code == 422


def test_once_showing_it_is_open_everywhere(client, world, soon):
    slug = soon["movie"]["slug"]
    client.patch(f"{API}/movies/{slug}", headers=world["admin"], json={"status": "now_showing", "rating": 8.0})
    assert len(public_shows(client, slug)) == 2
    assert client.get(f"{API}/movies/{slug}").json()["advance_cinemas"] == []


def test_customers_cannot_open_it(client, soon, customer_headers):
    res = client.put(f"{API}/admin/advance-booking/{soon['movie']['slug']}/{soon['cinemas'][0]['id']}",
                     headers=customer_headers)
    assert res.status_code == 403
