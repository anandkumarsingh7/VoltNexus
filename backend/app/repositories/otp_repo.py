"""Parameterized PostgreSQL queries for the email_otp_codes table."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

import psycopg


@dataclass(frozen=True)
class OtpRecord:
    id: UUID
    user_id: UUID
    purpose: str
    code_hmac: str
    attempts: int
    max_attempts: int
    expires_at: datetime
    consumed_at: datetime | None
    invalidated_at: datetime | None
    last_sent_at: datetime
    created_at: datetime


_OTP_COLUMNS = (
    "id, user_id, purpose, code_hmac, attempts, max_attempts, "
    "expires_at, consumed_at, invalidated_at, last_sent_at, created_at"
)


def _row_to_otp(row: tuple) -> OtpRecord:
    return OtpRecord(
        id=row[0],
        user_id=row[1],
        purpose=row[2],
        code_hmac=row[3],
        attempts=row[4],
        max_attempts=row[5],
        expires_at=row[6],
        consumed_at=row[7],
        invalidated_at=row[8],
        last_sent_at=row[9],
        created_at=row[10],
    )


def get_latest_active_otp(
    conn: psycopg.Connection,
    user_id: UUID,
    purpose: str,
    *,
    for_update: bool = False,
) -> OtpRecord | None:
    lock_clause = "FOR UPDATE" if for_update else ""
    with conn.cursor() as cur:
        cur.execute(
            f"""
            SELECT {_OTP_COLUMNS}
            FROM email_otp_codes
            WHERE user_id = %s
              AND purpose = %s
              AND consumed_at IS NULL
              AND invalidated_at IS NULL
            ORDER BY created_at DESC
            LIMIT 1
            {lock_clause}
            """,
            (user_id, purpose),
        )
        row = cur.fetchone()
        return _row_to_otp(row) if row is not None else None


def get_db_clock_timestamp(conn: psycopg.Connection) -> datetime:
    """Return PostgreSQL's current wall-clock timestamp for skew-free cooldown checks."""
    with conn.cursor() as cur:
        cur.execute("SELECT clock_timestamp()")
        return cur.fetchone()[0]


def get_latest_otp_sent_at(
    conn: psycopg.Connection,
    user_id: UUID,
    purpose: str,
) -> datetime | None:
    # Include lockout-invalidated rows (attempts >= max_attempts) so exhausting
    # wrong attempts cannot bypass the resend cooldown, while still allowing
    # immediate retry after an SMTP delivery failure (attempts = 0, invalidated).
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT last_sent_at
            FROM email_otp_codes
            WHERE user_id = %s
              AND purpose = %s
              AND (
                  invalidated_at IS NULL
                  OR attempts >= max_attempts
              )
            ORDER BY last_sent_at DESC
            LIMIT 1
            """,
            (user_id, purpose),
        )
        row = cur.fetchone()
        return row[0] if row is not None else None


def invalidate_active_otps(
    conn: psycopg.Connection,
    user_id: UUID,
    purpose: str,
) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            UPDATE email_otp_codes
            SET invalidated_at = now()
            WHERE user_id = %s
              AND purpose = %s
              AND consumed_at IS NULL
              AND invalidated_at IS NULL
            """,
            (user_id, purpose),
        )


def create_otp(
    conn: psycopg.Connection,
    *,
    user_id: UUID,
    purpose: str,
    code_hmac: str,
    max_attempts: int,
    expires_at: datetime,
    created_at: datetime | None = None,
    last_sent_at: datetime | None = None,
) -> OtpRecord:
    with conn.cursor() as cur:
        if created_at is not None and last_sent_at is not None:
            cur.execute(
                f"""
                INSERT INTO email_otp_codes
                    (user_id, purpose, code_hmac, max_attempts, expires_at, created_at, last_sent_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                RETURNING {_OTP_COLUMNS}
                """,
                (user_id, purpose, code_hmac, max_attempts, expires_at, created_at, last_sent_at),
            )
        else:
            cur.execute(
                f"""
                INSERT INTO email_otp_codes (user_id, purpose, code_hmac, max_attempts, expires_at)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING {_OTP_COLUMNS}
                """,
                (user_id, purpose, code_hmac, max_attempts, expires_at),
            )
        return _row_to_otp(cur.fetchone())


def increment_otp_attempts(
    conn: psycopg.Connection,
    otp_id: UUID,
    *,
    invalidate: bool,
) -> None:
    with conn.cursor() as cur:
        if invalidate:
            cur.execute(
                """
                UPDATE email_otp_codes
                SET attempts = attempts + 1,
                    invalidated_at = now()
                WHERE id = %s
                """,
                (otp_id,),
            )
        else:
            cur.execute(
                """
                UPDATE email_otp_codes
                SET attempts = attempts + 1
                WHERE id = %s
                """,
                (otp_id,),
            )


def mark_otp_consumed(conn: psycopg.Connection, otp_id: UUID) -> None:
    with conn.cursor() as cur:
        cur.execute(
            "UPDATE email_otp_codes SET consumed_at = now() WHERE id = %s",
            (otp_id,),
        )


def mark_otp_invalidated(conn: psycopg.Connection, otp_id: UUID) -> None:
    with conn.cursor() as cur:
        cur.execute(
            "UPDATE email_otp_codes SET invalidated_at = now() WHERE id = %s",
            (otp_id,),
        )
