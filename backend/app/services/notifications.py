"""The e-mails MovieBuddy sends customers by itself (migration 025).

Each function builds the e-mail(s) for one event and hands them to `send_later`, so a
request never waits for the mail server and a mail problem never breaks a booking.

  payment received   -> "We're checking your payment"
  payment approved   -> "You're booked"            (the ticket details + booking number)
  payment rejected   -> "We couldn't confirm your payment" / "Seat sold at the cinema"
  booking cancelled  -> by an admin, or because the cinema called the show off
  3 hours before     -> "Your show is today"        (app.services.automation)
  "Notify me"        -> "Booking is open"          (app.services.automation)
  launch             -> "MovieBuddy is open"       (Admin -> Waitlist)

All of them share one dark, orange layout (`_layout`) and have a plain-text twin.
"""

from __future__ import annotations

import html
from collections.abc import Iterable
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from app.core.config import get_settings
from app.core.email import OutgoingEmail, send_later
from app.models.booking import Booking

KARACHI = timezone(timedelta(hours=5))   # Pakistan has no daylight saving

BG, CARD, LINE, TEXT, MUTED, ACCENT = "#1f1f1f", "#292929", "#3a3a3a", "#f2f2f2", "#a3a3a3", "#ff5b1f"
FONT = "Manrope,'Segoe UI',Helvetica,Arial,sans-serif"


# ------------------------------------------------------------------ helpers --
def _site() -> str:
    return get_settings().site_url.rstrip("/")


def when(moment: datetime) -> str:
    """'Fri 19 Dec, 7:30 pm' in Karachi time."""
    t = moment.astimezone(KARACHI)
    hour = t.strftime("%I").lstrip("0")
    return f"{t:%a} {t.day} {t:%b}, {hour}:{t:%M} {t.strftime('%p').lower()}"


def rupees(amount: Decimal | int) -> str:
    return f"Rs {int(round(amount)):,}"


def seat_labels(booking: Booking) -> str:
    seats = sorted(booking.seats, key=lambda bs: (len(bs.seat.row_label), bs.seat.row_label, bs.seat.seat_number))
    return ", ".join(f"{bs.seat.row_label}{bs.seat.seat_number}" for bs in seats)


def _first_name(booking: Booking) -> str:
    name = (booking.user.full_name or "").strip()
    return name.split()[0] if name else "there"


def _booking_rows(booking: Booking) -> list[tuple[str, str]]:
    show = booking.show
    return [
        ("Film", show.movie.title),
        ("Cinema", f"{show.hall.cinema.name} · {show.hall.name}"),
        ("When", when(show.starts_at)),
        ("Seats", seat_labels(booking)),
        ("Booking number", booking.booking_ref),
    ]


def _layout(*, heading: str, intro: list[str], blocks: list[list[tuple[str, str]]] | None = None,
            button: tuple[str, str] | None = None, note: str | None = None) -> str:
    """One e-mail page: wordmark, heading, paragraphs, detail tables, a button, a small note.
    Table-based with inline styles, the only thing every mail app draws the same."""
    e = html.escape
    paras = "".join(
        f'<p style="margin:0 0 14px;font:500 15px/1.6 {FONT};color:{TEXT}">{p}</p>' for p in intro
    )
    tables = ""
    for rows in blocks or []:
        cells = "".join(
            f'<tr><td style="padding:9px 0;border-top:1px solid {LINE};font:600 11px/1.4 {FONT};'
            f'letter-spacing:.08em;text-transform:uppercase;color:{MUTED};width:38%">{e(label)}</td>'
            f'<td style="padding:9px 0;border-top:1px solid {LINE};font:700 14px/1.4 {FONT};color:{TEXT}">'
            f"{e(value)}</td></tr>"
            for label, value in rows
        )
        tables += (
            f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" '
            f'style="margin:6px 0 18px;border-bottom:1px solid {LINE}">{cells}</table>'
        )
    cta = ""
    if button:
        label, url = button
        cta = (
            f'<p style="margin:8px 0 22px"><a href="{e(url, quote=True)}" style="display:inline-block;'
            f"padding:12px 22px;border-radius:999px;background:{ACCENT};color:#151515;"
            f'font:700 14px/1 {FONT};text-decoration:none">{e(label)}</a></p>'
        )
    small = (
        f'<p style="margin:0;font:500 12px/1.6 {FONT};color:{MUTED}">{note}</p>' if note else ""
    )
    return (
        f'<div style="margin:0;padding:28px 12px;background:{BG}">'
        f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" '
        f'style="max-width:520px;margin:0 auto;background:{CARD};border-radius:16px">'
        f'<tr><td style="padding:26px 28px 6px;font:800 13px/1 {FONT};letter-spacing:.22em;color:{TEXT}">'
        f'MOVIE<span style="color:{ACCENT}">BUDDY</span></td></tr>'
        f'<tr><td style="padding:18px 28px 28px">'
        f'<h1 style="margin:0 0 16px;font:900 26px/1.15 {FONT};color:{TEXT}">{e(heading)}</h1>'
        f"{paras}{tables}{cta}{small}</td></tr></table>"
        f'<p style="margin:16px 0 0;text-align:center;font:600 11px/1.5 {FONT};letter-spacing:.18em;'
        f'text-transform:uppercase;color:{MUTED}">Entertainment <span style="color:{ACCENT};'
        f'font-style:italic;text-transform:none;letter-spacing:0">made easy</span></p></div>'
    )


