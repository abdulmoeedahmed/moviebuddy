"""Tests for 'forgot password': /api/v1/auth/forgot-password and /auth/reset-password"""

import re

import pytest

from app.core import email
from tests.conftest import API

USER = {"full_name": "Sara Ahmed", "email": "sara@example.com", "password": "OldSecret1"}
SAME_REPLY = "If an account exists for this e-mail, we've sent it a link to reset the password."


@pytest.fixture(autouse=True)
def empty_outbox():
    email.outbox.clear()
    yield
    email.outbox.clear()


@pytest.fixture
def sara(client):
    assert client.post(f"{API}/auth/register", json=USER).status_code == 201


def ask(client, address="sara@example.com", **headers):
    return client.post(f"{API}/auth/forgot-password", json={"email": address}, headers=headers)


def token_from_last_email() -> str:
    return re.search(r"reset-password\?token=([\w-]+)", email.outbox[-1].text).group(1)


def reset(client, token, password="NewSecret2"):
    return client.post(f"{API}/auth/reset-password", json={"token": token, "new_password": password})


def can_login(client, password) -> bool:
    res = client.post(f"{API}/auth/login", json={"email": USER["email"], "password": password})
    return res.status_code == 200


def test_reset_with_the_emailed_link(client, sara):
    res = ask(client, "SARA@example.com")             # any letter case
    assert res.status_code == 202 and res.json()["message"] == SAME_REPLY
    assert len(email.outbox) == 1
    mail = email.outbox[0]
    assert mail.to == "sara@example.com" and "Reset your MovieBuddy password" in mail.subject
    assert "30 minutes" in mail.text

    res = reset(client, token_from_last_email())
    assert res.status_code == 200, res.text
    assert can_login(client, "NewSecret2") and not can_login(client, "OldSecret1")


def test_same_answer_for_unknown_email(client, sara):
    res = ask(client, "nobody@example.com")
    assert res.status_code == 202 and res.json()["message"] == SAME_REPLY
    assert email.outbox == []                          # nothing sent, nothing revealed


def test_link_works_once(client, sara):
    ask(client)
    token = token_from_last_email()
    assert reset(client, token).status_code == 200
    res = reset(client, token, "Another3x")
    assert res.status_code == 422 and "invalid or has expired" in res.json()["error"]["message"]
    assert can_login(client, "NewSecret2")


def test_new_link_cancels_the_old_one(client, sara):
    ask(client)
    first = token_from_last_email()
    ask(client)
    second = token_from_last_email()
    assert first != second
    assert reset(client, first).status_code == 422
    assert reset(client, second).status_code == 200


def test_expired_link(client, sara, db_conn):
    ask(client)
    db_conn.execute("UPDATE password_resets SET expires_at = now() - interval '1 minute'")
    assert reset(client, token_from_last_email()).status_code == 422
    assert can_login(client, "OldSecret1")


def test_made_up_token(client, sara):
    assert reset(client, "x" * 43).status_code == 422


def test_new_password_must_be_strong(client, sara):
    ask(client)
    res = reset(client, token_from_last_email(), "short")
    assert res.status_code == 422
    assert can_login(client, "OldSecret1")             # nothing changed, link still usable
    assert reset(client, token_from_last_email()).status_code == 200


def test_only_a_hash_of_the_token_is_stored(client, sara, db_conn):
    ask(client)
    token = token_from_last_email()
    stored = db_conn.execute("SELECT token_hash FROM password_resets").fetchone()[0]
    assert len(stored) == 64 and token not in stored


def test_link_points_to_the_site_used(client, sara):
    ask(client, **{"Origin": "https://moviebuddypk.vercel.app"})
    assert "https://moviebuddypk.vercel.app/reset-password?token=" in email.outbox[-1].text
    ask(client, **{"Origin": "https://evil.example.com"})   # not ours: the default site instead
    assert "evil.example.com" not in email.outbox[-1].text


def test_too_many_requests_for_one_email(client, sara):
    for _ in range(3):
        assert ask(client).status_code == 202
    assert ask(client).status_code == 429
    assert len(email.outbox) == 3
