"""FastAPI application entry point.

Run:  uvicorn app.main:app --reload
Docs: http://localhost:8000/docs
"""

import asyncio
import contextlib
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.api.router import api_router
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.db.session import SessionLocal, engine
from app.services import automation
from app.services.booking_holds import expire_stale_holds
from app.web import mount_frontend

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("moviebuddy")


def _sweep_once() -> int:
    with SessionLocal() as db:
        released = expire_stale_holds(db)
        automation.run_all(db)   # release days, show reminders, "Notify me" e-mails
        return released


async def _sweep_expired_holds(interval: int) -> None:
    """Every `interval` seconds, cancel pending bookings whose hold ran out and run the
    automatic jobs (app.services.automation)."""
    while True:
        await asyncio.sleep(interval)
        try:
            released = await asyncio.to_thread(_sweep_once)
            if released:
                logger.info("Released %d expired seat hold(s)", released)
        except Exception:  # keep the loop alive if the DB blips
            logger.exception("Seat-hold sweep failed")


@asynccontextmanager
async def lifespan(_: FastAPI):
    interval = get_settings().hold_sweep_interval_seconds
    task = asyncio.create_task(_sweep_expired_holds(interval)) if interval > 0 else None
    yield
    if task:
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await task


# Sent with every response. The website only loads its own code, Google Fonts
# and poster images; it can't be framed by other sites (clickjacking).
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=(), payment=()",
    "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
    "Content-Security-Policy": (
        "default-src 'self'; script-src 'self'; "
        "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
        "font-src 'self' https://fonts.gstatic.com; img-src 'self' data: https:; "
        "connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'; object-src 'none'"
    ),
}


def create_app() -> FastAPI:
    settings = get_settings()
    production = settings.environment == "production"
    app = FastAPI(
        title=settings.app_name,
        version="0.2.0",
        description="Backend API for MovieBuddy - cinema browsing and ticket booking.",
        lifespan=lifespan,
        # The interactive API docs are for development only
        docs_url=None if production else "/docs",
        redoc_url=None if production else "/redoc",
        openapi_url=None if production else "/openapi.json",
    )

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        for name, value in SECURITY_HEADERS.items():
            # /docs (development only) loads Swagger UI from a CDN, so no CSP there
            if name == "Content-Security-Policy" and request.url.path in ("/docs", "/redoc"):
                continue
            response.headers.setdefault(name, value)
        return response


    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)
    app.include_router(api_router, prefix=settings.api_prefix)

    @app.get("/health", tags=["Health"], summary="Liveness + database check")
    def health() -> dict:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {"status": "ok", "database": "ok"}

    # Must come last: its catch-all route serves the website for every other path.
    if settings.frontend_dist:
        mount_frontend(app, Path(settings.frontend_dist), settings.api_prefix)

    return app


app = create_app()
