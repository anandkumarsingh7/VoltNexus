"""Security and integration tests for Step 2A email OTP, password lifecycle, sessions, and SMTP."""

from __future__ import annotations

import smtplib
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import MagicMock, patch
from uuid import uuid4

import psycopg
import pytest
from fastapi.testclient import TestClient

from app.config import Settings, assert_safe_test_db_name
from app.core.email import (
    DisabledEmailSender,
    SmtpEmailSender,
    sanitize_header_value,
)
from app.core.errors import AppError
from app.core.security import (
    CSRF_HEADER_NAME,
    CSRF_HEADER_VALUE,
    REFRESH_COOKIE_NAME,
    REFRESH_COOKIE_PATH,
    hash_password,
)
from app.db import connect, get_db, verify_connected_database
from app.main import create_app
from app.repositories.otp_repo import get_latest_otp_sent_at
from tests.test_auth import (
    InMemoryEmailSender,
    TEST_ORIGIN,
    VALID_PASSWORD,
    _build_auth_settings,
    _signup_verify_and_login,
)


@pytest.fixture
def step2a_ctx(migrated_test_db: Settings):
    expected_db = assert_safe_test_db_name(migrated_test_db.test_db_name)
    auth_settings = _build_auth_settings(
        migrated_test_db,
        auth_login_rate_limit=20,
        auth_signup_rate_limit=20,
        auth_otp_rate_limit=20,
        auth_resend_rate_limit=20,
        auth_forgot_password_rate_limit=20,
        auth_reset_password_rate_limit=20,
        auth_change_password_rate_limit=20,
    )
    sender = InMemoryEmailSender()
    conn: psycopg.Connection = connect(auth_settings)
    try:
        verify_connected_database(conn, expected_db, forbid_dev_db=True)
        with conn.transaction(force_rollback=True):
            app = create_app(auth_settings, manage_pool=False, email_sender=sender)

            def _override_get_db():
                yield conn

            app.dependency_overrides[get_db] = _override_get_db
            client = TestClient(app, raise_server_exceptions=False)
            yield client, conn, auth_settings, sender
    finally:
        conn.close()


def test_unverified_login_gated_with_403_only_after_valid_password(step2a_ctx):
    client, _conn, _settings, sender = step2a_ctx
    signup = client.post(
        "/api/v1/auth/signup",
        json={"email": "pending@example.com", "password": VALID_PASSWORD, "full_name": "Pending"},
    )
    assert signup.status_code == 201
    assert len(sender.messages) == 1

    # Wrong password still returns generic 401 (no enumeration)
    wrong = client.post(
        "/api/v1/auth/login",
        json={"email": "pending@example.com", "password": "WrongPassword99!"},
    )
    assert wrong.status_code == 401
    assert wrong.json()["error"]["code"] == "invalid_credentials"

    # Correct password returns 403 email_not_verified
    unverified = client.post(
        "/api/v1/auth/login",
        json={"email": "pending@example.com", "password": VALID_PASSWORD},
    )
    assert unverified.status_code == 403
    assert unverified.json()["error"]["code"] == "email_not_verified"


def test_unverified_duplicate_signup_resends_safely_without_leaking_info(step2a_ctx):
    client, conn, _settings, sender = step2a_ctx
    r1 = client.post(
        "/api/v1/auth/signup",
        json={"email": "repeat@example.com", "password": VALID_PASSWORD, "full_name": "Original"},
    )
    assert r1.status_code == 201
    assert len(sender.messages) == 1

    # Immediate repeat hits cooldown silently (same generic 201, no second email)
    r2 = client.post(
        "/api/v1/auth/signup",
        json={"email": "repeat@example.com", "password": "AnotherPassword1!", "full_name": "Spoof"},
    )
    assert r2.status_code == 201
    assert r2.json()["message"] == r1.json()["message"]
    assert len(sender.messages) == 1

    # Name/password were NOT overwritten
    with conn.cursor() as cur:
        cur.execute("SELECT full_name FROM users WHERE email = 'repeat@example.com'")
        assert cur.fetchone()[0] == "Original"


def test_otp_expiry_attempt_limit_lockout_and_single_use(step2a_ctx):
    client, conn, _settings, sender = step2a_ctx
    client.post(
        "/api/v1/auth/signup",
        json={"email": "otp@example.com", "password": VALID_PASSWORD, "full_name": "Otp User"},
    )
    valid_code = sender.latest_code("otp@example.com", "signup_verify")
    wrong_code = "000000" if valid_code != "000000" else "999999"

    # 5 wrong attempts invalidate the OTP; 6th valid code MUST fail
    for _ in range(5):
        bad = client.post(
            "/api/v1/auth/verify-email",
            json={"email": "otp@example.com", "code": wrong_code},
        )
        assert bad.status_code == 400
    assert (
        client.post(
            "/api/v1/auth/verify-email",
            json={"email": "otp@example.com", "code": valid_code},
        ).status_code
        == 400
    )

    # Confirm attempts=5 and invalidated_at IS NOT NULL persisted
    with conn.cursor() as cur:
        cur.execute("SELECT attempts, invalidated_at FROM email_otp_codes")
        attempts, invalidated_at = cur.fetchone()
        assert attempts == 5
        assert invalidated_at is not None

    # Lockout must NOT bypass the 60-second OTP resend cooldown, and response stays privacy-safe 202
    locked_resend = client.post("/api/v1/auth/resend-verification", json={"email": "otp@example.com"})
    assert locked_resend.status_code == 202
    assert "retry-after" not in locked_resend.headers
    assert len(sender.messages) == 1

    # Expire cooldown by backdating last_sent_at, resend, and test expiry
    with conn.cursor() as cur:
        cur.execute("UPDATE email_otp_codes SET last_sent_at = now() - interval '2 minutes'")
    resend = client.post("/api/v1/auth/resend-verification", json={"email": "otp@example.com"})
    assert resend.status_code == 202
    assert resend.json() == locked_resend.json()
    assert len(sender.messages) == 2
    fresh_code = sender.latest_code("otp@example.com", "signup_verify")

    # Cooldown suppresses immediate retry silently with identical 202 (no enumeration)
    cooldown = client.post("/api/v1/auth/resend-verification", json={"email": "otp@example.com"})
    assert cooldown.status_code == 202
    assert cooldown.json() == resend.json()
    assert "retry-after" not in cooldown.headers
    assert len(sender.messages) == 2

    # Backdate created_at, expires_at, and last_sent_at to simulate expiry past cooldown
    with conn.cursor() as cur:
        cur.execute(
            "UPDATE email_otp_codes SET created_at = now() - interval '20 minutes', "
            "expires_at = now() - interval '1 minute', "
            "last_sent_at = now() - interval '2 minutes' WHERE invalidated_at IS NULL"
        )
    expired = client.post(
        "/api/v1/auth/verify-email",
        json={"email": "otp@example.com", "code": fresh_code},
    )
    assert expired.status_code == 400

    # Issue a valid code and verify single-use consumption
    resend_ok = client.post("/api/v1/auth/resend-verification", json={"email": "otp@example.com"})
    assert resend_ok.status_code == 202
    final_code = sender.latest_code("otp@example.com", "signup_verify")
    assert (
        client.post(
            "/api/v1/auth/verify-email",
            json={"email": "otp@example.com", "code": final_code},
        ).status_code
        == 200
    )
    # Reusing the same OTP fails
    assert (
        client.post(
            "/api/v1/auth/verify-email",
            json={"email": "otp@example.com", "code": final_code},
        ).status_code
        == 400
    )


