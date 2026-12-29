"""Open and manage PostgreSQL connections and the psycopg_pool ConnectionPool.

In test mode (APP_ENV=test or when running under pytest), connections and pools
must target exactly the validated Settings.test_db_name ('*_test_db') and can
never target 'voltnexus_db'.
"""

from __future__ import annotations

import logging
import os
from collections.abc import Generator

import psycopg
from psycopg_pool import ConnectionPool, PoolTimeout

from app.config import (
    DEV_DB_NAME,
    Settings,
    assert_matches_test_db,
    assert_safe_test_db_name,
    get_settings,
)

logger = logging.getLogger("voltnexus.db")

_pool: ConnectionPool | None = None
_pool_timeout_seconds: float = 5.0


def _is_test_mode(settings: Settings) -> bool:
    env_app_env = os.getenv("APP_ENV", "").strip().lower()
    return (
        settings.app_env == "test"
        or env_app_env == "test"
        or bool(os.getenv("PYTEST_CURRENT_TEST"))
    )


def _validated_connection_kwargs(settings: Settings) -> dict[str, str | int]:
    """Validate and return psycopg connection kwargs; fail closed in test mode."""
    if _is_test_mode(settings):
        expected_test_db = assert_safe_test_db_name(settings.test_db_name)
        kwargs = settings.connection_kwargs()
        kwargs["dbname"] = assert_matches_test_db(str(kwargs["dbname"]), expected_test_db)
        return kwargs
    return settings.connection_kwargs()


def build_pool_conninfo_kwargs(settings: Settings) -> dict[str, str | int]:
    """Build pool connection kwargs with connect_timeout and test-mode guards."""
    if settings.db_connect_timeout_seconds < 1:
        raise RuntimeError("DB_CONNECT_TIMEOUT_SECONDS must be >= 1.")
    kwargs = _validated_connection_kwargs(settings)
    kwargs["connect_timeout"] = settings.db_connect_timeout_seconds
    return kwargs


def verify_connected_database(
    conn: psycopg.Connection,
    expected_db_name: str,
    *,
    forbid_dev_db: bool = True,
) -> str:
    """Confirm the live connection's current_database() matches expectations.

    Leaves an otherwise idle connection in the IDLE state so callers that
    subsequently open top-level transactions actually commit.
    """
    was_idle = conn.info.transaction_status == psycopg.pq.TransactionStatus.IDLE
    with conn.cursor() as cur:
        cur.execute("SELECT current_database()")
        row = cur.fetchone()
    if was_idle and not conn.autocommit:
        conn.rollback()
    actual_db = str(row[0]) if row else ""
    if forbid_dev_db and actual_db.lower() == DEV_DB_NAME:
        raise RuntimeError(
            f"Refusing to operate against development database '{DEV_DB_NAME}'."
        )
    if actual_db != expected_db_name:
        raise RuntimeError(
            f"Connected database '{actual_db}' does not match expected '{expected_db_name}'."
        )
    return actual_db


def connect(settings: Settings | None = None):
    current_settings = settings if settings is not None else get_settings()
    kwargs = _validated_connection_kwargs(current_settings)
    return psycopg.connect(**kwargs)


def create_pool(settings: Settings | None = None) -> ConnectionPool:
    """Create a closed ConnectionPool configured from validated settings."""
    current_settings = settings if settings is not None else get_settings()
    if current_settings.db_pool_min_size < 1:
        raise RuntimeError("DB_POOL_MIN_SIZE must be >= 1.")
    if current_settings.db_pool_max_size < current_settings.db_pool_min_size:
        raise RuntimeError("DB_POOL_MAX_SIZE must be >= DB_POOL_MIN_SIZE.")
    if current_settings.db_pool_timeout_seconds < 1:
        raise RuntimeError("DB_POOL_TIMEOUT_SECONDS must be >= 1.")

    conn_kwargs = build_pool_conninfo_kwargs(current_settings)
    return ConnectionPool(
        kwargs=conn_kwargs,
        min_size=current_settings.db_pool_min_size,
        max_size=current_settings.db_pool_max_size,
        timeout=float(current_settings.db_pool_timeout_seconds),
        open=False,
        check=ConnectionPool.check_connection,
    )


def init_pool(settings: Settings | None = None) -> ConnectionPool:
    """Initialize and open the module-level connection pool without blocking startup."""
    global _pool, _pool_timeout_seconds
    current_settings = settings if settings is not None else get_settings()
    pool = create_pool(current_settings)
    if _pool is not None:
        close_pool()
    pool.open(wait=False)
    _pool = pool
    _pool_timeout_seconds = float(current_settings.db_pool_timeout_seconds)
    return pool


def close_pool(timeout: float = 5.0) -> None:
    """Close and clear the module-level connection pool if initialized."""
    global _pool
    pool = _pool
    _pool = None
    if pool is not None:
        pool.close(timeout=timeout)


def get_pool() -> ConnectionPool:
    """Return the active module-level connection pool."""
    if _pool is None:
        raise RuntimeError("Database connection pool is not initialized.")
    return _pool


def get_db() -> Generator[psycopg.Connection, None, None]:
    """FastAPI dependency yielding a pooled PostgreSQL connection."""
    pool = get_pool()
    with pool.connection(timeout=_pool_timeout_seconds) as conn:
        yield conn


def check_readiness(
    pool: ConnectionPool | None = None,
    *,
    timeout: float | None = None,
) -> bool:
    """Run a lightweight SELECT 1 probe against the pool without leaking details."""
    try:
        active_pool = pool if pool is not None else get_pool()
        effective_timeout = _pool_timeout_seconds if timeout is None else timeout
        with active_pool.connection(timeout=effective_timeout) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
                row = cur.fetchone()
                return row == (1,)
    except (psycopg.Error, PoolTimeout, RuntimeError) as exc:
        logger.warning("Database readiness check failed (%s).", type(exc).__name__)
        return False
