"""Authentication service: OTP verification, password reset/change, and refresh sessions."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import UUID

import psycopg

from app.config import Settings
from app.core.email import EmailSender
from app.core.errors import AppError
from app.core.security import (
    compute_otp_hmac,
    create_access_token,
    generate_otp_code,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    verify_dummy_password,
    verify_otp_hmac,
    verify_password,
)
from app.repositories.otp_repo import (
    create_otp,
    get_db_clock_timestamp,
    get_latest_active_otp,
    get_latest_otp_sent_at,
    increment_otp_attempts,
    invalidate_active_otps,
    mark_otp_consumed,
    mark_otp_invalidated,
)
from app.repositories.sessions_repo import (
    create_session,
    get_session_by_hash,
    list_active_sessions_for_user,
    revoke_all_user_sessions,
    revoke_session_by_hash,
    revoke_session_by_id,
    revoke_session_by_id_for_user,
    rotate_session,
)
from app.repositories.users_repo import (
    UserRecord,
    create_user,
    get_user_by_email,
    get_user_by_id,
    increment_token_version,
    mark_email_verified,
    update_password_and_bump_version,
)
from app.schemas.auth import (
    AccessTokenResponse,
    ChangePasswordRequest,
    LoginRequest,
    MessageResponse,
    ResetPasswordRequest,
    SessionResponse,
    SessionsListResponse,
    SignupRequest,
    SignupResponse,
    UserResponse,
    VerifyEmailRequest,
)

GENERIC_LOGIN_ERROR = "Invalid email or password."
GENERIC_SIGNUP_VERIFY_MESSAGE = (
    "Verification required. Please check your email for a 6-digit code, "
    "or request a new code."
)
GENERIC_RESEND_MESSAGE = (
    "If an unverified account exists for that email, a verification code has been sent."
)
GENERIC_FORGOT_MESSAGE = (
    "If an account exists for that email, a password reset code has been sent."
)
GENERIC_INVALID_OTP = "Invalid or expired verification code."
GENERIC_INVALID_RESET_OTP = "Invalid or expired reset code."


def _sanitize_user_agent(raw: str | None) -> str | None:
    if not raw:
        return None
    cleaned = "".join(ch for ch in raw if ch >= " ").strip()
    return cleaned[:255] if cleaned else None


def to_user_response(user: UserRecord) -> UserResponse:
    return UserResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        email_verified=user.email_verified_at is not None,
        email_verified_at=user.email_verified_at,
        created_at=user.created_at,
    )


def _is_in_cooldown(
    last_sent_at: datetime | None,
    *,
    cooldown_seconds: int,
    now: datetime,
) -> bool:
    if last_sent_at is None:
        return False
    return (now - last_sent_at).total_seconds() < cooldown_seconds


def _issue_and_send_otp(
    conn: psycopg.Connection,
    *,
    user: UserRecord,
    purpose: str,
    settings: Settings,
    email_sender: EmailSender,
) -> bool:
    """Atomically enforce cooldown per user row, commit OTP, then send outside DB lock.

    Uses SELECT ... FROM users WHERE id = %s FOR UPDATE so concurrent signup,
    resend-verification, or forgot-password calls for the same account serialize
    cleanly without bypassing cooldown or leaving multiple active OTP rows.
    Returns True if an email was dispatched, False if silently skipped.
    """
    otp_code = ""
    otp_record = None
    target_email = ""
    target_name = ""

    with conn.transaction():
        locked_user = get_user_by_id(conn, user.id, for_update=True)
        if locked_user is None or not locked_user.is_active:
            return False
        if purpose == "signup_verify" and locked_user.email_verified_at is not None:
            return False

        now = get_db_clock_timestamp(conn)
        last_sent = get_latest_otp_sent_at(conn, locked_user.id, purpose)
        if _is_in_cooldown(
            last_sent,
            cooldown_seconds=settings.otp_resend_cooldown_seconds,
            now=now,
        ):
            return False

        otp_code = generate_otp_code()
        code_hmac = compute_otp_hmac(
            user_id=locked_user.id,
            purpose=purpose,
            otp_code=otp_code,
            settings=settings,
        )
        expires_at = now + timedelta(minutes=settings.otp_ttl_minutes)

        invalidate_active_otps(conn, locked_user.id, purpose)
        otp_record = create_otp(
            conn,
            user_id=locked_user.id,
            purpose=purpose,
            code_hmac=code_hmac,
            max_attempts=settings.otp_max_attempts,
            expires_at=expires_at,
            created_at=now,
            last_sent_at=now,
        )
        target_email = locked_user.email
        target_name = locked_user.full_name

    try:
        email_sender.send_otp_email(
            to_email=target_email,
            full_name=target_name,
            otp_code=otp_code,
            purpose=purpose,
            ttl_minutes=settings.otp_ttl_minutes,
        )
    except Exception:
        with conn.transaction():
            mark_otp_invalidated(conn, otp_record.id)
        raise
    return True


def signup_user(
    conn: psycopg.Connection,
    payload: SignupRequest,
    settings: Settings,
    email_sender: EmailSender,
) -> SignupResponse:
    """Register a user pending email OTP verification; 409 for verified duplicates."""
    # Close read-only lookup transaction cleanly so subsequent with conn.transaction()
    # blocks execute as real top-level commits (releasing row locks before SMTP).
    with conn.transaction():
        existing = get_user_by_email(conn, payload.email)
    if existing is not None:
        if existing.email_verified_at is not None:
            raise AppError(
                code="email_exists",
                message="An account with this email already exists.",
                status_code=409,
            )
        if existing.is_active:
            _issue_and_send_otp(
                conn,
                user=existing,
                purpose="signup_verify",
                settings=settings,
                email_sender=email_sender,
            )
        return SignupResponse(
            email=payload.email,
            verification_required=True,
            message=GENERIC_SIGNUP_VERIFY_MESSAGE,
        )

    password_hash = hash_password(payload.password)
    try:
        with conn.transaction():
            user = create_user(
                conn,
                email=payload.email,
                password_hash=password_hash,
                full_name=payload.full_name,
            )
    except psycopg.errors.UniqueViolation:
        with conn.transaction():
            raced = get_user_by_email(conn, payload.email)
        if raced is not None and raced.email_verified_at is not None:
            raise AppError(
                code="email_exists",
                message="An account with this email already exists.",
                status_code=409,
            )
        return SignupResponse(
            email=payload.email,
            verification_required=True,
            message=GENERIC_SIGNUP_VERIFY_MESSAGE,
        )

    _issue_and_send_otp(
        conn,
        user=user,
        purpose="signup_verify",
        settings=settings,
        email_sender=email_sender,
    )
    return SignupResponse(
        email=user.email,
        verification_required=True,
        message=GENERIC_SIGNUP_VERIFY_MESSAGE,
    )


def _consume_otp_or_record_failure(
    conn: psycopg.Connection,
    *,
    user: UserRecord | None,
    purpose: str,
    code: str,
    settings: Settings,
    error_message: str,
) -> UUID:
    """Validate an OTP strictly; always commits failed attempt increments before raising."""
    if user is None or not user.is_active:
        raise AppError(code="invalid_otp", message=error_message, status_code=400)

    now = datetime.now(UTC)
    failure_error: AppError | None = None
    matched_otp_id: UUID | None = None

    with conn.transaction():
        otp = get_latest_active_otp(conn, user.id, purpose, for_update=True)
        if otp is None or otp.expires_at <= now or otp.attempts >= otp.max_attempts:
            if otp is not None:
                mark_otp_invalidated(conn, otp.id)
            failure_error = AppError(code="invalid_otp", message=error_message, status_code=400)
        else:
            candidate_hmac = compute_otp_hmac(
                user_id=user.id,
                purpose=purpose,
                otp_code=code,
                settings=settings,
            )
            if not verify_otp_hmac(otp.code_hmac, candidate_hmac):
                next_attempts = otp.attempts + 1
                increment_otp_attempts(
                    conn,
                    otp.id,
                    invalidate=(next_attempts >= otp.max_attempts),
                )
                failure_error = AppError(code="invalid_otp", message=error_message, status_code=400)
            else:
                matched_otp_id = otp.id

    if failure_error is not None or matched_otp_id is None:
        raise failure_error or AppError(code="invalid_otp", message=error_message, status_code=400)
    return matched_otp_id


def verify_email_otp(
    conn: psycopg.Connection,
    payload: VerifyEmailRequest,
    settings: Settings,
) -> MessageResponse:
    with conn.transaction():
        user = get_user_by_email(conn, payload.email)
    if user is not None and user.email_verified_at is not None:
        raise AppError(code="invalid_otp", message=GENERIC_INVALID_OTP, status_code=400)

    otp_id = _consume_otp_or_record_failure(
        conn,
        user=user,
        purpose="signup_verify",
        code=payload.code,
        settings=settings,
        error_message=GENERIC_INVALID_OTP,
    )
    with conn.transaction():
        mark_otp_consumed(conn, otp_id)
        mark_email_verified(conn, user.id)
    return MessageResponse(message="Email verified successfully. You can now sign in.")


def resend_verification_otp(
    conn: psycopg.Connection,
    email: str,
    settings: Settings,
    email_sender: EmailSender,
) -> MessageResponse:
    with conn.transaction():
        user = get_user_by_email(conn, email)
    if user is not None and user.is_active and user.email_verified_at is None:
        _issue_and_send_otp(
            conn,
            user=user,
            purpose="signup_verify",
            settings=settings,
            email_sender=email_sender,
        )
    return MessageResponse(message=GENERIC_RESEND_MESSAGE)


def request_password_reset_otp(
    conn: psycopg.Connection,
    email: str,
    settings: Settings,
    email_sender: EmailSender,
) -> MessageResponse:
    with conn.transaction():
        user = get_user_by_email(conn, email)
    if user is not None and user.is_active:
        _issue_and_send_otp(
            conn,
            user=user,
            purpose="password_reset",
            settings=settings,
            email_sender=email_sender,
        )
    return MessageResponse(message=GENERIC_FORGOT_MESSAGE)


def reset_password_with_otp(
    conn: psycopg.Connection,
    payload: ResetPasswordRequest,
    settings: Settings,
) -> MessageResponse:
    with conn.transaction():
        user = get_user_by_email(conn, payload.email)
    otp_id = _consume_otp_or_record_failure(
        conn,
        user=user,
        purpose="password_reset",
        code=payload.code,
        settings=settings,
        error_message=GENERIC_INVALID_RESET_OTP,
    )
    new_hash = hash_password(payload.new_password)
    with conn.transaction():
        mark_otp_consumed(conn, otp_id)
        update_password_and_bump_version(conn, user.id, new_hash)
        revoke_all_user_sessions(conn, user.id)
    return MessageResponse(message="Password has been reset. Please sign in with your new password.")


def change_password(
    conn: psycopg.Connection,
    current_user: UserRecord,
    payload: ChangePasswordRequest,
) -> MessageResponse:
    if not verify_password(payload.current_password, current_user.password_hash):
        raise AppError(
            code="invalid_credentials",
            message="Current password is incorrect.",
            status_code=401,
        )
    if payload.new_password == payload.current_password:
        raise AppError(
            code="same_password",
            message="New password must be different from the current password.",
            status_code=422,
        )
    new_hash = hash_password(payload.new_password)
    with conn.transaction():
        update_password_and_bump_version(conn, current_user.id, new_hash)
        revoke_all_user_sessions(conn, current_user.id)
    return MessageResponse(message="Password updated. All active sessions have been signed out.")


def authenticate_user(conn: psycopg.Connection, payload: LoginRequest) -> UserRecord:
    """Verify credentials; block unverified accounts with 403 only after valid password."""
    with conn.transaction():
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
    if user.email_verified_at is None:
        raise AppError(
            code="email_not_verified",
            message="Please verify your email address before signing in.",
            status_code=403,
        )
    return user


def create_session_tokens(
    conn: psycopg.Connection,
    user: UserRecord,
    settings: Settings,
    *,
    user_agent: str | None = None,
) -> tuple[AccessTokenResponse, str]:
    """Create a persistent refresh_sessions row and return (access payload, raw opaque refresh)."""
    raw_refresh = generate_refresh_token()
    token_hash = hash_refresh_token(raw_refresh)
    expires_at = datetime.now(UTC) + timedelta(days=settings.refresh_token_ttl_days)
    safe_agent = _sanitize_user_agent(user_agent)

    with conn.transaction():
        create_session(
            conn,
            user_id=user.id,
            token_hash=token_hash,
            expires_at=expires_at,
            user_agent=safe_agent,
        )

    access_token, expires_in = create_access_token(user.id, user.token_version, settings)
    return (
        AccessTokenResponse(
            access_token=access_token,
            expires_in=expires_in,
            user=to_user_response(user),
        ),
        raw_refresh,
    )


def rotate_refresh_session(
    conn: psycopg.Connection,
    raw_refresh_token: str | None,
    settings: Settings,
    *,
    user_agent: str | None = None,
) -> tuple[AccessTokenResponse, str]:
    """Rotate an opaque refresh token atomically with replay detection."""
    if not raw_refresh_token:
        raise AppError(
            code="unauthorized",
            message="Invalid or expired session.",
            status_code=401,
        )

    token_hash = hash_refresh_token(raw_refresh_token)
    now = datetime.now(UTC)
    safe_agent = _sanitize_user_agent(user_agent)
    failure_error: AppError | None = None
    response_body: AccessTokenResponse | None = None
    new_raw_refresh: str | None = None

    with conn.transaction():
        session = get_session_by_hash(conn, token_hash, for_update=True)
        if session is None:
            failure_error = AppError(
                code="unauthorized",
                message="Invalid or expired session.",
                status_code=401,
            )
        elif session.revoked_at is not None and session.replaced_by_id is not None:
            # Replay of an already-rotated token: revoke entire user session family immediately.
            revoke_all_user_sessions(conn, session.user_id)
            increment_token_version(conn, session.user_id)
            failure_error = AppError(
                code="session_revoked",
                message="Session has been revoked for security. Please sign in again.",
                status_code=401,
            )
        elif session.revoked_at is not None or session.expires_at <= now:
            failure_error = AppError(
                code="unauthorized",
                message="Invalid or expired session.",
                status_code=401,
            )
        else:
            user = get_user_by_id(conn, session.user_id)
            if user is None or not user.is_active or user.email_verified_at is None:
                revoke_session_by_id(conn, session.id)
                failure_error = AppError(
                    code="unauthorized",
                    message="Invalid or expired session.",
                    status_code=401,
                )
            else:
                new_raw_refresh = generate_refresh_token()
                new_hash = hash_refresh_token(new_raw_refresh)
                new_expires_at = now + timedelta(days=settings.refresh_token_ttl_days)
                new_session = create_session(
                    conn,
                    user_id=user.id,
                    token_hash=new_hash,
                    expires_at=new_expires_at,
                    user_agent=safe_agent or session.user_agent,
                )
                rotate_session(conn, session.id, new_session.id)
                access_token, expires_in = create_access_token(
                    user.id, user.token_version, settings
                )
                response_body = AccessTokenResponse(
                    access_token=access_token,
                    expires_in=expires_in,
                    user=to_user_response(user),
                )

    if failure_error is not None or response_body is None or new_raw_refresh is None:
        raise failure_error or AppError(
            code="unauthorized",
            message="Invalid or expired session.",
            status_code=401,
        )
    return response_body, new_raw_refresh


def logout_current_session(conn: psycopg.Connection, raw_refresh_token: str | None) -> None:
    """Revoke only the current browser session; leave other devices active."""
    if not raw_refresh_token:
        return
    token_hash = hash_refresh_token(raw_refresh_token)
    with conn.transaction():
        revoke_session_by_hash(conn, token_hash)


def logout_all_sessions(conn: psycopg.Connection, user_id: UUID) -> None:
    """Revoke all active refresh sessions and bump users.token_version."""
    with conn.transaction():
        revoke_all_user_sessions(conn, user_id)
        updated = increment_token_version(conn, user_id)
    if updated is None:
        raise AppError(
            code="unauthorized",
            message="Invalid or expired token.",
            status_code=401,
        )


def list_user_sessions(
    conn: psycopg.Connection,
    user_id: UUID,
    current_raw_refresh: str | None,
) -> SessionsListResponse:
    current_hash = hash_refresh_token(current_raw_refresh) if current_raw_refresh else None
    sessions = list_active_sessions_for_user(conn, user_id)
    return SessionsListResponse(
        items=[
            SessionResponse(
                id=s.id,
                created_at=s.created_at,
                expires_at=s.expires_at,
                user_agent=s.user_agent,
                is_current=(current_hash is not None and s.token_hash == current_hash),
            )
            for s in sessions
        ]
    )


def revoke_user_session(conn: psycopg.Connection, user_id: UUID, session_id: UUID) -> None:
    with conn.transaction():
        revoked = revoke_session_by_id_for_user(conn, session_id, user_id)
    if not revoked:
        raise AppError(
            code="not_found",
            message="Session not found.",
            status_code=404,
        )
