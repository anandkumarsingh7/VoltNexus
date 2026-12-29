"""Versioned authentication, email OTP, password lifecycle, and session routes."""

from __future__ import annotations

from uuid import UUID

import psycopg
from fastapi import APIRouter, Depends, Request, Response, status

from app.config import Settings
from app.core.deps import get_app_settings, get_current_user, get_email_sender
from app.core.email import EmailSender
from app.core.errors import AppError, error_response
from app.core.rate_limit import (
    enforce_change_password_rate_limit,
    enforce_forgot_password_rate_limit,
    enforce_login_rate_limit,
    enforce_otp_rate_limit,
    enforce_refresh_rate_limit,
    enforce_resend_rate_limit,
    enforce_reset_password_rate_limit,
    enforce_signup_rate_limit,
)
from app.core.security import (
    REFRESH_COOKIE_NAME,
    clear_refresh_cookie,
    set_refresh_cookie,
    verify_csrf,
)
from app.db import get_db
from app.repositories.users_repo import UserRecord
from app.schemas.auth import (
    AccessTokenResponse,
    ChangePasswordRequest,
    EmailOnlyRequest,
    LoginRequest,
    MessageResponse,
    ResetPasswordRequest,
    SessionsListResponse,
    SignupRequest,
    SignupResponse,
    UserResponse,
    VerifyEmailRequest,
)
from app.services.auth_service import (
    authenticate_user,
    change_password,
    create_session_tokens,
    list_user_sessions,
    logout_all_sessions,
    logout_current_session,
    request_password_reset_otp,
    resend_verification_otp,
    reset_password_with_otp,
    revoke_user_session,
    rotate_refresh_session,
    signup_user,
    to_user_response,
    verify_email_otp,
)

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@router.post("/signup", response_model=SignupResponse, status_code=status.HTTP_201_CREATED)
def signup(
    payload: SignupRequest,
    _rate_limit: None = Depends(enforce_signup_rate_limit),
    settings: Settings = Depends(get_app_settings),
    email_sender: EmailSender = Depends(get_email_sender),
    conn: psycopg.Connection = Depends(get_db),
) -> SignupResponse:
    return signup_user(conn, payload, settings, email_sender)


@router.post("/verify-email", response_model=MessageResponse, status_code=status.HTTP_200_OK)
def verify_email(
    payload: VerifyEmailRequest,
    _rate_limit: None = Depends(enforce_otp_rate_limit),
    settings: Settings = Depends(get_app_settings),
    conn: psycopg.Connection = Depends(get_db),
) -> MessageResponse:
    return verify_email_otp(conn, payload, settings)


@router.post(
    "/resend-verification",
    response_model=MessageResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def resend_verification(
    payload: EmailOnlyRequest,
    _rate_limit: None = Depends(enforce_resend_rate_limit),
    settings: Settings = Depends(get_app_settings),
    email_sender: EmailSender = Depends(get_email_sender),
    conn: psycopg.Connection = Depends(get_db),
) -> MessageResponse:
    return resend_verification_otp(conn, payload.email, settings, email_sender)


@router.post("/login", response_model=AccessTokenResponse, status_code=status.HTTP_200_OK)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    _rate_limit: None = Depends(enforce_login_rate_limit),
    settings: Settings = Depends(get_app_settings),
    conn: psycopg.Connection = Depends(get_db),
) -> AccessTokenResponse:
    user = authenticate_user(conn, payload)
    body, raw_refresh = create_session_tokens(
        conn,
        user,
        settings,
        user_agent=request.headers.get("user-agent"),
    )
    set_refresh_cookie(response, raw_refresh, settings)
    return body


