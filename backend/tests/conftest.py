"""Shared pytest fixtures strictly isolated to the validated TEST_DB_NAME database."""

from __future__ import annotations

import sys
from pathlib import Path

import psycopg
import pytest

BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.config import Settings, assert_matches_test_db, assert_safe_test_db_name, get_settings
from app.db import connect, verify_connected_database
from migrations.migrate import apply_migrations, build_test_settings


@pytest.fixture(scope="session")
def test_db_settings() -> Settings:
    settings = build_test_settings(get_settings())
    expected_db = assert_safe_test_db_name(settings.test_db_name)
    assert_matches_test_db(settings.db_name, expected_db)
    return settings


@pytest.fixture(scope="session")
def migrated_test_db(test_db_settings: Settings) -> Settings:
    expected_db = assert_safe_test_db_name(test_db_settings.test_db_name)
    conn = connect(test_db_settings)
    try:
        verify_connected_database(conn, expected_db, forbid_dev_db=True)
        apply_migrations(conn)
    finally:
        conn.close()
    return test_db_settings


@pytest.fixture
def test_db_conn(migrated_test_db: Settings):
    """Yield a connection wrapped in a rolled-back transaction (no leftover test rows)."""
    expected_db = assert_safe_test_db_name(migrated_test_db.test_db_name)
    conn: psycopg.Connection = connect(migrated_test_db)
    try:
        verify_connected_database(conn, expected_db, forbid_dev_db=True)
        yield conn
    finally:
        conn.rollback()
        conn.close()
