"""Unit tests for Milestone 1 config validation, safety guards, errors, CORS, and logging."""

from __future__ import annotations

import logging
import os
import sys
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import config, db
from app.config import Settings, assert_safe_test_db_name, get_settings
from app.core.errors import AppError
from app.core.logging import SensitiveDataFilter, redact_sensitive_text
from app.main import create_app, health


def _make_settings(**overrides) -> Settings:
    base = {
        "db_host": "localhost",
        "db_port": 5432,
        "db_name": "voltnexus_db",
        "db_user": "example_user",
        "db_password": "example_password",
        "app_env": "test",
        "test_db_name": "voltnexus_test_db",
    }
    base.update(overrides)
    return Settings(**base)


def _clear_known_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for key in (
        "APP_ENV",
        "DB_HOST",
        "DB_PORT",
        "DB_NAME",
        "DB_USER",
        "DB_PASSWORD",
        "TEST_DB_NAME",
        "JWT_SECRET_KEY",
        "JWT_ALGORITHM",
        "ACCESS_TOKEN_TTL_MINUTES",
        "REFRESH_TOKEN_TTL_DAYS",
        "COOKIE_SECURE",
        "CORS_ORIGINS",
        "MAX_UPLOAD_MB",
        "MAX_UPLOAD_ROWS",
    ):
        monkeypatch.delenv(key, raising=False)


def test_whitespace_credentials_are_rejected():
    settings = _make_settings(db_user="   ", db_password="\t")
    assert settings.credentials_configured is False
    with pytest.raises(RuntimeError, match="DB_USER.*DB_PASSWORD"):
        settings.connection_kwargs()


def test_missing_host_and_name_are_rejected():
    settings = _make_settings(db_host=" ", db_name="")
    with pytest.raises(RuntimeError, match="DB_HOST.*DB_NAME"):
        settings.connection_kwargs()


@pytest.mark.parametrize("bad_port", ["abc", "0", "-1", "65536"])
def test_invalid_db_port_is_rejected(monkeypatch: pytest.MonkeyPatch, bad_port: str):
    _clear_known_env(monkeypatch)
    monkeypatch.setenv("DB_PORT", bad_port)
    with pytest.raises(RuntimeError, match="DB_PORT"):
        get_settings(load_env=False)


@pytest.mark.parametrize("bad_port", [0, -5, 65536])
def test_settings_connection_kwargs_rejects_out_of_range_port(bad_port: int):
    settings = _make_settings(db_port=bad_port)
    with pytest.raises(RuntimeError, match="DB_PORT"):
        settings.connection_kwargs()


@pytest.mark.parametrize(
    "unsafe_name",
    [
        "",
        "   ",
        "voltnexus_db",
        "VOLTNEXUS_DB",
        "postgres",
        "template1",
        "voltnexus_db_backup",
        "my_test_db; DROP DATABASE voltnexus_db",
        "123_test_db",
    ],
)
def test_unsafe_test_db_names_are_rejected(unsafe_name: str):
    with pytest.raises(RuntimeError):
        assert_safe_test_db_name(unsafe_name)


@pytest.mark.parametrize("safe_name", ["voltnexus_test_db", "  voltnexus_test_db  ", "ci_test_db"])
def test_safe_test_db_names_are_accepted(safe_name: str):
    assert assert_safe_test_db_name(safe_name) == safe_name.strip()


def test_get_settings_rejects_voltnexus_db_as_test_db(monkeypatch: pytest.MonkeyPatch):
    _clear_known_env(monkeypatch)
    monkeypatch.setenv("TEST_DB_NAME", "voltnexus_db")
    with pytest.raises(RuntimeError, match="voltnexus_db"):
        get_settings(load_env=False)


def test_test_connection_kwargs_never_targets_dev_db():
    settings = _make_settings(db_name="voltnexus_db", test_db_name="voltnexus_test_db")
    kwargs = settings.test_connection_kwargs()
    assert kwargs["dbname"] == "voltnexus_test_db"
    assert kwargs["dbname"] != "voltnexus_db"


