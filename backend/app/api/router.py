"""Collects every module's router under the API prefix (/api/v1)."""

from fastapi import APIRouter

from app.api.routes import admin, auth, bookings, cinemas, movies, payments, shows, waitlist

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(movies.router)
api_router.include_router(cinemas.router)
api_router.include_router(shows.router)
api_router.include_router(bookings.router)
api_router.include_router(payments.router)
api_router.include_router(admin.router)
api_router.include_router(waitlist.router)
