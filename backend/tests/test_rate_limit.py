"""Tests for the minimal in-memory auth login/signup rate limiter."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.config import Settings, get_settings
from app.core.rate_limit import SlidingWindowRateLimiter, resolve_client_ip
from app.db import get_db
from app.main import create_app


def _make_settings(**overrides) -> Settings:
    values = {
        "db_host": "localhost",
        "db_port": 5432,
        "db_name": "voltnexus_test_db",
        "db_user": "example_user",
        "db_password": "example_password",
        "app_env": "test",
        "test_db_name": "voltnexus_test_db",
        "jwt_secret_key": "test-only-signing-secret-minimum-32-chars-ok",
        "auth_login_rate_limit": 2,
        "auth_signup_rate_limit": 2,
        "auth_rate_limit_window_seconds": 60,
        "auth_rate_limit_max_keys": 100,
        "trusted_proxy_count": 0,
    }
    values.update(overrides)
    return Settings(**values)


def _fake_db_override():
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_cursor.fetchone.return_value = None
    mock_conn.cursor.return_value.__enter__.return_value = mock_cursor
    yield mock_conn


def _make_client(**setting_overrides) -> tuple[TestClient, object]:
    app = create_app(_make_settings(**setting_overrides), manage_pool=False)
    app.dependency_overrides[get_db] = _fake_db_override
    return TestClient(app, raise_server_exceptions=False), app


def _make_request(direct_host: str = "10.0.0.5", xff: str | None = None):
    req = MagicMock()
    req.client = MagicMock(host=direct_host) if direct_host is not None else None
    headers = {}
    if xff is not None:
        headers["x-forwarded-for"] = xff
    req.headers = headers
    return req


def test_limiter_window_reset_and_retry_after():
    now = 100.0
    limiter = SlidingWindowRateLimiter(
        max_requests=2,
        window_seconds=60,
        max_keys=10,
        clock=lambda: now,
    )

    assert limiter.check("login:1.2.3.4") == (True, 0)
    now = 110.0
    assert limiter.check("login:1.2.3.4") == (True, 0)

    now = 120.0
    allowed, retry_after = limiter.check("login:1.2.3.4")
    assert allowed is False
    assert retry_after == 40

    # Advance past the first request's window expiration
    now = 160.1
    assert limiter.check("login:1.2.3.4") == (True, 0)

    # Advance past all timestamps to confirm full reset
    now = 250.0
    assert limiter.check("login:1.2.3.4") == (True, 0)
    assert limiter.check("login:1.2.3.4") == (True, 0)


def test_limiter_bounds_memory_and_cleans_expired_entries():
    now = 0.0
    limiter = SlidingWindowRateLimiter(
        max_requests=2,
        window_seconds=30,
        max_keys=3,
        clock=lambda: now,
    )

    assert limiter.check("ip-1") == (True, 0)
    assert limiter.check("ip-2") == (True, 0)
    assert limiter.check("ip-3") == (True, 0)
    assert len(limiter._buckets) == 3

    # Adding a 4th distinct key evicts oldest to respect max_keys
    assert limiter.check("ip-4") == (True, 0)
    assert len(limiter._buckets) == 3
    assert "ip-1" not in limiter._buckets

    # Advance past window so sweep removes expired entries
    now = 60.0
    assert limiter.check("ip-5") == (True, 0)
    assert list(limiter._buckets.keys()) == ["ip-5"]


def test_resolve_client_ip_respects_trusted_proxy_count():
    req = _make_request("127.0.0.1", "203.0.113.10, 198.51.100.2")
    assert resolve_client_ip(req, trusted_proxy_count=0) == "127.0.0.1"
    assert resolve_client_ip(req, trusted_proxy_count=1) == "198.51.100.2"
    assert resolve_client_ip(req, trusted_proxy_count=2) == "203.0.113.10"
    # Not enough hops -> safe fallback to direct client host
    assert resolve_client_ip(req, trusted_proxy_count=3) == "127.0.0.1"
    assert resolve_client_ip(_make_request("127.0.0.1"), trusted_proxy_count=1) == "127.0.0.1"


def test_login_rate_limit_returns_429_with_retry_after_and_ignores_spoofed_xff():
    client, _app = _make_client(auth_login_rate_limit=2, trusted_proxy_count=0)
    payload = {"email": "nobody@example.com", "password": "WrongPassword1!"}

    r1 = client.post("/api/v1/auth/login", json=payload, headers={"X-Forwarded-For": "1.1.1.1"})
    r2 = client.post("/api/v1/auth/login", json=payload, headers={"X-Forwarded-For": "2.2.2.2"})
    r3 = client.post("/api/v1/auth/login", json=payload, headers={"X-Forwarded-For": "3.3.3.3"})

    assert r1.status_code == 401
    assert r2.status_code == 401
    assert r3.status_code == 429
    assert r3.json()["error"]["code"] == "too_many_requests"
    assert int(r3.headers["retry-after"]) >= 1


def test_login_and_signup_have_separate_rate_limit_buckets():
    client, _app = _make_client(auth_login_rate_limit=1, auth_signup_rate_limit=1)
    login_payload = {"email": "nobody@example.com", "password": "WrongPassword1!"}
    bad_signup_payload = {"email": "invalid", "password": "short", "full_name": "X"}

    # Exhaust login bucket
    assert client.post("/api/v1/auth/login", json=login_payload).status_code == 401
    assert client.post("/api/v1/auth/login", json=login_payload).status_code == 429

    # Signup bucket is still untouched and allows 1 request before hitting 429
    s1 = client.post("/api/v1/auth/signup", json=bad_signup_payload)
    assert s1.status_code == 422
    s2 = client.post("/api/v1/auth/signup", json=bad_signup_payload)
    assert s2.status_code == 429
    assert s2.json()["error"]["code"] == "too_many_requests"
    assert int(s2.headers["retry-after"]) >= 1


def test_route_window_reset_restores_access():
    now = 500.0
    client, app = _make_client()
    app.state.login_rate_limiter = SlidingWindowRateLimiter(
        max_requests=1,
        window_seconds=30,
        max_keys=10,
        clock=lambda: now,
    )
    payload = {"email": "nobody@example.com", "password": "WrongPassword1!"}

    assert client.post("/api/v1/auth/login", json=payload).status_code == 401
    blocked = client.post("/api/v1/auth/login", json=payload)
    assert blocked.status_code == 429
    assert int(blocked.headers["retry-after"]) == 30

    now = 531.0
    after_reset = client.post("/api/v1/auth/login", json=payload)
    assert after_reset.status_code == 401


@pytest.mark.parametrize(
    "env_key,bad_val",
    [
        ("AUTH_LOGIN_RATE_LIMIT", "0"),
        ("AUTH_SIGNUP_RATE_LIMIT", "0"),
        ("AUTH_REFRESH_RATE_LIMIT", "0"),
        ("AUTH_RATE_LIMIT_WINDOW_SECONDS", "0"),
        ("AUTH_RATE_LIMIT_MAX_KEYS", "0"),
        ("TRUSTED_PROXY_COUNT", "-1"),
    ],
)
def test_rate_limit_config_validation(monkeypatch: pytest.MonkeyPatch, env_key: str, bad_val: str):
    monkeypatch.setenv("TEST_DB_NAME", "voltnexus_test_db")
    monkeypatch.setenv(env_key, bad_val)
    with pytest.raises(RuntimeError, match=env_key):
        get_settings(load_env=False)
