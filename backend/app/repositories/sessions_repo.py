"""Parameterized PostgreSQL queries for the refresh_sessions table."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

import psycopg


@dataclass(frozen=True)
class RefreshSessionRecord:
    id: UUID
    user_id: UUID
    token_hash: str
    expires_at: datetime
    revoked_at: datetime | None
    replaced_by_id: UUID | None
    user_agent: str | None
    created_at: datetime


_SESSION_COLUMNS = (
    "id, user_id, token_hash, expires_at, revoked_at, replaced_by_id, user_agent, created_at"
)


def _row_to_session(row: tuple) -> RefreshSessionRecord:
    return RefreshSessionRecord(
        id=row[0],
        user_id=row[1],
        token_hash=row[2],
        expires_at=row[3],
        revoked_at=row[4],
        replaced_by_id=row[5],
        user_agent=row[6],
        created_at=row[7],
    )


def create_session(
    conn: psycopg.Connection,
    *,
    user_id: UUID,
    token_hash: str,
    expires_at: datetime,
    user_agent: str | None,
) -> RefreshSessionRecord:
    with conn.cursor() as cur:
        cur.execute(
            f"""
            INSERT INTO refresh_sessions (user_id, token_hash, expires_at, user_agent)
            VALUES (%s, %s, %s, %s)
            RETURNING {_SESSION_COLUMNS}
            """,
            (user_id, token_hash, expires_at, user_agent),
        )
        return _row_to_session(cur.fetchone())


def get_session_by_hash(
    conn: psycopg.Connection,
    token_hash: str,
    *,
    for_update: bool = False,
) -> RefreshSessionRecord | None:
    lock_clause = "FOR UPDATE" if for_update else ""
    with conn.cursor() as cur:
        cur.execute(
            f"""
            SELECT {_SESSION_COLUMNS}
            FROM refresh_sessions
            WHERE token_hash = %s
            {lock_clause}
            """,
            (token_hash,),
        )
        row = cur.fetchone()
        return _row_to_session(row) if row is not None else None


def rotate_session(
    conn: psycopg.Connection,
    old_session_id: UUID,
    new_session_id: UUID,
) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            UPDATE refresh_sessions
            SET revoked_at = now(),
                replaced_by_id = %s
            WHERE id = %s
            """,
            (new_session_id, old_session_id),
        )


def revoke_session_by_id(conn: psycopg.Connection, session_id: UUID) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            UPDATE refresh_sessions
            SET revoked_at = COALESCE(revoked_at, now())
            WHERE id = %s
            """,
            (session_id,),
        )


def revoke_session_by_hash(conn: psycopg.Connection, token_hash: str) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            UPDATE refresh_sessions
            SET revoked_at = COALESCE(revoked_at, now())
            WHERE token_hash = %s
            """,
            (token_hash,),
        )


def revoke_session_by_id_for_user(
    conn: psycopg.Connection,
    session_id: UUID,
    user_id: UUID,
) -> bool:
    with conn.cursor() as cur:
        cur.execute(
            """
            UPDATE refresh_sessions
            SET revoked_at = now()
            WHERE id = %s
              AND user_id = %s
              AND revoked_at IS NULL
            RETURNING id
            """,
            (session_id, user_id),
        )
        return cur.fetchone() is not None


def revoke_all_user_sessions(conn: psycopg.Connection, user_id: UUID) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            UPDATE refresh_sessions
            SET revoked_at = now()
            WHERE user_id = %s
              AND revoked_at IS NULL
            """,
            (user_id,),
        )


def list_active_sessions_for_user(
    conn: psycopg.Connection,
    user_id: UUID,
) -> list[RefreshSessionRecord]:
    with conn.cursor() as cur:
        cur.execute(
            f"""
            SELECT {_SESSION_COLUMNS}
            FROM refresh_sessions
            WHERE user_id = %s
              AND revoked_at IS NULL
              AND expires_at > now()
            ORDER BY created_at DESC
            """,
            (user_id,),
        )
        return [_row_to_session(row) for row in cur.fetchall()]