def test_cors_origins_parsing_and_wildcard_rejection(monkeypatch: pytest.MonkeyPatch):
    _clear_known_env(monkeypatch)
    monkeypatch.setenv("CORS_ORIGINS", " http://127.0.0.1:5173/ , http://localhost:5173 ")
    settings = get_settings(load_env=False)
    assert settings.cors_origins == ("http://127.0.0.1:5173", "http://localhost:5173")

    monkeypatch.setenv("CORS_ORIGINS", "*")
    with pytest.raises(RuntimeError, match="CORS_ORIGINS"):
        get_settings(load_env=False)


def test_invalid_boolean_and_env_values(monkeypatch: pytest.MonkeyPatch):
    _clear_known_env(monkeypatch)
    monkeypatch.setenv("COOKIE_SECURE", "maybe")
    with pytest.raises(RuntimeError, match="COOKIE_SECURE"):
        get_settings(load_env=False)

    monkeypatch.setenv("COOKIE_SECURE", "false")
    monkeypatch.setenv("APP_ENV", "staging")
    with pytest.raises(RuntimeError, match="APP_ENV"):
        get_settings(load_env=False)

    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setenv("JWT_ALGORITHM", "none")
    with pytest.raises(RuntimeError, match="JWT_ALGORITHM"):
        get_settings(load_env=False)


def test_production_fail_fast_validation():
    strong_secret = "a" * 40

    # Missing/placeholder secret
    with pytest.raises(RuntimeError, match="JWT_SECRET_KEY"):
        _make_settings(
            app_env="production",
            jwt_secret_key="replace_with_at_least_32_random_bytes",
            cookie_secure=True,
            cors_origins=("https://app.example.com",),
        ).validate_runtime()

    # Insecure cookie
    with pytest.raises(RuntimeError, match="COOKIE_SECURE"):
        _make_settings(
            app_env="production",
            jwt_secret_key=strong_secret,
            cookie_secure=False,
            cors_origins=("https://app.example.com",),
        ).validate_runtime()

    # Non-HTTPS origin
    with pytest.raises(RuntimeError, match="https://"):
        _make_settings(
            app_env="production",
            jwt_secret_key=strong_secret,
            cookie_secure=True,
            cors_origins=("http://app.example.com",),
        ).validate_runtime()

    # Valid production settings pass
    prod_base = dict(
        app_env="production",
        jwt_secret_key=strong_secret,
        otp_secret_key="o" * 40,
        cookie_secure=True,
        cors_origins=("https://app.example.com",),
        email_provider="smtp",
        smtp_host="smtp-relay.example.com",
        smtp_username="example_smtp_user",
        smtp_password="example_smtp_password",
        smtp_from_email="noreply@example.com",
    )
    _make_settings(**prod_base).validate_runtime()

    # Production requires non-placeholder OTP_SECRET_KEY
    with pytest.raises(RuntimeError, match="OTP_SECRET_KEY"):
        _make_settings(**{**prod_base, "otp_secret_key": "replace_with_short"}).validate_runtime()

    # Production requires EMAIL_PROVIDER=smtp and real SMTP fields
    with pytest.raises(RuntimeError, match="EMAIL_PROVIDER"):
        _make_settings(**{**prod_base, "email_provider": "disabled"}).validate_runtime()
    with pytest.raises(RuntimeError, match="SMTP_PASSWORD"):
        _make_settings(**{**prod_base, "smtp_password": "replace_with_smtp_password"}).validate_runtime()


def test_production_disables_openapi_docs():
    app = create_app(
        _make_settings(
            app_env="production",
            jwt_secret_key="b" * 40,
            otp_secret_key="o" * 40,
            cookie_secure=True,
            cors_origins=("https://app.example.com",),
            email_provider="smtp",
            smtp_host="smtp-relay.example.com",
            smtp_username="example_smtp_user",
            smtp_password="example_smtp_password",
            smtp_from_email="noreply@example.com",
        )
    )
    client = TestClient(app)
    assert client.get("/docs").status_code == 404
    assert client.get("/openapi.json").status_code == 404


