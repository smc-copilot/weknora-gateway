"""Isolated test-database guards. No project .env fallback."""

import os

import pytest

from wkg.testdb import TestDbUnsafe as IsolatedDbError
from wkg.testdb import isolated_dsn


def test_runtime_dsn_is_not_accepted(monkeypatch):
    monkeypatch.delenv("WKG_TEST_DATABASE_URL", raising=False)
    monkeypatch.setenv("DATABASE_URL", "postgresql://runtime@localhost/wkg_runtime")
    monkeypatch.setenv("WKG_DATABASE_URL", "postgresql://runtime@localhost/wkg_runtime")
    with pytest.raises(IsolatedDbError, match="TEST_DB_REQUIRED"):
        isolated_dsn()


def test_missing_disposable_marker_is_rejected(monkeypatch):
    monkeypatch.setenv("WKG_TEST_DATABASE_URL", "postgresql://tester@localhost/wk_gateway")
    monkeypatch.setenv("WKG_TEST_DBNAME", "wk_gateway")
    monkeypatch.setenv("WKG_TEST_ROLE", "tester")
    monkeypatch.setenv("WKG_TEST_CLUSTER", "localhost")
    monkeypatch.setenv("WKG_RUNTIME_DBNAME", "wkg_runtime")
    monkeypatch.delenv("WKG_TEST_DISPOSABLE", raising=False)
    with pytest.raises(IsolatedDbError, match="TEST_DB_UNSAFE"):
        isolated_dsn()


def test_five_target_mismatches_are_rejected(monkeypatch):
    base = dict(
        WKG_TEST_DATABASE_URL="postgresql://tester@localhost/wk_gateway",
        WKG_TEST_DBNAME="wk_gateway",
        WKG_TEST_ROLE="tester",
        WKG_TEST_CLUSTER="localhost",
        WKG_TEST_DISPOSABLE="1",
        WKG_RUNTIME_DBNAME="wkg_runtime",
    )
    cases = [
        {"WKG_TEST_DBNAME": "other_db"},
        {"WKG_TEST_CLUSTER": "other-host"},
        {"WKG_TEST_ROLE": "other_role"},
        {"WKG_TEST_DISPOSABLE": "0"},
        {"WKG_RUNTIME_DBNAME": "wk_gateway"},
    ]
    for override in cases:
        for key, value in base.items():
            monkeypatch.setenv(key, value)
        for key, value in override.items():
            monkeypatch.setenv(key, value)
        with pytest.raises(IsolatedDbError, match="TEST_DB_UNSAFE"):
            isolated_dsn()


def test_conftest_does_not_read_project_env():
    text = open(os.path.join(os.path.dirname(__file__), "conftest.py"), encoding="utf-8").read()
    assert "_load_env" not in text
    assert ' / ".env"' not in text
