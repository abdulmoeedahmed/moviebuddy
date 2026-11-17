"""Security basics: sign-in / sign-up limits and the headers on every response."""

from app.core.config import get_settings
from app.main import create_app
from tests.conftest import API


def test_password_guessing_is_stopped(client, insert_user):
    insert_user("victim@example.com", "RightPass1")
    for _ in range(10):
        res = client.post(f"{API}/auth/login", json={"email": "victim@example.com", "password": "WrongPass1"})
        assert res.status_code == 401
    # 11th try: blocked, even with the right password
    res = client.post(f"{API}/auth/login", json={"email": "Victim@Example.com", "password": "RightPass1"})
    assert res.status_code == 429 and res.json()["error"]["code"] == "TOO_MANY_REQUESTS"
    # the form login used by the docs shares the same limit
    res = client.post(f"{API}/auth/token", data={"username": "victim@example.com", "password": "RightPass1"})
    assert res.status_code == 429


def test_successful_logins_are_not_limited(client, insert_user):
    insert_user("busy@example.com", "RightPass1")
    for _ in range(15):
        assert client.post(f"{API}/auth/login", json={"email": "busy@example.com", "password": "RightPass1"}).status_code == 200


def test_mass_sign_ups_are_stopped(client):
    for i in range(10):
        res = client.post(f"{API}/auth/register",
                          json={"full_name": "Bot Account", "email": f"bot{i}@example.com", "password": "BotPass12"})
        assert res.status_code == 201, res.text
    res = client.post(f"{API}/auth/register",
                      json={"full_name": "Bot Account", "email": "bot99@example.com", "password": "BotPass12"})
    assert res.status_code == 429


def test_security_headers_on_every_response(client):
    for path in ("/health", f"{API}/movies", f"{API}/auth/me"):
        h = client.get(path).headers
        assert h["x-content-type-options"] == "nosniff"
        assert h["x-frame-options"] == "DENY"
        assert "frame-ancestors 'none'" in h["content-security-policy"]
        assert h["referrer-policy"] == "strict-origin-when-cross-origin"


def test_api_docs_hidden_on_the_live_site(monkeypatch):
    from fastapi.testclient import TestClient

    settings = get_settings()
    monkeypatch.setattr(settings, "environment", "production")
    monkeypatch.setattr(settings, "hold_sweep_interval_seconds", 0)
    with TestClient(create_app()) as c:
        for path in ("/docs", "/redoc", "/openapi.json"):
            assert c.get(path).status_code == 404
