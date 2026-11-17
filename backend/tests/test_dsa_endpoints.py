"""API tests for the features built on the OOP/DSA layer."""

from datetime import timedelta

from tests.conftest import API, future


class TestBestSeats:
    def test_suggests_side_by_side_seats(self, client, world):
        # world hall: 3 rows x 4 seats; row C premium; A1 wheelchair
        res = client.get(f"{API}/shows/{world['show']['id']}/seats/best", params={"count": 2})
        assert res.status_code == 200
        options = res.json()["options"]
        assert 1 <= len(options) <= 3
        best = [s["label"] for s in options[0]["seats"]]
        assert best == ["B2", "B3"]                     # ideal row (B), centred
        assert options[0]["total"] == 2000

    def test_skips_taken_seats(self, client, world, customer_headers):
        client.post(f"{API}/bookings", headers=customer_headers,
                    json={"show_id": world["show"]["id"], "seat_ids": [world["seats"]["B2"]]})
        res = client.get(f"{API}/shows/{world['show']['id']}/seats/best", params={"count": 2}).json()
        for option in res["options"]:
            assert "B2" not in [s["label"] for s in option["seats"]]

    def test_wheelchair_and_type_filters(self, client, world):
        sid = world["show"]["id"]
        premium = client.get(f"{API}/shows/{sid}/seats/best", params={"count": 3, "seat_type": "premium"}).json()
        assert all(s["seat_type"] == "premium" for o in premium["options"] for s in o["seats"])
        no_room = client.get(f"{API}/shows/{sid}/seats/best", params={"count": 4, "seat_type": "wheelchair"}).json()
        assert no_room["options"] == []

    def test_validation(self, client, world):
        sid = world["show"]["id"]
        assert client.get(f"{API}/shows/{sid}/seats/best", params={"count": 0}).status_code == 422
        assert client.get(f"{API}/shows/{sid}/seats/best", params={"count": 11}).status_code == 422
        assert client.get(f"{API}/shows/999/seats/best").status_code == 404


class TestSuggest:
    def test_title_autocomplete(self, client, world):
        res = client.get(f"{API}/movies/suggest", params={"q": "dun"})
        assert res.json() == [{"slug": "dune-part-two", "title": "Dune: Part Two"}]
        assert client.get(f"{API}/movies/suggest", params={"q": "part"}).json()[0]["slug"] == "dune-part-two"

    def test_index_refreshes_when_catalogue_changes(self, client, world):
        assert client.get(f"{API}/movies/suggest", params={"q": "zoo"}).json() == []
        client.post(f"{API}/movies", headers=world["admin"],
                    json={"title": "Zootopia 2", "duration_minutes": 100, "certificate": "PG",
                          "release_date": "2025-11-26", "status": "now_showing"})
        assert [m["title"] for m in client.get(f"{API}/movies/suggest", params={"q": "zoo"}).json()] == ["Zootopia 2"]
        client.patch(f"{API}/movies/zootopia-2", headers=world["admin"], json={"status": "archived"})
        assert client.get(f"{API}/movies/suggest", params={"q": "zoo"}).json() == []

    def test_validation(self, client):
        assert client.get(f"{API}/movies/suggest").status_code == 422


class TestCustomerConflicts:
    def _second_show(self, client, world, starts_at):
        hall = client.post(f"{API}/cinemas/{world['cinema']['id']}/halls", headers=world["admin"],
                           json={"name": "Hall 2", "layout": {"rows": 2, "seats_per_row": 3}}).json()
        show = client.post(f"{API}/shows", headers=world["admin"],
                           json={"movie_slug": "dune-part-two", "hall_id": hall["id"],
                                 "starts_at": starts_at.isoformat(), "base_price": 900}).json()
        return show, hall

    def test_cannot_book_two_overlapping_shows(self, client, world, customer_headers):
        client.post(f"{API}/bookings", headers=customer_headers,
                    json={"show_id": world["show"]["id"], "seat_ids": [world["seats"]["B1"]]})
        other, hall = self._second_show(client, world, future() + timedelta(hours=1))
        res = client.post(f"{API}/bookings", headers=customer_headers,
                          json={"show_id": other["id"], "seat_ids": [hall["seats"][0]["id"]]})
        assert res.status_code == 409 and res.json()["error"]["details"] == {"overlap": True}
        assert "You already have tickets for 'Dune: Part Two'" in res.json()["error"]["message"]

    def test_overlap_allowed_when_booking_for_someone_else(self, client, world, customer_headers):
        client.post(f"{API}/bookings", headers=customer_headers,
                    json={"show_id": world["show"]["id"], "seat_ids": [world["seats"]["B1"]]})
        other, hall = self._second_show(client, world, future() + timedelta(hours=1))
        res = client.post(f"{API}/bookings", headers=customer_headers,
                          json={"show_id": other["id"], "seat_ids": [hall["seats"][0]["id"]], "allow_overlap": True})
        assert res.status_code == 201

    def test_non_overlapping_and_same_show_are_fine(self, client, world, customer_headers):
        sid = world["show"]["id"]
        client.post(f"{API}/bookings", headers=customer_headers, json={"show_id": sid, "seat_ids": [world["seats"]["B1"]]})
        # more seats for the same show: allowed
        assert client.post(f"{API}/bookings", headers=customer_headers,
                           json={"show_id": sid, "seat_ids": [world["seats"]["B2"]]}).status_code == 201
        # a show that starts after the first one ends (166 + 20 min): allowed
        later, hall = self._second_show(client, world, future() + timedelta(minutes=186))
        assert client.post(f"{API}/bookings", headers=customer_headers,
                           json={"show_id": later["id"], "seat_ids": [hall["seats"][0]["id"]]}).status_code == 201

    def test_cancelled_booking_frees_the_time_slot(self, client, world, customer_headers):
        ref = client.post(f"{API}/bookings", headers=customer_headers,
                          json={"show_id": world["show"]["id"], "seat_ids": [world["seats"]["B1"]]}).json()["booking_ref"]
        client.post(f"{API}/bookings/{ref}/cancel", headers=customer_headers)
        other, hall = self._second_show(client, world, future() + timedelta(hours=1))
        assert client.post(f"{API}/bookings", headers=customer_headers,
                           json={"show_id": other["id"], "seat_ids": [hall["seats"][0]["id"]]}).status_code == 201

    def test_hall_clash_message_from_schedule(self, client, world):
        res = client.post(f"{API}/shows", headers=world["admin"],
                          json={"movie_slug": "dune-part-two", "hall_id": world["hall"]["id"],
                                "starts_at": (future() + timedelta(minutes=30)).isoformat(), "base_price": 1})
        assert res.status_code == 409
        assert res.json()["error"]["message"].startswith("This hall already has 'Dune: Part Two'")
