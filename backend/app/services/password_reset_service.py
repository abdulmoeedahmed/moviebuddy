"""'Forgot password': e-mail a one-time link, then set a new password with it.

* The link carries a random token (256 bits). Only its SHA-256 hash is stored, so
  the table alone can't be used to reset anyone's password.
* A link works once and for `password_reset_minutes` (30); asking for a new link
  cancels older ones, and using one cancels the rest.
* Asking for a link always gets the same answer, whether or not the e-mail has an
  account, so the form can't be used to find out who is registered.
"""

import hashlib
import html
import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.email import OutgoingEmail
from app.core.exceptions import BusinessRuleError
from app.core.security import hash_password
from app.models.user import PasswordReset, User
from app.services.auth_service import get_user_by_email

INVALID_LINK = "This reset link is invalid or has expired. Please ask for a new one."


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _cancel_open_links(db: Session, user_id: int, now: datetime) -> None:
    db.execute(
        update(PasswordReset)
        .where(PasswordReset.user_id == user_id, PasswordReset.used_at.is_(None))
        .values(used_at=now)
    )


def request_reset(db: Session, email: str, site_url: str) -> OutgoingEmail | None:
    """Create a reset link for this e-mail's account and return the e-mail to send.
    None when there is no active account (the caller answers the same either way)."""
    user = get_user_by_email(db, email)
    if user is None or not user.is_active:
        return None
    now = _now()
    minutes = get_settings().password_reset_minutes
    token = secrets.token_urlsafe(32)
    _cancel_open_links(db, user.id, now)
    db.add(PasswordReset(user_id=user.id, token_hash=_hash(token), expires_at=now + timedelta(minutes=minutes)))
    db.commit()

    link = f"{site_url.rstrip('/')}/reset-password?token={token}"
    name = user.full_name.split()[0] if user.full_name else "there"
    text = (
        f"Hi {name},\n\n"
        f"Someone (hopefully you) asked to reset the password for your MovieBuddy account.\n"
        f"Open this link to choose a new password. It works once, for {minutes} minutes:\n\n"
        f"{link}\n\n"
        f"If you didn't ask for this, ignore this e-mail: your password stays the same.\n\n"
        f"MovieBuddy"
    )
    safe_link = html.escape(link, quote=True)
    body = (
        f"<p>Hi {html.escape(name)},</p>"
        f"<p>Someone (hopefully you) asked to reset the password for your MovieBuddy account.</p>"
        f'<p><a href="{safe_link}" style="display:inline-block;padding:10px 18px;border-radius:999px;'
        f'background:#ff5b1f;color:#151515;font-weight:700;text-decoration:none">Choose a new password</a></p>'
        f"<p>The link works once, for {minutes} minutes. If the button doesn't work, copy this into "
        f"your browser:<br>{safe_link}</p>"
        f"<p>If you didn't ask for this, ignore this e-mail: your password stays the same.</p>"
        f"<p>MovieBuddy</p>"
    )
    return OutgoingEmail(to=user.email, subject="Reset your MovieBuddy password", text=text, html=body)


def reset_password(db: Session, token: str, new_password: str) -> User:
    """Use a link: set the new password and cancel every other open link for the account."""
    now = _now()
    reset = db.scalar(
        select(PasswordReset).where(PasswordReset.token_hash == _hash(token)).with_for_update()
    )
    if reset is None or reset.used_at is not None or reset.expires_at <= now:
        raise BusinessRuleError(INVALID_LINK)
    user = db.get(User, reset.user_id)
    if user is None or not user.is_active:
        raise BusinessRuleError(INVALID_LINK)
    user.password_hash = hash_password(new_password)
    _cancel_open_links(db, user.id, now)
    db.commit()
    return user