def test_unified_error_envelope_for_http_app_validation_and_unexpected():
    app = create_app(_make_settings())

    class Payload(BaseModel):
        capacity_ah: float

    @app.get("/_test/app-error")
    def raise_app_error():
        raise AppError(code="custom_fail", message="Custom failure.", status_code=409, details={"row": 3})

    @app.post("/_test/validate")
    def validate_body(payload: Payload):
        return payload.model_dump()

    @app.get("/_test/boom")
    def raise_boom():
        raise RuntimeError("sensitive internal trace detail")

    client = TestClient(app, raise_server_exceptions=False)

    # 404 HTTP exception
    r404 = client.get("/does-not-exist")
    assert r404.status_code == 404
    assert r404.json() == {
        "error": {"code": "not_found", "message": "Not Found", "details": []}
    }

    # AppError
    r_app = client.get("/_test/app-error")
    assert r_app.status_code == 409
    assert r_app.json() == {
        "error": {"code": "custom_fail", "message": "Custom failure.", "details": {"row": 3}}
    }

    # RequestValidationError (422) does not leak raw input field
    r422 = client.post("/_test/validate", json={"capacity_ah": "not-a-number"})
    assert r422.status_code == 422
    body422 = r422.json()
    assert body422["error"]["code"] == "validation_error"
    assert len(body422["error"]["details"]) == 1
    assert "input" not in body422["error"]["details"][0]

    # Unhandled exception (500) hides internal message
    r500 = client.get("/_test/boom")
    assert r500.status_code == 500
    assert r500.json() == {
        "error": {
            "code": "internal_error",
            "message": "An unexpected error occurred.",
            "details": [],
        }
    }
    assert "sensitive internal trace detail" not in r500.text


