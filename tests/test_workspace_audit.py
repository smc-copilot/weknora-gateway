"""A01 registry source classification and later local audit checks."""

import json
import os
from pathlib import Path

import pytest

from wkg.domain.common import Error


def _private(path, payload="{}"):
    path.write_text(payload, encoding="utf-8")
    if os.name == "posix":
        path.chmod(0o600)
    return path


def test_registry_source_distinguishes_unset_missing_empty_and_loaded(tmp_path, monkeypatch):
    from wkg.infrastructure.registry_source import resolve_registry_source

    monkeypatch.delenv("WKG_REGISTRY", raising=False)
    unset = resolve_registry_source(None)
    assert unset.origin == "UNSET" and unset.state == "UNSET" and unset.data == {}

    missing = tmp_path / "missing.json"
    gone = resolve_registry_source(str(missing))
    assert gone.origin == "CLI" and gone.state == "NOT_FOUND"

    empty = _private(tmp_path / "empty.json", "{}")
    loaded_empty = resolve_registry_source(str(empty))
    assert loaded_empty.state == "EMPTY" and loaded_empty.data == {}

    filled = _private(tmp_path / "filled.json", json.dumps({"proof-1": {"space_ref": "701"}}))
    loaded = resolve_registry_source(str(filled))
    assert loaded.state == "LOADED" and "proof-1" in loaded.data


def test_explicit_cli_path_does_not_fall_back_to_env(tmp_path, monkeypatch):
    from wkg.infrastructure.registry_source import resolve_registry_source

    env_file = _private(tmp_path / "env.json", json.dumps({"from": "env"}))
    monkeypatch.setenv("WKG_REGISTRY", str(env_file))
    missing = tmp_path / "cli-missing.json"
    source = resolve_registry_source(str(missing))
    assert source.origin == "CLI" and source.state == "NOT_FOUND"
    assert source.data == {}


def test_cli_and_env_must_be_the_same_file(tmp_path, monkeypatch):
    from wkg.infrastructure.registry_source import resolve_registry_source

    left = _private(tmp_path / "left.json", "{}")
    right = _private(tmp_path / "right.json", "{}")
    monkeypatch.setenv("WKG_REGISTRY", str(right))
    with pytest.raises(Error) as caught:
        resolve_registry_source(str(left))
    assert caught.value.code == "REGISTRY_SOURCE_CONFLICT"


def test_invalid_registry_json_is_unreadable(tmp_path, monkeypatch):
    from wkg.infrastructure.registry_source import resolve_registry_source

    monkeypatch.delenv("WKG_REGISTRY", raising=False)
    bad = _private(tmp_path / "bad.json", "{")
    source = resolve_registry_source(str(bad))
    assert source.state == "UNREADABLE"


def test_windows_private_acl_rejects_world_readable(tmp_path):
    from wkg.infrastructure.database import assert_private

    path = tmp_path / "secret.json"
    path.write_text("{}", encoding="utf-8")
    if os.name == "posix":
        path.chmod(0o644)
        with pytest.raises(Error) as caught:
            assert_private(path)
        assert caught.value.code == "PRIVATE_FILE"
        path.chmod(0o600)
        assert_private(path)
        return
    import subprocess

    subprocess.run(
        ["icacls", str(path), "/grant", "Everyone:(R)"],
        check=True,
        capture_output=True,
        text=True,
    )
    with pytest.raises(Error) as caught:
        assert_private(path)
    assert caught.value.code == "PRIVATE_FILE"


def test_workspace_audit_is_read_only_and_matches_seeded_chain(
    tmp_path, database, upstream, monkeypatch
):
    from conftest import seed

    # Keep the positive fixture unique without deleting other cases' connections.
    from wkg.domain.common import uid
    from wkg.infrastructure.custody_audit import audit_workspace

    file = Path(os.environ["WKG_REGISTRY"])
    item = json.loads(file.read_bytes())["A"]
    item["instance_id"] = uid()
    file.write_text(json.dumps({"A": item}), encoding="utf-8")
    account = seed("A")
    monkeypatch.setenv("WKG_REGISTRY", os.environ["WKG_REGISTRY"])
    before = Path(os.environ["WKG_REGISTRY"]).read_bytes()
    report, code = audit_workspace(
        {"business_key_id": account["k"], "expected_space_ref": "1"},
        registry_file=os.environ["WKG_REGISTRY"],
    )
    assert Path(os.environ["WKG_REGISTRY"]).read_bytes() == before
    assert report["remote_checked"] is False
    assert report["db_target_match"] is True
    assert report["business_chain_match"] is True
    assert report["bound_ok"] is True
    assert report["same_entry"] is True
    assert report["consistency"] == "LOCAL_MATCH"
    assert code == 0
    dumped = json.dumps(report)
    assert "native-A" not in dumped
    assert account["token"] not in dumped


def test_workspace_audit_missing_key_exits_input_error(database):
    from wkg.infrastructure.custody_audit import audit_workspace

    report, code = audit_workspace({}, registry_file=None)
    assert code == 1
    assert report["code"] == "INPUT_INVALID"
