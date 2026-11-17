"""Signed ticket codes: what the QR code on a MovieBuddy e-ticket carries.

A code is the booking reference plus a signature only this server can make:

    MB7K2X9Q.Zq3o0lUvXh1nVZ0b

The signature is an HMAC of the reference, keyed from the server's secret, so a
made-up or edited code fails verification. Copies of a real code (screenshots,
forwarded images) are stopped at the door instead: the first scan admits the
booking and records `checked_in_at`, every later scan shows "already used".

The key is derived from JWT_SECRET_KEY, so changing that secret also changes
every ticket code (old QR codes would then read as invalid).
"""

import base64
import hashlib
import hmac
import re

from app.core.config import get_settings

_REF = re.compile(r"^MB[A-Z0-9]{6,10}$")
_LABEL = b"moviebuddy-ticket-v1:"
_SIG_BYTES = 12  # 96-bit signature: 16 characters in the code


def _key() -> bytes:
    secret = get_settings().jwt_secret_key.encode()
    return hmac.new(secret, b"ticket-signing-key", hashlib.sha256).digest()


def _signature(ref: str) -> str:
    digest = hmac.new(_key(), _LABEL + ref.encode(), hashlib.sha256).digest()[:_SIG_BYTES]
    return base64.urlsafe_b64encode(digest).decode().rstrip("=")


def ticket_code(booking_ref: str) -> str:
    """The code printed in a booking's QR."""
    return f"{booking_ref}.{_signature(booking_ref)}"


def read_ticket_code(raw: str) -> str | None:
    """Booking reference from a scanned code, or None if it is fake or damaged.

    Accepts the bare code or the full link the QR opens (…/t/<code>)."""
    code = raw.strip().rstrip("/").rsplit("/", 1)[-1]
    ref, dot, sig = code.partition(".")
    if not dot or not _REF.match(ref):
        return None
    return ref if hmac.compare_digest(sig, _signature(ref)) else None