def test_forgot_and_reset_password_revokes_all_sessions_and_tokens(step2a_ctx):
    client, _conn, _settings, sender = step2a_ctx
    _signup, login = _signup_verify_and_login(client, sender, email="reset@example.com")
    old_access = login.json()["access_token"]
    old_refresh = login.cookies.get(REFRESH_COOKIE_NAME)

    # Unknown email returns identical generic 202 and sends no mail
    msg_count_before = len(sender.messages)
    unknown = client.post("/api/v1/auth/forgot-password", json={"email": "ghost@example.com"})
    assert unknown.status_code == 202
    assert len(sender.messages) == msg_count_before

    # Known account sends reset OTP
    known = client.post("/api/v1/auth/forgot-password", json={"email": "reset@example.com"})
    assert known.status_code == 202
    assert known.json()["message"] == unknown.json()["message"]
    reset_code = sender.latest_code("reset@example.com", "password_reset")

    new_password = "NewStrongVoltPassword2@"
    reset = client.post(
        "/api/v1/auth/reset-password",
        json={"email": "reset@example.com", "code": reset_code, "new_password": new_password},
    )
    assert reset.status_code == 200
    reset_cookie = reset.headers.get("set-cookie", "")
    assert f"{REFRESH_COOKIE_NAME}=" in reset_cookie
    assert "Max-Age=0" in reset_cookie
    assert "HttpOnly" in reset_cookie
    assert f"Path={REFRESH_COOKIE_PATH}" in reset_cookie
    assert "SameSite=lax" in reset_cookie

    # Prior access token and refresh cookie are revoked immediately
    assert (
        client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {old_access}"}).status_code
        == 401
    )
    client.cookies.set(REFRESH_COOKIE_NAME, old_refresh, path=REFRESH_COOKIE_PATH)
    assert (
        client.post(
            "/api/v1/auth/refresh",
            headers={CSRF_HEADER_NAME: CSRF_HEADER_VALUE, "Origin": TEST_ORIGIN},
        ).status_code
        == 401
    )

    # Reset OTP cannot be reused
    assert (
        client.post(
            "/api/v1/auth/reset-password",
            json={"email": "reset@example.com", "code": reset_code, "new_password": "ThirdPassword3#"},
        ).status_code
        == 400
    )

    # Old password fails, new password succeeds
    assert (
        client.post(
            "/api/v1/auth/login",
            json={"email": "reset@example.com", "password": VALID_PASSWORD},
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/api/v1/auth/login",
            json={"email": "reset@example.com", "password": new_password},
        ).status_code
        == 200
    )


def test_change_password_revokes_all_sessions_and_requires_relogin(step2a_ctx):
    client, _conn, _settings, sender = step2a_ctx
    _signup, login = _signup_verify_and_login(client, sender, email="change@example.com")
    old_access = login.json()["access_token"]
    old_refresh = login.cookies.get(REFRESH_COOKIE_NAME)
    headers = {"Authorization": f"Bearer {old_access}"}

    # Wrong current password
    assert (
        client.post(
            "/api/v1/auth/change-password",
            json={"current_password": "WrongPassword1!", "new_password": "BrandNewPassword2@"},
            headers=headers,
        ).status_code
        == 401
    )
    # Reusing same password rejected
    assert (
        client.post(
            "/api/v1/auth/change-password",
            json={"current_password": VALID_PASSWORD, "new_password": VALID_PASSWORD},
            headers=headers,
        ).status_code
        == 422
    )
    # Valid change revokes all sessions and clears cookie
    ok = client.post(
        "/api/v1/auth/change-password",
        json={"current_password": VALID_PASSWORD, "new_password": "BrandNewPassword2@"},
        headers=headers,
    )
    assert ok.status_code == 200
    assert "Max-Age=0" in ok.headers.get("set-cookie", "")

    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401
    client.cookies.set(REFRESH_COOKIE_NAME, old_refresh, path=REFRESH_COOKIE_PATH)
    assert (
        client.post(
            "/api/v1/auth/refresh",
            headers={CSRF_HEADER_NAME: CSRF_HEADER_VALUE, "Origin": TEST_ORIGIN},
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/api/v1/auth/login",
            json={"email": "change@example.com", "password": "BrandNewPassword2@"},
        ).status_code
        == 200
    )