def test_cors_allows_configured_origin_and_blocks_unknown_origin():
    app = create_app(_make_settings(cors_origins=("http://127.0.0.1:5173",)))
    client = TestClient(app)

    allowed = client.options(
        "/health",
        headers={
            "Origin": "http://127.0.0.1:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "X-VoltNexus-CSRF, Authorization",
        },
    )
    assert allowed.status_code == 200
    assert allowed.headers.get("access-control-allow-origin") == "http://127.0.0.1:5173"
    assert allowed.headers.get("access-control-allow-credentials") == "true"

    blocked = client.options(
        "/health",
        headers={
            "Origin": "https://evil.example.com",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert blocked.headers.get("access-control-allow-origin") is None


def test_logging_redacts_sensitive_values():
    sample = (
        "Authorization: Bearer eyJhbGciOiJIUzI1NiJ9.payload.sig "
        "password='supersecret' token=abc123 safe=value"
    )
    redacted = redact_sensitive_text(sample)
    assert "eyJhbGciOiJIUzI1NiJ9" not in redacted
    assert "supersecret" not in redacted
    assert "abc123" not in redacted
    assert "safe=value" in redacted

    record = logging.LogRecord(
        name="voltnexus.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="login attempt password=%s",
        args=("topsecret123",),
        exc_info=None,
    )
    flt = SensitiveDataFilter()
    assert flt.filter(record) is True
    assert "topsecret123" not in record.getMessage()
    assert "[REDACTED]" in record.getMessage()


def test_connection_kwargs_rejects_dev_db_in_test_mode():
    settings = _make_settings(app_env="test", db_name="voltnexus_db")
    with pytest.raises(RuntimeError, match="voltnexus_db"):
        settings.connection_kwargs()

    dev_settings = _make_settings(app_env="development", db_name="voltnexus_db")
    assert dev_settings.connection_kwargs()["dbname"] == "voltnexus_db"

    safe_test_settings = _make_settings(app_env="test", db_name="voltnexus_test_db")
    assert safe_test_settings.connection_kwargs()["dbname"] == "voltnexus_test_db"


@pytest.mark.parametrize(
    "app_env,db_name",
    [
        ("test", "voltnexus_db"),
        ("development", "voltnexus_db"),
        ("production", "voltnexus_db"),
        ("test", "postgres"),
        ("development", "voltnexus_db_backup"),
    ],
)
def test_db_connect_blocks_non_test_db_under_pytest_and_test_mode(app_env: str, db_name: str):
    settings = _make_settings(app_env=app_env, db_name=db_name)
    with patch.object(db.psycopg, "connect") as mock_connect:
        with pytest.raises(RuntimeError):
            db.connect(settings)
        mock_connect.assert_not_called()


def test_db_connect_blocks_dev_db_when_app_env_test_even_without_pytest_marker(
    monkeypatch: pytest.MonkeyPatch,
):
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    monkeypatch.setenv("APP_ENV", "test")
    settings = _make_settings(app_env="development", db_name="voltnexus_db")
    with patch.object(db.psycopg, "connect") as mock_connect:
        with pytest.raises(RuntimeError, match="voltnexus_db"):
            db.connect(settings)
        mock_connect.assert_not_called()


def test_db_connect_default_settings_blocks_voltnexus_db_under_pytest(
    monkeypatch: pytest.MonkeyPatch,
):
    _clear_known_env(monkeypatch)
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setenv("DB_HOST", "localhost")
    monkeypatch.setenv("DB_PORT", "5432")
    monkeypatch.setenv("DB_NAME", "voltnexus_db")
    monkeypatch.setenv("DB_USER", "example_user")
    monkeypatch.setenv("DB_PASSWORD", "example_password")
    with (
        patch.object(config, "_env_loaded", True),
        patch.object(db.psycopg, "connect") as mock_connect,
    ):
        with pytest.raises(RuntimeError, match="voltnexus_db"):
            db.connect()
        mock_connect.assert_not_called()


def test_db_connect_allows_validated_test_db():
    settings = _make_settings(app_env="test", db_name="voltnexus_test_db")
    with patch.object(db.psycopg, "connect", return_value="fake-conn") as mock_connect:
        conn = db.connect(settings)
        assert conn == "fake-conn"
        mock_connect.assert_called_once_with(
            host="localhost",
            port=5432,
            dbname="voltnexus_test_db",
            user="example_user",
            password="example_password",
        )


@pytest.mark.parametrize(
    "app_env,db_name,test_db_name",
    [
        ("test", "other_test_db", "voltnexus_test_db"),
        ("development", "other_test_db", "voltnexus_test_db"),
        ("test", "voltnexus_test_db", "ci_test_db"),
        ("test", "VoltNexus_Test_DB", "voltnexus_test_db"),
        ("test", "voltnexus_test_db", "voltnexus_db"),
        ("development", "voltnexus_test_db", "voltnexus_db"),
        ("test", "voltnexus_db", "voltnexus_test_db"),
        ("test", "voltnexus_db", "voltnexus_db"),
    ],
)
def test_db_connect_rejects_mismatched_or_unsafe_test_db_names(
    app_env: str,
    db_name: str,
    test_db_name: str,
):
    settings = _make_settings(app_env=app_env, db_name=db_name, test_db_name=test_db_name)
    with patch.object(db.psycopg, "connect") as mock_connect:
        with pytest.raises(RuntimeError):
            db.connect(settings)
        mock_connect.assert_not_called()


@pytest.mark.parametrize(
    "db_name,test_db_name",
    [
        ("other_test_db", "voltnexus_test_db"),
        ("voltnexus_test_db", "ci_test_db"),
        ("voltnexus_test_db", "voltnexus_db"),
        ("voltnexus_db", "voltnexus_test_db"),
    ],
)
def test_connection_kwargs_rejects_mismatched_test_db_in_test_mode(
    db_name: str,
    test_db_name: str,
):
    settings = _make_settings(app_env="test", db_name=db_name, test_db_name=test_db_name)
    with pytest.raises(RuntimeError):
        settings.connection_kwargs()


def test_db_connect_uses_exact_custom_test_db_name_when_matching():
    settings = _make_settings(
        app_env="test",
        db_name="ci_test_db",
        test_db_name="ci_test_db",
    )
    with patch.object(db.psycopg, "connect", return_value="fake-conn") as mock_connect:
        conn = db.connect(settings)
        assert conn == "fake-conn"
        assert mock_connect.call_args.kwargs["dbname"] == "ci_test_db"


def test_db_connect_rejects_mismatched_env_db_and_test_db_under_pytest(
    monkeypatch: pytest.MonkeyPatch,
):
    _clear_known_env(monkeypatch)
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("DB_HOST", "localhost")
    monkeypatch.setenv("DB_PORT", "5432")
    monkeypatch.setenv("DB_NAME", "other_test_db")
    monkeypatch.setenv("TEST_DB_NAME", "voltnexus_test_db")
    monkeypatch.setenv("DB_USER", "example_user")
    monkeypatch.setenv("DB_PASSWORD", "example_password")
    with (
        patch.object(config, "_env_loaded", True),
        patch.object(db.psycopg, "connect") as mock_connect,
    ):
        with pytest.raises(RuntimeError, match="must match configured TEST_DB_NAME"):
            db.connect()
        mock_connect.assert_not_called()


def test_production_health_endpoint_hides_database_details():
    prod_settings = _make_settings(
        app_env="production",
        db_host="internal-pg.secret.local",
        db_port=5439,
        db_name="voltnexus_prod_secret_db",
        db_user="secret_prod_user",
        db_password="secret_prod_password",
        jwt_secret_key="p" * 40,
        otp_secret_key="o" * 40,
        cookie_secure=True,
        cors_origins=("https://app.example.com",),
        email_provider="smtp",
        smtp_host="smtp-relay.example.com",
        smtp_username="example_smtp_user",
        smtp_password="example_smtp_password",
        smtp_from_email="noreply@example.com",
    )
    client = TestClient(create_app(prod_settings))
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "voltnexus-api",
        "phase": 0,
    }
    raw = response.text
    for forbidden in (
        "database",
        "internal-pg.secret.local",
        "5439",
        "voltnexus_prod_secret_db",
        "secret_prod_user",
        "secret_prod_password",
        "credentials_configured",
    ):
        assert forbidden not in raw


def test_production_health_helper_hides_database_details():
    isolated_prod_env = {
        "APP_ENV": "production",
        "DB_HOST": "internal-pg.secret.local",
        "DB_PORT": "5439",
        "DB_NAME": "voltnexus_prod_secret_db",
        "DB_USER": "secret_prod_user",
        "DB_PASSWORD": "secret_prod_password",
        "JWT_SECRET_KEY": "q" * 40,
        "COOKIE_SECURE": "true",
        "CORS_ORIGINS": "https://app.example.com",
        "TEST_DB_NAME": "voltnexus_test_db",
    }
    with (
        patch.object(config, "_env_loaded", True),
        patch.dict(os.environ, isolated_prod_env, clear=True),
    ):
        body = health()

    assert body == {
        "status": "ok",
        "service": "voltnexus-api",
        "phase": 0,
    }
    assert "database" not in body


@pytest.mark.parametrize("env_name", ["development", "test"])
def test_non_production_health_preserves_phase0_database_metadata(env_name: str):
    settings = _make_settings(
        app_env=env_name,
        db_host="localhost",
        db_port=5432,
        db_name="voltnexus_db" if env_name == "development" else "voltnexus_test_db",
        db_user="example_user",
        db_password="example_password",
    )
    client = TestClient(create_app(settings))
    response = client.get("/health")
    body = response.json()

    assert response.status_code == 200
    assert body["phase"] == 0
    assert body["database"] == {
        "name": settings.db_name,
        "host": "localhost",
        "port": 5432,
        "credentials_configured": True,
    }
    assert "password" not in body["database"]
