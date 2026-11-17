"""Reusable FastAPI dependencies: DB session, current user, admin guard."""

from typing import Annotated

import jwt
from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import AuthenticationError, PermissionDeniedError
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.user import User
from app.services import auth_service

# tokenUrl powers the "Authorize" button in Swagger UI (/docs).
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl=f"{get_settings().api_prefix}/auth/token", auto_error=False
)

DbSession = Annotated[Session, Depends(get_db)]


def get_current_user(
    db: DbSession, token: Annotated[str | None, Depends(oauth2_scheme)]
) -> User:
    if not token:
        raise AuthenticationError("Not authenticated. Send 'Authorization: Bearer <token>'.")
    try:
        payload = decode_access_token(token)
        user_id = int(payload["sub"])
    except (jwt.ExpiredSignatureError,):
        raise AuthenticationError("Your session has expired. Please log in again.")
    except (jwt.PyJWTError, ValueError, KeyError):
        raise AuthenticationError("Invalid authentication token.")

    user = auth_service.get_user_by_id(db, user_id)
    if user is None:
        raise AuthenticationError("Invalid authentication token.")
    if not user.is_active:
        raise PermissionDeniedError("This account has been disabled.")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def get_optional_user(
    db: DbSession, token: Annotated[str | None, Depends(oauth2_scheme)]
) -> User | None:
    """The signed-in user if a token was sent, else None (for public endpoints with admin extras)."""
    return get_current_user(db, token) if token else None


OptionalUser = Annotated[User | None, Depends(get_optional_user)]


def require_admin(user: CurrentUser) -> User:
    if not user.is_admin:
        raise PermissionDeniedError("Administrator access is required.")
    return user


AdminUser = Annotated[User, Depends(require_admin)]


def require_door_access(user: CurrentUser) -> User:
    """Door staff or admins: the only people who may check and admit e-tickets."""
    if not user.can_check_tickets:
        raise PermissionDeniedError("Only cinema door staff can check tickets.")
    return user


DoorUser = Annotated[User, Depends(require_door_access)]
