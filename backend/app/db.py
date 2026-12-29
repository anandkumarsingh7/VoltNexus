"""Open a connection to the configured PostgreSQL database.

In test mode (APP_ENV=test or when running under pytest), connections must
target exactly the validated Settings.test_db_name ('*_test_db') and can
never target 'voltnexus_db'.
"""

from __future__ import annotations

import os

import psycopg

from app.config import (
    Settings,
    assert_matches_test_db,
    assert_safe_test_db_name,
    get_settings,
)


def _is_test_mode(settings: Settings) -> bool:
    env_app_env = os.getenv("APP_ENV", "").strip().lower()
    return (
        settings.app_env == "test"
        or env_app_env == "test"
        or bool(os.getenv("PYTEST_CURRENT_TEST"))
    )


def connect(settings: Settings | None = None):
    current_settings = settings if settings is not None else get_settings()
    if _is_test_mode(current_settings):
        expected_test_db = assert_safe_test_db_name(current_settings.test_db_name)
        kwargs = current_settings.connection_kwargs()
        kwargs["dbname"] = assert_matches_test_db(str(kwargs["dbname"]), expected_test_db)
        return psycopg.connect(**kwargs)

    kwargs = current_settings.connection_kwargs()
    return psycopg.connect(**kwargs)