def test_refresh_token_replay_detection_revokes_all_user_sessions(step2a_ctx):
    client, _conn, _settings, sender = step2a_ctx
    _signup, login_device_1 = _signup_verify_and_login(client, sender, email="replay@example.com")
    token_1 = login_device_1.cookies.get(REFRESH_COOKIE_NAME)
    access_1 = login_device_1.json()["access_token"]

    # Second device login
    login_device_2 = client.post(
        "/api/v1/auth/login",
        json={"email": "replay@example.com", "password": VALID_PASSWORD},
    )
    assert login_device_2.status_code == 200
    token_2 = login_device_2.cookies.get(REFRESH_COOKIE_NAME)

    # Rotate device 1 legitimately
    client.cookies.set(REFRESH_COOKIE_NAME, token_1, path=REFRESH_COOKIE_PATH)
    rotated_resp = client.post(
        "/api/v1/auth/refresh",
        headers={CSRF_HEADER_NAME: CSRF_HEADER_VALUE, "Origin": TEST_ORIGIN},
    )
    assert rotated_resp.status_code == 200
    rotated_token_1 = rotated_resp.cookies.get(REFRESH_COOKIE_NAME)
    assert rotated_token_1 != token_1

    # Replay the ALREADY-ROTATED token_1 -> revokes ALL sessions and bumps token_version!
    client.cookies.set(REFRESH_COOKIE_NAME, token_1, path=REFRESH_COOKIE_PATH)
    replay = client.post(
        "/api/v1/auth/refresh",
        headers={CSRF_HEADER_NAME: CSRF_HEADER_VALUE, "Origin": TEST_ORIGIN},
    )
    assert replay.status_code == 401
    assert replay.json()["error"]["code"] == "session_revoked"
    assert "Max-Age=0" in replay.headers.get("set-cookie", "")

    # Device 1's rotated token, device 2's token, AND prior access JWT are ALL dead!
    for dead_cookie in (rotated_token_1, token_2):
        client.cookies.set(REFRESH_COOKIE_NAME, dead_cookie, path=REFRESH_COOKIE_PATH)
        assert (
            client.post(
                "/api/v1/auth/refresh",
                headers={CSRF_HEADER_NAME: CSRF_HEADER_VALUE, "Origin": TEST_ORIGIN},
            ).status_code
            == 401
        )
    assert (
        client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {access_1}"}).status_code
        == 401
    )


def test_single_device_logout_and_owner_isolated_session_management(step2a_ctx):
    client, _conn, _settings, sender = step2a_ctx
    _s1, login_a1 = _signup_verify_and_login(client, sender, email="alice@example.com")
    token_a1 = login_a1.cookies.get(REFRESH_COOKIE_NAME)
    access_a1 = login_a1.json()["access_token"]

    login_a2 = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": VALID_PASSWORD},
        headers={"User-Agent": "VoltNexus-Test-Browser/2"},
    )
    token_a2 = login_a2.cookies.get(REFRESH_COOKIE_NAME)

    # List Alice's 2 active sessions (never exposes token_hash)
    client.cookies.set(REFRESH_COOKIE_NAME, token_a2, path=REFRESH_COOKIE_PATH)
    sessions_resp = client.get(
        "/api/v1/auth/sessions",
        headers={"Authorization": f"Bearer {access_a1}"},
    )
    assert sessions_resp.status_code == 200
    items = sessions_resp.json()["items"]
    assert len(items) == 2
    assert "token_hash" not in sessions_resp.text
    assert sum(1 for item in items if item["is_current"]) == 1

    # Bob cannot revoke Alice's session (404)
    _sb, login_bob = _signup_verify_and_login(client, sender, email="bob@example.com")
    alice_session_id = items[0]["id"]
    assert (
        client.delete(
            f"/api/v1/auth/sessions/{alice_session_id}",
            headers={"Authorization": f"Bearer {login_bob.json()['access_token']}"},
        ).status_code
        == 404
    )

    # Single-device logout revokes only token_a1; token_a2 remains valid
    client.cookies.set(REFRESH_COOKIE_NAME, token_a1, path=REFRESH_COOKIE_PATH)
    assert (
        client.post(
            "/api/v1/auth/logout",
            headers={CSRF_HEADER_NAME: CSRF_HEADER_VALUE, "Origin": TEST_ORIGIN},
        ).status_code
        == 204
    )
    client.cookies.set(REFRESH_COOKIE_NAME, token_a1, path=REFRESH_COOKIE_PATH)
    assert (
        client.post(
            "/api/v1/auth/refresh",
            headers={CSRF_HEADER_NAME: CSRF_HEADER_VALUE, "Origin": TEST_ORIGIN},
        ).status_code
        == 401
    )
    client.cookies.set(REFRESH_COOKIE_NAME, token_a2, path=REFRESH_COOKIE_PATH)
    rotated_a2 = client.post(
        "/api/v1/auth/refresh",
        headers={CSRF_HEADER_NAME: CSRF_HEADER_VALUE, "Origin": TEST_ORIGIN},
    )
    assert rotated_a2.status_code == 200
    token_a2 = rotated_a2.cookies.get(REFRESH_COOKIE_NAME)

    # Create a 3rd active session and an expired session to verify filtering and owner delete
    login_a3 = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": VALID_PASSWORD},
        headers={"User-Agent": "VoltNexus-Test-Browser/3"},
    )
    assert login_a3.status_code == 200
    token_a3 = login_a3.cookies.get(REFRESH_COOKIE_NAME)

    conn = step2a_ctx[1]
    with conn.cursor() as cur:
        cur.execute("SELECT id FROM users WHERE email = 'alice@example.com'")
        alice_id = cur.fetchone()[0]
        cur.execute(
            "INSERT INTO refresh_sessions (user_id, token_hash, created_at, expires_at, user_agent) "
            "VALUES (%s, %s, now() - interval '10 days', now() - interval '1 day', 'Expired-Agent')",
            (alice_id, "e" * 64),
        )

    # GET /sessions excludes logged-out session_a1, rotated-old token_a2, and expired session
    client.cookies.set(REFRESH_COOKIE_NAME, token_a2, path=REFRESH_COOKIE_PATH)
    filtered = client.get(
        "/api/v1/auth/sessions",
        headers={"Authorization": f"Bearer {access_a1}"},
    )
    assert filtered.status_code == 200
    filtered_items = filtered.json()["items"]
    assert len(filtered_items) == 2
    assert all(item["user_agent"] != "Expired-Agent" for item in filtered_items)
    current_id = next(item["id"] for item in filtered_items if item["is_current"])
    other_id = next(item["id"] for item in filtered_items if not item["is_current"])

    # Owner deletes another owned session -> 204; repeat delete -> 404; deleted token fails refresh
    assert (
        client.delete(
            f"/api/v1/auth/sessions/{other_id}",
            headers={"Authorization": f"Bearer {access_a1}"},
        ).status_code
        == 204
    )
    assert (
        client.delete(
            f"/api/v1/auth/sessions/{other_id}",
            headers={"Authorization": f"Bearer {access_a1}"},
        ).status_code
        == 404
    )
    client.cookies.set(REFRESH_COOKIE_NAME, token_a3, path=REFRESH_COOKIE_PATH)
    assert (
        client.post(
            "/api/v1/auth/refresh",
            headers={CSRF_HEADER_NAME: CSRF_HEADER_VALUE, "Origin": TEST_ORIGIN},
        ).status_code
        == 401
    )

    # Only the remaining active session (current_id) is listed and still refreshes
    client.cookies.set(REFRESH_COOKIE_NAME, token_a2, path=REFRESH_COOKIE_PATH)
    remaining = client.get(
        "/api/v1/auth/sessions",
        headers={"Authorization": f"Bearer {access_a1}"},
    )
    assert remaining.status_code == 200
    assert [item["id"] for item in remaining.json()["items"]] == [current_id]
    assert (
        client.post(
            "/api/v1/auth/refresh",
            headers={CSRF_HEADER_NAME: CSRF_HEADER_VALUE, "Origin": TEST_ORIGIN},
        ).status_code
        == 200
    )


