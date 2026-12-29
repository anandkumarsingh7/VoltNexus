"""Phase 0 checks for the API shell and database settings.

Run from the backend folder with either pytest or Python:

    .\\.venv\\Scripts\\python.exe -m pytest tests\\test_phase0.py
    .\\.venv\\Scripts\\python.exe -B tests\\test_phase0.py

These tests are isolated from backend/.env and do not connect to any database
or bind a hardcoded network port.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import config
from app.config import Settings
from app.main import create_app, health


def test_health_function():
    isolated_env = {
        "DB_HOST": "localhost",
        "DB_PORT": "5432",
        "DB_NAME": "voltnexus_db",
        "DB_USER": "example_user",
        "DB_PASSWORD": "example_password",
        "APP_ENV": "test",
        "TEST_DB_NAME": "voltnexus_test_db",
    }
    with patch.object(config, "_env_loaded", True), patch.dict(os.environ, isolated_env, clear=True):
        body = health()

    assert body["status"] == "ok"
    assert body["service"] == "voltnexus-api"
    assert body["phase"] == 0
    assert body["database"]["name"] == "voltnexus_db"
    assert body["database"]["host"] == "localhost"
    assert body["database"]["port"] == 5432
    assert body["database"]["credentials_configured"] is True
    assert "password" not in body["database"]
    print("health function: PASS")
    print(json.dumps(body))


def test_missing_credentials_do_not_connect():
    settings = Settings(
        db_host="localhost",
        db_port=5432,
        db_name="voltnexus_db",
        db_user="",
        db_password="",
    )
    try:
        settings.connection_kwargs()
    except RuntimeError as exc:
        message = str(exc)
        assert "DB_USER" in message
        assert "DB_PASSWORD" in message
        print("missing credentials are rejected: PASS")
        return
    raise AssertionError("connection_kwargs() should fail when credentials are empty")


def test_connection_kwargs_shape():
    settings = Settings(
        db_host="localhost",
        db_port=5432,
        db_name="voltnexus_db",
        db_user="example_user",
        db_password="example_password",
    )
    kwargs = settings.connection_kwargs()
    assert kwargs["dbname"] == "voltnexus_db"
    assert kwargs["user"] == "example_user"
    assert kwargs["password"] == "example_password"
    assert kwargs["host"] == "localhost"
    assert kwargs["port"] == 5432
    print("connection settings shape: PASS")


def test_health_http():
    test_settings = Settings(
        db_host="localhost",
        db_port=5432,
        db_name="voltnexus_db",
        db_user="example_user",
        db_password="example_password",
        app_env="test",
    )
    client = TestClient(create_app(test_settings))
    response = client.get("/health")
    body = response.json()

    assert response.status_code == 200
    assert body["status"] == "ok"
    assert body["service"] == "voltnexus-api"
    assert body["phase"] == 0
    assert body["database"]["name"] == "voltnexus_db"
    assert body["database"]["credentials_configured"] is True
    assert "password" not in body["database"]
    print("health HTTP request: PASS")
    print(response.text)


if __name__ == "__main__":
    test_missing_credentials_do_not_connect()
    test_connection_kwargs_shape()
    test_health_function()
    test_health_http()
    print("all phase 0 checks passed")
