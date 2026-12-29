"""Load and validate VoltNexus settings from environment variables.

Copy backend/.env.example to backend/.env and fill in values there.
Secrets stay in that file and are never written in source code.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ENV_PATH = Path(__file__).resolve().parent.parent / ".env"

ALLOWED_APP_ENVS = frozenset({"development", "test", "production"})
ALLOWED_JWT_ALGORITHMS = frozenset({"HS256"})
ALLOWED_EMAIL_PROVIDERS = frozenset({"disabled", "smtp"})
ALLOWED_SMTP_SECURITY = frozenset({"starttls", "ssl"})
DEFAULT_CORS_ORIGINS = ("http://127.0.0.1:5173", "http://localhost:5173")
TEST_DB_NAME_PATTERN = re.compile(r"^[A-Za-z][A-Za-z0-9_]*_test_db$")
DEV_DB_NAME = "voltnexus_db"
PLACEHOLDER_PREFIX = "replace_with_"
MIN_JWT_SECRET_LENGTH = 32
MIN_OTP_SECRET_LENGTH = 32

_env_loaded = False


def load_env_file(force: bool = False) -> None:
    """Load backend/.env once without overriding existing environment variables."""
    global _env_loaded
    if _env_loaded and not force:
        return
    if ENV_PATH.exists():
        load_dotenv(ENV_PATH, override=False)
    _env_loaded = True


def _parse_int(name: str, raw: str, *, minimum: int | None = None, maximum: int | None = None) -> int:
    value_str = raw.strip()
    try:
        value = int(value_str)
    except ValueError as exc:
        raise RuntimeError(f"{name} must be an integer.") from exc
    if minimum is not None and value < minimum:
        raise RuntimeError(f"{name} must be >= {minimum}.")
    if maximum is not None and value > maximum:
        raise RuntimeError(f"{name} must be <= {maximum}.")
    return value


def _parse_bool(name: str, raw: str) -> bool:
    normalized = raw.strip().lower()
    if normalized in {"1", "true", "yes", "on"}:
        return True
    if normalized in {"0", "false", "no", "off"}:
        return False
    raise RuntimeError(f"{name} must be a boolean (true or false).")


def _parse_cors_origins(raw: str) -> tuple[str, ...]:
    origins = tuple(item.strip().rstrip("/") for item in raw.split(",") if item.strip())
    if "*" in origins:
        raise RuntimeError("CORS_ORIGINS must not contain '*' when credentials are enabled.")
    return origins


def assert_safe_test_db_name(db_name: str) -> str:
    """Strictly guard automated tests from ever targeting voltnexus_db or unsafe names."""
    normalized = db_name.strip()
    if not normalized:
        raise RuntimeError("TEST_DB_NAME must not be empty.")
    if normalized.lower() == DEV_DB_NAME:
        raise RuntimeError(
            f"Refusing to run automated tests against development database '{DEV_DB_NAME}'."
        )
    if not TEST_DB_NAME_PATTERN.fullmatch(normalized):
        raise RuntimeError(
            "TEST_DB_NAME must be a valid identifier ending with '_test_db' "
            "(for example, 'voltnexus_test_db')."
        )
    return normalized


def assert_matches_test_db(db_name: str, test_db_name: str) -> str:
    """Ensure db_name and test_db_name are both safe and match exactly."""
    expected_test_db = assert_safe_test_db_name(test_db_name)
    actual_db = assert_safe_test_db_name(db_name)
    if actual_db != expected_test_db:
        raise RuntimeError(
            f"Refusing test-mode connection to '{actual_db}': "
            f"must match configured TEST_DB_NAME '{expected_test_db}'."
        )
    return expected_test_db


@dataclass(frozen=True)
class Settings:
    db_host: str
    db_port: int
    db_name: str
    db_user: str
    db_password: str
    app_env: str = "development"
    test_db_name: str = "voltnexus_test_db"
    jwt_secret_key: str = ""
    jwt_algorithm: str = "HS256"
    access_token_ttl_minutes: int = 15
    refresh_token_ttl_days: int = 7
    cookie_secure: bool = False
    cors_origins: tuple[str, ...] = DEFAULT_CORS_ORIGINS
    max_upload_mb: int = 10
    max_upload_rows: int = 100000
    db_pool_min_size: int = 1
    db_pool_max_size: int = 10
    db_pool_timeout_seconds: int = 5
    db_connect_timeout_seconds: int = 5
    auth_login_rate_limit: int = 10
    auth_signup_rate_limit: int = 5
    auth_rate_limit_window_seconds: int = 900
    auth_rate_limit_max_keys: int = 10000
    trusted_proxy_count: int = 0
    auth_otp_rate_limit: int = 10
    auth_resend_rate_limit: int = 5
    auth_forgot_password_rate_limit: int = 5
    auth_reset_password_rate_limit: int = 10
    auth_change_password_rate_limit: int = 5
    auth_refresh_rate_limit: int = 30
    otp_secret_key: str = ""
    otp_ttl_minutes: int = 10
    otp_max_attempts: int = 5
    otp_resend_cooldown_seconds: int = 60
    email_provider: str = "disabled"
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from_email: str = ""
    smtp_from_name: str = "VoltNexus"
    smtp_security: str = "starttls"
    smtp_timeout_seconds: int = 10

    @property
    def credentials_configured(self) -> bool:
        return bool(self.db_user.strip() and self.db_password.strip())

    def _build_connection_kwargs(self, *, dbname_override: str | None = None) -> dict[str, str | int]:
        """Build kwargs accepted by psycopg.connect after validating required fields."""
        if not 1 <= self.db_port <= 65535:
            raise RuntimeError("DB_PORT must be between 1 and 65535.")

        host = self.db_host.strip()
        dbname = (self.db_name if dbname_override is None else dbname_override).strip()
        user = self.db_user.strip()
        password = self.db_password.strip()

        missing = [
            name
            for name, value in (
                ("DB_HOST", host),
                ("DB_NAME", dbname),
                ("DB_USER", user),
                ("DB_PASSWORD", password),
            )
            if not value
        ]
        if missing:
            joined = ", ".join(missing)
            raise RuntimeError(
                "Database is not configured. Set "
                f"{joined} in backend/.env (see backend/.env.example)."
            )
        return {
            "host": host,
            "port": self.db_port,
            "dbname": dbname,
            "user": user,
            "password": password,
        }

    def connection_kwargs(self) -> dict[str, str | int]:
        """Values accepted by psycopg.connect. Requires exact TEST_DB_NAME when app_env is 'test'."""
        kwargs = self._build_connection_kwargs()
        if self.app_env == "test":
            kwargs["dbname"] = assert_matches_test_db(str(kwargs["dbname"]), self.test_db_name)
        return kwargs

    def test_connection_kwargs(self) -> dict[str, str | int]:
        """Connection kwargs restricted strictly to the validated test database."""
        safe_test_db = assert_safe_test_db_name(self.test_db_name)
        return self._build_connection_kwargs(dbname_override=safe_test_db)

    def validate_runtime(self) -> None:
        """Validate non-DB runtime settings; fail fast for unsafe production configs."""
        if self.app_env not in ALLOWED_APP_ENVS:
            allowed = ", ".join(sorted(ALLOWED_APP_ENVS))
            raise RuntimeError(f"APP_ENV must be one of: {allowed}.")
        if not 1 <= self.db_port <= 65535:
            raise RuntimeError("DB_PORT must be between 1 and 65535.")
        if self.jwt_algorithm not in ALLOWED_JWT_ALGORITHMS:
            allowed = ", ".join(sorted(ALLOWED_JWT_ALGORITHMS))
            raise RuntimeError(f"JWT_ALGORITHM must be one of: {allowed}.")
        if self.access_token_ttl_minutes < 1:
            raise RuntimeError("ACCESS_TOKEN_TTL_MINUTES must be >= 1.")
        if self.refresh_token_ttl_days < 1:
            raise RuntimeError("REFRESH_TOKEN_TTL_DAYS must be >= 1.")
        if self.max_upload_mb < 1:
            raise RuntimeError("MAX_UPLOAD_MB must be >= 1.")
        if self.max_upload_rows < 1:
            raise RuntimeError("MAX_UPLOAD_ROWS must be >= 1.")
        if self.db_pool_min_size < 1:
            raise RuntimeError("DB_POOL_MIN_SIZE must be >= 1.")
        if self.db_pool_max_size < self.db_pool_min_size:
            raise RuntimeError("DB_POOL_MAX_SIZE must be >= DB_POOL_MIN_SIZE.")
        if self.db_pool_timeout_seconds < 1:
            raise RuntimeError("DB_POOL_TIMEOUT_SECONDS must be >= 1.")
        if self.db_connect_timeout_seconds < 1:
            raise RuntimeError("DB_CONNECT_TIMEOUT_SECONDS must be >= 1.")
        if self.auth_login_rate_limit < 1:
            raise RuntimeError("AUTH_LOGIN_RATE_LIMIT must be >= 1.")
        if self.auth_signup_rate_limit < 1:
            raise RuntimeError("AUTH_SIGNUP_RATE_LIMIT must be >= 1.")
        if self.auth_rate_limit_window_seconds < 1:
            raise RuntimeError("AUTH_RATE_LIMIT_WINDOW_SECONDS must be >= 1.")
        if self.auth_rate_limit_max_keys < 1:
            raise RuntimeError("AUTH_RATE_LIMIT_MAX_KEYS must be >= 1.")
        if self.trusted_proxy_count < 0:
            raise RuntimeError("TRUSTED_PROXY_COUNT must be >= 0.")
        if self.auth_otp_rate_limit < 1:
            raise RuntimeError("AUTH_OTP_RATE_LIMIT must be >= 1.")
        if self.auth_resend_rate_limit < 1:
            raise RuntimeError("AUTH_RESEND_RATE_LIMIT must be >= 1.")
        if self.auth_forgot_password_rate_limit < 1:
            raise RuntimeError("AUTH_FORGOT_PASSWORD_RATE_LIMIT must be >= 1.")
        if self.auth_reset_password_rate_limit < 1:
            raise RuntimeError("AUTH_RESET_PASSWORD_RATE_LIMIT must be >= 1.")
        if self.auth_change_password_rate_limit < 1:
            raise RuntimeError("AUTH_CHANGE_PASSWORD_RATE_LIMIT must be >= 1.")
        if self.auth_refresh_rate_limit < 1:
            raise RuntimeError("AUTH_REFRESH_RATE_LIMIT must be >= 1.")
        if self.otp_ttl_minutes < 1:
            raise RuntimeError("OTP_TTL_MINUTES must be >= 1.")
        if self.otp_max_attempts < 1:
            raise RuntimeError("OTP_MAX_ATTEMPTS must be >= 1.")
        if self.otp_resend_cooldown_seconds < 1:
            raise RuntimeError("OTP_RESEND_COOLDOWN_SECONDS must be >= 1.")
        if self.email_provider not in ALLOWED_EMAIL_PROVIDERS:
            allowed = ", ".join(sorted(ALLOWED_EMAIL_PROVIDERS))
            raise RuntimeError(f"EMAIL_PROVIDER must be one of: {allowed}.")
        if self.smtp_security not in ALLOWED_SMTP_SECURITY:
            allowed = ", ".join(sorted(ALLOWED_SMTP_SECURITY))
            raise RuntimeError(f"SMTP_SECURITY must be one of: {allowed}.")
        if not 1 <= self.smtp_port <= 65535:
            raise RuntimeError("SMTP_PORT must be between 1 and 65535.")
        if self.smtp_timeout_seconds < 1:
            raise RuntimeError("SMTP_TIMEOUT_SECONDS must be >= 1.")
        if "*" in self.cors_origins:
            raise RuntimeError("CORS_ORIGINS must not contain '*' when credentials are enabled.")
        assert_safe_test_db_name(self.test_db_name)

        if self.app_env == "production":
            secret = self.jwt_secret_key.strip()
            if not secret or len(secret) < MIN_JWT_SECRET_LENGTH or secret.lower().startswith(PLACEHOLDER_PREFIX):
                raise RuntimeError(
                    f"Production requires JWT_SECRET_KEY of at least {MIN_JWT_SECRET_LENGTH} "
                    "non-placeholder characters."
                )
            if not self.cookie_secure:
                raise RuntimeError("Production requires COOKIE_SECURE=true.")
            if not self.cors_origins:
                raise RuntimeError("Production requires at least one HTTPS origin in CORS_ORIGINS.")
            if any(not origin.lower().startswith("https://") for origin in self.cors_origins):
                raise RuntimeError("Production requires all CORS_ORIGINS entries to use https://.")
            otp_secret = self.otp_secret_key.strip()
            if (
                not otp_secret
                or len(otp_secret) < MIN_OTP_SECRET_LENGTH
                or otp_secret.lower().startswith(PLACEHOLDER_PREFIX)
            ):
                raise RuntimeError(
                    f"Production requires OTP_SECRET_KEY of at least {MIN_OTP_SECRET_LENGTH} "
                    "non-placeholder characters."
                )
            if self.email_provider != "smtp":
                raise RuntimeError("Production requires EMAIL_PROVIDER=smtp.")
            for field_name, field_val in (
                ("SMTP_HOST", self.smtp_host.strip()),
                ("SMTP_USERNAME", self.smtp_username.strip()),
                ("SMTP_PASSWORD", self.smtp_password.strip()),
                ("SMTP_FROM_EMAIL", self.smtp_from_email.strip()),
            ):
                if not field_val or field_val.lower().startswith(PLACEHOLDER_PREFIX):
                    raise RuntimeError(f"Production requires {field_name} to be configured.")


def get_settings(*, load_env: bool = True) -> Settings:
    if load_env:
        load_env_file()

    port = _parse_int("DB_PORT", os.getenv("DB_PORT", "5432"), minimum=1, maximum=65535)
    access_ttl = _parse_int(
        "ACCESS_TOKEN_TTL_MINUTES",
        os.getenv("ACCESS_TOKEN_TTL_MINUTES", "15"),
        minimum=1,
    )
    refresh_ttl = _parse_int(
        "REFRESH_TOKEN_TTL_DAYS",
        os.getenv("REFRESH_TOKEN_TTL_DAYS", "7"),
        minimum=1,
    )
    max_upload_mb = _parse_int("MAX_UPLOAD_MB", os.getenv("MAX_UPLOAD_MB", "10"), minimum=1)
    max_upload_rows = _parse_int(
        "MAX_UPLOAD_ROWS",
        os.getenv("MAX_UPLOAD_ROWS", "100000"),
        minimum=1,
    )
    pool_min_size = _parse_int(
        "DB_POOL_MIN_SIZE",
        os.getenv("DB_POOL_MIN_SIZE", "1"),
        minimum=1,
    )
    pool_max_size = _parse_int(
        "DB_POOL_MAX_SIZE",
        os.getenv("DB_POOL_MAX_SIZE", "10"),
        minimum=1,
    )
    if pool_max_size < pool_min_size:
        raise RuntimeError("DB_POOL_MAX_SIZE must be >= DB_POOL_MIN_SIZE.")
    pool_timeout_seconds = _parse_int(
        "DB_POOL_TIMEOUT_SECONDS",
        os.getenv("DB_POOL_TIMEOUT_SECONDS", "5"),
        minimum=1,
    )
    connect_timeout_seconds = _parse_int(
        "DB_CONNECT_TIMEOUT_SECONDS",
        os.getenv("DB_CONNECT_TIMEOUT_SECONDS", "5"),
        minimum=1,
    )
    login_rate_limit = _parse_int(
        "AUTH_LOGIN_RATE_LIMIT",
        os.getenv("AUTH_LOGIN_RATE_LIMIT", "10"),
        minimum=1,
    )
    signup_rate_limit = _parse_int(
        "AUTH_SIGNUP_RATE_LIMIT",
        os.getenv("AUTH_SIGNUP_RATE_LIMIT", "5"),
        minimum=1,
    )
    rate_limit_window_seconds = _parse_int(
        "AUTH_RATE_LIMIT_WINDOW_SECONDS",
        os.getenv("AUTH_RATE_LIMIT_WINDOW_SECONDS", "900"),
        minimum=1,
    )
    rate_limit_max_keys = _parse_int(
        "AUTH_RATE_LIMIT_MAX_KEYS",
        os.getenv("AUTH_RATE_LIMIT_MAX_KEYS", "10000"),
        minimum=1,
    )
    trusted_proxy_count = _parse_int(
        "TRUSTED_PROXY_COUNT",
        os.getenv("TRUSTED_PROXY_COUNT", "0"),
        minimum=0,
    )
    otp_rate_limit = _parse_int(
        "AUTH_OTP_RATE_LIMIT",
        os.getenv("AUTH_OTP_RATE_LIMIT", "10"),
        minimum=1,
    )
    resend_rate_limit = _parse_int(
        "AUTH_RESEND_RATE_LIMIT",
        os.getenv("AUTH_RESEND_RATE_LIMIT", "5"),
        minimum=1,
    )
    forgot_password_rate_limit = _parse_int(
        "AUTH_FORGOT_PASSWORD_RATE_LIMIT",
        os.getenv("AUTH_FORGOT_PASSWORD_RATE_LIMIT", "5"),
        minimum=1,
    )
    reset_password_rate_limit = _parse_int(
        "AUTH_RESET_PASSWORD_RATE_LIMIT",
        os.getenv("AUTH_RESET_PASSWORD_RATE_LIMIT", "10"),
        minimum=1,
    )
    change_password_rate_limit = _parse_int(
        "AUTH_CHANGE_PASSWORD_RATE_LIMIT",
        os.getenv("AUTH_CHANGE_PASSWORD_RATE_LIMIT", "5"),
        minimum=1,
    )
    refresh_rate_limit = _parse_int(
        "AUTH_REFRESH_RATE_LIMIT",
        os.getenv("AUTH_REFRESH_RATE_LIMIT", "30"),
        minimum=1,
    )
    otp_ttl_minutes = _parse_int(
        "OTP_TTL_MINUTES",
        os.getenv("OTP_TTL_MINUTES", "10"),
        minimum=1,
    )
    otp_max_attempts = _parse_int(
        "OTP_MAX_ATTEMPTS",
        os.getenv("OTP_MAX_ATTEMPTS", "5"),
        minimum=1,
    )
    otp_resend_cooldown_seconds = _parse_int(
        "OTP_RESEND_COOLDOWN_SECONDS",
        os.getenv("OTP_RESEND_COOLDOWN_SECONDS", "60"),
        minimum=1,
    )
    email_provider = os.getenv("EMAIL_PROVIDER", "disabled").strip().lower()
    if email_provider not in ALLOWED_EMAIL_PROVIDERS:
        allowed = ", ".join(sorted(ALLOWED_EMAIL_PROVIDERS))
        raise RuntimeError(f"EMAIL_PROVIDER must be one of: {allowed}.")
    smtp_security = os.getenv("SMTP_SECURITY", "starttls").strip().lower()
    if smtp_security not in ALLOWED_SMTP_SECURITY:
        allowed = ", ".join(sorted(ALLOWED_SMTP_SECURITY))
        raise RuntimeError(f"SMTP_SECURITY must be one of: {allowed}.")
    smtp_port = _parse_int("SMTP_PORT", os.getenv("SMTP_PORT", "587"), minimum=1, maximum=65535)
    smtp_timeout_seconds = _parse_int(
        "SMTP_TIMEOUT_SECONDS",
        os.getenv("SMTP_TIMEOUT_SECONDS", "10"),
        minimum=1,
    )
    cookie_secure = _parse_bool("COOKIE_SECURE", os.getenv("COOKIE_SECURE", "false"))
    cors_raw = os.getenv("CORS_ORIGINS", ",".join(DEFAULT_CORS_ORIGINS))
    cors_origins = _parse_cors_origins(cors_raw)

    app_env = os.getenv("APP_ENV", "development").strip().lower()
    if app_env not in ALLOWED_APP_ENVS:
        allowed = ", ".join(sorted(ALLOWED_APP_ENVS))
        raise RuntimeError(f"APP_ENV must be one of: {allowed}.")

    jwt_algorithm = os.getenv("JWT_ALGORITHM", "HS256").strip().upper()
    if jwt_algorithm not in ALLOWED_JWT_ALGORITHMS:
        allowed = ", ".join(sorted(ALLOWED_JWT_ALGORITHMS))
        raise RuntimeError(f"JWT_ALGORITHM must be one of: {allowed}.")

    test_db_name = assert_safe_test_db_name(os.getenv("TEST_DB_NAME", "voltnexus_test_db"))

    return Settings(
        db_host=os.getenv("DB_HOST", "localhost").strip(),
        db_port=port,
        db_name=os.getenv("DB_NAME", DEV_DB_NAME).strip(),
        db_user=os.getenv("DB_USER", "").strip(),
        db_password=os.getenv("DB_PASSWORD", "").strip(),
        app_env=app_env,
        test_db_name=test_db_name,
        jwt_secret_key=os.getenv("JWT_SECRET_KEY", "").strip(),
        jwt_algorithm=jwt_algorithm,
        access_token_ttl_minutes=access_ttl,
        refresh_token_ttl_days=refresh_ttl,
        cookie_secure=cookie_secure,
        cors_origins=cors_origins,
        max_upload_mb=max_upload_mb,
        max_upload_rows=max_upload_rows,
        db_pool_min_size=pool_min_size,
        db_pool_max_size=pool_max_size,
        db_pool_timeout_seconds=pool_timeout_seconds,
        db_connect_timeout_seconds=connect_timeout_seconds,
        auth_login_rate_limit=login_rate_limit,
        auth_signup_rate_limit=signup_rate_limit,
        auth_rate_limit_window_seconds=rate_limit_window_seconds,
        auth_rate_limit_max_keys=rate_limit_max_keys,
        trusted_proxy_count=trusted_proxy_count,
        auth_otp_rate_limit=otp_rate_limit,
        auth_resend_rate_limit=resend_rate_limit,
        auth_forgot_password_rate_limit=forgot_password_rate_limit,
        auth_reset_password_rate_limit=reset_password_rate_limit,
        auth_change_password_rate_limit=change_password_rate_limit,
        auth_refresh_rate_limit=refresh_rate_limit,
        otp_secret_key=os.getenv("OTP_SECRET_KEY", "").strip(),
        otp_ttl_minutes=otp_ttl_minutes,
        otp_max_attempts=otp_max_attempts,
        otp_resend_cooldown_seconds=otp_resend_cooldown_seconds,
        email_provider=email_provider,
        smtp_host=os.getenv("SMTP_HOST", "").strip(),
        smtp_port=smtp_port,
        smtp_username=os.getenv("SMTP_USERNAME", "").strip(),
        smtp_password=os.getenv("SMTP_PASSWORD", "").strip(),
        smtp_from_email=os.getenv("SMTP_FROM_EMAIL", "").strip(),
        smtp_from_name=os.getenv("SMTP_FROM_NAME", "VoltNexus").strip() or "VoltNexus",
        smtp_security=smtp_security,
        smtp_timeout_seconds=smtp_timeout_seconds,
    )