def test_smtp_delivery_failure_invalidates_otp_and_returns_503(migrated_test_db: Settings):
    class FailingSender:
        def send_otp_email(self, **_kwargs):
            raise AppError(
                code="email_delivery_failed",
                message="Unable to send verification email right now. Please try again later.",
                status_code=503,
            )

    settings = _build_auth_settings(migrated_test_db)
    conn = connect(settings)
    try:
        verify_connected_database(conn, "voltnexus_test_db", forbid_dev_db=True)
        with conn.transaction(force_rollback=True):
            app = create_app(settings, manage_pool=False, email_sender=FailingSender())
            app.dependency_overrides[get_db] = lambda: (yield conn)
            client = TestClient(app, raise_server_exceptions=False)
            resp = client.post(
                "/api/v1/auth/signup",
                json={"email": "failmail@example.com", "password": VALID_PASSWORD, "full_name": "Fail"},
            )
            assert resp.status_code == 503
            with conn.cursor() as cur:
                cur.execute("SELECT user_id, invalidated_at FROM email_otp_codes")
                user_id, invalidated_at = cur.fetchone()
                assert invalidated_at is not None
            # Delivery failure (attempts=0, invalidated) must not trap user in cooldown
            assert get_latest_otp_sent_at(conn, user_id, "signup_verify") is None
    finally:
        conn.close()


def test_smtp_sender_starttls_ssl_header_sanitization_and_disabled():
    assert sanitize_header_value("Alice\r\nBcc: evil@example.com") == "AliceBcc: evil@example.com"

    with pytest.raises(AppError) as disabled_exc:
        DisabledEmailSender().send_otp_email(
            to_email="u@example.com",
            full_name="User",
            otp_code="123456",
            purpose="signup_verify",
            ttl_minutes=10,
        )
    assert disabled_exc.value.status_code == 503

    base = Settings(
        db_host="localhost",
        db_port=5432,
        db_name="voltnexus_test_db",
        db_user="u",
        db_password="p",
        app_env="test",
        email_provider="smtp",
        smtp_host="smtp-relay.example.com",
        smtp_port=587,
        smtp_username="smtp_user",
        smtp_password="smtp_secret_value",
        smtp_from_email="noreply@example.com",
        smtp_security="starttls",
    )
    sender = SmtpEmailSender(base)
    fake_smtp = MagicMock()
    with patch("app.core.email.smtplib.SMTP") as mock_smtp:
        mock_smtp.return_value.__enter__.return_value = fake_smtp
        sender.send_otp_email(
            to_email="u@example.com",
            full_name="Alice\r\nInjected",
            otp_code="123456",
            purpose="signup_verify",
            ttl_minutes=10,
        )
        fake_smtp.starttls.assert_called_once()
        fake_smtp.login.assert_called_once_with("smtp_user", "smtp_secret_value")
        fake_smtp.send_message.assert_called_once()
        sent_msg = fake_smtp.send_message.call_args.args[0]
        assert "\r" not in sent_msg["Subject"]
        assert "\n" not in sent_msg["To"]

    # SMTP SSL branch (port 465)
    ssl_settings = Settings(
        db_host="localhost",
        db_port=5432,
        db_name="voltnexus_test_db",
        db_user="u",
        db_password="p",
        app_env="test",
        email_provider="smtp",
        smtp_host="smtp-relay.example.com",
        smtp_port=465,
        smtp_username="smtp_user",
        smtp_password="smtp_secret_value",
        smtp_from_email="noreply@example.com",
        smtp_security="ssl",
    )
    ssl_sender = SmtpEmailSender(ssl_settings)
    fake_ssl_smtp = MagicMock()
    with patch("app.core.email.smtplib.SMTP_SSL") as mock_smtp_ssl:
        mock_smtp_ssl.return_value.__enter__.return_value = fake_ssl_smtp
        ssl_sender.send_otp_email(
            to_email="u@example.com",
            full_name="Alice",
            otp_code="654321",
            purpose="password_reset",
            ttl_minutes=10,
        )
        fake_ssl_smtp.login.assert_called_once_with("smtp_user", "smtp_secret_value")
        fake_ssl_smtp.send_message.assert_called_once()

    # SMTP failure hides credentials/details
    with patch("app.core.email.smtplib.SMTP", side_effect=smtplib.SMTPAuthenticationError(535, b"bad smtp_secret_value")):
        with pytest.raises(AppError) as err_exc:
            sender.send_otp_email(
                to_email="u@example.com",
                full_name="Alice",
                otp_code="123456",
                purpose="password_reset",
                ttl_minutes=10,
            )
        assert err_exc.value.status_code == 503
        assert "smtp_secret_value" not in err_exc.value.message


