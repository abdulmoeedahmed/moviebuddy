"""E-ticket QR codes and the door check (/api/v1/door/tickets/*) and door-staff accounts."""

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


def scan(client, headers, code, admit=False):
    return client.post(f"{API}/door/tickets/{'admit' if admit else 'check'}", headers=headers, json={"code": code})


class TestTicketCode:
    def test_only_confirmed_bookings_get_a_code(self, client, world, customer_headers, staff_headers):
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
    def test_admit_once_then_copies_are_refused(self, client, world, customer_headers, staff_headers):
        b = confirmed_booking(client, world, customer_headers)
        code = b["ticket_code"]

        res = scan(client, staff_headers, code)
        assert res.status_code == 200 and res.json()["result"] == "valid"
        assert res.json()["booking"]["booking_ref"] == b["booking_ref"]

        first = scan(client, staff_headers, code, admit=True).json()
        assert first["result"] == "admitted" and first["checked_in_at"]

        again = scan(client, staff_headers, f"https://moviebuddypk.vercel.app/t/{code}", admit=True).json()
        assert again["result"] == "already_used" and again["checked_in_at"] == first["checked_in_at"]
        assert scan(client, staff_headers, code).json()["result"] == "already_used"
        assert client.get(f"{API}/bookings/{b['booking_ref']}", headers=customer_headers).json()["checked_in_at"]

    def test_two_phones_scanning_at_once_admit_only_one(self, client, world, customer_headers, staff_headers):
        code = confirmed_booking(client, world, customer_headers)["ticket_code"]
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: scan(client, staff_headers, code, admit=True).json()["result"], range(2)))
        assert sorted(results) == ["admitted", "already_used"]

    def test_fake_code_is_invalid_and_reveals_nothing(self, client, world, customer_headers, staff_headers):
        real = confirmed_booking(client, world, customer_headers)["ticket_code"]
        fake = real.split(".")[0] + ".AAAAAAAAAAAAAAAA"
        for code in (fake, "MB12345678.abc", "not a ticket"):
            body = scan(client, staff_headers, code, admit=True).json()
            assert body["result"] == "invalid" and body["booking"] is None
        assert scan(client, staff_headers, real).json()["result"] == "valid"  # the real one was not touched

    def test_unconfirmed_booking_is_refused(self, client, world, customer_headers, staff_headers):
        ref = client.post(
            f"{API}/bookings", headers=customer_headers,
            json={"show_id": world["show"]["id"], "seat_ids": [world["seats"]["A3"]]},
        ).json()["booking_ref"]
        body = scan(client, staff_headers, ticket_code(ref), admit=True).json()
        assert body["result"] == "not_confirmed" and body["checked_in_at"] is None

    def test_finished_show_is_refused(self, client, world, customer_headers, staff_headers, db_conn):
        code = confirmed_booking(client, world, customer_headers)["ticket_code"]
        db_conn.execute(
            "UPDATE shows SET starts_at = now() - interval '6 hours', ends_at = now() - interval '3 hours' WHERE id = %s",
            (world["show"]["id"],),
        )
        assert scan(client, staff_headers, code, admit=True).json()["result"] == "show_over"

    def test_only_staff_and_admins_can_check(self, client, world, customer_headers, staff_headers):
        code = confirmed_booking(client, world, customer_headers)["ticket_code"]
        for path in ("check", "admit"):
            assert client.post(f"{API}/door/tickets/{path}", headers=customer_headers, json={"code": code}).status_code == 403
            assert client.post(f"{API}/door/tickets/{path}", json={"code": code}).status_code == 401
        assert scan(client, world["admin"], code).json()["result"] == "valid"   # admins can too

    def test_door_sees_no_contact_or_payment_details(self, client, world, customer_headers, staff_headers):
        code = confirmed_booking(client, world, customer_headers, label="B3")["ticket_code"]
        body = scan(client, staff_headers, code).json()
        seen = str(body)
        assert body["booking"]["seats"] == ["B3"] and body["booking"]["movie_title"] == "Dune: Part Two"
        for secret in ("user@example.com", "03001234567", "TX", "payment", "email", "phone", "total"):
            assert secret not in seen, secret


