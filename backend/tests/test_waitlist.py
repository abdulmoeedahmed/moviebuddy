"""Tests for the waitlist (migration 022)."""

import pytest

from tests.conftest import API


def join(client, **body):
    data = {"name": "Ayesha Khan", "phone": "0300-1234567", **body}
    return client.post(f"{API}/waitlist", json=data)


class TestJoin:
    def test_join_and_count(self, client):
        res = join(client, email="ayesha@example.com", favourite_cinema="Nueplex DHA", source="instagram")
        assert res.status_code == 201, res.text
        assert res.json() == {"position": 1, "already_joined": False}
        assert join(client, name="Bilal", phone="+92 321 7654321").json()["position"] == 2
        assert client.get(f"{API}/waitlist/count").json() == {"count": 2}

    @pytest.mark.parametrize("phone", ["03001234567", "+923001234567", "92 300 1234567", "300 1234567"])
    def test_same_number_keeps_first_place(self, client, phone):
        join(client)
        res = join(client, name="Someone Else", phone=phone)
        assert res.status_code == 201 and res.json() == {"position": 1, "already_joined": True}
        assert client.get(f"{API}/waitlist/count").json()["count"] == 1

    @pytest.mark.parametrize("body", [
        {"phone": "12345"}, {"phone": "0423 1234567"}, {"name": " "}, {"email": "not-an-email"},
        {"source": "bad source!"},
    ])
    def test_validation(self, client, body):
        assert join(client, **body).status_code == 422

    def test_rate_limited(self, client):
        for i in range(10):
            assert join(client, phone=f"030012345{i:02d}").status_code == 201
        assert join(client, phone="03009999999").status_code == 429


class TestAdmin:
    def test_admin_sees_everyone(self, client, admin_headers):
        join(client, favourite_cinema="Nueplex DHA", source="instagram")
        join(client, name="Bilal", phone="03217654321", favourite_cinema="Nueplex DHA")
        join(client, name="Sara", phone="03331112222")
        res = client.get(f"{API}/admin/waitlist", headers=admin_headers)
        assert res.status_code == 200
        body = res.json()
        assert body["total"] == 3 and body["last_7_days"] == 3
        assert body["by_cinema"] == [{"label": "Nueplex DHA", "count": 2}, {"label": "Not given", "count": 1}]
        assert body["by_source"][0] == {"label": "Not given", "count": 2}
        assert [e["name"] for e in body["entries"]] == ["Sara", "Bilal", "Ayesha Khan"]   # newest first

    def test_csv(self, client, admin_headers):
        join(client)
        res = client.get(f"{API}/admin/waitlist.csv", headers=admin_headers)
        assert res.status_code == 200 and res.headers["content-type"].startswith("text/csv")
        assert "Ayesha Khan,03001234567" in res.text

    def test_customers_cannot_see_it(self, client, customer_headers):
        assert client.get(f"{API}/admin/waitlist", headers=customer_headers).status_code == 403
        assert client.get(f"{API}/admin/waitlist").status_code == 401
