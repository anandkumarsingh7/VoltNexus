"""Unit and live voltnexus_test_db tests for Milestone 2 pooling, migrations, and readiness."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from unittest.mock import MagicMock, patch

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg_pool import PoolTimeout

from app import db
from app.config import Settings, get_settings
from app.main import create_app
from migrations.migrate import (
    _open_target_connection,
    apply_migrations,
    discover_migrations,
)


def _make_settings(**overrides) -> Settings:
    base = {
        "db_host": "localhost",
        "db_port": 5432,
        "db_name": "voltnexus_test_db",
        "db_user": "example_user",
        "db_password": "example_password",
        "app_env": "test",
        "test_db_name": "voltnexus_test_db",
    }
    base.update(overrides)
    return Settings(**base)


# ---------------------------------------------------------------------------
# Unit tests (no live database connection required)
# ---------------------------------------------------------------------------


def test_pool_defaults_and_validation(monkeypatch: pytest.MonkeyPatch):
    for key in (
        "DB_POOL_MIN_SIZE",
        "DB_POOL_MAX_SIZE",
        "DB_POOL_TIMEOUT_SECONDS",
        "DB_CONNECT_TIMEOUT_SECONDS",
    ):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("TEST_DB_NAME", "voltnexus_test_db")

    settings = get_settings(load_env=False)
    assert settings.db_pool_min_size == 1
    assert settings.db_pool_max_size == 10
    assert settings.db_pool_timeout_seconds == 5
    assert settings.db_connect_timeout_seconds == 5

    monkeypatch.setenv("DB_POOL_MIN_SIZE", "8")
    monkeypatch.setenv("DB_POOL_MAX_SIZE", "4")
    with pytest.raises(RuntimeError, match="DB_POOL_MAX_SIZE"):
        get_settings(load_env=False)

    monkeypatch.setenv("DB_POOL_MIN_SIZE", "1")
    monkeypatch.setenv("DB_POOL_MAX_SIZE", "10")
    monkeypatch.setenv("DB_CONNECT_TIMEOUT_SECONDS", "0")
    with pytest.raises(RuntimeError, match="DB_CONNECT_TIMEOUT_SECONDS"):
        get_settings(load_env=False)


@pytest.mark.parametrize(
    "app_env,db_name,test_db_name",
    [
        ("test", "voltnexus_db", "voltnexus_test_db"),
        ("development", "voltnexus_db", "voltnexus_test_db"),
        ("test", "other_test_db", "voltnexus_test_db"),
        ("test", "voltnexus_test_db", "voltnexus_db"),
    ],
)
def test_create_pool_refuses_dev_or_mismatched_test_db(
    app_env: str,
    db_name: str,
    test_db_name: str,
):
    settings = _make_settings(app_env=app_env, db_name=db_name, test_db_name=test_db_name)
    with patch.object(db, "ConnectionPool") as mock_pool:
        with pytest.raises(RuntimeError):
            db.create_pool(settings)
        mock_pool.assert_not_called()


def test_create_pool_uses_approved_defaults_and_connect_timeout():
    settings = _make_settings()
    with patch.object(db, "ConnectionPool") as mock_pool:
        db.create_pool(settings)
        mock_pool.assert_called_once()
        call_kwargs = mock_pool.call_args.kwargs
        assert call_kwargs["min_size"] == 1
        assert call_kwargs["max_size"] == 10
        assert call_kwargs["timeout"] == 5.0
        assert call_kwargs["open"] is False
        assert call_kwargs["kwargs"]["dbname"] == "voltnexus_test_db"
        assert call_kwargs["kwargs"]["connect_timeout"] == 5


def test_health_ready_returns_200_without_exposing_db_details():
    settings = _make_settings(
        db_host="internal-pg.secret.local",
        db_port=5439,
        db_user="secret_user",
        db_password="secret_password",
    )
    client = TestClient(create_app(settings, manage_pool=False))
    with patch("app.routers.health.check_readiness", return_value=True):
        response = client.get("/health/ready")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ready",
        "service": "voltnexus-api",
        "database": {"status": "ok"},
    }
    for forbidden in (
        "internal-pg.secret.local",
        "5439",
        "voltnexus_test_db",
        "secret_user",
        "secret_password",
    ):
        assert forbidden not in response.text


@pytest.mark.parametrize(
    "exc",
    [
        PoolTimeout("pool timeout internal detail"),
        psycopg.OperationalError("password authentication failed for secret_user"),
        RuntimeError("Database connection pool is not initialized."),
    ],
)
def test_health_ready_returns_503_safe_envelope_on_failure(exc: Exception):
    fake_pool = MagicMock()
    fake_pool.connection.side_effect = exc

    settings = _make_settings()
    client = TestClient(create_app(settings, manage_pool=False))
    with patch.object(db, "_pool", fake_pool):
        response = client.get("/health/ready")

    assert response.status_code == 503
    assert response.json() == {
        "error": {
            "code": "service_unavailable",
            "message": "Database is not ready.",
            "details": [],
        }
    }
    assert "secret_user" not in response.text
    assert "password" not in response.text
    assert "pool timeout internal detail" not in response.text


def test_health_liveness_stays_200_phase_0_when_not_ready():
    prod_settings = _make_settings(
        app_env="production",
        db_name="voltnexus_prod_secret_db",
        db_host="internal-pg.secret.local",
        jwt_secret_key="x" * 40,
        otp_secret_key="o" * 40,
        cookie_secure=True,
        cors_origins=("https://app.example.com",),
        email_provider="smtp",
        smtp_host="smtp-relay.example.com",
        smtp_username="example_smtp_user",
        smtp_password="example_smtp_password",
        smtp_from_email="noreply@example.com",
    )
    client = TestClient(create_app(prod_settings, manage_pool=False))
    with patch("app.routers.health.check_readiness", return_value=False):
        liveness = client.get("/health")
        readiness = client.get("/health/ready")

    assert liveness.status_code == 200
    assert liveness.json() == {"status": "ok", "service": "voltnexus-api", "phase": 0}
    assert readiness.status_code == 503


def test_discover_migrations_rejects_invalid_filename(tmp_path: Path):
    (tmp_path / "bad_name.sql").write_text("SELECT 1;", encoding="utf-8")
    with pytest.raises(RuntimeError, match="Invalid migration filename"):
        discover_migrations(tmp_path)


def test_migrate_refuses_voltnexus_db_in_test_mode():
    settings = _make_settings(app_env="test", db_name="voltnexus_db", test_db_name="voltnexus_test_db")
    with patch("migrations.migrate.connect") as mock_connect:
        with pytest.raises(RuntimeError, match="voltnexus_db"):
            _open_target_connection(settings, test_target=False)
        mock_connect.assert_not_called()


@pytest.mark.parametrize("reported_db", ["voltnexus_db", "other_test_db"])
def test_verify_connected_database_rejects_dev_or_unexpected_db(reported_db: str):
    fake_cur = MagicMock()
    fake_cur.fetchone.return_value = (reported_db,)
    fake_conn = MagicMock()
    fake_conn.cursor.return_value.__enter__.return_value = fake_cur

    with pytest.raises(RuntimeError):
        db.verify_connected_database(fake_conn, "voltnexus_test_db", forbid_dev_db=True)


# ---------------------------------------------------------------------------
# Live integration tests (strictly on voltnexus_test_db)
# ---------------------------------------------------------------------------


def test_live_connected_to_exact_test_db(test_db_conn: psycopg.Connection, test_db_settings: Settings):
    with test_db_conn.cursor() as cur:
        cur.execute("SELECT current_database()")
        actual_db = cur.fetchone()[0]
    assert actual_db == test_db_settings.test_db_name
    assert actual_db == "voltnexus_test_db"
    assert actual_db != "voltnexus_db"


def test_live_migrations_idempotent_and_exact_phase1_tables(test_db_conn: psycopg.Connection):
    # Re-running apply_migrations must apply nothing new.
    assert apply_migrations(test_db_conn) == []

    with test_db_conn.cursor() as cur:
        cur.execute(
            "SELECT table_name FROM information_schema.tables "
            "WHERE table_schema = 'public' AND table_type = 'BASE TABLE' "
            "ORDER BY table_name"
        )
        tables = {row[0] for row in cur.fetchall()}

    expected = {
        "schema_migrations",
        "users",
        "batteries",
        "ingestion_jobs",
        "battery_cycle_summaries",
        "email_otp_codes",
        "refresh_sessions",
    }
    assert tables == expected

    deferred = {
        "lifecycle_events",
        "ingestion_row_errors",
        "battery_telemetry_points",
        "model_registry",
        "health_predictions",
    }
    assert tables.isdisjoint(deferred)

    # Confirm no role column on users and new auth columns exist.
    with test_db_conn.cursor() as cur:
        cur.execute(
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_schema = 'public' AND table_name = 'users'"
        )
        user_cols = {row[0] for row in cur.fetchall()}
    assert "role" not in user_cols
    assert {"token_version", "email_verified_at", "password_changed_at"} <= user_cols


def test_live_users_constraints_and_updated_at_trigger(test_db_conn: psycopg.Connection):
    with test_db_conn.cursor() as cur:
        cur.execute(
            "INSERT INTO users (email, password_hash, full_name) "
            "VALUES ('alice@example.com', 'hash1', 'Alice') "
            "RETURNING id, created_at, updated_at"
        )
        user_id, _created_at, updated_before = cur.fetchone()

        # Case-insensitive unique email
        with pytest.raises(psycopg.errors.UniqueViolation):
            with test_db_conn.transaction():
                cur.execute(
                    "INSERT INTO users (email, password_hash, full_name) "
                    "VALUES ('ALICE@example.com', 'hash2', 'Alice Two')"
                )

        # Blank full_name rejected
        with pytest.raises(psycopg.errors.CheckViolation):
            with test_db_conn.transaction():
                cur.execute(
                    "INSERT INTO users (email, password_hash, full_name) "
                    "VALUES ('bob@example.com', 'hash3', '   ')"
                )

        # Negative token_version rejected
        with pytest.raises(psycopg.errors.CheckViolation):
            with test_db_conn.transaction():
                cur.execute(
                    "UPDATE users SET token_version = -1 WHERE id = %s",
                    (user_id,),
                )

        # updated_at trigger advances on UPDATE (clock_timestamp check inside same txn)
        cur.execute(
            "UPDATE users SET updated_at = '2020-01-01T00:00:00Z'::timestamptz, "
            "full_name = 'Alice Updated' WHERE id = %s RETURNING updated_at",
            (user_id,),
        )
        updated_after = cur.fetchone()[0]
        assert updated_after > updated_before or updated_after.year >= 2026


def test_live_batteries_constraints_and_fk_restrict(test_db_conn: psycopg.Connection):
    with test_db_conn.cursor() as cur:
        cur.execute(
            "INSERT INTO users (email, password_hash, full_name) "
            "VALUES ('owner@example.com', 'hash1', 'Owner') RETURNING id"
        )
        owner_id = cur.fetchone()[0]

        cur.execute(
            "INSERT INTO batteries (owner_id, battery_code, chemistry, nominal_capacity_ah, nominal_voltage_v) "
            "VALUES (%s, 'BAT-001', 'NMC', 50.000, 360.000) "
            "RETURNING id, eol_soh_threshold_pct, lifecycle_status",
            (owner_id,),
        )
        battery_id, eol_pct, status = cur.fetchone()
        assert eol_pct == Decimal("80.00")
        assert status == "active"

        # Duplicate (owner_id, battery_code) rejected
        with pytest.raises(psycopg.errors.UniqueViolation):
            with test_db_conn.transaction():
                cur.execute(
                    "INSERT INTO batteries (owner_id, battery_code, chemistry, nominal_capacity_ah, nominal_voltage_v) "
                    "VALUES (%s, 'BAT-001', 'LFP', 50.000, 360.000)",
                    (owner_id,),
                )

        # Invalid EOL threshold rejected
        for bad_eol in (0, 100.01):
            with pytest.raises(psycopg.errors.CheckViolation):
                with test_db_conn.transaction():
                    cur.execute(
                        "UPDATE batteries SET eol_soh_threshold_pct = %s WHERE id = %s",
                        (bad_eol, battery_id),
                    )

        # ON DELETE RESTRICT prevents deleting a user who owns a battery
        with pytest.raises(psycopg.errors.RestrictViolation):
            with test_db_conn.transaction():
                cur.execute("DELETE FROM users WHERE id = %s", (owner_id,))

        # updated_at trigger overwrites stale timestamp on UPDATE
        cur.execute(
            "UPDATE batteries SET updated_at = '2020-01-01T00:00:00Z'::timestamptz, "
            "name = 'Pack A' WHERE id = %s RETURNING updated_at",
            (battery_id,),
        )
        assert cur.fetchone()[0].year >= 2026


def test_live_ingestion_jobs_and_cycle_summary_constraints(test_db_conn: psycopg.Connection):
    sha_hex = "a" * 64
    with test_db_conn.cursor() as cur:
        cur.execute(
            "INSERT INTO users (email, password_hash, full_name) "
            "VALUES ('ingester@example.com', 'hash1', 'Ingester') RETURNING id"
        )
        user_id = cur.fetchone()[0]

        cur.execute(
            "INSERT INTO batteries (owner_id, battery_code, chemistry, nominal_capacity_ah, nominal_voltage_v) "
            "VALUES (%s, 'BAT-CSV', 'LFP', 2.000, 3.700) RETURNING id",
            (user_id,),
        )
        battery_id = cur.fetchone()[0]

        # Row counts invariant: valid + rejected <= total
        with pytest.raises(psycopg.errors.CheckViolation):
            with test_db_conn.transaction():
                cur.execute(
                    "INSERT INTO ingestion_jobs "
                    "(battery_id, uploaded_by, original_filename, file_size_bytes, file_sha256, "
                    "status, row_count_total, row_count_valid, row_count_rejected) "
                    "VALUES (%s, %s, 'a.csv', 100, %s, 'failed', 5, 3, 3)",
                    (battery_id, user_id, sha_hex),
                )

        # Failed upload does NOT block retrying the same SHA-256
        cur.execute(
            "INSERT INTO ingestion_jobs "
            "(battery_id, uploaded_by, original_filename, file_size_bytes, file_sha256, status, row_count_total, row_count_rejected) "
            "VALUES (%s, %s, 'a.csv', 100, %s, 'failed', 5, 5)",
            (battery_id, user_id, sha_hex),
        )
        cur.execute(
            "INSERT INTO ingestion_jobs "
            "(battery_id, uploaded_by, original_filename, file_size_bytes, file_sha256, status, row_count_total, row_count_valid) "
            "VALUES (%s, %s, 'a.csv', 100, %s, 'completed', 5, 5) RETURNING id",
            (battery_id, user_id, sha_hex),
        )
        job_id = cur.fetchone()[0]

        # Duplicate completed SHA-256 blocked
        with pytest.raises(psycopg.errors.UniqueViolation):
            with test_db_conn.transaction():
                cur.execute(
                    "INSERT INTO ingestion_jobs "
                    "(battery_id, uploaded_by, original_filename, file_size_bytes, file_sha256, status, row_count_total, row_count_valid) "
                    "VALUES (%s, %s, 'a.csv', 100, %s, 'completed', 5, 5)",
                    (battery_id, user_id, sha_hex),
                )

        # Valid cycle summary row
        cur.execute(
            "INSERT INTO battery_cycle_summaries "
            "(battery_id, ingestion_job_id, cycle_number, discharge_capacity_ah, soh_observed_pct, soh_source) "
            "VALUES (%s, %s, 1, 1.95, 97.5, 'derived_capacity')",
            (battery_id, job_id),
        )

        # Duplicate (battery_id, cycle_number) rejected
        with pytest.raises(psycopg.errors.UniqueViolation):
            with test_db_conn.transaction():
                cur.execute(
                    "INSERT INTO battery_cycle_summaries "
                    "(battery_id, ingestion_job_id, cycle_number, discharge_capacity_ah) "
                    "VALUES (%s, %s, 1, 1.94)",
                    (battery_id, job_id),
                )

        # avg_voltage_v < min_voltage_v rejected even when max_voltage_v IS NULL
        with pytest.raises(psycopg.errors.CheckViolation):
            with test_db_conn.transaction():
                cur.execute(
                    "INSERT INTO battery_cycle_summaries "
                    "(battery_id, ingestion_job_id, cycle_number, discharge_capacity_ah, avg_voltage_v, min_voltage_v) "
                    "VALUES (%s, %s, 2, 1.90, 3.0, 3.2)",
                    (battery_id, job_id),
                )

        # avg_voltage_v > max_voltage_v rejected even when min_voltage_v IS NULL
        with pytest.raises(psycopg.errors.CheckViolation):
            with test_db_conn.transaction():
                cur.execute(
                    "INSERT INTO battery_cycle_summaries "
                    "(battery_id, ingestion_job_id, cycle_number, discharge_capacity_ah, avg_voltage_v, max_voltage_v) "
                    "VALUES (%s, %s, 3, 1.90, 4.3, 4.2)",
                    (battery_id, job_id),
                )

        # Missing both discharge_capacity_ah and soh_observed_pct rejected
        with pytest.raises(psycopg.errors.CheckViolation):
            with test_db_conn.transaction():
                cur.execute(
                    "INSERT INTO battery_cycle_summaries "
                    "(battery_id, ingestion_job_id, cycle_number) "
                    "VALUES (%s, %s, 4)",
                    (battery_id, job_id),
                )

        # Out-of-range SoH and temperature rejected
        with pytest.raises(psycopg.errors.CheckViolation):
            with test_db_conn.transaction():
                cur.execute(
                    "INSERT INTO battery_cycle_summaries "
                    "(battery_id, ingestion_job_id, cycle_number, soh_observed_pct) "
                    "VALUES (%s, %s, 5, 130.0)",
                    (battery_id, job_id),
                )
        with pytest.raises(psycopg.errors.CheckViolation):
            with test_db_conn.transaction():
                cur.execute(
                    "INSERT INTO battery_cycle_summaries "
                    "(battery_id, ingestion_job_id, cycle_number, soh_observed_pct, avg_temp_c) "
                    "VALUES (%s, %s, 6, 95.0, -70.0)",
                    (battery_id, job_id),
                )


def test_live_migration_rolls_back_atomically_on_sql_error(
    test_db_conn: psycopg.Connection,
    tmp_path: Path,
):
    broken_sql = (
        "CREATE TABLE rollback_probe_temp (id INT);\n"
        "SELECT 1 / 0;\n"
    )
    (tmp_path / "999_broken_probe.sql").write_text(broken_sql, encoding="utf-8")

    with pytest.raises(psycopg.errors.DivisionByZero):
        apply_migrations(test_db_conn, migrations_dir=tmp_path)

    with test_db_conn.cursor() as cur:
        cur.execute("SELECT to_regclass('public.rollback_probe_temp')")
        assert cur.fetchone()[0] is None
        cur.execute(
            "SELECT 1 FROM schema_migrations WHERE version = '999_broken_probe'"
        )
        assert cur.fetchone() is None


def test_live_lifespan_pool_health_ready_and_get_db(migrated_test_db: Settings):
    app = create_app(migrated_test_db, manage_pool=True)

    @app.get("/_test/db-name")
    def read_db_name():
        gen = db.get_db()
        conn = next(gen)
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT current_database()")
                return {"db": cur.fetchone()[0]}
        finally:
            gen.close()

    with TestClient(app) as client:
        liveness = client.get("/health")
        assert liveness.status_code == 200
        assert liveness.json()["phase"] == 0

        readiness = client.get("/health/ready")
        assert readiness.status_code == 200
        assert readiness.json() == {
            "status": "ready",
            "service": "voltnexus-api",
            "database": {"status": "ok"},
        }
        assert "voltnexus_test_db" not in readiness.text

        db_resp = client.get("/_test/db-name")
        assert db_resp.status_code == 200
        assert db_resp.json() == {"db": "voltnexus_test_db"}

    # After shutdown, pool is cleanly closed and cleared.
    with pytest.raises(RuntimeError, match="not initialized"):
        db.get_pool()
    assert db.check_readiness() is False
