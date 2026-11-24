"""Paying for several bookings (different films) with one wallet transfer."""

from datetime import timedelta

from tests.conftest import API, CINEMA_OK, future


def _second_show(client, world):
    """Another film at the same cinema, after the first one ends (no overlap)."""
    movie = client.post(f"{API}/movies", headers=world["admin"], json={
        "title": "Moana 2", "duration_minutes": 100, "certificate": "PG", "genres": ["Animation"],
        "rating": 7.0, "release_date": "2024-11-27", "status": "now_showing"}).json()
    hall = client.post(f"{API}/cinemas/{world['cinema']['id']}/halls", headers=world["admin"],
                       json={"name": "Hall 2", "layout": {"rows": 2, "seats_per_row": 3}}).json()
    show = client.post(f"{API}/shows", headers=world["admin"], json={
        "movie_slug": movie["slug"], "hall_id": hall["id"],
        "starts_at": (future() + timedelta(hours=5)).isoformat(), "base_price": 800}).json()
    return show, {s["label"]: s["id"] for s in hall["seats"]}


def _basket(client, world, headers):
    """Two unpaid bookings for two films. Returns (ref1, ref2)."""
    client.put(f"{API}/admin/payment-accounts/jazzcash", headers=world["admin"],
               json={"account_number": "03009998887", "account_title": "MovieBuddy"})
    r1 = client.post(f"{API}/bookings", headers=headers,
                     json={"show_id": world["show"]["id"], "seat_ids": [world["seats"]["B1"], world["seats"]["B2"]]})
    show2, seats2 = _second_show(client, world)
    r2 = client.post(f"{API}/bookings", headers=headers,
                     json={"show_id": show2["id"], "seat_ids": [seats2["A1"]]})
    assert r1.status_code == 201 and r2.status_code == 201, (r1.text, r2.text)
    return r1.json()["booking_ref"], r2.json()["booking_ref"]


def _pay_together(client, headers, refs, tid="TOGETHER123"):
    return client.post(f"{API}/bookings/payment", headers=headers, json={
        "booking_refs": refs, "payment_method": "jazzcash",
        "payer_account": "03001234567", "transaction_id": tid})


def test_unpaid_bookings_share_one_timer_and_are_listed(client, world, customer_headers, db_conn):
    ref1, _ = _basket(client, world, customer_headers)
    # make the first hold nearly run out, then book again: it catches up with the newest
    db_conn.execute("UPDATE bookings SET expires_at = now() + interval '1 minute' WHERE booking_ref = %s", (ref1,))
    show2_refs = client.get(f"{API}/bookings", headers=customer_headers, params={"payment": "unpaid"}).json()["items"]
    assert len(show2_refs) == 2
    client.post(f"{API}/bookings", headers=customer_headers,
                json={"show_id": world["show"]["id"], "seat_ids": [world["seats"]["B3"]]})
    items = client.get(f"{API}/bookings", headers=customer_headers, params={"payment": "unpaid"}).json()["items"]
    assert len(items) == 3 and len({b["expires_at"] for b in items}) == 1


def test_one_transfer_pays_for_several_films(client, world, customer_headers):
    ref1, ref2 = _basket(client, world, customer_headers)
    res = _pay_together(client, customer_headers, [ref1, ref2])
    assert res.status_code == 200, res.text
    body = res.json()
    assert [b["booking_ref"] for b in body] == [ref1, ref2]
    assert {b["payment_status"] for b in body} == {"submitted"}
    assert {b["payment_group"] for b in body} == {ref1}
    assert {b["transaction_id"] for b in body} == {"TOGETHER123"}
    assert client.get(f"{API}/bookings", headers=customer_headers, params={"payment": "unpaid"}).json()["items"] == []

    # the admin approves one of them: the whole transfer is confirmed
    assert client.post(f"{API}/bookings/{ref2}/approve", json=CINEMA_OK, headers=world["admin"]).json()["status"] == "confirmed"
    for ref in (ref1, ref2):
        assert client.get(f"{API}/bookings/{ref}", headers=customer_headers).json()["status"] == "confirmed"


def test_rejecting_the_transfer_cancels_all_of_it(client, world, customer_headers):
    ref1, ref2 = _basket(client, world, customer_headers)
    _pay_together(client, customer_headers, [ref1, ref2])
    res = client.post(f"{API}/bookings/{ref1}/reject", headers=world["admin"], json={"reason": "No money arrived"})
    assert res.status_code == 200
    for ref in (ref1, ref2):
        b = client.get(f"{API}/bookings/{ref}", headers=customer_headers).json()
        assert b["status"] == "cancelled" and b["payment_note"] == "No money arrived"


def test_transaction_id_cannot_be_reused_for_another_payment(client, world, customer_headers):
    ref1, ref2 = _basket(client, world, customer_headers)
    assert _pay_together(client, customer_headers, [ref1]).status_code == 200
    res = _pay_together(client, customer_headers, [ref2])            # same TID, separate payment
    assert res.status_code == 409 and "already been used" in res.json()["error"]["message"]
    assert _pay_together(client, customer_headers, [ref2], tid="OTHER9999").status_code == 200


def test_cannot_pay_for_someone_elses_booking(client, world, customer_headers, customer2_headers):
    ref1, _ = _basket(client, world, customer_headers)
    other = client.post(f"{API}/bookings", headers=customer2_headers,
                        json={"show_id": world["show"]["id"], "seat_ids": [world["seats"]["C1"]]}).json()["booking_ref"]
    res = _pay_together(client, customer_headers, [ref1, other])
    assert res.status_code == 404
    # nothing was changed
    assert client.get(f"{API}/bookings/{ref1}", headers=customer_headers).json()["payment_status"] == "unpaid"


def test_paying_one_booking_still_works(client, world, customer_headers):
    ref1, ref2 = _basket(client, world, customer_headers)
    res = client.post(f"{API}/bookings/{ref1}/payment", headers=customer_headers, json={
        "payment_method": "jazzcash", "payer_account": "03001234567", "transaction_id": "SINGLE1234"})
    assert res.status_code == 200 and res.json()["payment_group"] == ref1
    client.post(f"{API}/bookings/{ref1}/approve", json=CINEMA_OK, headers=world["admin"])
    # the other booking was not paid, so it is untouched
    assert client.get(f"{API}/bookings/{ref2}", headers=customer_headers).json()["payment_status"] == "unpaid"


def test_same_booking_twice_is_rejected(client, world, customer_headers):
    ref1, _ = _basket(client, world, customer_headers)
    assert _pay_together(client, customer_headers, [ref1, ref1]).status_code == 422


def test_bookings_paid_together_can_be_listed(client, world, customer_headers, customer2_headers):
    ref1, ref2 = _basket(client, world, customer_headers)
    _pay_together(client, customer_headers, [ref1, ref2])
    got = client.get(f"{API}/bookings", headers=customer_headers, params={"group": ref1}).json()["items"]
    assert sorted(b["booking_ref"] for b in got) == sorted([ref1, ref2])
    # someone else asking for that group sees nothing
    assert client.get(f"{API}/bookings", headers=customer2_headers, params={"group": ref1}).json()["items"] == []
