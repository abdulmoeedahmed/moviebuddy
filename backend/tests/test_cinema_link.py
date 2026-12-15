"""Tests for the cinema link: seat blocks (migration 021) and the hooks a cinema's
ticketing system will plug into (app/services/cinema_link.py)."""

from app.services import cinema_link
from tests.conftest import API, pay
from tests.test_bookings import book, seat_status


def set_block(client, world, rows, cutoff=0, headers=None):
    return client.put(f"{API}/halls/{world['hall']['id']}/seat-block", headers=headers or world["admin"],
                      json={"rows": rows, "cutoff_minutes": cutoff})


class TestSeatBlock:
    def test_only_block_rows_are_sold_online(self, client, world, customer_headers):
        res = set_block(client, world, ["b"])
        assert res.status_code == 200, res.text
        assert res.json() == {"hall_id": world["hall"]["id"], "rows": ["B"], "seat_count": 4, "cutoff_minutes": 0}
        status = seat_status(client, world)
        assert status["B1"] == "available" and status["A2"] == status["C3"] == "unavailable"
        show = client.get(f"{API}/shows/{world['show']['id']}").json()
        assert show["capacity"] == 4 and show["seats_left"] == 4
        assert book(client, world, customer_headers, "A2").status_code == 422
        res = book(client, world, customer_headers, "B2")
        assert res.status_code == 201 and res.json()["show"]["seats_left"] == 3

    def test_no_rows_sells_the_whole_hall_again(self, client, world):
        set_block(client, world, ["B"])
        res = set_block(client, world, [])
        assert res.json()["rows"] == [] and res.json()["seat_count"] == 0
        assert set(seat_status(client, world).values()) == {"available"}

    def test_booking_closes_before_the_show(self, client, world, customer_headers, db_conn):
        set_block(client, world, ["B"], cutoff=120)
        assert book(client, world, customer_headers, "B1").status_code == 201
        db_conn.execute("UPDATE shows SET starts_at = now() + interval '90 minutes', ends_at = now() + interval '5 hours'")
        res = book(client, world, customer_headers, "B2")
        assert res.status_code == 409 and "closed" in res.json()["error"]["message"]

    def test_rules(self, client, world, customer_headers):
        assert set_block(client, world, ["Z"]).status_code == 409
        assert set_block(client, world, ["B"], cutoff=5000).status_code == 422
        assert set_block(client, world, ["B"], headers=customer_headers).status_code == 403
        assert client.get(f"{API}/halls/{world['hall']['id']}/seat-block", headers=world["admin"]).json()["rows"] == []


class TestLinkHooks:
    def test_seat_gone_at_cinema_on_hold(self, client, world, customer_headers, monkeypatch):
        def refuse(self, db, booking):
            raise cinema_link.SeatsGoneAtCinema([world["seats"]["B1"]])

        monkeypatch.setattr(cinema_link.CinemaLink, "hold", refuse)
        res = book(client, world, customer_headers, "B1", "B2")
        assert res.status_code == 409 and res.json()["error"]["details"] == {"seats": ["B1"]}
        assert seat_status(client, world)["B2"] == "available"       # the refused booking let go of its seats

    def test_sell_on_approve_and_release_on_cancel(self, client, world, customer_headers, monkeypatch):
        calls = []
        monkeypatch.setattr(cinema_link.CinemaLink, "sell", lambda self, db, b: calls.append(("sell", b.booking_ref)))
        monkeypatch.setattr(cinema_link.CinemaLink, "release", lambda self, db, b: calls.append(("release", b.booking_ref)))
        paid = book(client, world, customer_headers, "B1").json()["booking_ref"]
        assert pay(client, world["admin"], customer_headers, paid).status_code == 200
        held = book(client, world, customer_headers, "B2").json()["booking_ref"]
        assert client.post(f"{API}/bookings/{held}/cancel", headers=customer_headers).status_code == 200
        assert calls == [("sell", paid), ("release", held)]

    def test_sell_refused_keeps_payment_waiting(self, client, world, customer_headers, monkeypatch):
        def refuse(self, db, booking):
            raise cinema_link.SeatsGoneAtCinema([])

        ref = book(client, world, customer_headers, "B1").json()["booking_ref"]
        monkeypatch.setattr(cinema_link.CinemaLink, "sell", refuse)
        res = pay(client, world["admin"], customer_headers, ref)
        assert res.status_code == 409
        b = client.get(f"{API}/bookings/{ref}", headers=customer_headers).json()
        assert b["status"] == "pending"
