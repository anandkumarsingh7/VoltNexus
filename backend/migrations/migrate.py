"""Run numbered SQL migrations against PostgreSQL using raw psycopg 3.

Usage (from backend/):
    .\\.venv\\Scripts\\python.exe migrations\\migrate.py --test
    .\\.venv\\Scripts\\python.exe migrations\\migrate.py --test --status

In test mode (--test, APP_ENV=test, or under pytest), migrations strictly
target Settings.test_db_name and refuse voltnexus_db both before and after
connecting (via SELECT current_database()).
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import psycopg

BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.config import (
    Settings,
    assert_matches_test_db,
    assert_safe_test_db_name,
    get_settings,
)
from app.db import _is_test_mode, connect, verify_connected_database

MIGRATIONS_DIR = Path(__file__).resolve().parent
MIGRATION_FILENAME_PATTERN = re.compile(r"^[0-9]{3}_[a-z0-9_]+\.sql$")
MIGRATION_ADVISORY_LOCK_ID = 728394651

SCHEMA_MIGRATIONS_DDL = """
CREATE TABLE IF NOT EXISTS schema_migrations (
    version     VARCHAR(100) PRIMARY KEY,
    applied_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
"""


def discover_migrations(migrations_dir: Path = MIGRATIONS_DIR) -> list[tuple[str, Path]]:
    """Return sorted (version, path) pairs after validating every SQL filename."""
    sql_files = sorted(migrations_dir.glob("*.sql"))
    migrations: list[tuple[str, Path]] = []
    for path in sql_files:
        if not MIGRATION_FILENAME_PATTERN.fullmatch(path.name):
            raise RuntimeError(
                f"Invalid migration filename '{path.name}'. "
                "Expected format: NNN_lowercase_name.sql (e.g., 001_init_core.sql)."
            )
        migrations.append((path.stem, path))
    return migrations


def build_test_settings(base_settings: Settings) -> Settings:
    """Return Settings explicitly targeting the validated test database."""
    safe_test_db = assert_safe_test_db_name(base_settings.test_db_name)
    assert_matches_test_db(safe_test_db, safe_test_db)
    return Settings(
        db_host=base_settings.db_host,
        db_port=base_settings.db_port,
        db_name=safe_test_db,
        db_user=base_settings.db_user,
        db_password=base_settings.db_password,
        app_env="test",
        test_db_name=safe_test_db,
        jwt_secret_key=base_settings.jwt_secret_key,
        jwt_algorithm=base_settings.jwt_algorithm,
        access_token_ttl_minutes=base_settings.access_token_ttl_minutes,
        refresh_token_ttl_days=base_settings.refresh_token_ttl_days,
        cookie_secure=base_settings.cookie_secure,
        cors_origins=base_settings.cors_origins,
        max_upload_mb=base_settings.max_upload_mb,
        max_upload_rows=base_settings.max_upload_rows,
        db_pool_min_size=base_settings.db_pool_min_size,
        db_pool_max_size=base_settings.db_pool_max_size,
        db_pool_timeout_seconds=base_settings.db_pool_timeout_seconds,
        db_connect_timeout_seconds=base_settings.db_connect_timeout_seconds,
    )


def ensure_schema_migrations(conn: psycopg.Connection) -> None:
    with conn.transaction():
        with conn.cursor() as cur:
            cur.execute("SELECT pg_advisory_xact_lock(%s)", (MIGRATION_ADVISORY_LOCK_ID,))
            cur.execute(SCHEMA_MIGRATIONS_DDL)


def get_applied_versions(conn: psycopg.Connection) -> set[str]:
    with conn.cursor() as cur:
        cur.execute(
            "SELECT to_regclass('public.schema_migrations')"
        )
        if cur.fetchone()[0] is None:
            return set()
        cur.execute("SELECT version FROM schema_migrations ORDER BY version")
        return {str(row[0]) for row in cur.fetchall()}


def apply_migrations(
    conn: psycopg.Connection,
    migrations_dir: Path = MIGRATIONS_DIR,
) -> list[str]:
    """Bootstrap schema_migrations and apply pending SQL files transactionally."""
    migrations = discover_migrations(migrations_dir)
    ensure_schema_migrations(conn)

    applied_now: list[str] = []
    for version, sql_path in migrations:
        sql_text = sql_path.read_text(encoding="utf-8")
        with conn.transaction():
            with conn.cursor() as cur:
                cur.execute("SELECT pg_advisory_xact_lock(%s)", (MIGRATION_ADVISORY_LOCK_ID,))
                cur.execute(
                    "SELECT 1 FROM schema_migrations WHERE version = %s",
                    (version,),
                )
                if cur.fetchone() is not None:
                    continue
                cur.execute(sql_text)
                cur.execute(
                    "INSERT INTO schema_migrations (version) VALUES (%s)",
                    (version,),
                )
                applied_now.append(version)
    return applied_now


def _open_target_connection(settings: Settings, *, test_target: bool) -> tuple[psycopg.Connection, str]:
    if test_target or _is_test_mode(settings):
        target_settings = build_test_settings(settings) if test_target else settings
        expected_db = assert_safe_test_db_name(target_settings.test_db_name)
        assert_matches_test_db(target_settings.db_name, expected_db)
        conn = connect(target_settings)
        try:
            verify_connected_database(conn, expected_db, forbid_dev_db=True)
        except Exception:
            conn.close()
            raise
        return conn, expected_db

    expected_db = settings.db_name.strip()
    conn = connect(settings)
    try:
        verify_connected_database(conn, expected_db, forbid_dev_db=False)
    except Exception:
        conn.close()
        raise
    return conn, expected_db


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Apply VoltNexus numbered SQL migrations.")
    parser.add_argument(
        "--test",
        action="store_true",
        help="Target strictly the validated TEST_DB_NAME database.",
    )
    parser.add_argument(
        "--status",
        action="store_true",
        help="List applied and pending migrations without modifying the database.",
    )
    args = parser.parse_args(argv)

    settings = get_settings()
    migrations = discover_migrations()
    conn, target_db = _open_target_connection(settings, test_target=args.test)
    try:
        if args.status:
            applied = get_applied_versions(conn)
            pending = [version for version, _ in migrations if version not in applied]
            print(f"database: {target_db}")
            print(f"applied: {sorted(applied)}")
            print(f"pending: {pending}")
            return 0

        applied_now = apply_migrations(conn)
        print(f"database: {target_db}")
        print(f"newly_applied: {applied_now}")
        return 0
    finally:
        conn.close()


if __name__ == "__main__":
    raise SystemExit(main())