def _text(*, heading: str, intro: list[str], blocks: list[list[tuple[str, str]]] | None = None,
          button: tuple[str, str] | None = None, note: str | None = None) -> str:
    import re

    def plain(s: str) -> str:
        return html.unescape(re.sub(r"<[^>]+>", "", s))

    parts = [heading, ""] + [plain(p) for p in intro]
    for rows in blocks or []:
        parts += [""] + [f"{label}: {value}" for label, value in rows]
    if button:
        parts += ["", f"{button[0]}: {button[1]}"]
    if note:
        parts += ["", plain(note)]
    parts += ["", "MovieBuddy · Entertainment made easy"]
    return "\n".join(parts)


def _email(to: str, subject: str, **content) -> OutgoingEmail:
    return OutgoingEmail(to=to, subject=subject, text=_text(**content), html=_layout(**content))


def _group_blocks(bookings: list[Booking]) -> list[list[tuple[str, str]]]:
    return [_booking_rows(b) for b in bookings]


def _total(bookings: Iterable[Booking]) -> Decimal:
    return sum((b.total_amount for b in bookings), Decimal(0))


# ------------------------------------------------------------ the e-mails --
def payment_received(bookings: list[Booking]) -> OutgoingEmail:
    first = bookings[0]
    films = "your tickets" if len(bookings) == 1 else f"your {len(bookings)} bookings"
    return _email(
        first.user.email,
        f"We're checking your payment · {first.show.movie.title}" if len(bookings) == 1
        else "We're checking your payment",
        heading="We're checking your payment",
        intro=[
            f"Hi {html.escape(_first_name(first))},",
            f"We got your payment details for {films} ({rupees(_total(bookings))}, transaction ID "
            f"<b>{html.escape(first.payment_reference or '')}</b>). We're checking it now and your seats are "
            f"held while we do.",
            "You'll get another e-mail as soon as it's confirmed.",
        ],
        blocks=_group_blocks(bookings),
        button=("See your booking", f"{_site()}/bookings/{first.booking_ref}"),
    )


def booking_confirmed(bookings: list[Booking]) -> OutgoingEmail:
    first = bookings[0]
    many = len(bookings) > 1
    return _email(
        first.user.email,
        "You're booked" if many else f"You're booked · {first.show.movie.title}",
        heading="You're booked",
        intro=[
            f"Hi {html.escape(_first_name(first))},",
            "Your payment is confirmed and your seats are yours. "
            + ("Here are your bookings." if many else "Here's your booking."),
        ],
        blocks=_group_blocks(bookings),
        button=("Open your ticket", f"{_site()}/bookings/{first.booking_ref}"),
        note=(
            "<b>Collecting your tickets:</b> at the cinema's counter, give your name and the booking "
            "number. Please come at least 15 minutes before the show. Tickets are non-refundable."
        ),
    )


