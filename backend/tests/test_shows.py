"""Tests for /api/v1/shows"""

from datetime import timedelta

from tests.conftest import API, future


def make_show(client, world, starts_at, price=1000, slug=None, hall_id=None):
    return client.post(
        f"{API}/shows",
        headers=world["admin"],
        json={"movie_slug": slug or world["movie"]["slug"], "hall_id": hall_id or world["hall"]["id"],
              "starts_at": starts_at.isoformat(), "base_price": price},
    )


class TestCreate:
    def test_end_time_is_runtime_plus_cleaning(self, world):
        show = world["show"]
        assert show["status"] == "scheduled"
        assert show["capacity"] == 12 and show["seats_left"] == 12
        assert show["movie"]["slug"] == "dune-part-two"
        assert show["cinema"]["city"] == "Karachi" and show["cinema"]["area"] == "DHA"
        from datetime import datetime
        start, end = datetime.fromisoformat(show["starts_at"]), datetime.fromisoformat(show["ends_at"])
        assert end - start == timedelta(minutes=166 + 20)

    def test_overlap_in_same_hall_409_with_explanation(self, client, world):
        res = make_show(client, world, future() + timedelta(hours=1))
        assert res.status_code == 409
        assert "Dune: Part Two" in res.json()["error"]["message"]

    def test_back_to_back_is_fine(self, client, world):
        res = make_show(client, world, future() + timedelta(minutes=186))
        assert res.status_code == 201, res.text

    def test_rules(self, client, world, db_conn):
        assert make_show(client, world, future(days=-1)).status_code == 422                 # past
        assert make_show(client, world, future(days=5), slug="no-such-movie").status_code == 422
        assert make_show(client, world, future(days=5), hall_id=999).status_code == 422
        db_conn.execute("UPDATE movies SET status = 'archived'")
        assert make_show(client, world, future(days=5)).status_code == 422

    def test_runtime_tba_cannot_be_scheduled(self, client, world):
        client.post(f"{API}/movies", headers=world["admin"],
                    json={"title": "Avengers: Doomsday", "certificate": "PG-13", "release_date": "2026-12-18", "status": "coming_soon"})
        res = make_show(client, world, future(days=40), slug="avengers-doomsday")
        assert res.status_code == 422 and "runtime" in res.json()["error"]["message"]

    def test_needs_timezone(self, client, world):
        res = client.post(f"{API}/shows", headers=world["admin"],
                          json={"movie_slug": "dune-part-two", "hall_id": world["hall"]["id"],
                                "starts_at": "2030-01-01T19:00:00", "base_price": 1000})
        assert res.status_code == 422 and res.json()["error"]["details"][0]["field"] == "starts_at"

    def test_inactive_hall_rejected(self, client, world):
        client.patch(f"{API}/halls/{world['hall']['id']}", json={"is_active": False}, headers=world["admin"])
        assert make_show(client, world, future(days=5)).status_code == 422

    def test_customer_forbidden(self, client, world, customer_headers):
        res = client.post(f"{API}/shows", headers=customer_headers,
                          json={"movie_slug": "dune-part-two", "hall_id": 1, "starts_at": future(5).isoformat(), "base_price": 1})
        assert res.status_code == 403


