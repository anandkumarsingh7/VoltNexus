"""FastAPI request dependencies for settings, email sender, and authenticated user."""

from __future__ import annotations

from uuid import UUID

import psycopg
from fastapi import Depends, Header, Request

from app.config import Settings
from app.core.email import EmailSender
from app.core.errors import AppError
from app.core.security import decode_token
from app.db import get_db
from app.repositories.users_repo import UserRecord, get_user_by_id


def get_app_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_email_sender(request: Request) -> EmailSender:
    return request.app.state.email_sender


def _extract_bearer_token(authorization: str | None) -> str:
    if not authorization:
        raise AppError(
            code="unauthorized",
            message="Authentication required.",
            status_code=401,
        )
    parts = authorization.strip().split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer" or not parts[1].strip():
        raise AppError(
            code="unauthorized",
            message="Invalid authorization header.",
            status_code=401,
        )
    return parts[1].strip()


def get_current_user(
    authorization: str | None = Header(default=None),
    settings: Settings = Depends(get_app_settings),
    conn: psycopg.Connection = Depends(get_db),
) -> UserRecord:
    """Resolve and verify the currently authenticated, active, verified user."""
    token = _extract_bearer_token(authorization)
    payload = decode_token(token, expected_type="access", settings=settings)
    user_id = UUID(str(payload["sub"]))
    # Run read-only lookup inside a transaction block so non-nested psycopg 3
    # connections return to IDLE before downstream route handlers open commits.
    with conn.transaction():
        user = get_user_by_id(conn, user_id)
    if user is None or not user.is_active or user.token_version != payload["ver"]:
        raise AppError(
            code="unauthorized",
            message="Invalid or expired token.",
            status_code=401,
        )
    if user.email_verified_at is None:
        raise AppError(
            code="email_not_verified",
            message="Please verify your email address before accessing this resource.",
            status_code=403,
        )
    return user
