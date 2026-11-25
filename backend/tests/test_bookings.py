"""Tests for /api/v1/bookings"""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

import pytest

from tests.conftest import API, CINEMA_OK, pay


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
        assert sorted((s["label"], s["price"]) for s in b["seats"]) == [("B1", 1000), ("C1", 1000)]
        assert b["total_amount"] == 2000                      # computed by DB trigger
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


def set_account(client, admin, method="jazzcash", **extra):
    body = {"account_number": "0300-999 8887", "account_title": "MovieBuddy", **extra}
    return client.put(f"{API}/admin/payment-accounts/{method}", headers=admin, json=body)


def submit(client, headers, ref, method="jazzcash", tid="TX123456", payer="03001234567"):
    return client.post(f"{API}/bookings/{ref}/payment", headers=headers,
                       json={"payment_method": method, "payer_account": payer, "transaction_id": tid})


class TestPaymentAccounts:
    def test_admin_sets_accounts_customers_see_active_ones(self, client, world, customer_headers):
        admin = world["admin"]
        assert client.get(f"{API}/payment-accounts").json() == []
        res = set_account(client, admin, "jazzcash")
        assert res.status_code == 200 and res.json()["account_number"] == "03009998887"
        set_account(client, admin, "easypaisa", is_active=False)
        public = client.get(f"{API}/payment-accounts").json()
        assert [a["method"] for a in public] == ["jazzcash"]
        assert [a["method"] for a in client.get(f"{API}/admin/payment-accounts", headers=admin).json()] == ["easypaisa", "jazzcash"]
        assert client.delete(f"{API}/admin/payment-accounts/jazzcash", headers=admin).status_code == 204
        assert client.get(f"{API}/payment-accounts").json() == []

    def test_only_admin_edits(self, client, customer_headers):
        assert set_account(client, customer_headers).status_code == 403
        assert client.get(f"{API}/admin/payment-accounts", headers=customer_headers).status_code == 403

    @pytest.mark.parametrize("body", [
        {"account_number": "12345", "account_title": "MovieBuddy"},
        {"account_number": "03001234567", "account_title": " "},
    ])
    def test_account_validation(self, client, admin_headers, body):
        res = client.put(f"{API}/admin/payment-accounts/jazzcash", headers=admin_headers, json=body)
        assert res.status_code == 422
        assert client.put(f"{API}/admin/payment-accounts/bitcoin", headers=admin_headers,
                          json={"account_number": "03001234567", "account_title": "X Y"}).status_code == 422