def test_step2a_otp_and_password_route_rate_limits(migrated_test_db: Settings):
    auth_settings = _build_auth_settings(
        migrated_test_db,
        auth_otp_rate_limit=1,
        auth_resend_rate_limit=1,
        auth_forgot_password_rate_limit=1,
        auth_reset_password_rate_limit=1,
        auth_change_password_rate_limit=1,
    )
    sender = InMemoryEmailSender()
    conn: psycopg.Connection = connect(auth_settings)
    try:
        verify_connected_database(conn, "voltnexus_test_db", forbid_dev_db=True)
        with conn.transaction(force_rollback=True):
            app = create_app(auth_settings, manage_pool=False, email_sender=sender)
            app.dependency_overrides[get_db] = lambda: (yield conn)
            client = TestClient(app, raise_server_exceptions=False)

            _s, login = _signup_verify_and_login(client, sender, email="ratelimit2a@example.com")
            bearer = {"Authorization": f"Bearer {login.json()['access_token']}"}

            # verify-email already used once by helper -> 2nd hit triggers 429
            r_otp = client.post(
                "/api/v1/auth/verify-email",
                json={"email": "ratelimit2a@example.com", "code": "000000"},
            )
            assert r_otp.status_code == 429
            assert int(r_otp.headers["retry-after"]) >= 1

            # resend-verification: 1 allowed, 2nd triggers 429
            assert (
                client.post(
                    "/api/v1/auth/resend-verification",
                    json={"email": "ghost@example.com"},
                ).status_code
                == 202
            )
            r_resend = client.post(
                "/api/v1/auth/resend-verification",
                json={"email": "ghost@example.com"},
            )
            assert r_resend.status_code == 429
            assert int(r_resend.headers["retry-after"]) >= 1

            # forgot-password: 1 allowed, 2nd triggers 429
            assert (
                client.post(
                    "/api/v1/auth/forgot-password",
                    json={"email": "ghost@example.com"},
                ).status_code
                == 202
            )
            r_forgot = client.post(
                "/api/v1/auth/forgot-password",
                json={"email": "ghost@example.com"},
            )
            assert r_forgot.status_code == 429
            assert int(r_forgot.headers["retry-after"]) >= 1

            # reset-password: 1 allowed, 2nd triggers 429
            assert (
                client.post(
                    "/api/v1/auth/reset-password",
                    json={"email": "ghost@example.com", "code": "000000", "new_password": "NewPassword9!"},
                ).status_code
                == 400
            )
            r_reset = client.post(
                "/api/v1/auth/reset-password",
                json={"email": "ghost@example.com", "code": "000000", "new_password": "NewPassword9!"},
            )
            assert r_reset.status_code == 429
            assert int(r_reset.headers["retry-after"]) >= 1

            # change-password: 1 allowed (fails 401), 2nd triggers 429
            assert (
                client.post(
                    "/api/v1/auth/change-password",
                    json={"current_password": "WrongPassword1!", "new_password": "NewPassword9!"},
                    headers=bearer,
                ).status_code
                == 401
            )
            r_change = client.post(
                "/api/v1/auth/change-password",
                json={"current_password": "WrongPassword1!", "new_password": "NewPassword9!"},
                headers=bearer,
            )
            assert r_change.status_code == 429
            assert int(r_change.headers["retry-after"]) >= 1
    finally:
        conn.close()


def test_migration_002_constraints(migrated_test_db: Settings):
    expected_db = assert_safe_test_db_name(migrated_test_db.test_db_name)
    auth_settings = _build_auth_settings(migrated_test_db)
    conn: psycopg.Connection = connect(auth_settings)
    try:
        verify_connected_database(conn, expected_db, forbid_dev_db=True)
        with conn.transaction(force_rollback=True):
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO users (email, password_hash, full_name) "
                    "VALUES ('constraints@example.com', 'hash', 'Tester') RETURNING id"
                )
                user_id = cur.fetchone()[0]

                # Invalid OTP purpose rejected
                with pytest.raises(psycopg.errors.CheckViolation):
                    with conn.transaction():
                        cur.execute(
                            "INSERT INTO email_otp_codes (user_id, purpose, code_hmac, expires_at) "
                            "VALUES (%s, 'invalid_purpose', %s, now() + interval '10 minutes')",
                            (user_id, "a" * 64),
                        )

                # Negative attempts rejected
                with pytest.raises(psycopg.errors.CheckViolation):
                    with conn.transaction():
                        cur.execute(
                            "INSERT INTO email_otp_codes (user_id, purpose, code_hmac, attempts, expires_at) "
                            "VALUES (%s, 'signup_verify', %s, -1, now() + interval '10 minutes')",
                            (user_id, "a" * 64),
                        )

                # expires_at <= created_at rejected
                with pytest.raises(psycopg.errors.CheckViolation):
                    with conn.transaction():
                        cur.execute(
                            "INSERT INTO email_otp_codes (user_id, purpose, code_hmac, created_at, expires_at) "
                            "VALUES (%s, 'signup_verify', %s, now(), now() - interval '1 minute')",
                            (user_id, "a" * 64),
                        )

                # refresh_sessions expires_at <= created_at rejected
                with pytest.raises(psycopg.errors.CheckViolation):
                    with conn.transaction():
                        cur.execute(
                            "INSERT INTO refresh_sessions (user_id, token_hash, created_at, expires_at) "
                            "VALUES (%s, %s, now(), now() - interval '1 minute')",
                            (user_id, "b" * 64),
                        )
    finally:
        conn.close()


