"""Tests for /api/v1/bookings"""

from concurrent.futures import ThreadPoolExecutor

import pytest

from tests.conftest import API


def book(client, world, headers, *labels):
    return client.post(
        f"{API}/bookings",
        headers=headers,
        json={"show_id": world["show"]["id"], "seat_ids": [world["seats"][label] for label in labels]},
    )


def seat_status(client, world) -> dict[str, str]:
    res = client.get(f"{API}/shows/{world['show']['id']}/seats").json()
    return {s["label"]: s["status"] for row in res["rows"] for s in row["seats"]}


class TestCreate:
    def test_hold_seats(self, client, world, customer_headers):
        res = book(client, world, customer_headers, "B1", "C1")
        assert res.status_code == 201, res.text
        b = res.json()
        assert b["booking_ref"].startswith("MB") and len(b["booking_ref"]) == 10
        assert b["status"] == "pending" and b["expires_at"] is not None and b["can_cancel"] is True
        assert sorted((s["label"], s["price"]) for s in b["seats"]) == [("B1", 1000), ("C1", 1250)]
        assert b["total_amount"] == 2250                      # computed by DB trigger
        assert b["show"]["seats_left"] == 10
        assert res.headers["Location"] == f"/api/v1/bookings/{b['booking_ref']}"
        status = seat_status(client, world)
        assert status["B1"] == status["C1"] == "taken" and status["B2"] == "available"

    def test_requires_login(self, client, world):
        assert client.post(f"{API}/bookings", json={"show_id": 1, "seat_ids": [1]}).status_code == 401

    def test_taken_seat_409_lists_seats(self, client, world, customer_headers, customer2_headers):
        book(client, world, customer_headers, "B1")
        res = book(client, world, customer2_headers, "B1", "B2")
        assert res.status_code == 409
        assert res.json()["error"]["details"] == {"seats": ["B1"]}

    @pytest.mark.parametrize("seat_ids, field_msg", [
        ([], "seat_ids"),
        ([1, 1], "seat_ids"),
        (list(range(1, 12)), "seat_ids"),
    ])
    def test_body_validation(self, client, world, customer_headers, seat_ids, field_msg):
        res = client.post(f"{API}/bookings", json={"show_id": world["show"]["id"], "seat_ids": seat_ids}, headers=customer_headers)
        assert res.status_code == 422
        assert res.json()["error"]["details"][0]["field"] == field_msg

    def test_seat_from_other_hall_422(self, client, world, customer_headers):
        other = client.post(f"{API}/cinemas/{world['cinema']['id']}/halls", headers=world["admin"],
                            json={"name": "Hall 2", "layout": {"rows": 1, "seats_per_row": 2}}).json()
        res = client.post(f"{API}/bookings", headers=customer_headers,
                          json={"show_id": world["show"]["id"], "seat_ids": [other["seats"][0]["id"]]})
        assert res.status_code == 422

    def test_inactive_seat_422(self, client, world, customer_headers):
        client.patch(f"{API}/halls/{world['hall']['id']}/seats/{world['seats']['B2']}", json={"is_active": False}, headers=world["admin"])
        assert book(client, world, customer_headers, "B2").status_code == 422

    def test_show_rules(self, client, world, customer_headers, db_conn):
        assert client.post(f"{API}/bookings", json={"show_id": 999, "seat_ids": [1]}, headers=customer_headers).status_code == 422
        db_conn.execute("UPDATE shows SET starts_at = now() - interval '10 minutes', ends_at = now() + interval '3 hours'")
        assert book(client, world, customer_headers, "B1").status_code == 409

    def test_concurrent_requests_for_same_seat(self, client, world, customer_headers, customer2_headers):
        """Two customers hit 'book' for the same seat at once: exactly one wins."""
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda h: book(client, world, h, "C4"), [customer_headers, customer2_headers]))
        assert sorted(r.status_code for r in results) == [201, 409]