class TestPayment:
    def test_submit_then_admin_approves(self, client, world, customer_headers):
        set_account(client, world["admin"])
        ref = book(client, world, customer_headers, "B1").json()["booking_ref"]
        assert client.get(f"{API}/bookings/{ref}", headers=customer_headers).json()["payment_status"] == "unpaid"

        res = submit(client, customer_headers, ref, tid=" tx 1234 5678 ", payer="+92 300 1234567")
        assert res.status_code == 200, res.text
        b = res.json()
        assert b["status"] == "pending" and b["payment_status"] == "submitted"
        assert b["transaction_id"] == "TX12345678" and b["payer_account"] == "03001234567"
        assert b["payment_method"] == "jazzcash" and b["payment_submitted_at"]
        # seats stay held until the show starts while an admin checks
        assert datetime.fromisoformat(b["expires_at"]) == datetime.fromisoformat(world["show"]["starts_at"])
        assert b["can_cancel"] is False
        assert seat_status(client, world)["B1"] == "taken"
        # reporting twice is refused
        assert submit(client, customer_headers, ref, tid="OTHER9999").status_code == 409

        queue = client.get(f"{API}/bookings", params={"all_users": True, "payment": "submitted"}, headers=world["admin"]).json()
        assert [q["booking_ref"] for q in queue["items"]] == [ref]
        assert client.get(f"{API}/admin/stats", headers=world["admin"]).json()["payments_to_check"] == 1

        ok = client.post(f"{API}/bookings/{ref}/approve", json=CINEMA_OK, headers=world["admin"])
        assert ok.status_code == 200
        b = ok.json()
        assert b["status"] == "confirmed" and b["payment_status"] == "paid" and b["confirmed_at"]
        assert b["transaction_id"] == "TX12345678" and b["expires_at"] is None
        assert client.post(f"{API}/bookings/{ref}/approve", json=CINEMA_OK, headers=world["admin"]).status_code == 409

    def test_customer_cannot_approve_own_payment(self, client, world, customer_headers):
        set_account(client, world["admin"])
        ref = book(client, world, customer_headers, "B1").json()["booking_ref"]
        submit(client, customer_headers, ref)
        assert client.post(f"{API}/bookings/{ref}/approve", json=CINEMA_OK, headers=customer_headers).status_code == 403
        assert client.post(f"{API}/bookings/{ref}/confirm", headers=customer_headers,
                           json={"payment_method": "jazzcash"}).status_code in (404, 405)

    def test_approve_needs_reported_payment(self, client, world, customer_headers):
        ref = book(client, world, customer_headers, "B1").json()["booking_ref"]
        assert client.post(f"{API}/bookings/{ref}/approve", json=CINEMA_OK, headers=world["admin"]).status_code == 409

    def test_approve_needs_seats_confirmed_with_cinema(self, client, world, customer_headers):
        set_account(client, world["admin"])
        ref = book(client, world, customer_headers, "B1").json()["booking_ref"]
        submit(client, customer_headers, ref)
        # without the cinema check (missing, or not ticked) nothing is approved
        assert client.post(f"{API}/bookings/{ref}/approve", headers=world["admin"]).status_code == 422
        res = client.post(f"{API}/bookings/{ref}/approve", headers=world["admin"],
                          json={"seats_confirmed_with_cinema": False})
        assert res.status_code == 422
        b = client.get(f"{API}/bookings/{ref}", headers=customer_headers).json()
        assert b["status"] == "pending" and b["payment_status"] == "submitted"

    def test_seat_sold_at_cinema(self, client, world, customer_headers, customer2_headers):
        set_account(client, world["admin"])
        ref = book(client, world, customer_headers, "B1", "B2").json()["booking_ref"]
        submit(client, customer_headers, ref)
        reject = lambda body: client.post(f"{API}/bookings/{ref}/reject", headers=world["admin"], json=body)
        assert reject({}).status_code == 422
        # the admin must say which seats the cinema sold
        assert reject({"seats_sold_at_cinema": True}).status_code == 422
        # only seats in this booking
        assert reject({"seats_sold_at_cinema": True, "sold_seat_ids": [world["seats"]["C1"]]}).status_code == 422
        left = client.get(f"{API}/shows/{world['show']['id']}").json()["seats_left"]

        res = reject({"seats_sold_at_cinema": True, "sold_seat_ids": [world["seats"]["B1"]]})
        assert res.status_code == 200, res.text
        b = res.json()
        assert b["status"] == "cancelled" and b["payment_status"] == "rejected"
        assert b["seats_sold_at_cinema"] is True and "sold at the cinema" in b["payment_note"]
        # B1 was sold at the cinema: shown as taken and can't be booked; B2 is free again
        seats = seat_status(client, world)
        assert seats["B1"] == "taken" and seats["B2"] == "available"
        assert client.get(f"{API}/shows/{world['show']['id']}").json()["seats_left"] == left + 1
        assert book(client, world, customer2_headers, "B1").status_code == 409
        assert book(client, world, customer2_headers, "B2").status_code == 201

    def test_reject_cancels_and_releases(self, client, world, customer_headers):
        set_account(client, world["admin"])
        ref = book(client, world, customer_headers, "B1").json()["booking_ref"]
        submit(client, customer_headers, ref)
        res = client.post(f"{API}/bookings/{ref}/reject", headers=world["admin"],
                          json={"reason": "No payment with this transaction ID arrived."})
        assert res.status_code == 200
        b = res.json()
        assert b["status"] == "cancelled" and b["payment_status"] == "rejected"
        assert b["payment_note"] == "No payment with this transaction ID arrived."
        assert b["seats_sold_at_cinema"] is False
        assert seat_status(client, world)["B1"] == "available"
        # the transaction ID is free again for a new booking
        ref2 = book(client, world, customer_headers, "B2").json()["booking_ref"]
        assert submit(client, customer_headers, ref2).status_code == 200

    def test_same_transaction_id_cannot_pay_twice(self, client, world, customer_headers, customer2_headers):
        set_account(client, world["admin"])
        ref1 = book(client, world, customer_headers, "B1").json()["booking_ref"]
        ref2 = book(client, world, customer2_headers, "B2").json()["booking_ref"]
        assert submit(client, customer_headers, ref1, tid="TX777777").status_code == 200
        res = submit(client, customer2_headers, ref2, tid="tx777777")
        assert res.status_code == 409 and "already been used" in res.json()["error"]["message"]
        # a different wallet's transaction with the same digits is a different payment
        set_account(client, world["admin"], "easypaisa")
        assert submit(client, customer2_headers, ref2, method="easypaisa", tid="TX777777").status_code == 200

    def test_wallet_must_be_offered(self, client, world, customer_headers):
        set_account(client, world["admin"], "jazzcash", is_active=False)
        ref = book(client, world, customer_headers, "B1").json()["booking_ref"]
        assert submit(client, customer_headers, ref).status_code == 422
        assert submit(client, customer_headers, ref, method="sadapay").status_code == 422

    @pytest.mark.parametrize("field, value", [
        ("payment_method", "bitcoin"),
        ("payment_method", "card"),
        ("payer_account", "12345"),
        ("payer_account", "04001234567"),
        ("transaction_id", "12"),
        ("transaction_id", "TX-12345!"),
    ])
    def test_body_validation(self, client, world, customer_headers, field, value):
        set_account(client, world["admin"])
        ref = book(client, world, customer_headers, "B1").json()["booking_ref"]
        body = {"payment_method": "jazzcash", "payer_account": "03001234567", "transaction_id": "TX123456", field: value}
        res = client.post(f"{API}/bookings/{ref}/payment", headers=customer_headers, json=body)
        assert res.status_code == 422

    def test_customer_cannot_cancel_once_paid_but_admin_can(self, client, world, customer_headers):
        set_account(client, world["admin"])
        ref = book(client, world, customer_headers, "B1").json()["booking_ref"]
        submit(client, customer_headers, ref)
        assert client.post(f"{API}/bookings/{ref}/cancel", headers=customer_headers).status_code == 409
        assert client.post(f"{API}/bookings/{ref}/cancel", headers=world["admin"]).json()["status"] == "cancelled"

    def test_expired_hold_cannot_be_paid_and_seat_is_freed(self, client, world, customer_headers, db_conn):
        set_account(client, world["admin"])
        ref = book(client, world, customer_headers, "B1").json()["booking_ref"]
        db_conn.execute("UPDATE bookings SET expires_at = now() - interval '1 minute'")
        res = submit(client, customer_headers, ref)
        assert res.status_code == 409 and "expired" in res.json()["error"]["message"]
        assert client.get(f"{API}/bookings/{ref}", headers=customer_headers).json()["status"] == "cancelled"
        assert seat_status(client, world)["B1"] == "available"


