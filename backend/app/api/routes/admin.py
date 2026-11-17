"""Admin-only endpoints for the dashboard."""

from typing import Annotated

from fastapi import APIRouter, Query

from app.api.deps import AdminUser, DbSession
from app.schemas.admin import StatsOut
from app.schemas.common import ErrorResponse
from app.services import admin_service

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get(
    "/stats",
    response_model=StatsOut,
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}},
    summary="Dashboard numbers: catalogue, bookings, revenue, daily revenue, top movies",
)
def stats(db: DbSession, _: AdminUser, days: Annotated[int, Query(ge=1, le=90)] = 7):
    return admin_service.get_stats(db, days=days)
