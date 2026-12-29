"""Authentication service implementing signup, login, refresh, and global logout."""

from __future__ import annotations

from uuid import UUID

import psycopg

from app.config import Settings
from app.core.errors import AppError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_dummy_password,
    verify_password,
)
from app.repositories.users_repo import (
    UserRecord,
    create_user,
    get_user_by_email,
    get_user_by_id,
    increment_token_version,
)
from app.schemas.auth import (
    AccessTokenResponse,
    LoginRequest,
    SignupRequest,
    UserResponse,
)

GENERIC_LOGIN_ERROR = "Invalid email or password."


def to_user_response(user: UserRecord) -> UserResponse:
    return UserResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        created_at=user.created_at,
    )


def signup_user(conn: psycopg.Connection, payload: SignupRequest) -> UserRecord:
    """Create a new user account with Argon2id password hash."""
    password_hash = hash_password(payload.password)
    try:
        with conn.transaction():
            return create_user(
                conn,
                email=payload.email,
                password_hash=password_hash,
                full_name=payload.full_name,
            )
    except psycopg.errors.UniqueViolation as exc:
        raise AppError(
            code="email_exists",
            message="An account with this email already exists.",
            status_code=409,
        ) from exc


def authenticate_user(conn: psycopg.Connection, payload: LoginRequest) -> UserRecord:
    """Verify credentials using identical error messages to avoid user enumeration."""
    user = get_user_by_email(conn, payload.email)
    if user is None:
        verify_dummy_password(payload.password)
        raise AppError(
            code="invalid_credentials",
            message=GENERIC_LOGIN_ERROR,
            status_code=401,
        )

    password_ok = verify_password(payload.password, user.password_hash)
    if not password_ok or not user.is_active:
        raise AppError(
            code="invalid_credentials",
            message=GENERIC_LOGIN_ERROR,
            status_code=401,
        )
    return user


def issue_auth_tokens(
    user: UserRecord,
    settings: Settings,
) -> tuple[AccessTokenResponse, str]:
    """Mint a short-lived access JWT and stateless refresh JWT bound to token_version."""
    access_token, expires_in = create_access_token(user.id, user.token_version, settings)
    refresh_token = create_refresh_token(user.id, user.token_version, settings)
    response_body = AccessTokenResponse(
        access_token=access_token,
        expires_in=expires_in,
        user=to_user_response(user),
    )
    return response_body, refresh_token


def refresh_access_token(
    conn: psycopg.Connection,
    refresh_token: str | None,
    settings: Settings,
) -> tuple[AccessTokenResponse, str]:
    """Verify the HttpOnly refresh JWT against active user state and token_version."""
    if not refresh_token:
        raise AppError(
            code="unauthorized",
            message="Invalid or expired token.",
            status_code=401,
        )

    payload = decode_token(refresh_token, expected_type="refresh", settings=settings)
    user_id = UUID(str(payload["sub"]))
    user = get_user_by_id(conn, user_id)
    if user is None or not user.is_active or user.token_version != payload["ver"]:
        raise AppError(
            code="unauthorized",
            message="Invalid or expired token.",
            status_code=401,
        )
    return issue_auth_tokens(user, settings)


def logout_all_sessions(conn: psycopg.Connection, user_id: UUID) -> None:
    """Increment users.token_version to globally revoke all issued refresh JWTs."""
    with conn.transaction():
        updated = increment_token_version(conn, user_id)
    if updated is None:
        raise AppError(
            code="unauthorized",
            message="Invalid or expired token.",
            status_code=401,
        )
