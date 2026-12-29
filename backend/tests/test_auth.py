"""Integration and security tests for /api/v1/auth strictly on voltnexus_test_db."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import jwt
import psycopg
import pytest
from fastapi.testclient import TestClient

from app.config import Settings, assert_safe_test_db_name
from app.core.security import (
    CSRF_HEADER_NAME,
    CSRF_HEADER_VALUE,
    REFRESH_COOKIE_NAME,
    REFRESH_COOKIE_PATH,
    create_access_token,
    hash_password,
    hash_refresh_token,
)
from app.db import connect, get_db, verify_connected_database
from app.main import create_app

TEST_ORIGIN = "http://127.0.0.1:5173"
TEST_JWT_SECRET = "test-only-signing-secret-minimum-32-chars-ok"
TEST_OTP_SECRET = "test-only-otp-hmac-secret-minimum-32-chars-ok"
VALID_PASSWORD = "StrongVoltPassword1!"


class InMemoryEmailSender:
    """Test-only EmailSender capturing sent OTP emails in memory."""

    def __init__(self) -> None:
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
        self.messages.append(
            {
                "to_email": to_email,
                "full_name": full_name,
                "otp_code": otp_code,
                "purpose": purpose,
                "ttl_minutes": ttl_minutes,
            }
        )

    def latest_code(self, email: str, purpose: str) -> str:
        matches = [
            m for m in self.messages if m["to_email"] == email.strip().lower() and m["purpose"] == purpose
        ]
        assert matches, f"No OTP email captured for {email} ({purpose})"
        return matches[-1]["otp_code"]


def _build_auth_settings(base: Settings, **overrides) -> Settings:
    values = {
        "db_host": base.db_host,
        "db_port": base.db_port,
        "db_name": base.db_name,
        "db_user": base.db_user,
        "db_password": base.db_password,
        "app_env": "test",
        "test_db_name": base.test_db_name,
        "jwt_secret_key": TEST_JWT_SECRET,
        "otp_secret_key": TEST_OTP_SECRET,
        "jwt_algorithm": "HS256",
        "access_token_ttl_minutes": 15,
        "refresh_token_ttl_days": 7,
        "cookie_secure": False,
        "cors_origins": (TEST_ORIGIN, "http://localhost:5173"),
    }
    values.update(overrides)
    return Settings(**values)


@pytest.fixture
def auth_ctx(migrated_test_db: Settings):
    """Provide (client, conn, settings, email_sender) in a force-rolled-back test_db txn."""
    expected_db = assert_safe_test_db_name(migrated_test_db.test_db_name)
    auth_settings = _build_auth_settings(migrated_test_db)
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


def _signup_verify_and_login(
    client: TestClient,
    sender: InMemoryEmailSender,
    *,
    email: str = "driver@example.com",
    password: str = VALID_PASSWORD,
    full_name: str = "Test Driver",
):
    signup_resp = client.post(
        "/api/v1/auth/signup",
        json={"email": email, "password": password, "full_name": full_name},
    )
    assert signup_resp.status_code == 201
    code = sender.latest_code(email, "signup_verify")
    verify_resp = client.post(
        "/api/v1/auth/verify-email",
        json={"email": email, "code": code},
    )
    assert verify_resp.status_code == 200
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert login_resp.status_code == 200
    return signup_resp, login_resp


def test_auth_tests_strictly_target_voltnexus_test_db(auth_ctx):
    _client, conn, _settings, _sender = auth_ctx
    with conn.cursor() as cur:
        cur.execute("SELECT current_database()")
        actual = cur.fetchone()[0]
    assert actual == "voltnexus_test_db"
    assert actual != "voltnexus_db"


def test_signup_normalizes_email_hashes_password_ignores_role_and_stores_otp_hmac(auth_ctx):
    client, conn, _settings, sender = auth_ctx
    resp = client.post(
        "/api/v1/auth/signup",
        json={
            "email": "  Asha.Patel@Example.COM  ",
            "password": VALID_PASSWORD,
            "full_name": "  Asha Patel  ",
            "role": "admin",
        },
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["email"] == "asha.patel@example.com"
    assert body["verification_required"] is True
    assert "access_token" not in body

    code = sender.latest_code("asha.patel@example.com", "signup_verify")
    assert code not in resp.text

    with conn.cursor() as cur:
        cur.execute(
            "SELECT id, password_hash, token_version, email_verified_at "
            "FROM users WHERE email = 'asha.patel@example.com'"
        )
        user_id, stored_hash, token_version, verified_at = cur.fetchone()
        assert stored_hash.startswith("$argon2id$")
        assert stored_hash != VALID_PASSWORD
        assert token_version == 0
        assert verified_at is None

        cur.execute("SELECT code_hmac FROM email_otp_codes WHERE user_id = %s", (user_id,))
        stored_hmac = cur.fetchone()[0]
        assert len(stored_hmac) == 64
        assert code not in stored_hmac


def test_signup_duplicate_verified_returns_409(auth_ctx):
    client, _conn, _settings, sender = auth_ctx
    _signup_verify_and_login(client, sender, email="dup@example.com")

    second = client.post(
        "/api/v1/auth/signup",
        json={"email": "DUP@example.com", "password": VALID_PASSWORD, "full_name": "Two"},
    )
    assert second.status_code == 409
    assert second.json()["error"]["code"] == "email_exists"


@pytest.mark.parametrize(
    "payload",
    [
        {"email": "not-an-email", "password": VALID_PASSWORD, "full_name": "Test"},
        {"email": "a..b@example.com", "password": VALID_PASSWORD, "full_name": "Test"},
        {"email": ".a@example.com", "password": VALID_PASSWORD, "full_name": "Test"},
        {"email": "ok@example.com", "password": "short", "full_name": "Test"},
        {"email": "ok@example.com", "password": " " * 12, "full_name": "Test"},
        {"email": "ok@example.com", "password": "a" * 129, "full_name": "Test"},
        {"email": "ok@example.com", "password": VALID_PASSWORD, "full_name": "   "},
    ],
)
def test_signup_validation_rejects_invalid_inputs(auth_ctx, payload: dict):
    client, _conn, _settings, _sender = auth_ctx
    resp = client.post("/api/v1/auth/signup", json=payload)
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "validation_error"


def test_login_issues_bearer_jwt_and_opaque_httponly_refresh_cookie(auth_ctx):
    client, conn, _settings, sender = auth_ctx
    _signup, login = _signup_verify_and_login(client, sender)
    body = login.json()

    assert body["token_type"] == "bearer"
    assert body["expires_in"] == 15 * 60
    assert body["access_token"]
    assert body["user"]["email_verified"] is True
    assert "password_hash" not in body["user"]

    raw_refresh = login.cookies.get(REFRESH_COOKIE_NAME)
    assert raw_refresh
    # Opaque token, NOT a JWT
    assert raw_refresh.count(".") != 2

    set_cookie = login.headers.get("set-cookie", "")
    assert f"{REFRESH_COOKIE_NAME}=" in set_cookie
    assert "HttpOnly" in set_cookie
    assert f"Path={REFRESH_COOKIE_PATH}" in set_cookie
    assert "SameSite=lax" in set_cookie

    # Stored only as SHA-256 hash
    with conn.cursor() as cur:
        cur.execute(
            "SELECT token_hash FROM refresh_sessions WHERE token_hash = %s",
            (hash_refresh_token(raw_refresh),),
        )
        assert cur.fetchone() is not None


def test_login_uses_generic_error_for_unknown_wrong_and_inactive(auth_ctx):
    client, conn, _settings, sender = auth_ctx
    _signup_verify_and_login(client, sender, email="active@example.com")
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO users (email, password_hash, full_name, is_active, email_verified_at) "
            "VALUES ('inactive@example.com', %s, 'Inactive', FALSE, now())",
            (hash_password(VALID_PASSWORD),),
        )

    unknown = client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@example.com", "password": VALID_PASSWORD},
    )
    wrong = client.post(
        "/api/v1/auth/login",
        json={"email": "active@example.com", "password": "WrongPassword99!"},
    )
    inactive = client.post(
        "/api/v1/auth/login",
        json={"email": "inactive@example.com", "password": VALID_PASSWORD},
    )

    for resp in (unknown, wrong, inactive):
        assert resp.status_code == 401
        assert resp.json()["error"]["code"] == "invalid_credentials"
        assert resp.json()["error"]["message"] == "Invalid email or password."


def test_me_requires_valid_verified_access_token_and_rejects_refresh_token(auth_ctx):
    client, conn, settings, sender = auth_ctx
    _signup, login = _signup_verify_and_login(client, sender)
    user_id = login.json()["user"]["id"]
    access_token = login.json()["access_token"]
    refresh_token = login.cookies.get(REFRESH_COOKIE_NAME)

    ok_resp = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {access_token}"})
    assert ok_resp.status_code == 200
    assert ok_resp.json()["email"] == "driver@example.com"
    assert ok_resp.json()["email_verified"] is True
    assert "password_hash" not in ok_resp.json()

    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.get("/api/v1/auth/me", headers={"Authorization": "Basic abc"}).status_code == 401
    assert (
        client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {refresh_token}"}).status_code
        == 401
    )

    expired = jwt.encode(
        {
            "sub": user_id,
            "type": "access",
            "ver": 0,
            "iat": int((datetime.now(UTC) - timedelta(hours=1)).timestamp()),
            "exp": int((datetime.now(UTC) - timedelta(minutes=5)).timestamp()),
            "jti": "expired-test",
        },
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {expired}"}).status_code == 401

    missing_ver = jwt.encode(
        {
            "sub": user_id,
            "type": "access",
            "iat": int(datetime.now(UTC).timestamp()),
            "exp": int((datetime.now(UTC) + timedelta(minutes=15)).timestamp()),
            "jti": "missing-ver-test",
        },
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )
    assert (
        client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {missing_ver}"}).status_code
        == 401
    )

    # Unverified user blocked with 403 even with a valid access token
    with conn.cursor() as cur:
        cur.execute("UPDATE users SET email_verified_at = NULL WHERE id = %s", (user_id,))
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {access_token}"}).status_code == 403

    # Deactivated user blocked with 401
    with conn.cursor() as cur:
        cur.execute(
            "UPDATE users SET email_verified_at = now(), is_active = FALSE WHERE id = %s",
            (user_id,),
        )
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {access_token}"}).status_code == 401


def test_refresh_enforces_csrf_origin_and_rotates_token(auth_ctx):
    client, _conn, settings, sender = auth_ctx
    _signup, login = _signup_verify_and_login(client, sender)
    user_id = login.json()["user"]["id"]
    access_token, _ = create_access_token(user_id, 0, settings)

    # CSRF checks
    assert client.post("/api/v1/auth/refresh", headers={"Origin": TEST_ORIGIN}).status_code == 403
    assert (
        client.post(
            "/api/v1/auth/refresh",
            headers={CSRF_HEADER_NAME: "0", "Origin": TEST_ORIGIN},
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/auth/refresh",
            headers={CSRF_HEADER_NAME: CSRF_HEADER_VALUE, "Origin": "https://evil.example.com"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/auth/refresh",
            headers={
                CSRF_HEADER_NAME: CSRF_HEADER_VALUE,
                "Referer": f"https://evil.example.com/?next={TEST_ORIGIN}",
            },
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/auth/refresh",
            headers={CSRF_HEADER_NAME: CSRF_HEADER_VALUE},
        ).status_code
        == 403
    )

    # Valid Origin + CSRF header rotates cookie
    old_cookie = login.cookies.get(REFRESH_COOKIE_NAME)
    ok_resp = client.post(
        "/api/v1/auth/refresh",
        headers={CSRF_HEADER_NAME: CSRF_HEADER_VALUE, "Origin": TEST_ORIGIN},
    )
    assert ok_resp.status_code == 200
    rotated_cookie = ok_resp.cookies.get(REFRESH_COOKIE_NAME)
    assert rotated_cookie and rotated_cookie != old_cookie

    # Valid Referer origin fallback when Origin is absent
    referer_ok = client.post(
        "/api/v1/auth/refresh",
        headers={CSRF_HEADER_NAME: CSRF_HEADER_VALUE, "Referer": f"{TEST_ORIGIN}/dashboard"},
    )
    assert referer_ok.status_code == 200

    # Access JWT placed inside refresh cookie must fail
    client.cookies.set(REFRESH_COOKIE_NAME, access_token, path=REFRESH_COOKIE_PATH)
    bad_type = client.post(
        "/api/v1/auth/refresh",
        headers={CSRF_HEADER_NAME: CSRF_HEADER_VALUE, "Origin": TEST_ORIGIN},
    )
    assert bad_type.status_code == 401


def test_logout_clears_cookie_and_enforces_csrf(auth_ctx):
    client, _conn, _settings, sender = auth_ctx
    _signup_verify_and_login(client, sender)

    assert client.post("/api/v1/auth/logout", headers={"Origin": TEST_ORIGIN}).status_code == 403

    resp = client.post(
        "/api/v1/auth/logout",
        headers={CSRF_HEADER_NAME: CSRF_HEADER_VALUE, "Origin": TEST_ORIGIN},
    )
    assert resp.status_code == 204
    set_cookie = resp.headers.get("set-cookie", "")
    assert f"{REFRESH_COOKIE_NAME}=" in set_cookie
    assert "Max-Age=0" in set_cookie


def test_logout_all_immediately_revokes_prior_access_and_refresh_tokens(auth_ctx):
    client, conn, settings, sender = auth_ctx
    _signup, login = _signup_verify_and_login(client, sender)
    user_id = login.json()["user"]["id"]
    old_access = login.json()["access_token"]
    old_refresh = login.cookies.get(REFRESH_COOKIE_NAME)

    assert (
        client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {old_access}"}).status_code
        == 200
    )

    resp = client.post(
        "/api/v1/auth/logout-all",
        headers={"Authorization": f"Bearer {old_access}"},
    )
    assert resp.status_code == 204
    assert "Max-Age=0" in resp.headers.get("set-cookie", "")

    with conn.cursor() as cur:
        cur.execute("SELECT token_version FROM users WHERE id = %s", (user_id,))
        assert cur.fetchone()[0] == 1
        cur.execute(
            "SELECT count(*) FROM refresh_sessions WHERE user_id = %s AND revoked_at IS NULL",
            (user_id,),
        )
        assert cur.fetchone()[0] == 0

    # Prior access token rejected immediately
    assert (
        client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {old_access}"}).status_code
        == 401
    )

    # Prior refresh cookie rejected
    client.cookies.set(REFRESH_COOKIE_NAME, old_refresh, path=REFRESH_COOKIE_PATH)
    assert (
        client.post(
            "/api/v1/auth/refresh",
            headers={CSRF_HEADER_NAME: CSRF_HEADER_VALUE, "Origin": TEST_ORIGIN},
        ).status_code
        == 401
    )

    # Fresh access token minted with new token_version works
    new_access, _ = create_access_token(user_id, 1, settings)
    assert (
        client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {new_access}"}).status_code
        == 200
    )


def test_missing_jwt_secret_fails_safely_without_leaking_internals(migrated_test_db: Settings):
    weak_settings = _build_auth_settings(migrated_test_db, jwt_secret_key="replace_with_placeholder")
    app = create_app(weak_settings, manage_pool=False)
    app.dependency_overrides[get_db] = lambda: None
    client = TestClient(app, raise_server_exceptions=False)

    resp = client.get("/api/v1/auth/me", headers={"Authorization": "Bearer fake.jwt.token"})
    assert resp.status_code == 500
    assert "JWT_SECRET_KEY" not in resp.text
    assert "replace_with_placeholder" not in resp.text

    fake_user_id = "00000000-0000-0000-0000-000000000001"
    with pytest.raises(RuntimeError, match="JWT_SECRET_KEY"):
        create_access_token(fake_user_id, 0, weak_settings)