class TestConfirmAndCancel:
    def test_confirm(self, client, world, customer_headers):
        ref = book(client, world, customer_headers, "B1").json()["booking_ref"]
        res = client.post(f"{API}/bookings/{ref}/confirm", json={"payment_method": "easypaisa"}, headers=customer_headers)
        assert res.status_code == 200
        b = res.json()
        assert b["status"] == "confirmed" and b["payment_method"] == "easypaisa"
        assert b["confirmed_at"] and b["expires_at"] is None
        again = client.post(f"{API}/bookings/{ref}/confirm", json={"payment_method": "jazzcash"}, headers=customer_headers)
        assert again.status_code == 409

    def test_confirm_bad_payment_method(self, client, world, customer_headers):
        ref = book(client, world, customer_headers, "B1").json()["booking_ref"]
        res = client.post(f"{API}/bookings/{ref}/confirm", json={"payment_method": "bitcoin"}, headers=customer_headers)
        assert res.status_code == 422

    @pytest.mark.parametrize("method", ["card", "wallet", "cash"])
    def test_retired_payment_methods_rejected(self, client, world, customer_headers, method):
        """Checkout is wallets only; older methods are readable but not accepted."""
        ref = book(client, world, customer_headers, "B1").json()["booking_ref"]
        res = client.post(f"{API}/bookings/{ref}/confirm", json={"payment_method": method}, headers=customer_headers)
        assert res.status_code == 422

    @pytest.mark.parametrize("method", ["easypaisa", "jazzcash", "nayapay", "sadapay"])
    def test_each_wallet_accepted(self, client, world, customer_headers, method):
        ref = book(client, world, customer_headers, "B1").json()["booking_ref"]
        res = client.post(f"{API}/bookings/{ref}/confirm", json={"payment_method": method}, headers=customer_headers)
        assert res.status_code == 200 and res.json()["payment_method"] == method

    def test_wallet_payment_gives_transaction_id(self, client, world, customer_headers):
        ref = book(client, world, customer_headers, "B1").json()["booking_ref"]
        res = client.post(f"{API}/bookings/{ref}/confirm", headers=customer_headers,
                          json={"payment_method": "jazzcash", "wallet_number": "0300-1234567"})
        assert res.status_code == 200
        txn = res.json()["transaction_id"]
        assert txn.startswith("JC") and len(txn) == 14
        # the receipt reads the same later
        assert client.get(f"{API}/bookings/{ref}", headers=customer_headers).json()["transaction_id"] == txn

    @pytest.mark.parametrize("number, message", [
        ("03001230000", "Insufficient balance"),
        ("03001231111", "declined on the phone"),
    ])
    def test_declined_wallet_keeps_hold(self, client, world, customer_headers, number, message):
        ref = book(client, world, customer_headers, "B1").json()["booking_ref"]
        res = client.post(f"{API}/bookings/{ref}/confirm", headers=customer_headers,
                          json={"payment_method": "easypaisa", "wallet_number": number})
        assert res.status_code == 402
        assert res.json()["error"]["code"] == "PAYMENT_DECLINED" and message in res.json()["error"]["message"]
        b = client.get(f"{API}/bookings/{ref}", headers=customer_headers).json()
        assert b["status"] == "pending" and b["transaction_id"] is None
        # retry with another number succeeds
        ok = client.post(f"{API}/bookings/{ref}/confirm", headers=customer_headers,
                         json={"payment_method": "easypaisa", "wallet_number": "+92 300 1234567"})
        assert ok.status_code == 200 and ok.json()["transaction_id"].startswith("EP")

    @pytest.mark.parametrize("number", ["12345", "04001234567", "0300123456789"])
    def test_bad_wallet_number_422(self, client, world, customer_headers, number):
        ref = book(client, world, customer_headers, "B1").json()["booking_ref"]
        res = client.post(f"{API}/bookings/{ref}/confirm", headers=customer_headers,
                          json={"payment_method": "nayapay", "wallet_number": number})
        assert res.status_code == 422

    def test_expired_hold_cannot_be_confirmed_and_seat_is_freed(self, client, world, customer_headers, db_conn):
        ref = book(client, world, customer_headers, "B1").json()["booking_ref"]
        db_conn.execute("UPDATE bookings SET expires_at = now() - interval '1 minute'")
        res = client.post(f"{API}/bookings/{ref}/confirm", json={"payment_method": "jazzcash"}, headers=customer_headers)
        assert res.status_code == 409 and "expired" in res.json()["error"]["message"]
        assert client.get(f"{API}/bookings/{ref}", headers=customer_headers).json()["status"] == "cancelled"
        assert seat_status(client, world)["B1"] == "available"

    def test_reading_an_expired_hold_shows_it_cancelled(self, client, world, customer_headers, db_conn):
        ref = book(client, world, customer_headers, "B1").json()["booking_ref"]
        db_conn.execute("UPDATE bookings SET expires_at = now() - interval '1 minute'")
        assert client.get(f"{API}/bookings/{ref}", headers=customer_headers).json()["status"] == "cancelled"
        assert client.get(f"{API}/bookings", headers=customer_headers).json()["items"][0]["status"] == "cancelled"

    def test_expired_holds_released_before_new_booking(self, client, world, customer_headers, customer2_headers, db_conn):
        book(client, world, customer_headers, "B1")
        db_conn.execute("UPDATE bookings SET expires_at = now() - interval '1 minute'")
        assert book(client, world, customer2_headers, "B1").status_code == 201

    def test_cancel_pending(self, client, world, customer_headers):
        ref = book(client, world, customer_headers, "B1").json()["booking_ref"]
        res = client.post(f"{API}/bookings/{ref}/cancel", headers=customer_headers)
        assert res.status_code == 200 and res.json()["status"] == "cancelled" and res.json()["can_cancel"] is False
        assert seat_status(client, world)["B1"] == "available"
        assert client.post(f"{API}/bookings/{ref}/cancel", headers=customer_headers).status_code == 409

    def test_cancel_confirmed_is_refund_and_seat_resellable(self, client, world, customer_headers, customer2_headers):
        ref = book(client, world, customer_headers, "B1").json()["booking_ref"]
        client.post(f"{API}/bookings/{ref}/confirm", json={"payment_method": "jazzcash"}, headers=customer_headers)
        res = client.post(f"{API}/bookings/{ref}/cancel", headers=customer_headers)
        assert res.status_code == 200 and res.json()["status"] == "refunded"
        assert book(client, world, customer2_headers, "B1").status_code == 201

    def test_cancel_too_close_to_showtime(self, client, world, customer_headers, db_conn):
        ref = book(client, world, customer_headers, "B1").json()["booking_ref"]
        client.post(f"{API}/bookings/{ref}/confirm", json={"payment_method": "jazzcash"}, headers=customer_headers)
        db_conn.execute("UPDATE shows SET starts_at = now() + interval '30 minutes', ends_at = now() + interval '4 hours'")
        res = client.post(f"{API}/bookings/{ref}/cancel", headers=customer_headers)
        assert res.status_code == 409 and "120 minutes" in res.json()["error"]["message"]
        # an admin can still cancel it
        assert client.post(f"{API}/bookings/{ref}/cancel", headers=world["admin"]).json()["status"] == "refunded"