def test_refresh_rate_limit_and_separate_bucket(migrated_test_db: Settings):
    auth_settings = _build_auth_settings(
        migrated_test_db,
        auth_login_rate_limit=5,
        auth_refresh_rate_limit=1,
    )
    sender = InMemoryEmailSender()
    conn: psycopg.Connection = connect(auth_settings)
    try:
        verify_connected_database(conn, "voltnexus_test_db", forbid_dev_db=True)
        with conn.transaction(force_rollback=True):
            app = create_app(auth_settings, manage_pool=False, email_sender=sender)
            app.dependency_overrides[get_db] = lambda: (yield conn)
            client = TestClient(app, raise_server_exceptions=False)

            _s, login = _signup_verify_and_login(client, sender, email="refreshlimit@example.com")
            client.cookies.set(
                REFRESH_COOKIE_NAME,
                login.cookies.get(REFRESH_COOKIE_NAME),
                path=REFRESH_COOKIE_PATH,
            )

            first = client.post(
                "/api/v1/auth/refresh",
                headers={CSRF_HEADER_NAME: CSRF_HEADER_VALUE, "Origin": TEST_ORIGIN},
            )
            assert first.status_code == 200

            second = client.post(
                "/api/v1/auth/refresh",
                headers={CSRF_HEADER_NAME: CSRF_HEADER_VALUE, "Origin": TEST_ORIGIN},
            )
            assert second.status_code == 429
            assert second.json()["error"]["code"] == "too_many_requests"
            assert int(second.headers["retry-after"]) >= 1

            # Login bucket remains independent of refresh bucket
            assert (
                client.post(
                    "/api/v1/auth/login",
                    json={"email": "refreshlimit@example.com", "password": VALID_PASSWORD},
                ).status_code
                == 200
            )
    finally:
        conn.close()


def test_cookie_security_attributes_and_clearing_when_secure_enabled(migrated_test_db: Settings):
    auth_settings = _build_auth_settings(
        migrated_test_db,
        cookie_secure=True,
        auth_refresh_rate_limit=10,
    )
    sender = InMemoryEmailSender()
    conn: psycopg.Connection = connect(auth_settings)
    try:
        verify_connected_database(conn, "voltnexus_test_db", forbid_dev_db=True)
        with conn.transaction(force_rollback=True):
            app = create_app(auth_settings, manage_pool=False, email_sender=sender)
            app.dependency_overrides[get_db] = lambda: (yield conn)
            client = TestClient(app, raise_server_exceptions=False)

            def _assert_cookie_attrs(resp, *, cleared: bool = False) -> None:
                header = resp.headers.get("set-cookie", "")
                assert f"{REFRESH_COOKIE_NAME}=" in header
                assert "HttpOnly" in header
                assert "Secure" in header
                assert f"Path={REFRESH_COOKIE_PATH}" in header
                assert "SameSite=lax" in header
                if cleared:
                    assert "Max-Age=0" in header

            _s, login = _signup_verify_and_login(client, sender, email="securecookie@example.com")
            _assert_cookie_attrs(login, cleared=False)
            access = login.json()["access_token"]
            raw_refresh = login.cookies.get(REFRESH_COOKIE_NAME)

            client.cookies.set(REFRESH_COOKIE_NAME, raw_refresh, path=REFRESH_COOKIE_PATH)
            refreshed = client.post(
                "/api/v1/auth/refresh",
                headers={CSRF_HEADER_NAME: CSRF_HEADER_VALUE, "Origin": TEST_ORIGIN},
            )
            assert refreshed.status_code == 200
            _assert_cookie_attrs(refreshed, cleared=False)

            # Invalid refresh clears cookie with matching Secure/HttpOnly/Path/SameSite attributes
            client.cookies.set(REFRESH_COOKIE_NAME, "not-a-real-token", path=REFRESH_COOKIE_PATH)
            bad_refresh = client.post(
                "/api/v1/auth/refresh",
                headers={CSRF_HEADER_NAME: CSRF_HEADER_VALUE, "Origin": TEST_ORIGIN},
            )
            assert bad_refresh.status_code == 401
            _assert_cookie_attrs(bad_refresh, cleared=True)

            # Reset password clears cookie with matching security attributes
            forgot = client.post(
                "/api/v1/auth/forgot-password",
                json={"email": "securecookie@example.com"},
            )
            assert forgot.status_code == 202
            reset_code = sender.latest_code("securecookie@example.com", "password_reset")
            reset_resp = client.post(
                "/api/v1/auth/reset-password",
                json={
                    "email": "securecookie@example.com",
                    "code": reset_code,
                    "new_password": "ResetSecurePassword2@",
                },
            )
            assert reset_resp.status_code == 200
            _assert_cookie_attrs(reset_resp, cleared=True)

            # Re-login and verify change-password and logout clearing attributes
            relogin = client.post(
                "/api/v1/auth/login",
                json={"email": "securecookie@example.com", "password": "ResetSecurePassword2@"},
            )
            assert relogin.status_code == 200
            change_resp = client.post(
                "/api/v1/auth/change-password",
                json={
                    "current_password": "ResetSecurePassword2@",
                    "new_password": "ChangedSecurePassword3#",
                },
                headers={"Authorization": f"Bearer {relogin.json()['access_token']}"},
            )
            assert change_resp.status_code == 200
            _assert_cookie_attrs(change_resp, cleared=True)

            # Re-login and verify logout clears cookie with matching security attributes
            relogin2 = client.post(
                "/api/v1/auth/login",
                json={"email": "securecookie@example.com", "password": "ChangedSecurePassword3#"},
            )
            assert relogin2.status_code == 200
            logout_resp = client.post(
                "/api/v1/auth/logout",
                headers={CSRF_HEADER_NAME: CSRF_HEADER_VALUE, "Origin": TEST_ORIGIN},
            )
            assert logout_resp.status_code == 204
            _assert_cookie_attrs(logout_resp, cleared=True)
            assert access != relogin2.json()["access_token"]
    finally:
        conn.close()


