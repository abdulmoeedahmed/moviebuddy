"""Waitlist: anyone can join; admins see who is waiting."""

from fastapi import APIRouter, Request, Response, status

from app.api.deps import AdminUser, DbSession
from app.core import rate_limit
from app.schemas.common import ErrorResponse
from app.schemas.waitlist import LaunchEmailResult, WaitlistAdminOut, WaitlistCount, WaitlistJoin, WaitlistJoined
from app.services import waitlist_service

router = APIRouter(tags=["Waitlist"])
_ADMIN = {401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}}


@router.post(
    "/waitlist",
    response_model=WaitlistJoined,
    status_code=status.HTTP_201_CREATED,
    responses={429: {"model": ErrorResponse}},
    summary="Join the waitlist (one place per e-mail)",
)
def join_waitlist(data: WaitlistJoin, request: Request, db: DbSession):
    rate_limit.check_waitlist_allowed(request)
    return waitlist_service.join(db, data)


@router.get("/waitlist/count", response_model=WaitlistCount, summary="How many people are waiting")
def waitlist_count(db: DbSession):
    return WaitlistCount(count=waitlist_service.count(db))


@router.get("/admin/waitlist", response_model=WaitlistAdminOut, responses=_ADMIN, summary="Everyone on the waitlist (admin)")
def admin_waitlist(db: DbSession, _: AdminUser):
    return waitlist_service.admin_overview(db)


@router.get("/admin/waitlist.csv", responses=_ADMIN, summary="The waitlist as a spreadsheet file (admin)")
def admin_waitlist_csv(db: DbSession, _: AdminUser):
    return Response(
        content="\ufeff" + waitlist_service.as_csv(db),  # BOM so Excel reads Urdu names correctly
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="moviebuddy-waitlist.csv"'},
    )


@router.post(
    "/admin/waitlist/launch-email",
    response_model=LaunchEmailResult,
    responses=_ADMIN,
    summary="Launch day: e-mail everyone on the waitlist that MovieBuddy is open (admin)",
)
def admin_launch_email(db: DbSession, _: AdminUser):
    return waitlist_service.send_launch_emails(db)
