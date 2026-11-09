"""Business logic for registration, login and user lookup.

Services take a Session plus validated schemas, raise AppError subclasses on
failure, and know nothing about HTTP.
"""

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import AuthenticationError, ConflictError, PermissionDeniedError
from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import User
from app.schemas.user import UserLogin, UserRegister


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(func.lower(User.email) == email.lower()))


def get_user_by_id(db: Session, user_id: int) -> User | None:
    return db.get(User, user_id)


def register_user(db: Session, data: UserRegister, role: str = "customer") -> User:
    if get_user_by_email(db, data.email):
        raise ConflictError("An account with this e-mail already exists.")

    user = User(
        full_name=data.full_name,
        email=data.email,
        phone=data.phone,
        password_hash=hash_password(data.password),
        role=role,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        # Two sign-ups with the same e-mail at the same moment: the unique index wins.
        db.rollback()
        raise ConflictError("An account with this e-mail already exists.")
    db.refresh(user)
    return user


def authenticate(db: Session, data: UserLogin) -> User:
    user = get_user_by_email(db, data.email)
    # Always run bcrypt, even for unknown e-mails, so response time doesn't reveal which exist.
    password_ok = verify_password(data.password, user.password_hash if user else None)
    if not user or not password_ok:
        raise AuthenticationError("Incorrect e-mail or password.")
    if not user.is_active:
        raise PermissionDeniedError("This account has been disabled.")
    return user


def issue_token(user: User) -> tuple[str, int]:
    return create_access_token(user.id, user.role)