class TestStaffAccounts:
    def test_staff_can_do_nothing_but_check_tickets(self, client, world, staff_headers, customer_headers):
        ref = client.post(
            f"{API}/bookings", headers=customer_headers,
            json={"show_id": world["show"]["id"], "seat_ids": [world["seats"]["A4"]]},
        ).json()["booking_ref"]
        forbidden = [
            ("get", "/admin/stats", None),
            ("get", "/admin/staff", None),
            ("post", "/admin/staff", {"full_name": "Sneaky", "email": "x@example.com", "password": "SneakyPass1"}),
            ("get", "/bookings?all_users=true", None),
            ("post", f"/bookings/{ref}/approve", None),
            ("post", f"/bookings/{ref}/reject", {"note": "no"}),
            ("put", "/admin/payment-accounts/jazzcash", {"account_number": "03000000000", "account_title": "X"}),
            ("post", "/movies", {"title": "X", "duration_minutes": 90}),
            ("delete", f"/shows/{world['show']['id']}", None),
        ]
        for method, path, body in forbidden:
            kw = {"json": body} if body is not None else {}
            res = getattr(client, method)(f"{API}{path}", headers=staff_headers, **kw)
            assert res.status_code in (403, 422), (path, res.status_code)
            assert res.status_code == 403 or method != "get", path
        assert client.get(f"{API}/bookings/{ref}", headers=staff_headers).status_code in (403, 404)

    def test_admin_creates_lists_and_switches_off_staff(self, client, world):
        admin = world["admin"]
        res = client.post(f"{API}/admin/staff", headers=admin,
                          json={"full_name": "  Gate   One ", "email": "Gate1@Example.com", "password": "GatePass12"})
        assert res.status_code == 201, res.text
        staff = res.json()
        assert staff["role"] == "staff" and staff["full_name"] == "Gate One" and staff["email"] == "gate1@example.com"
        assert "password" not in str(staff) and "hash" not in str(staff)
        assert client.post(f"{API}/admin/staff", headers=admin,
                           json={"full_name": "Dup", "email": "gate1@example.com", "password": "GatePass12"}).status_code == 409
        assert [u["id"] for u in client.get(f"{API}/admin/staff", headers=admin).json()] == [staff["id"]]

        login = client.post(f"{API}/auth/login", json={"email": "gate1@example.com", "password": "GatePass12"})
        assert login.status_code == 200 and login.json()["user"]["role"] == "staff"
        token = {"Authorization": f"Bearer {login.json()['access_token']}"}
        assert scan(client, token, "not a ticket").json()["result"] == "invalid"

        off = client.patch(f"{API}/admin/staff/{staff['id']}", headers=admin, json={"is_active": False})
        assert off.status_code == 200 and off.json()["is_active"] is False
        assert scan(client, token, "not a ticket").status_code in (401, 403)        # old sign-in stops working
        assert client.post(f"{API}/auth/login", json={"email": "gate1@example.com", "password": "GatePass12"}).status_code == 403
        assert client.patch(f"{API}/admin/staff/{staff['id']}", headers=admin, json={"is_active": True}).json()["is_active"]

    def test_only_staff_accounts_can_be_switched_here(self, client, world, customer_headers, db_conn):
        customer_id = db_conn.execute("SELECT id FROM users WHERE email = 'user@example.com'").fetchone()[0]
        res = client.patch(f"{API}/admin/staff/{customer_id}", headers=world["admin"], json={"is_active": False})
        assert res.status_code == 404

    def test_staff_sign_in_lasts_a_shift(self):
        import jwt
        from app.core.config import get_settings
        from app.core.security import create_access_token
        settings = get_settings()
        for role, hours in (("staff", 12), ("customer", settings.access_token_expire_minutes / 60)):
            token, _ = create_access_token(1, role)
            claims = jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
            assert abs((claims["exp"] - claims["iat"]) / 3600 - hours) < 0.01
