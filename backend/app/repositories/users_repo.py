"""Parameterized PostgreSQL queries for the users table."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

import psycopg


@dataclass(frozen=True)
class UserRecord:
    id: UUID
    email: str
    password_hash: str
    full_name: str
    is_active: bool
    token_version: int
    created_at: datetime


_USER_COLUMNS = (
    "id, email, password_hash, full_name, is_active, token_version, created_at"
)


def _row_to_user(row: tuple) -> UserRecord:
    return UserRecord(
        id=row[0],
        email=row[1],
        password_hash=row[2],
        full_name=row[3],
        is_active=row[4],
        token_version=row[5],
        created_at=row[6],
    )


def create_user(
    conn: psycopg.Connection,
    *,
    email: str,
    password_hash: str,
    full_name: str,
) -> UserRecord:
    with conn.cursor() as cur:
        cur.execute(
            f"""
            INSERT INTO users (email, password_hash, full_name)
            VALUES (%s, %s, %s)
            RETURNING {_USER_COLUMNS}
            """,
            (email, password_hash, full_name),
        )
        return _row_to_user(cur.fetchone())


def get_user_by_email(conn: psycopg.Connection, email: str) -> UserRecord | None:
    with conn.cursor() as cur:
        cur.execute(
            f"SELECT {_USER_COLUMNS} FROM users WHERE lower(email) = %s",
            (email,),
        )
        row = cur.fetchone()
        return _row_to_user(row) if row is not None else None


def get_user_by_id(conn: psycopg.Connection, user_id: UUID) -> UserRecord | None:
    with conn.cursor() as cur:
        cur.execute(
            f"SELECT {_USER_COLUMNS} FROM users WHERE id = %s",
            (user_id,),
        )
        row = cur.fetchone()
        return _row_to_user(row) if row is not None else None


def increment_token_version(conn: psycopg.Connection, user_id: UUID) -> int | None:
    with conn.cursor() as cur:
        cur.execute(
            """
            UPDATE users
            SET token_version = token_version + 1
            WHERE id = %s
            RETURNING token_version
            """,
            (user_id,),
        )
        row = cur.fetchone()
        return int(row[0]) if row is not None else None
