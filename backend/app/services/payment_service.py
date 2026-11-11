"""MovieBuddy's own wallet accounts that customers send money to."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.payment import PaymentAccount
from app.schemas.payment import PaymentAccountIn

METHODS = ("easypaisa", "jazzcash", "nayapay", "sadapay")


def list_accounts(db: Session, *, active_only: bool) -> list[PaymentAccount]:
    stmt = select(PaymentAccount)
    if active_only:
        stmt = stmt.where(PaymentAccount.is_active)
    accounts = {a.method: a for a in db.scalars(stmt)}
    return [accounts[m] for m in METHODS if m in accounts]   # checkout order


def save_account(db: Session, method: str, data: PaymentAccountIn) -> PaymentAccount:
    account = db.get(PaymentAccount, method) or PaymentAccount(method=method)
    account.account_number = data.account_number
    account.account_title = data.account_title
    account.is_active = data.is_active
    db.add(account)
    db.commit()
    db.refresh(account)
    return account


def delete_account(db: Session, method: str) -> None:
    account = db.get(PaymentAccount, method)
    if account is not None:
        db.delete(account)
        db.commit()
