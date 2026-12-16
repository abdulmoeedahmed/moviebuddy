"""Tests for the waitlist (migrations 022-023)."""

import pytest

from tests.conftest import API


def join(client, **body):
    data = {"name": "Ayesha Khan", "email": "ayesha@example.com", **body}
    return client.post(f"{API}/waitlist", json=data)


class TestJoin:
    def test_join_and_count(self, client):
        res = join(client, favourite_cinema="Nueplex DHA", source="instagram")
        assert res.status_code == 201, res.text
        assert res.json() == {"position": 1, "already_joined": False}
        assert join(client, name="Bilal", email="bilal@example.com").json()["position"] == 2
        assert client.get(f"{API}/waitlist/count").json() == {"count": 2}

    @pytest.mark.parametrize("email", ["ayesha@example.com", "Ayesha@Example.com", "  AYESHA@example.com "])
    def test_same_email_keeps_first_place(self, client, email):
        join(client)
        res = join(client, name="Someone Else", email=email)
        assert res.status_code == 201 and res.json() == {"position": 1, "already_joined": True}
        assert client.get(f"{API}/waitlist/count").json()["count"] == 1

    @pytest.mark.parametrize("body", [
        {"email": "not-an-email"}, {"email": ""}, {"email": None}, {"name": " "}, {"source": "bad source!"},
    ])
    def test_validation(self, client, body):
        assert join(client, **body).status_code == 422

    def test_email_is_required(self, client):
        assert client.post(f"{API}/waitlist", json={"name": "Ayesha"}).status_code == 422

    def test_rate_limited(self, client):
        for i in range(10):
            assert join(client, email=f"person{i}@example.com").status_code == 201
        assert join(client, email="one.more@example.com").status_code == 429


class TestAdmin:
    def test_admin_sees_everyone(self, client, admin_headers):
        join(client, favourite_cinema="Nueplex DHA", source="instagram")
        join(client, name="Bilal", email="bilal@example.com", favourite_cinema="Nueplex DHA")
        join(client, name="Sara", email="sara@example.com")
        res = client.get(f"{API}/admin/waitlist", headers=admin_headers)
        assert res.status_code == 200
        body = res.json()
        assert body["total"] == 3 and body["last_7_days"] == 3
        assert body["by_cinema"] == [{"label": "Nueplex DHA", "count": 2}, {"label": "Not given", "count": 1}]
        assert body["by_source"][0] == {"label": "Not given", "count": 2}
        assert [e["name"] for e in body["entries"]] == ["Sara", "Bilal", "Ayesha Khan"]   # newest first
        assert body["entries"][0]["email"] == "sara@example.com"

    def test_csv(self, client, admin_headers):
        join(client)
        res = client.get(f"{API}/admin/waitlist.csv", headers=admin_headers)
        assert res.status_code == 200 and res.headers["content-type"].startswith("text/csv")
        assert "1,Ayesha Khan,ayesha@example.com" in res.text

    def test_customers_cannot_see_it(self, client, customer_headers):
        assert client.get(f"{API}/admin/waitlist", headers=customer_headers).status_code == 403
        assert client.get(f"{API}/admin/waitlist").status_code == 401
