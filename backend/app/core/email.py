"""Outgoing e-mail (only "forgot password" links so far).

Sends through any SMTP server set in the settings (on the live site, Gmail with an
app password). With no SMTP host - development and tests - nothing is sent: the
message is logged and kept in `outbox`, so the link can still be used locally.
"""

import logging
import smtplib
import ssl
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
