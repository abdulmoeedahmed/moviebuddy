"""Door checks: door staff (and admins) scan e-ticket QR codes at the cinema entrance.

This is the only thing a 'staff' account can do."""

from fastapi import APIRouter

from app.api.deps import DbSession, DoorUser
from app.schemas.common import ErrorResponse
from app.schemas.ticket import TicketCheckOut, TicketScan
from app.services import ticket_service

router = APIRouter(prefix="/door", tags=["Door"])
_ERRORS = {401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}}


@router.post("/tickets/check", response_model=TicketCheckOut, responses=_ERRORS,
             summary="Look up a scanned e-ticket QR without marking it used")
def check_ticket(body: TicketScan, db: DbSession, staff: DoorUser):
    return ticket_service.check(db, body.code, staff, admit=False)


@router.post("/tickets/admit", response_model=TicketCheckOut, responses=_ERRORS,
             summary="Admit an e-ticket: marks it used, so any copy of the QR is refused")
def admit_ticket(body: TicketScan, db: DbSession, staff: DoorUser):
    return ticket_service.check(db, body.code, staff, admit=True)