class TestRead:
    def test_list_and_filters(self, client, world):
        make_show(client, world, future(days=3))
        assert client.get(f"{API}/shows").json()["total"] == 2
        assert client.get(f"{API}/shows", params={"movie": "dune-part-two"}).json()["total"] == 2
        assert client.get(f"{API}/shows", params={"movie": "other"}).json()["total"] == 0
        assert client.get(f"{API}/shows", params={"city": "KARACHI"}).json()["total"] == 2
        assert client.get(f"{API}/shows", params={"area": "dha"}).json()["total"] == 2
        assert client.get(f"{API}/shows", params={"area": "Clifton"}).json()["total"] == 0
        assert client.get(f"{API}/shows", params={"cinema_id": 999}).json()["total"] == 0
        day = future(days=3).date().isoformat()
        assert client.get(f"{API}/shows", params={"date": day}).json()["total"] == 1

    def test_past_and_cancelled_hidden(self, client, world, db_conn):
        db_conn.execute("UPDATE shows SET starts_at = now() - interval '5 hours', ends_at = now() - interval '2 hours'")
        assert client.get(f"{API}/shows").json()["total"] == 0

    def test_get_and_404(self, client, world):
        assert client.get(f"{API}/shows/{world['show']['id']}").status_code == 200
        assert client.get(f"{API}/shows/999").status_code == 404

    def test_seat_map_prices_and_status(self, client, world, db_conn):
        db_conn.execute("UPDATE seats SET is_active = false WHERE row_label = 'B' AND seat_number = 4")
        res = client.get(f"{API}/shows/{world['show']['id']}/seats")
        assert res.status_code == 200
        rows = {r["row_label"]: {s["label"]: s for s in r["seats"]} for r in res.json()["rows"]}
        assert list(rows) == ["A", "B", "C"]
        assert rows["A"]["A1"]["seat_type"] == "wheelchair" and rows["A"]["A1"]["price"] == 1000
        assert rows["C"]["C1"]["seat_type"] == "premium" and rows["C"]["C1"]["price"] == 1250
        assert rows["B"]["B4"]["status"] == "unavailable"
        assert rows["A"]["A2"]["status"] == "available"


class TestChange:
    def test_price_change(self, client, world):
        res = client.patch(f"{API}/shows/{world['show']['id']}", json={"base_price": 1200}, headers=world["admin"])
        assert res.status_code == 200 and res.json()["base_price"] == 1200

    def test_reschedule_without_bookings(self, client, world):
        new_start = future(days=4)
        res = client.patch(f"{API}/shows/{world['show']['id']}", json={"starts_at": new_start.isoformat()}, headers=world["admin"])
        assert res.status_code == 200

    def test_reschedule_into_clash_409(self, client, world):
        other = make_show(client, world, future(days=4)).json()
        res = client.patch(f"{API}/shows/{other['id']}", json={"starts_at": (future() + timedelta(minutes=30)).isoformat()},
                           headers=world["admin"])
        assert res.status_code == 409

    def test_reschedule_with_bookings_409(self, client, world, customer_headers):
        client.post(f"{API}/bookings", json={"show_id": world["show"]["id"], "seat_ids": [world["seats"]["A2"]]},
                    headers=customer_headers)
        res = client.patch(f"{API}/shows/{world['show']['id']}", json={"starts_at": future(days=4).isoformat()},
                           headers=world["admin"])
        assert res.status_code == 409

    def test_delete_without_bookings(self, client, world):
        assert client.delete(f"{API}/shows/{world['show']['id']}", headers=world["admin"]).status_code == 204
        assert client.get(f"{API}/shows/{world['show']['id']}").status_code == 404

    def test_delete_with_bookings_409(self, client, world, customer_headers):
        client.post(f"{API}/bookings", json={"show_id": world["show"]["id"], "seat_ids": [world["seats"]["A2"]]},
                    headers=customer_headers)
        assert client.delete(f"{API}/shows/{world['show']['id']}", headers=world["admin"]).status_code == 409

    def test_cancel_refunds_and_releases(self, client, world, customer_headers, customer2_headers):
        sid = world["show"]["id"]
        paid = client.post(f"{API}/bookings", json={"show_id": sid, "seat_ids": [world["seats"]["A2"]]}, headers=customer_headers).json()
        client.post(f"{API}/bookings/{paid['booking_ref']}/confirm", json={"payment_method": "jazzcash"}, headers=customer_headers)
        held = client.post(f"{API}/bookings", json={"show_id": sid, "seat_ids": [world["seats"]["A3"]]}, headers=customer2_headers).json()

        res = client.post(f"{API}/shows/{sid}/cancel", headers=world["admin"])
        assert res.status_code == 200 and res.json()["status"] == "cancelled"
        assert res.json()["seats_left"] == 12
        assert client.get(f"{API}/bookings/{paid['booking_ref']}", headers=customer_headers).json()["status"] == "refunded"
        assert client.get(f"{API}/bookings/{held['booking_ref']}", headers=customer2_headers).json()["status"] == "cancelled"
        assert client.post(f"{API}/shows/{sid}/cancel", headers=world["admin"]).status_code == 409
        assert client.patch(f"{API}/shows/{sid}", json={"base_price": 5}, headers=world["admin"]).status_code == 409
        # the slot is free again
        assert make_show(client, world, future()).status_code == 201