class TestAccess:
    def test_other_customers_get_404(self, client, world, customer_headers, customer2_headers):
        ref = book(client, world, customer_headers, "B1").json()["booking_ref"]
        assert client.get(f"{API}/bookings/{ref}", headers=customer2_headers).status_code == 404
        assert client.post(f"{API}/bookings/{ref}/cancel", headers=customer2_headers).status_code == 404
        assert client.post(f"{API}/bookings/{ref}/confirm", json={"payment_method": "jazzcash"}, headers=customer2_headers).status_code == 404

    def test_admin_can_view_but_not_pay(self, client, world, customer_headers):
        ref = book(client, world, customer_headers, "B1").json()["booking_ref"]
        assert client.get(f"{API}/bookings/{ref}", headers=world["admin"]).status_code == 200
        res = client.post(f"{API}/bookings/{ref}/confirm", json={"payment_method": "jazzcash"}, headers=world["admin"])
        assert res.status_code == 403

    def test_bad_ref_format_422(self, client, customer_headers):
        assert client.get(f"{API}/bookings/not-a-ref", headers=customer_headers).status_code == 422

    def test_my_bookings_and_admin_all(self, client, world, customer_headers, customer2_headers):
        ref1 = book(client, world, customer_headers, "B1").json()["booking_ref"]
        book(client, world, customer_headers, "B2")
        book(client, world, customer2_headers, "B3")
        client.post(f"{API}/bookings/{ref1}/confirm", json={"payment_method": "jazzcash"}, headers=customer_headers)

        mine = client.get(f"{API}/bookings", headers=customer_headers).json()
        assert mine["total"] == 2
        confirmed = client.get(f"{API}/bookings", params={"status": "confirmed"}, headers=customer_headers).json()
        assert [b["booking_ref"] for b in confirmed["items"]] == [ref1]
        assert client.get(f"{API}/bookings", params={"all_users": True}, headers=customer_headers).status_code == 403
        assert client.get(f"{API}/bookings", params={"all_users": True}, headers=world["admin"]).json()["total"] == 3
