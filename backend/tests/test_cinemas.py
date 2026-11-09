"""Tests for /api/v1/cinemas and /api/v1/halls"""

import pytest

from tests.conftest import API

CINEMA = {
    "name": "Cinepax Ocean Mall",
    "address": "4th Floor, Ocean Mall, Khayaban-e-Jami, Block 9, Clifton",
    "area": "Clifton",
    "phone": "021-111-683-683",
}
LAYOUT = {"rows": 8, "seats_per_row": 12, "premium_rows": ["G", "H"], "wheelchair_seats": ["a1", "A2"]}


@pytest.fixture
def cinema(client, admin_headers):
    res = client.post(f"{API}/cinemas", json=CINEMA, headers=admin_headers)
    assert res.status_code == 201, res.text
    return res.json()


class TestCinemas:
    def test_create_and_read(self, client, cinema):
        assert cinema["halls"] == [] and cinema["is_active"] is True
        got = client.get(f"{API}/cinemas/{cinema['id']}").json()
        assert got["name"] == "Cinepax Ocean Mall"
        assert got["area"] == "Clifton" and got["city"] == "Karachi"       # city defaults to Karachi

    def test_list_filters_by_area_case_insensitive(self, client, admin_headers, cinema):
        client.post(f"{API}/cinemas", headers=admin_headers,
                    json={"name": "Nueplex Cinemas Askari IV", "address": "Main Rashid Minhas Road, Askari IV", "area": "Askari IV"})
        assert [c["name"] for c in client.get(f"{API}/cinemas", params={"area": "clifton"}).json()] == ["Cinepax Ocean Mall"]
        assert client.get(f"{API}/cinemas/areas").json() == ["Askari IV", "Clifton"]
        assert client.get(f"{API}/cinemas/cities").json() == ["Karachi"]

    def test_area_is_required(self, client, admin_headers):
        body = {k: v for k, v in CINEMA.items() if k != "area"}
        res = client.post(f"{API}/cinemas", json=body, headers=admin_headers)
        assert res.status_code == 422 and res.json()["error"]["details"][0]["field"] == "area"

    def test_inactive_hidden_from_list(self, client, admin_headers, customer_headers, cinema):
        client.patch(f"{API}/cinemas/{cinema['id']}", json={"is_active": False}, headers=admin_headers)
        assert client.get(f"{API}/cinemas").json() == []
        # admins can still see (and reopen) closed cinemas
        listed = client.get(f"{API}/cinemas", params={"include_inactive": True}, headers=admin_headers).json()
        assert [c["is_active"] for c in listed] == [False]
        assert client.get(f"{API}/cinemas", params={"include_inactive": True}).status_code == 403
        assert client.get(f"{API}/cinemas", params={"include_inactive": True}, headers=customer_headers).status_code == 403

    def test_duplicate_name_in_same_city_409(self, client, admin_headers, cinema):
        res = client.post(f"{API}/cinemas", json={**CINEMA, "name": "CINEPAX ocean mall"}, headers=admin_headers)
        assert res.status_code == 409
        # the same chain name is allowed in a different city
        other_city = client.post(f"{API}/cinemas", json={**CINEMA, "city": "Hyderabad"}, headers=admin_headers)
        assert other_city.status_code == 201

    def test_validation(self, client, admin_headers):
        res = client.post(f"{API}/cinemas", json={"name": "", "address": "x", "area": "y", "phone": "abc"}, headers=admin_headers)
        assert res.status_code == 422
        assert {d["field"] for d in res.json()["error"]["details"]} == {"name", "phone"}  # area "y" is fine

    def test_permissions(self, client, customer_headers):
        assert client.post(f"{API}/cinemas", json=CINEMA).status_code == 401
        assert client.post(f"{API}/cinemas", json=CINEMA, headers=customer_headers).status_code == 403

    def test_update_and_404(self, client, admin_headers, cinema):
        res = client.patch(f"{API}/cinemas/{cinema['id']}", json={"phone": None, "address": "New"}, headers=admin_headers)
        assert res.status_code == 200 and res.json()["phone"] is None and res.json()["address"] == "New"
        assert client.patch(f"{API}/cinemas/999", json={"address": "x"}, headers=admin_headers).status_code == 404
        assert client.get(f"{API}/cinemas/999").status_code == 404

    def test_delete_cascades_halls(self, client, admin_headers, cinema, db_conn):
        client.post(f"{API}/cinemas/{cinema['id']}/halls", json={"name": "Hall 1", "layout": LAYOUT}, headers=admin_headers)
        assert client.delete(f"{API}/cinemas/{cinema['id']}", headers=admin_headers).status_code == 204
        assert db_conn.execute("SELECT count(*) FROM seats").fetchone()[0] == 0

    def test_delete_blocked_by_shows(self, client, world):
        res = client.delete(f"{API}/cinemas/{world['cinema']['id']}", headers=world["admin"])
        assert res.status_code == 409 and "is_active" in res.json()["error"]["message"]


