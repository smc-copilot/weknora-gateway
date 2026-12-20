"""Isolated test-database guards. No project .env fallback."""

import os

import pytest

from scripts.testdb import TestDbUnsafe as IsolatedDbError
from scripts.testdb import isolate_process_env, isolated_dsn, reset_public


def test_runtime_dsn_is_not_accepted(monkeypatch):
    monkeypatch.delenv("WKG_TEST_DATABASE_URL", raising=False)
    monkeypatch.setenv("DATABASE_URL", "postgresql://runtime@localhost/wkg_runtime")
    monkeypatch.setenv("WKG_DATABASE_URL", "postgresql://runtime@localhost/wkg_runtime")
    with pytest.raises(IsolatedDbError, match="TEST_DB_REQUIRED"):
        isolated_dsn()


def test_file_dsn_conflict_is_rejected(monkeypatch, tmp_path):
    path = tmp_path / "dsn"
    path.write_text("postgresql://runtime@localhost/wkg_runtime", encoding="utf-8")
    monkeypatch.setenv("WKG_TEST_DATABASE_URL", "postgresql://tester@localhost/wk_gateway_ph01_test")
    monkeypatch.setenv("WKG_TEST_DBNAME", "wk_gateway_ph01_test")
    monkeypatch.setenv("WKG_TEST_ROLE", "tester")
    monkeypatch.setenv("WKG_TEST_CLUSTER", "localhost")
    monkeypatch.setenv("WKG_TEST_DISPOSABLE", "1")
    monkeypatch.setenv("WKG_RUNTIME_DBNAME", "wk_gateway")
    monkeypatch.setenv("WKG_DATABASE_URL_FILE", str(path))
    with pytest.raises(IsolatedDbError, match="TEST_DB_UNSAFE"):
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
        WKG_TEST_DATABASE_URL="postgresql://tester@localhost/wk_gateway_ph01_test",
        WKG_TEST_DBNAME="wk_gateway_ph01_test",
        WKG_TEST_ROLE="tester",
        WKG_TEST_CLUSTER="localhost",
        WKG_TEST_DISPOSABLE="1",
        WKG_RUNTIME_DBNAME="wk_gateway",
    )
    cases = [
        {"WKG_TEST_DBNAME": "other_db"},
        {"WKG_TEST_CLUSTER": "other-host"},
        {"WKG_TEST_ROLE": "other_role"},
        {"WKG_TEST_DISPOSABLE": "0"},
        {"WKG_RUNTIME_DBNAME": "wk_gateway_ph01_test"},
    ]
    for override in cases:
        for key, value in base.items():
            monkeypatch.setenv(key, value)
        for key, value in override.items():
            monkeypatch.setenv(key, value)
        with pytest.raises(IsolatedDbError, match="TEST_DB_UNSAFE"):
            isolated_dsn()


def test_reset_refuses_before_connect_on_mismatch(monkeypatch):
    monkeypatch.setenv("WKG_TEST_DATABASE_URL", "postgresql://tester@localhost/wk_gateway")
    monkeypatch.setenv("WKG_TEST_DBNAME", "wk_gateway")
    monkeypatch.setenv("WKG_TEST_ROLE", "tester")
    monkeypatch.setenv("WKG_TEST_CLUSTER", "localhost")
    monkeypatch.setenv("WKG_TEST_DISPOSABLE", "1")
    monkeypatch.setenv("WKG_RUNTIME_DBNAME", "wk_gateway")
    with pytest.raises(IsolatedDbError, match="TEST_DB_UNSAFE"):
        reset_public("postgresql://tester@localhost/wk_gateway")


def test_isolate_process_env_strips_runtime_sources():
    env = {
        "DATABASE_URL": "postgresql://runtime/wk_gateway",
        "WKG_DATABASE_URL": "postgresql://runtime/wk_gateway",
        "WKG_DATABASE_URL_FILE": "dsn",
        "PGHOST": "localhost",
        "WKG_MASTER_KEY": "secret",
        "WKG_REGISTRY": "registry.json",
        "WEKNORA_ADMIN_PASSWORD": "secret",
        "WKG_TEST_DBNAME": "wk_gateway_ph01_test",
    }
    isolate_process_env(env)
    assert "DATABASE_URL" not in env
    assert "WKG_DATABASE_URL" not in env
    assert "WKG_MASTER_KEY" not in env
    assert env["WKG_TEST_DBNAME"] == "wk_gateway_ph01_test"


def test_conftest_does_not_read_project_env():
    text = open(os.path.join(os.path.dirname(__file__), "conftest.py"), encoding="utf-8").read()
    assert "_load_env" not in text
    assert ' / ".env"' not in text
    assert "TRUNCATE workspace_ops" not in text
    assert "isolate_workspace_ops" not in text


def test_setting_does_not_fall_back_to_database_url(monkeypatch):
    from wkg.infrastructure.database import setting

    monkeypatch.delenv("WKG_DATABASE_URL", raising=False)
    monkeypatch.delenv("WKG_DATABASE_URL_FILE", raising=False)
    monkeypatch.setenv("DATABASE_URL", "postgresql://runtime@localhost/wk_gateway")
    assert setting("WKG_DATABASE_URL") in (None, "")
