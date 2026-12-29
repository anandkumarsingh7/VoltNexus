"""Versioned authentication endpoints under /api/v1/auth."""

from __future__ import annotations

import psycopg
from fastapi import APIRouter, Depends, Request, Response, status

from app.config import Settings
from app.core.deps import get_app_settings, get_current_user
from app.core.rate_limit import enforce_login_rate_limit, enforce_signup_rate_limit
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
    LoginRequest,
    SignupRequest,
    UserResponse,
)
from app.services.auth_service import (
    authenticate_user,
    issue_auth_tokens,
    logout_all_sessions,
    refresh_access_token,
    signup_user,
    to_user_response,
)

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@router.post("/signup", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def signup(
    payload: SignupRequest,
    _rate_limit: None = Depends(enforce_signup_rate_limit),
    conn: psycopg.Connection = Depends(get_db),
) -> UserResponse:
    user = signup_user(conn, payload)
    return to_user_response(user)


@router.post("/login", response_model=AccessTokenResponse, status_code=status.HTTP_200_OK)
def login(
    payload: LoginRequest,
    response: Response,
    _rate_limit: None = Depends(enforce_login_rate_limit),
    settings: Settings = Depends(get_app_settings),
    conn: psycopg.Connection = Depends(get_db),
) -> AccessTokenResponse:
    user = authenticate_user(conn, payload)
    body, refresh_token = issue_auth_tokens(user, settings)
    set_refresh_cookie(response, refresh_token, settings)
    return body


@router.post("/refresh", response_model=AccessTokenResponse, status_code=status.HTTP_200_OK)
def refresh(
    request: Request,
    response: Response,
    settings: Settings = Depends(get_app_settings),
    conn: psycopg.Connection = Depends(get_db),
) -> AccessTokenResponse:
    verify_csrf(request, settings)
    raw_refresh = request.cookies.get(REFRESH_COOKIE_NAME)
    body, new_refresh_token = refresh_access_token(conn, raw_refresh, settings)
    set_refresh_cookie(response, new_refresh_token, settings)
    return body


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    request: Request,
    settings: Settings = Depends(get_app_settings),
) -> Response:
    verify_csrf(request, settings)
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


@router.get("/me", response_model=UserResponse, status_code=status.HTTP_200_OK)
def me(current_user: UserRecord = Depends(get_current_user)) -> UserResponse:
    return to_user_response(current_user)
