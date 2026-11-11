"""MovieBuddy's wallet accounts: public list for checkout, admin editing."""

from typing import Annotated

from fastapi import APIRouter, Path, Response, status

from app.api.deps import AdminUser, DbSession
from app.schemas.booking import PaymentMethod
from app.schemas.common import ErrorResponse
from app.schemas.payment import PaymentAccountIn, PaymentAccountOut
from app.services import payment_service

router = APIRouter(tags=["Payments"])
_ADMIN = {401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}}
Method = Annotated[PaymentMethod, Path()]


@router.get(
    "/payment-accounts",
    response_model=list[PaymentAccountOut],
    summary="Wallets customers can pay into (active only)",
)
def public_accounts(db: DbSession):
    return payment_service.list_accounts(db, active_only=True)


@router.get(
    "/admin/payment-accounts",
    response_model=list[PaymentAccountOut],
    responses=_ADMIN,
    summary="Admin: all of MovieBuddy's wallet accounts",
)
def admin_accounts(db: DbSession, _: AdminUser):
    return payment_service.list_accounts(db, active_only=False)


@router.put(
    "/admin/payment-accounts/{method}",
    response_model=PaymentAccountOut,
    responses={**_ADMIN, 422: {"model": ErrorResponse}},
    summary="Admin: set the wallet number customers pay into",
)
def save_account(method: Method, data: PaymentAccountIn, db: DbSession, _: AdminUser):
    return payment_service.save_account(db, method, data)


@router.delete(
    "/admin/payment-accounts/{method}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=_ADMIN,
    summary="Admin: stop offering a wallet and forget its number",
)
def delete_account(method: Method, db: DbSession, _: AdminUser):
    payment_service.delete_account(db, method)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
