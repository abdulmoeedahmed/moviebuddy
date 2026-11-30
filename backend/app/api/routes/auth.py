"""Authentication endpoints: /auth/register, /auth/login, /auth/token, /auth/me,
/auth/forgot-password, /auth/reset-password"""

from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import ValidationError

from app.api.deps import CurrentUser, DbSession
from app.core import rate_limit
from app.core.config import RENDER_SITE, get_settings
from app.core.email import send_email
from app.core.exceptions import AuthenticationError
from app.schemas.common import ErrorResponse
from app.schemas.user import ForgotPassword, MessageOut, ResetPassword, TokenOut, UserLogin, UserOut, UserRegister
from app.services import auth_service, password_reset_service

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _login(request: Request, db, data: UserLogin):
    """Check the password, with a limit on failed attempts (stops password guessing)."""
    rate_limit.check_login_allowed(request, data.email)
    try:
        return auth_service.authenticate(db, data)
    except AuthenticationError:
        rate_limit.record_failed_login(request, data.email)
        raise


def _token_response(user) -> TokenOut:
    token, expires_in = auth_service.issue_token(user)
    return TokenOut(access_token=token, expires_in=expires_in, user=UserOut.model_validate(user))


@router.post(
    "/register",
    response_model=TokenOut,
    status_code=status.HTTP_201_CREATED,
    summary="Create a customer account",
    responses={409: {"model": ErrorResponse, "description": "E-mail already registered"},
               429: {"model": ErrorResponse, "description": "Too many sign-ups from this address"}},
)
def register(data: UserRegister, request: Request, db: DbSession) -> TokenOut:
    """Creates the account and logs the user in straight away (returns a token)."""
    rate_limit.check_signup_allowed(request)
    user = auth_service.register_user(db, data)
    return _token_response(user)


@router.post(
    "/login",
    response_model=TokenOut,
    summary="Log in with e-mail and password (JSON)",
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 429: {"model": ErrorResponse}},
)
def login(data: UserLogin, request: Request, db: DbSession) -> TokenOut:
    user = _login(request, db, data)
    return _token_response(user)


@router.post(
    "/token",
    response_model=TokenOut,
    summary="OAuth2 password login (form) - used by the Swagger 'Authorize' button",
    responses={401: {"model": ErrorResponse}},
)
def token(form: Annotated[OAuth2PasswordRequestForm, Depends()], request: Request, db: DbSession) -> TokenOut:
    try:
        data = UserLogin(email=form.username, password=form.password)
    except ValidationError:
        raise AuthenticationError("Incorrect e-mail or password.")
    user = _login(request, db, data)
    return _token_response(user)


@router.get(
    "/me",
    response_model=UserOut,
    summary="The logged-in user's profile",
    responses={401: {"model": ErrorResponse}},
)
def me(user: CurrentUser) -> UserOut:
    return UserOut.model_validate(user)


FORGOT_REPLY = "If an account exists for this e-mail, we've sent it a link to reset the password."


def _site_url(request: Request) -> str:
    """The reset link points back to the copy of the website the customer used
    (Render or Vercel), if it is one of ours; otherwise to SITE_URL."""
    settings = get_settings()
    ours = {*settings.cors_origin_list, settings.site_url.rstrip("/"), RENDER_SITE}
    origin = (request.headers.get("origin") or "").rstrip("/")
    return origin if origin in ours else settings.site_url


@router.post(
    "/forgot-password",
    response_model=MessageOut,
    status_code=status.HTTP_202_ACCEPTED,
    summary="E-mail a one-time link to reset the password",
    responses={429: {"model": ErrorResponse, "description": "Too many requests"}},
)
def forgot_password(data: ForgotPassword, request: Request, background: BackgroundTasks, db: DbSession) -> MessageOut:
    """Always gives the same answer, so it can't be used to find out who has an account.
    The e-mail goes out after the response, so the answer takes as long either way."""
    rate_limit.check_reset_request_allowed(request, data.email)
    message = password_reset_service.request_reset(db, data.email, _site_url(request))
    if message is not None:
        background.add_task(send_email, message)
    return MessageOut(message=FORGOT_REPLY)


@router.post(
    "/reset-password",
    response_model=MessageOut,
    summary="Set a new password with the token from the e-mailed link",
    responses={422: {"model": ErrorResponse, "description": "Link invalid, used or expired"},
               429: {"model": ErrorResponse}},
)
def reset_password(data: ResetPassword, request: Request, db: DbSession) -> MessageOut:
    rate_limit.check_reset_attempt_allowed(request)
    user = password_reset_service.reset_password(db, data.token, data.new_password)
    rate_limit.failed_login_by_email.events_clear(user.email.lower())
    return MessageOut(message="Your password has been changed. You can sign in with it now.")