class _ThreadSafeEmailSender:
    """Thread-safe test-only EmailSender with optional send latency to force overlap."""

    def __init__(self, *, delay_seconds: float = 0.05) -> None:
        self._lock = threading.Lock()
        self._delay_seconds = delay_seconds
        self.messages: list[dict] = []

    def send_otp_email(
        self,
        *,
        to_email: str,
        full_name: str,
        otp_code: str,
        purpose: str,
        ttl_minutes: int,
    ) -> None:
        if self._delay_seconds > 0:
            time.sleep(self._delay_seconds)
        with self._lock:
            self.messages.append(
                {
                    "to_email": to_email,
                    "full_name": full_name,
                    "otp_code": otp_code,
                    "purpose": purpose,
                    "ttl_minutes": ttl_minutes,
                }
            )


def _run_concurrent_otp_post(
    migrated_test_db: Settings,
    *,
    path: str,
    email: str,
    num_threads: int = 6,
) -> tuple[list[tuple[int, dict, bool]], _ThreadSafeEmailSender]:
    expected_db = assert_safe_test_db_name(migrated_test_db.test_db_name)
    auth_settings = _build_auth_settings(
        migrated_test_db,
        auth_resend_rate_limit=50,
        auth_forgot_password_rate_limit=50,
    )
    sender = _ThreadSafeEmailSender(delay_seconds=0.05)
    app = create_app(auth_settings, manage_pool=False, email_sender=sender)

    def _per_request_db():
        req_conn = connect(auth_settings)
        try:
            verify_connected_database(req_conn, expected_db, forbid_dev_db=True)
            yield req_conn
        finally:
            req_conn.close()

    app.dependency_overrides[get_db] = _per_request_db
    barrier = threading.Barrier(num_threads)

    def _worker(_idx: int) -> tuple[int, dict, bool]:
        with TestClient(app, raise_server_exceptions=False) as thread_client:
            barrier.wait(timeout=10)
            resp = thread_client.post(path, json={"email": email})
            return resp.status_code, resp.json(), ("retry-after" in resp.headers)

    with ThreadPoolExecutor(max_workers=num_threads) as pool:
        results = list(pool.map(_worker, range(num_threads)))
    return results, sender


def test_concurrent_resend_verification_enforces_cooldown_atomically(migrated_test_db: Settings):
    expected_db = assert_safe_test_db_name(migrated_test_db.test_db_name)
    auth_settings = _build_auth_settings(migrated_test_db)
    email = f"conc-resend-{uuid4().hex}@example.com"
    user_id = None

    admin_conn = connect(auth_settings)
    try:
        verify_connected_database(admin_conn, expected_db, forbid_dev_db=True)
        with admin_conn.transaction():
            with admin_conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO users (email, password_hash, full_name) "
                    "VALUES (%s, %s, 'Concurrent Resend') RETURNING id",
                    (email, hash_password(VALID_PASSWORD)),
                )
                user_id = cur.fetchone()[0]
                cur.execute(
                    "INSERT INTO email_otp_codes "
                    "(user_id, purpose, code_hmac, created_at, last_sent_at, expires_at) "
                    "VALUES (%s, 'signup_verify', %s, now() - interval '2 minutes', "
                    "now() - interval '2 minutes', now() + interval '8 minutes')",
                    (user_id, "a" * 64),
                )

        results, sender = _run_concurrent_otp_post(
            migrated_test_db,
            path="/api/v1/auth/resend-verification",
            email=email,
            num_threads=6,
        )

        statuses = [r[0] for r in results]
        bodies = [r[1] for r in results]
        has_retry_after = [r[2] for r in results]
        assert statuses == [202] * 6
        assert all(body == bodies[0] for body in bodies)
        assert not any(has_retry_after)
        assert len(sender.messages) == 1

        with admin_conn.cursor() as cur:
            cur.execute(
                "SELECT count(*) FROM email_otp_codes "
                "WHERE user_id = %s AND purpose = 'signup_verify' "
                "AND consumed_at IS NULL AND invalidated_at IS NULL",
                (user_id,),
            )
            assert cur.fetchone()[0] == 1
            cur.execute(
                "SELECT count(*) FROM email_otp_codes "
                "WHERE user_id = %s AND purpose = 'signup_verify'",
                (user_id,),
            )
            assert cur.fetchone()[0] == 2
    finally:
        if admin_conn.info.transaction_status != psycopg.pq.TransactionStatus.IDLE:
            admin_conn.rollback()
        if user_id is not None:
            with admin_conn.transaction():
                with admin_conn.cursor() as cur:
                    cur.execute("DELETE FROM users WHERE id = %s", (user_id,))
        admin_conn.close()