def payment_rejected(bookings: list[Booking], reason: str, *, sold_at_cinema: bool) -> OutgoingEmail:
    first = bookings[0]
    if sold_at_cinema:
        heading = "A seat was sold at the cinema"
        intro = [
            f"Hi {html.escape(_first_name(first))},",
            "Sorry: a seat you chose was sold at the cinema's own counter before we could book it, so this "
            "booking is cancelled. <b>We'll send your money back</b> to the account you paid from.",
            "Other seats may still be free for the same show.",
        ]
        button = ("Choose other seats", f"{_site()}/bookings/{first.booking_ref}")
    else:
        heading = "We couldn't confirm your payment"
        intro = [
            f"Hi {html.escape(_first_name(first))},",
            "We couldn't match your payment, so this booking is cancelled and the seats are free again.",
            f"Reason: {html.escape(reason)}",
            "If you did send the money, reply to this e-mail with a screenshot of the transfer and we'll sort it out.",
        ]
        button = ("See your booking", f"{_site()}/bookings/{first.booking_ref}")
    return _email(first.user.email, heading, heading=heading, intro=intro,
                  blocks=_group_blocks(bookings), button=button)


def booking_cancelled(booking: Booking, *, show_called_off: bool) -> OutgoingEmail:
    paid = booking.status == "refunded" or booking.payment_submitted_at is not None
    heading = "Your show was cancelled" if show_called_off else "Your booking was cancelled"
    why = (
        "The cinema has called off this show, so your booking is cancelled."
        if show_called_off else "Your booking has been cancelled by MovieBuddy."
    )
    intro = [f"Hi {html.escape(_first_name(booking))},", why]
    if paid:
        intro.append(f"<b>We'll send your {rupees(booking.total_amount)} back</b> to the account you paid from.")
    intro.append("Sorry about this.")
    return _email(booking.user.email, f"{heading} · {booking.show.movie.title}", heading=heading,
                  intro=intro, blocks=[_booking_rows(booking)],
                  button=("Find another show", f"{_site()}/movies/{booking.show.movie.slug}"))


def show_reminder(booking: Booking) -> OutgoingEmail:
    show = booking.show
    return _email(
        booking.user.email,
        f"Your show is today · {show.movie.title} at {when(show.starts_at).split(', ')[1]}",
        heading="Your show is today",
        intro=[
            f"Hi {html.escape(_first_name(booking))},",
            f"<b>{html.escape(show.movie.title)}</b> starts at {when(show.starts_at).split(', ')[1]}. "
            "Collect your tickets at the cinema's counter with your name and booking number. "
            "Please come at least 15 minutes early.",
        ],
        blocks=[_booking_rows(booking)],
        button=("Open your ticket", f"{_site()}/bookings/{booking.booking_ref}"),
    )


def booking_open(email: str, movie, cinemas: list[str], *, advance: bool) -> OutgoingEmail:
    where = ", ".join(cinemas[:-1]) + f" and {cinemas[-1]}" if len(cinemas) > 1 else (cinemas[0] if cinemas else "")
    heading = f"{movie.title}: booking is open"
    lines = [
        "You asked us to tell you when you could book this film."
        + (f" Advance booking is now open at {html.escape(where)}." if advance and where
           else f" It's now showing{' at ' + html.escape(where) if where else ''}."),
    ]
    if advance:
        lines.append(f"It's in cinemas from {movie.release_date.day} {movie.release_date:%b}. Good seats go first.")
    return _email(email, heading, heading=heading, intro=lines,
                  button=("Book tickets", f"{_site()}/movies/{movie.slug}"),
                  note="You're getting this once because you pressed \"Notify me\" on MovieBuddy.")


def launch(email: str, name: str) -> OutgoingEmail:
    return _email(
        email,
        "MovieBuddy is open",
        heading="MovieBuddy is open",
        intro=[
            f"Hi {html.escape((name or '').split()[0] if name else 'there')},",
            "Thanks for waiting. You can now see what's showing at Karachi's cinemas, pick your exact seats "
            "and book in a few taps.",
        ],
        button=("Book your first film", _site()),
        note="You're getting this because you joined the MovieBuddy waitlist. We won't e-mail you again about it.",
    )


# ------------------------------------------------------------ send helpers --
def send(messages: list[OutgoingEmail | None]) -> None:
    send_later([m for m in messages if m is not None])
