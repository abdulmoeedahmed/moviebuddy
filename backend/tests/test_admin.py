"""Tests for /api/v1/admin/* and the admin-facing additions to other endpoints."""

from tests.conftest import API, future, pay


def book_and_pay(client, world, headers, *labels):
    ref = client.post(
        f"{API}/bookings", headers=headers,
        json={"show_id": world["show"]["id"], "seat_ids": [world["seats"][l] for l in labels]},
    ).json()["booking_ref"]
    pay(client, world["admin"], headers, ref)
    return ref


def test_stats_requires_admin(client, customer_headers):
    assert client.get(f"{API}/admin/stats").status_code == 401
    assert client.get(f"{API}/admin/stats", headers=customer_headers).status_code == 403


def test_stats_empty_database(client, admin_headers):
    s = client.get(f"{API}/admin/stats", headers=admin_headers).json()
    assert s["revenue_total"] == 0 and s["tickets_sold"] == 0 and s["top_movies"] == []
    assert len(s["daily_revenue"]) == 7 and all(d["revenue"] == 0 for d in s["daily_revenue"])


def test_stats_counts_confirmed_only(client, world, customer_headers, customer2_headers):
    book_and_pay(client, world, customer_headers, "B1", "C1")          # 1000 + 1000 (premium rows cost the same)
    client.post(f"{API}/bookings", headers=customer2_headers,          # pending: not revenue
                json={"show_id": world["show"]["id"], "seat_ids": [world["seats"]["B2"]]})
    refunded = book_and_pay(client, world, customer2_headers, "B3")
    client.post(f"{API}/bookings/{refunded}/cancel", headers=world["admin"])  # only admins can refund

    s = client.get(f"{API}/admin/stats", headers=world["admin"]).json()
    assert s["revenue_total"] == 2000 and s["tickets_sold"] == 2
    assert s["bookings_confirmed"] == 1 and s["bookings_pending"] == 1 and s["bookings_refunded"] == 1
    assert s["daily_revenue"][-1]["revenue"] == 2000 and s["daily_revenue"][-1]["tickets"] == 2
    assert s["revenue_last_7_days"] == 2000
    assert s["top_movies"] == [{"slug": "dune-part-two", "title": "Dune: Part Two", "tickets": 2, "revenue": 2000}]
    assert s["movies_now_showing"] == 1 and s["cinemas"] == 1 and s["halls"] == 1 and s["upcoming_shows"] == 1
    assert s["customers"] == 2


def test_booking_includes_customer(client, world, customer_headers):
    ref = book_and_pay(client, world, customer_headers, "B1")
    b = client.get(f"{API}/bookings/{ref}", headers=world["admin"]).json()
    assert b["customer"]["email"] == "user@example.com"


def test_admin_can_list_cancelled_and_past_shows(client, world):
    sid = world["show"]["id"]
    client.post(f"{API}/shows/{sid}/cancel", headers=world["admin"])
    assert client.get(f"{API}/shows").json()["total"] == 0
    assert client.get(f"{API}/shows", params={"status": "cancelled"}).json()["total"] == 1
    assert client.get(f"{API}/shows", params={"status": "all", "include_past": True}).json()["total"] == 1
    assert client.get(f"{API}/shows", params={"status": "bogus"}).status_code == 422