def test_concurrent_forgot_password_enforces_cooldown_atomically(migrated_test_db: Settings):
    expected_db = assert_safe_test_db_name(migrated_test_db.test_db_name)
    auth_settings = _build_auth_settings(migrated_test_db)
    email = f"conc-forgot-{uuid4().hex}@example.com"
    user_id = None

    admin_conn = connect(auth_settings)
    try:
        verify_connected_database(admin_conn, expected_db, forbid_dev_db=True)
        with admin_conn.transaction():
            with admin_conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO users (email, password_hash, full_name, email_verified_at) "
                    "VALUES (%s, %s, 'Concurrent Forgot', now()) RETURNING id",
                    (email, hash_password(VALID_PASSWORD)),
                )
                user_id = cur.fetchone()[0]

        results, sender = _run_concurrent_otp_post(
            migrated_test_db,
            path="/api/v1/auth/forgot-password",
            email=email,
            num_threads=6,
        )

        statuses = [r[0] for r in results]
        bodies = [r[1] for r in results]
        has_retry_after = [r[2] for r in results]
        assert statuses == [202] * 6
        assert all(body == bodies[0] for body in bodies)
        assert not any(has_retry_after)
        assert len(sender.messages) == 1

        with admin_conn.cursor() as cur:
            cur.execute(
                "SELECT count(*) FROM email_otp_codes "
                "WHERE user_id = %s AND purpose = 'password_reset' "
                "AND consumed_at IS NULL AND invalidated_at IS NULL",
                (user_id,),
            )
            assert cur.fetchone()[0] == 1
            cur.execute(
                "SELECT count(*) FROM email_otp_codes "
                "WHERE user_id = %s AND purpose = 'password_reset'",
                (user_id,),
            )
            assert cur.fetchone()[0] == 1
    finally:
        if admin_conn.info.transaction_status != psycopg.pq.TransactionStatus.IDLE:
            admin_conn.rollback()
        if user_id is not None:
            with admin_conn.transaction():
                with admin_conn.cursor() as cur:
                    cur.execute("DELETE FROM users WHERE id = %s", (user_id,))
        admin_conn.close()


def test_resend_and_forgot_password_responses_are_consistent_for_known_and_unknown_emails(
    step2a_ctx,
):
    client, conn, _settings, sender = step2a_ctx
    _s, _login = _signup_verify_and_login(client, sender, email="verified-enum@example.com")
    client.post(
        "/api/v1/auth/signup",
        json={"email": "pending-enum@example.com", "password": VALID_PASSWORD, "full_name": "Pending"},
    )
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO users (email, password_hash, full_name, is_active, email_verified_at) "
            "VALUES ('inactive-enum@example.com', %s, 'Inactive', FALSE, now())",
            (hash_password(VALID_PASSWORD),),
        )
        cur.execute(
            "UPDATE email_otp_codes SET last_sent_at = now() - interval '2 minutes'"
        )
    count_before = len(sender.messages)

    # /resend-verification: identical 202 body & no retry-after across all account states
    r_unknown = client.post("/api/v1/auth/resend-verification", json={"email": "missing@example.com"})
    r_verified = client.post("/api/v1/auth/resend-verification", json={"email": "verified-enum@example.com"})
    r_pending_ok = client.post("/api/v1/auth/resend-verification", json={"email": "pending-enum@example.com"})
    r_pending_cd = client.post("/api/v1/auth/resend-verification", json={"email": "pending-enum@example.com"})
    for resp in (r_unknown, r_verified, r_pending_ok, r_pending_cd):
        assert resp.status_code == 202
        assert resp.json() == r_unknown.json()
        assert "retry-after" not in resp.headers
    # Only the single eligible unverified request sent an email; cooldown suppressed the repeat
    assert len(sender.messages) == count_before + 1

    # /forgot-password: identical 202 body & no retry-after across all account states
    f_unknown = client.post("/api/v1/auth/forgot-password", json={"email": "missing@example.com"})
    f_inactive = client.post("/api/v1/auth/forgot-password", json={"email": "inactive-enum@example.com"})
    f_active_ok = client.post("/api/v1/auth/forgot-password", json={"email": "verified-enum@example.com"})
    f_active_cd = client.post("/api/v1/auth/forgot-password", json={"email": "verified-enum@example.com"})
    for resp in (f_unknown, f_inactive, f_active_ok, f_active_cd):
        assert resp.status_code == 202
        assert resp.json() == f_unknown.json()
        assert "retry-after" not in resp.headers
    # Only the single eligible active request sent a reset email; cooldown suppressed the repeat
    assert len(sender.messages) == count_before + 2


def test_failed_otp_attempts_commit_without_outer_transaction_wrapper(migrated_test_db: Settings):
    """Verify wrong OTP attempts persist on real pooled/non-nested psycopg 3 connections."""
    expected_db = assert_safe_test_db_name(migrated_test_db.test_db_name)
    auth_settings = _build_auth_settings(migrated_test_db, auth_otp_rate_limit=20)
    sender = InMemoryEmailSender()
    email = f"persist-otp-{uuid4().hex}@example.com"
    user_id = None

    app = create_app(auth_settings, manage_pool=False, email_sender=sender)

    def _per_request_db():
        req_conn = connect(auth_settings)
        try:
            verify_connected_database(req_conn, expected_db, forbid_dev_db=True)
            yield req_conn
        finally:
            req_conn.close()

    app.dependency_overrides[get_db] = _per_request_db
    client = TestClient(app, raise_server_exceptions=False)
    admin_conn = connect(auth_settings)
    try:
        verify_connected_database(admin_conn, expected_db, forbid_dev_db=True)
        signup = client.post(
            "/api/v1/auth/signup",
            json={"email": email, "password": VALID_PASSWORD, "full_name": "Persist User"},
        )
        assert signup.status_code == 201
        valid_code = sender.latest_code(email, "signup_verify")
        wrong_code = "000000" if valid_code != "000000" else "999999"

        with admin_conn.cursor() as cur:
            cur.execute("SELECT id FROM users WHERE email = %s", (email,))
            user_id = cur.fetchone()[0]
        admin_conn.rollback()

        for _ in range(5):
            resp = client.post("/api/v1/auth/verify-email", json={"email": email, "code": wrong_code})
            assert resp.status_code == 400

        with admin_conn.cursor() as cur:
            cur.execute(
                "SELECT attempts, invalidated_at FROM email_otp_codes WHERE user_id = %s",
                (user_id,),
            )
            attempts, invalidated_at = cur.fetchone()
            assert attempts == 5
            assert invalidated_at is not None
        admin_conn.rollback()

        # Valid code is rejected after real committed lockout
        assert (
            client.post("/api/v1/auth/verify-email", json={"email": email, "code": valid_code}).status_code
            == 400
        )
    finally:
        if user_id is not None:
            with admin_conn.transaction():
                with admin_conn.cursor() as cur:
                    cur.execute("DELETE FROM users WHERE id = %s", (user_id,))
        admin_conn.close()
