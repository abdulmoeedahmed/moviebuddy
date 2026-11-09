"""Tests for /api/v1/auth/*"""

from datetime import datetime, timedelta, timezone

import jwt

from app.core.config import get_settings
from tests.conftest import API

VALID = {
    "full_name": "  Ayesha   Khan ",
    "email": "Ayesha.Khan@Example.com",
    "phone": "+92 301 2345678",
    "password": "Secret123",
}


def error_fields(res) -> set[str]:
    return {d["field"] for d in res.json()["error"]["details"]}


# ---------------------------------------------------------------- register --
class TestRegister:
    def test_creates_customer_and_returns_token(self, client):
        res = client.post(f"{API}/auth/register", json=VALID)
        assert res.status_code == 201, res.text
        body = res.json()
        assert body["token_type"] == "bearer"
        assert body["access_token"]
        assert body["expires_in"] == 3600
        user = body["user"]
        assert user["email"] == "ayesha.khan@example.com"   # normalised to lower case
        assert user["full_name"] == "Ayesha Khan"           # extra spaces collapsed
        assert user["role"] == "customer"
        assert "password" not in user and "password_hash" not in user

    def test_password_is_hashed_in_db(self, client, db_conn):
        client.post(f"{API}/auth/register", json=VALID)
        stored = db_conn.execute("SELECT password_hash FROM users").fetchone()[0]
        assert stored != VALID["password"] and stored.startswith("$2b$")

    def test_duplicate_email_any_case_is_409(self, client):
        assert client.post(f"{API}/auth/register", json=VALID).status_code == 201
        res = client.post(f"{API}/auth/register", json={**VALID, "email": "AYESHA.KHAN@example.COM"})
        assert res.status_code == 409
        assert res.json()["error"]["code"] == "CONFLICT"

    def test_cannot_self_register_as_admin(self, client):
        res = client.post(f"{API}/auth/register", json={**VALID, "role": "admin"})
        assert res.status_code == 201
        assert res.json()["user"]["role"] == "customer"

    def test_validation_errors(self, client):
        res = client.post(
            f"{API}/auth/register",
            json={"full_name": "A", "email": "not-an-email", "phone": "abc", "password": "short"},
        )
        assert res.status_code == 422
        body = res.json()["error"]
        assert body["code"] == "VALIDATION_ERROR"
        assert error_fields(res) == {"full_name", "email", "phone", "password"}

    def test_password_needs_letter_and_number(self, client):
        for pw in ("onlyletters", "12345678"):
            res = client.post(f"{API}/auth/register", json={**VALID, "password": pw})
            assert res.status_code == 422 and error_fields(res) == {"password"}

    def test_password_over_72_bytes_rejected(self, client):
        res = client.post(f"{API}/auth/register", json={**VALID, "password": "a1" * 37})
        assert res.status_code == 422 and error_fields(res) == {"password"}

    def test_missing_body_fields(self, client):
        res = client.post(f"{API}/auth/register", json={})
        assert res.status_code == 422
        assert {"full_name", "email", "password"} <= error_fields(res)


# ------------------------------------------------------------------- login --
class TestLogin:
    def test_login_success(self, client):
        client.post(f"{API}/auth/register", json=VALID)
        res = client.post(f"{API}/auth/login", json={"email": "AYESHA.khan@example.com", "password": "Secret123"})
        assert res.status_code == 200
        assert res.json()["user"]["email"] == "ayesha.khan@example.com"

    def test_wrong_password_and_unknown_email_look_the_same(self, client):
        client.post(f"{API}/auth/register", json=VALID)
        wrong = client.post(f"{API}/auth/login", json={"email": VALID["email"], "password": "Wrong1234"})
        unknown = client.post(f"{API}/auth/login", json={"email": "nobody@example.com", "password": "Wrong1234"})
        assert wrong.status_code == unknown.status_code == 401
        assert wrong.json() == unknown.json()
        assert wrong.headers["WWW-Authenticate"] == "Bearer"

    def test_disabled_account_is_403(self, client, insert_user):
        insert_user("off@example.com", "Secret123", is_active=False)
        res = client.post(f"{API}/auth/login", json={"email": "off@example.com", "password": "Secret123"})
        assert res.status_code == 403

    def test_placeholder_hash_never_logs_in(self, client, db_conn):
        db_conn.execute(
            "INSERT INTO users (full_name, email, password_hash) VALUES ('X', 'seed@example.com', '$2b$12$SAMPLEONLY')"
        )
        res = client.post(f"{API}/auth/login", json={"email": "seed@example.com", "password": "anything1"})
        assert res.status_code == 401

    def test_oauth2_form_token_endpoint(self, client):
        client.post(f"{API}/auth/register", json=VALID)
        res = client.post(f"{API}/auth/token", data={"username": VALID["email"], "password": "Secret123"})
        assert res.status_code == 200 and res.json()["access_token"]
        bad = client.post(f"{API}/auth/token", data={"username": "not-an-email", "password": "x"})
        assert bad.status_code == 401


# ---------------------------------------------------------------------- me --
class TestMe:
    def test_me_with_token(self, client):
        token = client.post(f"{API}/auth/register", json=VALID).json()["access_token"]
        res = client.get(f"{API}/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert res.status_code == 200
        assert res.json()["email"] == "ayesha.khan@example.com"

    def test_me_without_token(self, client):
        res = client.get(f"{API}/auth/me")
        assert res.status_code == 401
        assert res.json()["error"]["code"] == "UNAUTHORIZED"

    def test_me_with_garbage_token(self, client):
        res = client.get(f"{API}/auth/me", headers={"Authorization": "Bearer not.a.jwt"})
        assert res.status_code == 401
        assert res.json()["error"]["message"] == "Invalid authentication token."

    def test_me_with_expired_token(self, client, insert_user):
        user_id = insert_user("old@example.com", "Secret123")
        s = get_settings()
        past = datetime.now(timezone.utc) - timedelta(hours=2)
        token = jwt.encode(
            {"sub": str(user_id), "role": "customer", "type": "access", "iat": past, "exp": past + timedelta(minutes=5)},
            s.jwt_secret_key,
            algorithm=s.jwt_algorithm,
        )
        res = client.get(f"{API}/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert res.status_code == 401
        assert "expired" in res.json()["error"]["message"]

    def test_token_signed_with_other_key_rejected(self, client, insert_user):
        user_id = insert_user("forged@example.com", "Secret123", role="admin")
        forged = jwt.encode(
            {"sub": str(user_id), "role": "admin", "type": "access",
             "exp": datetime.now(timezone.utc) + timedelta(hours=1)},
            "x" * 40,
            algorithm="HS256",
        )
        res = client.get(f"{API}/auth/me", headers={"Authorization": f"Bearer {forged}"})
        assert res.status_code == 401

    def test_token_for_deleted_user_rejected(self, client, db_conn):
        token = client.post(f"{API}/auth/register", json=VALID).json()["access_token"]
        db_conn.execute("DELETE FROM users")
        res = client.get(f"{API}/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert res.status_code == 401
