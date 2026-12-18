"""Outgoing e-mail: password reset links and the customer e-mails in app.services.notifications.

Sends through any SMTP server set in the settings (on the live site, Gmail with an
app password). With no SMTP host - development and tests - nothing is sent: the
message is logged and kept in `outbox`, so the link can still be used locally.
"""

import logging
import smtplib
import ssl
import threading
from dataclasses import dataclass
from email.message import EmailMessage

from app.core.config import get_settings

logger = logging.getLogger("moviebuddy.email")


@dataclass
class OutgoingEmail:
    to: str
    subject: str
    text: str
    html: str | None = None


outbox: list[OutgoingEmail] = []   # what was "sent" without SMTP (dev/tests); newest last


def send_email(message: OutgoingEmail) -> None:
    """Send one e-mail. Never raises: a failed send is logged, not shown to the customer."""
    settings = get_settings()
    if not settings.smtp_host:
        outbox.append(message)
        del outbox[:-50]
        logger.info("E-mail not sent (no SMTP set) to %s: %s\n%s", message.to, message.subject, message.text)
        return

    msg = EmailMessage()
    msg["From"] = f"MovieBuddy <{settings.mail_from or settings.smtp_user}>"
    msg["To"] = message.to
    msg["Subject"] = message.subject
    msg.set_content(message.text)
    if message.html:
        msg.add_alternative(message.html, subtype="html")
    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20) as smtp:
            smtp.starttls(context=ssl.create_default_context())
            if settings.smtp_user and settings.smtp_password:
                smtp.login(settings.smtp_user, settings.smtp_password)
            smtp.send_message(msg)
        logger.info("E-mail sent to %s: %s", message.to, message.subject)
    except Exception:  # noqa: BLE001 - mail problems must never break the request
        logger.exception("Could not send e-mail to %s", message.to)


def send_later(messages: list[OutgoingEmail]) -> None:
    """Send e-mails without making the customer wait: in a background thread when SMTP is
    set, straight into `outbox` otherwise (so tests see them at once)."""
    messages = [m for m in messages if m and m.to]
    if not messages:
        return
    if not get_settings().smtp_host:
        for message in messages:
            send_email(message)
        return

    def run() -> None:
        for message in messages:
            send_email(message)

    threading.Thread(target=run, name="moviebuddy-email", daemon=True).start()
