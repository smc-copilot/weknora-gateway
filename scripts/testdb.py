"""Explicit isolated test-database checks. Never falls back to runtime DSNs."""

from __future__ import annotations

import os

import psycopg
from psycopg.conninfo import conninfo_to_dict

RUNTIME_ENV = (
    "DATABASE_URL",
    "WKG_DATABASE_URL",
    "WKG_DATABASE_URL_FILE",
    "PGHOST",
    "PGPORT",
    "PGDATABASE",
    "PGUSER",
    "PGPASSWORD",
    "PGSERVICE",
    "PGPASSFILE",
    "WKG_MASTER_KEY",
    "WKG_REGISTRY",
    "WKG_INSTANCE_CATALOG_FILE",
    "WKG_APPROVAL_FILE",
    "WKG_ADMIN_POLICY_FILE",
    "WKG_ADMIN_ENV_FILE",
    "WKG_MASTER_KEY_FILE",
    "WKG_RUN_ID",
    "MODEL_API_KEY",
    "MODEL_BASE_URL",
    "MODEL_CHAT",
    "MODEL_VISION",
    "MODEL_EMBEDDING",
    "MODEL_RERANK",
    "MODEL_PROVIDER",
    "MODEL_EMBEDDING_DIMENSION",
    "MODEL_EMBEDDING_CONFIG",
    "WKG_CONFIRMED_BASE_URL",
    "WKG_CA_FILE",
    "WKG_CONNECTION_ID",
    "WKG_BLOCK_DEFAULT_TRANSPORT",
    "WEKNORA_BASE_URL",
    "WEKNORA_ADMIN_USERNAME",
    "WEKNORA_ADMIN_PASSWORD",
    "WEKNORA_PLATFORM_API_KEY",
)


class TestDbUnsafe(RuntimeError):
    pass


def _required(name):
    value = os.environ.get(name)
    if not value:
        raise TestDbUnsafe("TEST_DB_UNSAFE")
    return value


def isolate_process_env(environ=None):
    env = os.environ if environ is None else environ
    for key in RUNTIME_ENV:
        env.pop(key, None)
    return env


def isolated_dsn():
    raw = os.environ.get("WKG_TEST_DATABASE_URL")
    if not raw:
        raise TestDbUnsafe("TEST_DB_REQUIRED")
    if os.environ.get("WKG_DATABASE_URL") and os.environ.get("WKG_DATABASE_URL") != raw:
        raise TestDbUnsafe("TEST_DB_UNSAFE")
    if os.environ.get("WKG_DATABASE_URL_FILE"):
        raise TestDbUnsafe("TEST_DB_UNSAFE")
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


def _verify_row(conn):
    expected_db = _required("WKG_TEST_DBNAME")
    expected_role = _required("WKG_TEST_ROLE")
    expected_cluster = _required("WKG_TEST_CLUSTER")
    row = conn.execute(
        "select current_database(), current_user, coalesce(inet_server_addr()::text, 'local')"
    ).fetchone()
    if row[0] != expected_db or row[1] != expected_role:
        raise TestDbUnsafe("TEST_DB_UNSAFE")
    marker = os.environ.get("WKG_TEST_CLUSTER_ID")
    if marker:
        ident = conn.execute("select current_setting('cluster_name', true)").fetchone()[0]
        if ident and ident != marker:
            raise TestDbUnsafe("TEST_DB_UNSAFE")
    if not expected_cluster:
        raise TestDbUnsafe("TEST_DB_UNSAFE")
    return True


def verify_connected_target(dsn):
    isolated_dsn()
    with psycopg.connect(dsn, autocommit=True) as conn:
        return _verify_row(conn)


def reset_public(dsn):
    expected = isolated_dsn()
    if dsn.replace("postgresql+asyncpg://", "postgresql://", 1) != expected:
        raise TestDbUnsafe("TEST_DB_UNSAFE")
    with psycopg.connect(expected, autocommit=True) as conn:
        _verify_row(conn)
        conn.execute("DROP SCHEMA IF EXISTS public CASCADE")
        conn.execute("CREATE SCHEMA public")
        _verify_row(conn)
