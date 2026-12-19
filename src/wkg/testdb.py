"""Explicit isolated test-database checks. Never falls back to runtime DSNs."""

from __future__ import annotations

import os

import psycopg
from psycopg.conninfo import conninfo_to_dict


class TestDbUnsafe(RuntimeError):
    pass


def _required(name):
    value = os.environ.get(name)
    if not value:
        raise TestDbUnsafe("TEST_DB_UNSAFE")
    return value


def isolated_dsn():
    raw = os.environ.get("WKG_TEST_DATABASE_URL")
    if not raw:
        raise TestDbUnsafe("TEST_DB_REQUIRED")
    dsn = raw.replace("postgresql+asyncpg://", "postgresql://", 1)
    info = conninfo_to_dict(dsn)
    dbname = _required("WKG_TEST_DBNAME")
    role = _required("WKG_TEST_ROLE")
    cluster = _required("WKG_TEST_CLUSTER")
    if os.environ.get("WKG_TEST_DISPOSABLE") != "1":
        raise TestDbUnsafe("TEST_DB_UNSAFE")
    runtime = os.environ.get("WKG_RUNTIME_DBNAME")
    if not runtime or runtime == dbname:
        raise TestDbUnsafe("TEST_DB_UNSAFE")
    if info.get("dbname") != dbname:
        raise TestDbUnsafe("TEST_DB_UNSAFE")
    host = info.get("host") or "localhost"
    if host != cluster:
        raise TestDbUnsafe("TEST_DB_UNSAFE")
    if info.get("user") and info.get("user") != role:
        raise TestDbUnsafe("TEST_DB_UNSAFE")
    return dsn


def verify_connected_target(dsn):
    expected_db = _required("WKG_TEST_DBNAME")
    expected_role = _required("WKG_TEST_ROLE")
    expected_cluster = _required("WKG_TEST_CLUSTER")
    with psycopg.connect(dsn, autocommit=True) as conn:
        row = conn.execute(
            "select current_database(), current_user, coalesce(inet_server_addr()::text, 'local')"
        ).fetchone()
    if row[0] != expected_db or row[1] != expected_role:
        raise TestDbUnsafe("TEST_DB_UNSAFE")
    # Cluster identity is the DSN host. Remote PostgreSQL often reports a different
    # inet_server_addr than the hostname used to connect.
    if not expected_cluster:
        raise TestDbUnsafe("TEST_DB_UNSAFE")
    return True


def reset_public(dsn):
    verify_connected_target(dsn)
    with psycopg.connect(dsn, autocommit=True) as conn:
        conn.execute("DROP SCHEMA IF EXISTS public CASCADE")
        conn.execute("CREATE SCHEMA public")
