"""E-ticket QR codes and the door check (/api/v1/admin/tickets/*)."""

from concurrent.futures import ThreadPoolExecutor

from app.core.tickets import read_ticket_code, ticket_code
from tests.conftest import API, pay


def confirmed_booking(client, world, headers, label="B2"):
    ref = client.post(
        f"{API}/bookings", headers=headers,
        json={"show_id": world["show"]["id"], "seat_ids": [world["seats"][label]]},
    ).json()["booking_ref"]
    assert pay(client, world["admin"], headers, ref).status_code == 200
    return client.get(f"{API}/bookings/{ref}", headers=headers).json()


def scan(client, world, code, admit=False):
    return client.post(f"{API}/admin/tickets/{'admit' if admit else 'check'}",
                       headers=world["admin"], json={"code": code})


class TestTicketCode:
    def test_only_confirmed_bookings_get_a_code(self, client, world, customer_headers):
        pending = client.post(
            f"{API}/bookings", headers=customer_headers,
            json={"show_id": world["show"]["id"], "seat_ids": [world["seats"]["A2"]]},
        ).json()
        assert pending["ticket_code"] is None
        b = confirmed_booking(client, world, customer_headers)
        assert b["ticket_code"] == ticket_code(b["booking_ref"])
        assert b["ticket_code"].startswith(b["booking_ref"] + ".") and b["checked_in_at"] is None

    def test_codes_are_unique_and_cannot_be_forged(self):
        a, b = ticket_code("MBAAAAAA"), ticket_code("MBAAAAAB")
        assert a != b and read_ticket_code(a) == "MBAAAAAA"
        sig = a.split(".")[1]
        assert read_ticket_code(f"MBAAAAAB.{sig}") is None          # signature from another ticket
        assert read_ticket_code(a[:-1] + ("A" if a[-1] != "A" else "B")) is None  # edited
        assert read_ticket_code("MBAAAAAA") is None                 # no signature
        assert read_ticket_code("hello") is None
        assert read_ticket_code(f"https://moviebuddypk.vercel.app/t/{a}") == "MBAAAAAA"  # link form


class TestDoorCheck:
    def test_admit_once_then_copies_are_refused(self, client, world, customer_headers):
        b = confirmed_booking(client, world, customer_headers)
        code = b["ticket_code"]

        res = scan(client, world, code)
        assert res.status_code == 200 and res.json()["result"] == "valid"
        assert res.json()["booking"]["booking_ref"] == b["booking_ref"]

        first = scan(client, world, code, admit=True).json()
        assert first["result"] == "admitted" and first["checked_in_at"]

        again = scan(client, world, f"https://moviebuddypk.vercel.app/t/{code}", admit=True).json()
        assert again["result"] == "already_used" and again["checked_in_at"] == first["checked_in_at"]
        assert scan(client, world, code).json()["result"] == "already_used"
        assert client.get(f"{API}/bookings/{b['booking_ref']}", headers=customer_headers).json()["checked_in_at"]

    def test_two_phones_scanning_at_once_admit_only_one(self, client, world, customer_headers):
        code = confirmed_booking(client, world, customer_headers)["ticket_code"]
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: scan(client, world, code, admit=True).json()["result"], range(2)))
        assert sorted(results) == ["admitted", "already_used"]

    def test_fake_code_is_invalid_and_reveals_nothing(self, client, world, customer_headers):
        real = confirmed_booking(client, world, customer_headers)["ticket_code"]
        fake = real.split(".")[0] + ".AAAAAAAAAAAAAAAA"
        for code in (fake, "MB12345678.abc", "not a ticket"):
            body = scan(client, world, code, admit=True).json()
            assert body["result"] == "invalid" and body["booking"] is None
        assert scan(client, world, real).json()["result"] == "valid"  # the real one was not touched

    def test_unconfirmed_booking_is_refused(self, client, world, customer_headers):
        ref = client.post(
            f"{API}/bookings", headers=customer_headers,
            json={"show_id": world["show"]["id"], "seat_ids": [world["seats"]["A3"]]},
        ).json()["booking_ref"]
        body = scan(client, world, ticket_code(ref), admit=True).json()
        assert body["result"] == "not_confirmed" and body["checked_in_at"] is None

    def test_finished_show_is_refused(self, client, world, customer_headers, db_conn):
        code = confirmed_booking(client, world, customer_headers)["ticket_code"]
        db_conn.execute(
            "UPDATE shows SET starts_at = now() - interval '6 hours', ends_at = now() - interval '3 hours' WHERE id = %s",
            (world["show"]["id"],),
        )
        assert scan(client, world, code, admit=True).json()["result"] == "show_over"

    def test_only_staff_can_check(self, client, world, customer_headers):
        code = confirmed_booking(client, world, customer_headers)["ticket_code"]
        for path in ("check", "admit"):
            assert client.post(f"{API}/admin/tickets/{path}", headers=customer_headers, json={"code": code}).status_code == 403
            assert client.post(f"{API}/admin/tickets/{path}", json={"code": code}).status_code == 401
