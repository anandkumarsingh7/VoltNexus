"""Open a connection to the existing voltnexus_db database.

This module does not create tables or run queries. Call connect() only
after backend/.env contains the database user and password.
"""

import psycopg

from app.config import get_settings


def connect():
    settings = get_settings()
    return psycopg.connect(**settings.connection_kwargs())
