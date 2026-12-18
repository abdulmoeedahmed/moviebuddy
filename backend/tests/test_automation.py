"""Things that happen by themselves (migration 025): customer e-mails, the release-day
switch, show reminders, "Notify me" and the launch e-mail to the waitlist."""

from datetime import date, datetime, timedelta, timezone

import pytest

from app.core import email
from app.db.session import SessionLocal
from app.services import automation
from tests.conftest import API, CINEMA_OK, future, pay


@pytest.fixture(autouse=True)
def empty_outbox():
    email.outbox.clear()
    yield
    email.outbox.clear()


def sent(to=None):
    return [m for m in email.outbox if to is None or m.to == to]


def book(client, headers, show_id, seat_ids):
    res = client.post(f"{API}/bookings", headers=headers, json={"show_id": show_id, "seat_ids": seat_ids})
    assert res.status_code == 201, res.text
    return res.json()["booking_ref"]


def report_payment(client, admin, headers, ref, tid="TX5550001"):
    client.put(f"{API}/admin/payment-accounts/jazzcash", headers=admin,
               json={"account_number": "03009998887", "account_title": "MovieBuddy"})
    res = client.post(f"{API}/bookings/{ref}/payment", headers=headers,
                      json={"payment_method": "jazzcash", "payer_account": "03001234567", "transaction_id": tid})
    assert res.status_code == 200, res.text


def run(job):
    with SessionLocal() as db:
        return job(db)


# ------------------------------------------------------------ customer e-mails --
def test_payment_received_then_confirmed(client, world, customer_headers):
    ref = book(client, customer_headers, world["show"]["id"], [world["seats"]["B2"], world["seats"]["B3"]])
    assert sent() == []                                   # holding seats sends nothing
    report_payment(client, world["admin"], customer_headers, ref)
    [checking] = sent("user@example.com")
    assert checking.subject.startswith("We're checking your payment")
    assert "TX5550001" in checking.text and ref in checking.text and "B2, B3" in checking.text

    email.outbox.clear()
    res = client.post(f"{API}/bookings/{ref}/approve", json=CINEMA_OK, headers=world["admin"])
    assert res.status_code == 200
    [booked] = sent("user@example.com")
    assert booked.subject == "You're booked · Dune: Part Two"
    assert ref in booked.text and "Nueplex Cinemas DHA" in booked.text and "non-refundable" in booked.text
    assert f"/bookings/{ref}" in booked.html


def test_rejected_payment(client, world, customer_headers):
    ref = book(client, customer_headers, world["show"]["id"], [world["seats"]["B2"]])
    report_payment(client, world["admin"], customer_headers, ref)
    email.outbox.clear()
    client.post(f"{API}/bookings/{ref}/reject", headers=world["admin"], json={"reason": "No payment arrived"})
    [mail] = sent("user@example.com")
    assert mail.subject == "We couldn't confirm your payment" and "No payment arrived" in mail.text


def test_sold_at_cinema(client, world, customer_headers):
    seat = world["seats"]["B2"]
    ref = book(client, customer_headers, world["show"]["id"], [seat])
    report_payment(client, world["admin"], customer_headers, ref)
    email.outbox.clear()
    res = client.post(f"{API}/bookings/{ref}/reject", headers=world["admin"],
                      json={"seats_sold_at_cinema": True, "sold_seat_ids": [seat]})
    assert res.status_code == 200, res.text
    [mail] = sent("user@example.com")
    assert mail.subject == "A seat was sold at the cinema" and "send your money back" in mail.text


def test_show_called_off(client, world, customer_headers, customer2_headers):
    paid = book(client, customer_headers, world["show"]["id"], [world["seats"]["B2"]])
    assert pay(client, world["admin"], customer_headers, paid).status_code == 200
    book(client, customer2_headers, world["show"]["id"], [world["seats"]["B3"]])   # only holding, never paid
    email.outbox.clear()
    assert client.post(f"{API}/shows/{world['show']['id']}/cancel", headers=world["admin"]).status_code == 200
    assert [m.to for m in sent()] == ["user@example.com"]          # not the one who never paid
    assert sent()[0].subject.startswith("Your show was cancelled") and "send your Rs" in sent()[0].text


def test_customer_cancelling_own_hold_gets_no_mail(client, world, customer_headers):
    ref = book(client, customer_headers, world["show"]["id"], [world["seats"]["B2"]])
    assert client.post(f"{API}/bookings/{ref}/cancel", headers=customer_headers).status_code == 200
    assert sent() == []


# ------------------------------------------------------------------ release day --
def test_release_day_switch(client, world):
    admin = world["admin"]
    for slug, title, released, runtime in [("out-today", "Out Today", "2026-01-10", 120),
                                           ("next-week", "Next Week", "2026-01-17", 120),
                                           ("no-runtime", "No Runtime", "2026-01-10", None)]:
        body = {"title": title, "slug": slug, "certificate": "PG", "release_date": released, "status": "coming_soon"}
        if runtime:
            body["duration_minutes"] = runtime
        assert client.post(f"{API}/movies", headers=admin, json=body).status_code == 201

    titles = run(lambda db: automation.release_due_films(db, today=date(2026, 1, 10)))
    assert titles == ["Out Today"]
    status = lambda s: client.get(f"{API}/movies/{s}").json()["status"]
    assert (status("out-today"), status("next-week"), status("no-runtime")) == ("now_showing", "coming_soon", "coming_soon")
    assert run(lambda db: automation.release_due_films(db, today=date(2026, 1, 10))) == []   # once only


