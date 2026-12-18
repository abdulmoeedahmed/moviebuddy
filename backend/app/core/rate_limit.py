"""Simple in-memory rate limits for sign-in and sign-up.

Stops password guessing (too many failed logins for one e-mail, or from one
address) and mass account creation. The live site runs as a single server
process, so keeping the counters in memory is enough; they reset on restart.
"""

import threading
import time
from collections import defaultdict, deque

from fastapi import Request, status

from app.core.exceptions import AppError


class TooManyRequestsError(AppError):
    status_code = status.HTTP_429_TOO_MANY_REQUESTS
    code = "TOO_MANY_REQUESTS"


class SlidingWindow:
    """At most `limit` events per `window` seconds for each key."""

    def __init__(self, limit: int, window: float):
        self.limit = limit
        self.window = window
        self._events: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def _trim(self, q: deque[float], now: float) -> None:
        while q and q[0] <= now - self.window:
            q.popleft()

    def blocked(self, key: str) -> bool:
        now = time.monotonic()
        with self._lock:
            q = self._events.get(key)
            if not q:
                return False
            self._trim(q, now)
            return len(q) >= self.limit

    def hit(self, key: str) -> None:
        now = time.monotonic()
        with self._lock:
            q = self._events[key]
            self._trim(q, now)
            q.append(now)
            if len(self._events) > 50_000:  # keep memory bounded
                for k in [k for k, v in self._events.items() if not v][:10_000]:
                    del self._events[k]

    def reset(self) -> None:
        with self._lock:
            self._events.clear()

    def events_clear(self, key: str) -> None:
        """Forget one key's events (e.g. failed logins after a password reset)."""
        with self._lock:
            self._events.pop(key, None)


# Failed logins: 10 per e-mail and 30 per address in 15 minutes.
failed_login_by_email = SlidingWindow(10, 15 * 60)
failed_login_by_ip = SlidingWindow(30, 15 * 60)
# New accounts: 10 per address per hour.
signup_by_ip = SlidingWindow(10, 60 * 60)

_WAIT = "Too many attempts. Please wait a few minutes and try again."


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def check_login_allowed(request: Request, email: str) -> None:
    if failed_login_by_email.blocked(email.lower()) or failed_login_by_ip.blocked(client_ip(request)):
        raise TooManyRequestsError(_WAIT)


def record_failed_login(request: Request, email: str) -> None:
    failed_login_by_email.hit(email.lower())
    failed_login_by_ip.hit(client_ip(request))


def check_signup_allowed(request: Request) -> None:
    ip = client_ip(request)
    if signup_by_ip.blocked(ip):
        raise TooManyRequestsError(_WAIT)
    signup_by_ip.hit(ip)


# Waitlist sign-ups: 10 per address per hour.
waitlist_by_ip = SlidingWindow(10, 60 * 60)


def check_waitlist_allowed(request: Request) -> None:
    ip = client_ip(request)
    if waitlist_by_ip.blocked(ip):
        raise TooManyRequestsError(_WAIT)
    waitlist_by_ip.hit(ip)


# "Notify me" on coming-soon films: 20 per address per hour.
alerts_by_ip = SlidingWindow(20, 60 * 60)


def check_alert_allowed(request: Request) -> None:
    ip = client_ip(request)
    if alerts_by_ip.blocked(ip):
        raise TooManyRequestsError(_WAIT)
    alerts_by_ip.hit(ip)


# "Forgot password" e-mails: 3 per e-mail and 10 per address per hour;
# trying reset links: 20 per address in 15 minutes.
reset_request_by_email = SlidingWindow(3, 60 * 60)
reset_request_by_ip = SlidingWindow(10, 60 * 60)
reset_attempt_by_ip = SlidingWindow(20, 15 * 60)


def check_reset_request_allowed(request: Request, email: str) -> None:
    ip = client_ip(request)
    if reset_request_by_email.blocked(email.lower()) or reset_request_by_ip.blocked(ip):
        raise TooManyRequestsError(_WAIT)
    reset_request_by_email.hit(email.lower())
    reset_request_by_ip.hit(ip)


def check_reset_attempt_allowed(request: Request) -> None:
    ip = client_ip(request)
    if reset_attempt_by_ip.blocked(ip):
        raise TooManyRequestsError(_WAIT)
    reset_attempt_by_ip.hit(ip)


def reset_all() -> None:
    for limiter in (failed_login_by_email, failed_login_by_ip, signup_by_ip,
                    reset_request_by_email, reset_request_by_ip, reset_attempt_by_ip, waitlist_by_ip):
        limiter.reset()