class TestCancel:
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

    def test_paid_tickets_are_non_refundable_for_customers(self, client, world, customer_headers):
        ref = book(client, world, customer_headers, "B1").json()["booking_ref"]
        confirmed = pay(client, world["admin"], customer_headers, ref).json()
        assert confirmed["status"] == "confirmed" and confirmed["can_cancel"] is False
        res = client.post(f"{API}/bookings/{ref}/cancel", headers=customer_headers)
        assert res.status_code == 409 and "non-refundable" in res.json()["error"]["message"]
        assert client.get(f"{API}/bookings/{ref}", headers=customer_headers).json()["status"] == "confirmed"

    def test_admin_can_still_cancel_a_paid_booking(self, client, world, customer_headers, customer2_headers):
        ref = book(client, world, customer_headers, "B1").json()["booking_ref"]
        pay(client, world["admin"], customer_headers, ref)
        assert client.post(f"{API}/bookings/{ref}/cancel", headers=world["admin"]).json()["status"] == "refunded"
        assert book(client, world, customer2_headers, "B1").status_code == 201


class TestAccess:
    def test_other_customers_get_404(self, client, world, customer_headers, customer2_headers):
        ref = book(client, world, customer_headers, "B1").json()["booking_ref"]
        assert client.get(f"{API}/bookings/{ref}", headers=customer2_headers).status_code == 404
        assert client.post(f"{API}/bookings/{ref}/cancel", headers=customer2_headers).status_code == 404
        assert client.post(f"{API}/bookings/{ref}/payment", headers=customer2_headers,
                           json={"payment_method": "jazzcash", "payer_account": "03001234567",
                                 "transaction_id": "TX123456"}).status_code == 404

    def test_admin_can_view_but_not_pay(self, client, world, customer_headers):
        ref = book(client, world, customer_headers, "B1").json()["booking_ref"]
        assert client.get(f"{API}/bookings/{ref}", headers=world["admin"]).status_code == 200
        res = client.post(f"{API}/bookings/{ref}/payment", headers=world["admin"],
                          json={"payment_method": "jazzcash", "payer_account": "03001234567", "transaction_id": "TX123456"})
        assert res.status_code == 403

    def test_bad_ref_format_422(self, client, customer_headers):
        assert client.get(f"{API}/bookings/not-a-ref", headers=customer_headers).status_code == 422

    def test_my_bookings_and_admin_all(self, client, world, customer_headers, customer2_headers):
        ref1 = book(client, world, customer_headers, "B1").json()["booking_ref"]
        book(client, world, customer_headers, "B2")
        book(client, world, customer2_headers, "B3")
        pay(client, world["admin"], customer_headers, ref1)

        mine = client.get(f"{API}/bookings", headers=customer_headers).json()
        assert mine["total"] == 2
        confirmed = client.get(f"{API}/bookings", params={"status": "confirmed"}, headers=customer_headers).json()
        assert [b["booking_ref"] for b in confirmed["items"]] == [ref1]
        assert client.get(f"{API}/bookings", params={"all_users": True}, headers=customer_headers).status_code == 403
        assert client.get(f"{API}/bookings", params={"all_users": True}, headers=world["admin"]).json()["total"] == 3
