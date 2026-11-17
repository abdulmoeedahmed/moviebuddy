"""Admin-only endpoints for the dashboard."""

from typing import Annotated

from fastapi import APIRouter, Query

from app.api.deps import AdminUser, DbSession
from app.schemas.admin import StatsOut
from app.schemas.ticket import TicketCheckOut, TicketScan
from app.schemas.common import ErrorResponse
from app.services import admin_service, ticket_service

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get(
    "/stats",
    response_model=StatsOut,
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}},
    summary="Dashboard numbers: catalogue, bookings, revenue, daily revenue, top movies",
)
def stats(db: DbSession, _: AdminUser, days: Annotated[int, Query(ge=1, le=90)] = 7):
    return admin_service.get_stats(db, days=days)


# ------------------------------------------------------------ door checks --
@router.post(
    "/tickets/check",
    response_model=TicketCheckOut,
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}},
    summary="Look up a scanned e-ticket QR without marking it used",
)
def check_ticket(body: TicketScan, db: DbSession, admin: AdminUser):
    return ticket_service.check(db, body.code, admin, admit=False)


@router.post(
    "/tickets/admit",
    response_model=TicketCheckOut,
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}},
    summary="Admit an e-ticket: marks it used, so any copy of the QR is refused",
)
def admit_ticket(body: TicketScan, db: DbSession, admin: AdminUser):
    return ticket_service.check(db, body.code, admin, admit=True)
