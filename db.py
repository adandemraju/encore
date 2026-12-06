import os
from contextlib import contextmanager

import mysql.connector
from dotenv import load_dotenv

load_dotenv()


def get_db_connection():
    settings = dict(
        database=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
    )
    socket_path = os.getenv("INSTANCE_UNIX_SOCKET")
    if socket_path:
        # On Cloud Run: Google mounts an encrypted connection to Cloud SQL as a
        # Unix socket at /cloudsql/<instance connection name>. No proxy needed.
        return mysql.connector.connect(unix_socket=socket_path, **settings)
    # Locally: TCP to the Cloud SQL Auth Proxy on 127.0.0.1:3306.
    return mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT", 3306)),
        **settings,
    )


# ---------------------------------------------------------------------------
# Helpers for routes. Always pass user input through `params` (never build SQL
# with f-strings or +), e.g. query_one("SELECT ... WHERE user_id = %s", (uid,)).
# Every helper opens its own connection and always closes it, even on errors.
# ---------------------------------------------------------------------------

def query_all(sql, params=()):
    """Run a SELECT and return a list of rows as dicts (empty list if none)."""
    conn = get_db_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(sql, params)
            return cursor.fetchall()
        finally:
            cursor.close()
    finally:
        conn.close()


def query_one(sql, params=()):
    """Run a SELECT and return the first row as a dict, or None."""
    rows = query_all(sql, params)
    return rows[0] if rows else None


def execute(sql, params=()):
    """Run one INSERT/UPDATE/DELETE, commit it, and return the number of rows
    affected. Rolls back and re-raises on any error.

    A return value of 0 on UPDATE/DELETE usually means the row does not exist
    or does not belong to the current user (when the WHERE checks ownership).
    """
    with transaction() as cursor:
        cursor.execute(sql, params)
        return cursor.rowcount


@contextmanager
def transaction():
    """Run several statements as one all-or-nothing unit.

        with transaction() as cursor:
            cursor.execute("UPDATE ...", (...))
            cursor.execute("INSERT ...", (...))
            new_id = cursor.lastrowid

    Commits if the block finishes, rolls back if anything raises.
    """
    conn = get_db_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        try:
            yield cursor
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
    finally:
        conn.close()