class TestHalls:
    def test_create_generates_seat_layout(self, client, admin_headers, cinema):
        res = client.post(f"{API}/cinemas/{cinema['id']}/halls",
                          json={"name": "Hall 1", "hall_type": "standard", "layout": LAYOUT}, headers=admin_headers)
        assert res.status_code == 201, res.text
        hall = res.json()
        assert hall["capacity"] == 96 and len(hall["seats"]) == 96
        types = {s["label"]: s["seat_type"] for s in hall["seats"]}
        assert types["A1"] == types["A2"] == "wheelchair"
        assert types["A3"] == "standard" and types["G1"] == types["H12"] == "premium"
        assert hall["seats"][0]["label"] == "A1" and hall["seats"][-1]["label"] == "H12"
        assert client.get(f"{API}/cinemas/{cinema['id']}").json()["halls"][0]["capacity"] == 96

    def test_vip_hall_has_recliners(self, client, admin_headers, cinema):
        hall = client.post(f"{API}/cinemas/{cinema['id']}/halls",
                           json={"name": "VIP", "hall_type": "vip", "layout": {"rows": 2, "seats_per_row": 4}},
                           headers=admin_headers).json()
        assert {s["seat_type"] for s in hall["seats"]} == {"recliner"}

    @pytest.mark.parametrize("layout", [
        {"rows": 0, "seats_per_row": 5},
        {"rows": 27, "seats_per_row": 5},
        {"rows": 3, "seats_per_row": 5, "premium_rows": ["D"]},
        {"rows": 3, "seats_per_row": 5, "wheelchair_seats": ["A9"]},
        {"rows": 3, "seats_per_row": 5, "wheelchair_seats": ["1A"]},
    ])
    def test_invalid_layouts(self, client, admin_headers, cinema, layout):
        res = client.post(f"{API}/cinemas/{cinema['id']}/halls", json={"name": "X", "layout": layout}, headers=admin_headers)
        assert res.status_code == 422

    def test_duplicate_hall_name_409_and_missing_cinema_404(self, client, admin_headers, cinema):
        body = {"name": "Hall 1", "layout": {"rows": 1, "seats_per_row": 1}}
        client.post(f"{API}/cinemas/{cinema['id']}/halls", json=body, headers=admin_headers)
        assert client.post(f"{API}/cinemas/{cinema['id']}/halls", json=body, headers=admin_headers).status_code == 409
        assert client.post(f"{API}/cinemas/999/halls", json=body, headers=admin_headers).status_code == 404

    def test_update_hall_and_seat(self, client, admin_headers, cinema):
        hall = client.post(f"{API}/cinemas/{cinema['id']}/halls", json={"name": "Hall 1", "layout": LAYOUT}, headers=admin_headers).json()
        res = client.patch(f"{API}/halls/{hall['id']}", json={"name": "Hall One", "hall_type": "3d"}, headers=admin_headers)
        assert res.status_code == 200 and res.json()["name"] == "Hall One"
        seat_id = hall["seats"][5]["id"]
        res = client.patch(f"{API}/halls/{hall['id']}/seats/{seat_id}", json={"is_active": False}, headers=admin_headers)
        assert res.status_code == 200 and res.json()["is_active"] is False
        assert client.get(f"{API}/halls/{hall['id']}").json()["capacity"] == 95
        assert client.patch(f"{API}/halls/{hall['id']}/seats/999999", json={"is_active": False}, headers=admin_headers).status_code == 404

    def test_delete_hall(self, client, admin_headers, world):
        cinema_id = world["cinema"]["id"]
        hall = client.post(f"{API}/cinemas/{cinema_id}/halls", json={"name": "Spare", "layout": {"rows": 1, "seats_per_row": 2}}, headers=admin_headers).json()
        assert client.delete(f"{API}/halls/{hall['id']}", headers=admin_headers).status_code == 204
        assert client.get(f"{API}/halls/{hall['id']}").status_code == 404
        assert client.delete(f"{API}/halls/{world['hall']['id']}", headers=admin_headers).status_code == 409