# --------------------------------------------------------------- show reminders --
def test_show_reminder_once_three_hours_before(client, world, customer_headers):
    ref = book(client, customer_headers, world["show"]["id"], [world["seats"]["B2"]])
    pay(client, world["admin"], customer_headers, ref)
    email.outbox.clear()
    starts = datetime.fromisoformat(world["show"]["starts_at"])

    assert run(lambda db: automation.send_show_reminders(db, now=starts - timedelta(hours=5))) == 0   # too early
    assert run(lambda db: automation.send_show_reminders(db, now=starts - timedelta(hours=2))) == 1
    [mail] = sent("user@example.com")
    assert mail.subject.startswith("Your show is today · Dune: Part Two at ")
    assert run(lambda db: automation.send_show_reminders(db, now=starts - timedelta(hours=1))) == 0   # once only


# --------------------------------------------------------------------- notify me --
@pytest.fixture
def coming(client, world):
    movie = client.post(
        f"{API}/movies", headers=world["admin"],
        json={"title": "Avengers: Doomsday", "duration_minutes": 150, "certificate": "PG-13",
              "release_date": (date.today() + timedelta(days=20)).isoformat(), "status": "coming_soon"},
    ).json()
    show = client.post(f"{API}/shows", headers=world["admin"],
                       json={"movie_slug": movie["slug"], "hall_id": world["hall"]["id"],
                             "starts_at": future(days=20, hour=20).isoformat(), "base_price": 1200}).json()
    return {"movie": movie, "show": show}


def test_notify_me(client, world, coming, customer_headers):
    slug = coming["movie"]["slug"]
    res = client.post(f"{API}/movies/{slug}/notify", json={"email": " Sara@Example.com "})
    assert res.status_code == 201 and res.json() == {"email": "sara@example.com", "already": False}
    assert client.post(f"{API}/movies/{slug}/notify", json={"email": "sara@example.com"}).json()["already"] is True
    # signed in: the account's e-mail is used
    assert client.post(f"{API}/movies/{slug}/notify", json={}, headers=customer_headers).json()["email"] == "user@example.com"
    # signed out with no e-mail
    assert client.post(f"{API}/movies/{slug}/notify", json={}).status_code == 422
    # a film that is already out
    assert client.post(f"{API}/movies/{world['movie']['slug']}/notify", json={"email": "a@example.com"}).status_code == 422

    # nobody is e-mailed while the film can't be booked anywhere...
    assert run(automation.send_movie_alerts) == 0
    # ...then the cinema opens advance booking
    client.put(f"{API}/admin/advance-booking/{slug}/{world['cinema']['id']}", headers=world["admin"])
    assert run(automation.send_movie_alerts) == 2
    mails = {m.to: m for m in sent()}
    assert set(mails) == {"sara@example.com", "user@example.com"}
    assert mails["sara@example.com"].subject == "Avengers: Doomsday: booking is open"
    assert "Advance booking is now open at Nueplex Cinemas DHA" in mails["sara@example.com"].text
    assert run(automation.send_movie_alerts) == 0          # once only


def test_notify_me_when_released(client, world, coming):
    slug = coming["movie"]["slug"]
    client.post(f"{API}/movies/{slug}/notify", json={"email": "sara@example.com"})
    client.patch(f"{API}/movies/{slug}", headers=world["admin"], json={"status": "now_showing"})
    assert run(automation.send_movie_alerts) == 1
    assert "It's now showing at Nueplex Cinemas DHA" in sent()[0].text


# ------------------------------------------------------------------ launch day --
def test_launch_email_to_waitlist(client, world, customer_headers):
    for name, mail in [("Sara Khan", "sara@example.com"), ("Ali", "ali@example.com")]:
        client.post(f"{API}/waitlist", json={"name": name, "email": mail})
    assert client.post(f"{API}/admin/waitlist/launch-email", headers=customer_headers).status_code == 403

    res = client.post(f"{API}/admin/waitlist/launch-email", headers=world["admin"])
    assert res.json() == {"sent": 2, "left": 0}
    assert {m.to for m in sent()} == {"sara@example.com", "ali@example.com"}
    assert sent("sara@example.com")[0].subject == "MovieBuddy is open" and "Hi Sara," in sent("sara@example.com")[0].text
    overview = client.get(f"{API}/admin/waitlist", headers=world["admin"]).json()
    assert overview["launch_emailed"] == 2

    email.outbox.clear()
    assert client.post(f"{API}/admin/waitlist/launch-email", headers=world["admin"]).json() == {"sent": 0, "left": 0}
    assert sent() == []                                    # nobody gets it twice
