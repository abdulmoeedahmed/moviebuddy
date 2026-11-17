"""Admin-only endpoints for the dashboard."""

from typing import Annotated

from fastapi import APIRouter, Query

from app.api.deps import AdminUser, DbSession
from app.schemas.admin import StatsOut
from app.schemas.common import ErrorResponse
from app.schemas.user import StaffCreate, StaffUpdate, UserOut
from app.services import admin_service, staff_service

router = APIRouter(prefix="/admin", tags=["Admin"])
_ERRORS = {401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}}


@router.get(
    "/stats",
    response_model=StatsOut,
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}},
    summary="Dashboard numbers: catalogue, bookings, revenue, daily revenue, top movies",
)
def stats(db: DbSession, _: AdminUser, days: Annotated[int, Query(ge=1, le=90)] = 7):
    return admin_service.get_stats(db, days=days)



# ------------------------------------------------------------ door staff --

@router.get("/staff", response_model=list[UserOut], responses=_ERRORS,
            summary="Door-staff accounts (they can only check tickets)")
def list_staff(db: DbSession, _: AdminUser):
    return staff_service.list_staff(db)


@router.post("/staff", response_model=UserOut, status_code=201,
             responses={**_ERRORS, 409: {"model": ErrorResponse}},
             summary="Create a door-staff account with a temporary password")
def create_staff(body: StaffCreate, db: DbSession, _: AdminUser):
    return staff_service.create_staff(db, body)


@router.patch("/staff/{user_id}", response_model=UserOut,
              responses={**_ERRORS, 404: {"model": ErrorResponse}},
              summary="Switch a door-staff account off (or back on)")
def update_staff(user_id: int, body: StaffUpdate, db: DbSession, _: AdminUser):
    return staff_service.update_staff(db, user_id, body)
