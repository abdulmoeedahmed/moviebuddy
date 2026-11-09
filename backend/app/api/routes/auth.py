"""Authentication endpoints: /auth/register, /auth/login, /auth/token, /auth/me"""

from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import ValidationError

from app.api.deps import CurrentUser, DbSession
from app.core.exceptions import AuthenticationError
from app.schemas.common import ErrorResponse
from app.schemas.user import TokenOut, UserLogin, UserOut, UserRegister
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _token_response(user) -> TokenOut:
    token, expires_in = auth_service.issue_token(user)
    return TokenOut(access_token=token, expires_in=expires_in, user=UserOut.model_validate(user))


@router.post(
    "/register",
    response_model=TokenOut,
    status_code=status.HTTP_201_CREATED,
    summary="Create a customer account",
    responses={409: {"model": ErrorResponse, "description": "E-mail already registered"}},
)
def register(data: UserRegister, db: DbSession) -> TokenOut:
    """Creates the account and logs the user in straight away (returns a token)."""
    user = auth_service.register_user(db, data)
    return _token_response(user)


@router.post(
    "/login",
    response_model=TokenOut,
    summary="Log in with e-mail and password (JSON)",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}},
)
def login(data: UserLogin, db: DbSession) -> TokenOut:
    user = auth_service.authenticate(db, data)
    return _token_response(user)


@router.post(
    "/token",
    response_model=TokenOut,
    summary="OAuth2 password login (form) - used by the Swagger 'Authorize' button",
    responses={401: {"model": ErrorResponse}},
)
def token(form: Annotated[OAuth2PasswordRequestForm, Depends()], db: DbSession) -> TokenOut:
    try:
        data = UserLogin(email=form.username, password=form.password)
    except ValidationError:
        raise AuthenticationError("Incorrect e-mail or password.")
    user = auth_service.authenticate(db, data)
    return _token_response(user)


@router.get(
    "/me",
    response_model=UserOut,
    summary="The logged-in user's profile",
    responses={401: {"model": ErrorResponse}},
)
def me(user: CurrentUser) -> UserOut:
    return UserOut.model_validate(user)
