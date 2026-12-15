"""Phase 0 checks for the API shell and database settings.

Run from the backend folder:

    .\\.venv\\Scripts\\python.exe tests\\test_phase0.py

This does not install extra packages. It calls the health function, then
starts Uvicorn briefly and requests /health with the Python standard library.
"""

import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import Settings
from app.main import health


def test_health_function():
    body = health()
    assert body["status"] == "ok"
    assert body["service"] == "voltnexus-api"
    assert body["phase"] == 0
    assert body["database"]["name"] == "voltnexus_db"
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
    import subprocess

    port = 8000
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
        ],
        cwd=str(Path(__file__).resolve().parent.parent),
    )
    url = f"http://127.0.0.1:{port}/health"
    try:
        last_error = None
        for _ in range(40):
            if process.poll() is not None:
                raise RuntimeError(f"Uvicorn exited early with code {process.returncode}")
            try:
                with urllib.request.urlopen(url, timeout=1) as response:
                    raw = response.read().decode()
                    status = response.status
                break
            except (urllib.error.URLError, ConnectionError, TimeoutError) as exc:
                last_error = exc
                time.sleep(0.25)
        else:
            raise RuntimeError(f"Could not reach {url}: {last_error}")

        body = json.loads(raw)
        assert status == 200
        assert body["status"] == "ok"
        assert body["database"]["name"] == "voltnexus_db"
        assert "password" not in body["database"]
        print("health HTTP request: PASS")
        print(raw)
    finally:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()


if __name__ == "__main__":
    test_missing_credentials_do_not_connect()
    test_connection_kwargs_shape()
    test_health_function()
    test_health_http()
    print("all phase 0 checks passed")