@router.post("/refresh", response_model=AccessTokenResponse, status_code=status.HTTP_200_OK)
def refresh(
    request: Request,
    response: Response,
    _rate_limit: None = Depends(enforce_refresh_rate_limit),
    settings: Settings = Depends(get_app_settings),
    conn: psycopg.Connection = Depends(get_db),
):
    verify_csrf(request, settings)
    raw_refresh = request.cookies.get(REFRESH_COOKIE_NAME)
    try:
        body, new_raw_refresh = rotate_refresh_session(
            conn,
            raw_refresh,
            settings,
            user_agent=request.headers.get("user-agent"),
        )
    except AppError as exc:
        err_resp = error_response(
            status_code=exc.status_code,
            code=exc.code,
            message=exc.message,
            details=exc.details,
            headers=exc.headers,
        )
        clear_refresh_cookie(err_resp, settings)
        return err_resp

    set_refresh_cookie(response, new_raw_refresh, settings)
    return body


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    request: Request,
    settings: Settings = Depends(get_app_settings),
    conn: psycopg.Connection = Depends(get_db),
) -> Response:
    verify_csrf(request, settings)
    logout_current_session(conn, request.cookies.get(REFRESH_COOKIE_NAME))
    resp = Response(status_code=status.HTTP_204_NO_CONTENT)
    clear_refresh_cookie(resp, settings)
    return resp


@router.post("/logout-all", status_code=status.HTTP_204_NO_CONTENT)
def logout_all(
    current_user: UserRecord = Depends(get_current_user),
    settings: Settings = Depends(get_app_settings),
    conn: psycopg.Connection = Depends(get_db),
) -> Response:
    logout_all_sessions(conn, current_user.id)
    resp = Response(status_code=status.HTTP_204_NO_CONTENT)
    clear_refresh_cookie(resp, settings)
    return resp


@router.post(
    "/forgot-password",
    response_model=MessageResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def forgot_password(
    payload: EmailOnlyRequest,
    _rate_limit: None = Depends(enforce_forgot_password_rate_limit),
    settings: Settings = Depends(get_app_settings),
    email_sender: EmailSender = Depends(get_email_sender),
    conn: psycopg.Connection = Depends(get_db),
) -> MessageResponse:
    return request_password_reset_otp(conn, payload.email, settings, email_sender)


@router.post("/reset-password", response_model=MessageResponse, status_code=status.HTTP_200_OK)
def reset_password(
    payload: ResetPasswordRequest,
    response: Response,
    _rate_limit: None = Depends(enforce_reset_password_rate_limit),
    settings: Settings = Depends(get_app_settings),
    conn: psycopg.Connection = Depends(get_db),
) -> MessageResponse:
    result = reset_password_with_otp(conn, payload, settings)
    clear_refresh_cookie(response, settings)
    return result


@router.post("/change-password", response_model=MessageResponse, status_code=status.HTTP_200_OK)
def change_password_route(
    payload: ChangePasswordRequest,
    response: Response,
    _rate_limit: None = Depends(enforce_change_password_rate_limit),
    current_user: UserRecord = Depends(get_current_user),
    settings: Settings = Depends(get_app_settings),
    conn: psycopg.Connection = Depends(get_db),
) -> MessageResponse:
    result = change_password(conn, current_user, payload)
    clear_refresh_cookie(response, settings)
    return result


@router.get("/me", response_model=UserResponse, status_code=status.HTTP_200_OK)
def me(current_user: UserRecord = Depends(get_current_user)) -> UserResponse:
    return to_user_response(current_user)


@router.get("/sessions", response_model=SessionsListResponse, status_code=status.HTTP_200_OK)
def list_sessions(
    request: Request,
    current_user: UserRecord = Depends(get_current_user),
    conn: psycopg.Connection = Depends(get_db),
) -> SessionsListResponse:
    return list_user_sessions(conn, current_user.id, request.cookies.get(REFRESH_COOKIE_NAME))


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def revoke_session(
    session_id: UUID,
    current_user: UserRecord = Depends(get_current_user),
    conn: psycopg.Connection = Depends(get_db),
) -> Response:
    revoke_user_session(conn, current_user.id, session_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
