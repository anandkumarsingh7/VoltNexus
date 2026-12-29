"""Password hashing (Argon2id), JWT access tokens, opaque refresh tokens, OTP HMAC, and CSRF."""

from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta
from urllib.parse import urlsplit
from uuid import UUID, uuid4

import jwt
from fastapi import Request, Response
from pwdlib import PasswordHash
from pwdlib.exceptions import UnknownHashError

from app.config import (
    MIN_JWT_SECRET_LENGTH,
    MIN_OTP_SECRET_LENGTH,
    PLACEHOLDER_PREFIX,
    Settings,
)
from app.core.errors import AppError

REFRESH_COOKIE_NAME = "voltnexus_refresh"
REFRESH_COOKIE_PATH = "/api/v1/auth"
CSRF_HEADER_NAME = "X-VoltNexus-CSRF"
CSRF_HEADER_VALUE = "1"
REFRESH_TOKEN_BYTES = 48

_password_hasher = PasswordHash.recommended()
_dummy_password_hash: str | None = None


def hash_password(password: str) -> str:
    """Hash a plaintext password using Argon2id."""
    return _password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a password against an Argon2id hash without raising on bad hashes."""
    try:
        return bool(_password_hasher.verify(password, password_hash))
    except (UnknownHashError, ValueError, TypeError):
        return False


def verify_dummy_password(password: str) -> None:
    """Perform constant-cost Argon2id verification when a user does not exist."""
    global _dummy_password_hash
    if _dummy_password_hash is None:
        _dummy_password_hash = hash_password("voltnexus-dummy-timing-guard")
    verify_password(password, _dummy_password_hash)


def _require_secret(value: str, *, env_name: str, min_length: int) -> str:
    secret = value.strip()
    if (
        not secret
        or len(secret) < min_length
        or secret.lower().startswith(PLACEHOLDER_PREFIX)
    ):
        raise RuntimeError(
            f"{env_name} must be at least {min_length} non-placeholder characters."
        )
    return secret


def require_jwt_secret(settings: Settings) -> str:
    """Require a strong non-placeholder JWT signing secret before auth operations."""
    return _require_secret(
        settings.jwt_secret_key,
        env_name="JWT_SECRET_KEY",
        min_length=MIN_JWT_SECRET_LENGTH,
    )


def require_otp_secret(settings: Settings) -> str:
    """Require a strong non-placeholder OTP HMAC secret before OTP operations."""
    return _require_secret(
        settings.otp_secret_key,
        env_name="OTP_SECRET_KEY",
        min_length=MIN_OTP_SECRET_LENGTH,
    )


def create_access_token(
    user_id: UUID,
    token_version: int,
    settings: Settings,
) -> tuple[str, int]:
    """Create a short-lived signed access JWT bound to users.token_version."""
    secret = require_jwt_secret(settings)
    now = datetime.now(UTC)
    expires_in = settings.access_token_ttl_minutes * 60
    payload = {
        "sub": str(user_id),
        "type": "access",
        "ver": token_version,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(seconds=expires_in)).timestamp()),
        "jti": uuid4().hex,
    }
    token = jwt.encode(payload, secret, algorithm=settings.jwt_algorithm)
    return token, expires_in


def decode_token(token: str, *, expected_type: str, settings: Settings) -> dict:
    """Decode and strictly verify JWT signature, expiry, type, version, and subject."""
    secret = require_jwt_secret(settings)
    required_claims = ["sub", "type", "ver", "iat", "exp", "jti"]

    try:
        payload = jwt.decode(
            token,
            secret,
            algorithms=[settings.jwt_algorithm],
            options={"require": required_claims},
        )
    except jwt.InvalidTokenError as exc:
        raise AppError(
            code="unauthorized",
            message="Invalid or expired token.",
            status_code=401,
        ) from exc

    if payload.get("type") != expected_type:
        raise AppError(
            code="unauthorized",
            message="Invalid or expired token.",
            status_code=401,
        )

    try:
        UUID(str(payload["sub"]))
    except (ValueError, TypeError) as exc:
        raise AppError(
            code="unauthorized",
            message="Invalid or expired token.",
            status_code=401,
        ) from exc

    ver = payload.get("ver")
    if isinstance(ver, bool) or not isinstance(ver, int) or ver < 0:
        raise AppError(
            code="unauthorized",
            message="Invalid or expired token.",
            status_code=401,
        )

    return payload


def generate_refresh_token() -> str:
    """Generate a high-entropy opaque CSPRNG refresh token."""
    return secrets.token_urlsafe(REFRESH_TOKEN_BYTES)


def hash_refresh_token(raw_token: str) -> str:
    """Return SHA-256 hex digest of a high-entropy opaque refresh token."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def generate_otp_code() -> str:
    """Generate a 6-digit numeric OTP using CSPRNG."""
    return f"{secrets.randbelow(1_000_000):06d}"


def compute_otp_hmac(
    *,
    user_id: UUID,
    purpose: str,
    otp_code: str,
    settings: Settings,
) -> str:
    """Compute keyed HMAC-SHA256 for an OTP bound to user_id and purpose."""
    secret = require_otp_secret(settings).encode("utf-8")
    message = f"{user_id}:{purpose}:{otp_code}".encode("utf-8")
    return hmac.new(secret, message, hashlib.sha256).hexdigest()


def verify_otp_hmac(expected_hmac: str, candidate_hmac: str) -> bool:
    """Constant-time comparison of OTP HMAC digests."""
    return hmac.compare_digest(expected_hmac, candidate_hmac)


def set_refresh_cookie(response: Response, token: str, settings: Settings) -> None:
    """Set the HttpOnly refresh cookie scoped strictly to /api/v1/auth."""
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=token,
        max_age=settings.refresh_token_ttl_days * 86400,
        path=REFRESH_COOKIE_PATH,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
    )


def clear_refresh_cookie(response: Response, settings: Settings) -> None:
    """Clear the HttpOnly refresh cookie with matching security attributes."""
    response.delete_cookie(
        key=REFRESH_COOKIE_NAME,
        path=REFRESH_COOKIE_PATH,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
    )


def _extract_origin(raw_url: str) -> str | None:
    parsed = urlsplit(raw_url.strip())
    if not parsed.scheme or not parsed.netloc:
        return None
    if parsed.scheme.lower() not in {"http", "https"}:
        return None
    return f"{parsed.scheme.lower()}://{parsed.netloc.lower()}"


def verify_csrf(request: Request, settings: Settings) -> None:
    """Enforce custom header and Origin/Referer allowlist on cookie-authenticated routes."""
    header_value = request.headers.get(CSRF_HEADER_NAME, "")
    if not hmac.compare_digest(header_value, CSRF_HEADER_VALUE):
        raise AppError(
            code="csrf_failed",
            message="Missing or invalid CSRF protection header.",
            status_code=403,
        )

    origin_header = request.headers.get("origin")
    referer_header = request.headers.get("referer")
    candidate = _extract_origin(origin_header) if origin_header else None
    if candidate is None and referer_header:
        candidate = _extract_origin(referer_header)

    allowed = {
        extracted
        for entry in settings.cors_origins
        if (extracted := _extract_origin(entry)) is not None
    }
    if candidate is None or candidate not in allowed:
        raise AppError(
            code="csrf_failed",
            message="Request origin is not allowed.",
            status_code=403,
        )
