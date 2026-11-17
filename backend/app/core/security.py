"""Password hashing (bcrypt) and JWT access tokens."""

from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.core.config import get_settings

# bcrypt only uses the first 72 bytes of a password; the schemas reject longer ones.
BCRYPT_MAX_BYTES = 72

# Used to spend the same time on logins for unknown e-mails (avoids user enumeration by timing).
_DUMMY_HASH = bcrypt.hashpw(b"dummy-password", bcrypt.gensalt()).decode()


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(rounds=12)).decode()


def _looks_like_bcrypt(value: str | None) -> bool:
    return bool(value) and len(value) == 60 and value.startswith(("$2a$", "$2b$", "$2y$"))


def verify_password(password: str, password_hash: str | None) -> bool:
    # Malformed hashes (e.g. the seed's placeholders) would crash bcrypt, so they are
    # checked against a dummy hash instead: same timing, and the result is always False.
    usable = _looks_like_bcrypt(password_hash)
    try:
        matches = bcrypt.checkpw(
            password.encode("utf-8"), (password_hash if usable else _DUMMY_HASH).encode()
        )
    except ValueError:
        return False
    return usable and matches


def create_access_token(user_id: int, role: str) -> tuple[str, int]:
    """Return (token, lifetime_in_seconds)."""
    settings = get_settings()
    minutes = settings.staff_token_expire_minutes if role == "staff" else settings.access_token_expire_minutes
    expires_in = minutes * 60
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "role": role,
        "iat": now,
        "exp": now + timedelta(seconds=expires_in),
        "type": "access",
    }
    token = jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)
    return token, expires_in


def decode_access_token(token: str) -> dict:
    """Decode and validate a token. Raises jwt.PyJWTError if invalid or expired."""
    settings = get_settings()
    payload = jwt.decode(
        token,
        settings.jwt_secret_key,
        algorithms=[settings.jwt_algorithm],
        options={"require": ["sub", "exp", "type"]},
    )
    if payload.get("type") != "access":
        raise jwt.InvalidTokenError("Wrong token type")
    return payload
