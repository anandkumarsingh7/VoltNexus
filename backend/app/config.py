"""Load PostgreSQL settings from environment variables.

Copy backend/.env.example to backend/.env and fill in the values there.
Passwords stay in that file and are never written in source code.
"""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ENV_PATH = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(ENV_PATH)


@dataclass(frozen=True)
class Settings:
    db_host: str
    db_port: int
    db_name: str
    db_user: str
    db_password: str

    @property
    def credentials_configured(self) -> bool:
        return bool(self.db_user and self.db_password)

    def connection_kwargs(self) -> dict:
        """Values accepted by psycopg.connect. Raises if a required value is missing."""
        missing = [
            name
            for name, value in (
                ("DB_HOST", self.db_host),
                ("DB_NAME", self.db_name),
                ("DB_USER", self.db_user),
                ("DB_PASSWORD", self.db_password),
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
            "host": self.db_host,
            "port": self.db_port,
            "dbname": self.db_name,
            "user": self.db_user,
            "password": self.db_password,
        }


def get_settings() -> Settings:
    port_raw = os.getenv("DB_PORT", "5432")
    try:
        port = int(port_raw)
    except ValueError as exc:
        raise RuntimeError("DB_PORT must be an integer.") from exc

    return Settings(
        db_host=os.getenv("DB_HOST", "localhost"),
        db_port=port,
        db_name=os.getenv("DB_NAME", "voltnexus_db"),
        db_user=os.getenv("DB_USER", ""),
        db_password=os.getenv("DB_PASSWORD", ""),
    )
