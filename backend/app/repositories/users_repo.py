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
    email_verified_at: datetime | None
    password_changed_at: datetime | None
    created_at: datetime


_USER_COLUMNS = (
    "id, email, password_hash, full_name, is_active, token_version, "
    "email_verified_at, password_changed_at, created_at"
)


def _row_to_user(row: tuple) -> UserRecord:
    return UserRecord(
        id=row[0],
        email=row[1],
        password_hash=row[2],
        full_name=row[3],
        is_active=row[4],
        token_version=row[5],
        email_verified_at=row[6],
        password_changed_at=row[7],
        created_at=row[8],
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


def get_user_by_id(
    conn: psycopg.Connection,
    user_id: UUID,
    *,
    for_update: bool = False,
) -> UserRecord | None:
    lock_clause = "FOR UPDATE" if for_update else ""
    with conn.cursor() as cur:
        cur.execute(
            f"SELECT {_USER_COLUMNS} FROM users WHERE id = %s {lock_clause}",
            (user_id,),
        )
        row = cur.fetchone()
        return _row_to_user(row) if row is not None else None


def mark_email_verified(conn: psycopg.Connection, user_id: UUID) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            UPDATE users
            SET email_verified_at = COALESCE(email_verified_at, now())
            WHERE id = %s
            """,
            (user_id,),
        )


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


def update_password_and_bump_version(
    conn: psycopg.Connection,
    user_id: UUID,
    new_password_hash: str,
) -> int | None:
    with conn.cursor() as cur:
        cur.execute(
            """
            UPDATE users
            SET password_hash = %s,
                password_changed_at = now(),
                token_version = token_version + 1
            WHERE id = %s
            RETURNING token_version
            """,
            (new_password_hash, user_id),
        )
        row = cur.fetchone()
        return int(row[0]) if row is not None else None
