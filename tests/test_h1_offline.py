"""Isolated CLI and management approval checks. Use only in a disposable Python test environment.

Run python -m pytest -q tests/test_h1_offline.py from the project root with test dependencies installed.
Never reads a workspace configuration. No registry, database or upstream is required.
"""

import io
import json
import os
import secrets
import socket
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx
import pytest

from wkg.cli import main


@pytest.mark.parametrize(
    "action", ["instance-check", "workspace-resolve", "workspace-ensure-key", "resource-handoff"]
)
@pytest.mark.parametrize(
    "case",
    [
        "not_approved",
        "old_run",
        "expired",
        "missing_expiry",
        "url_drift",
        "invalid_expiry",
        "naive_expiry",
        "missing_target",
        "bad_url",
        "no_url",
        "wrong_digest",
        "unpinned",
        "duplicated",
        "invalid_action",
        "wrong_scope",
        "truthy",
        "valid",
    ],
)
def test_block_before_login(action, case, tmp_path, monkeypatch, capsys):
    for k in list(os.environ):
        if k.startswith(("WEKNORA_", "WKG_", "MODEL_", "PG")):
            monkeypatch.delenv(k, raising=False)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("WKG_CANDIDATE_DIGEST", "a" * 64)
    target = tmp_path / "synthetic.env"
    permit = tmp_path / "mock-only.json"
    unused = tmp_path / "no-registry.json"
    url = "https://one.example.invalid"
    target.write_text(
        f"WEKNORA_BASE_URL={url}\n"
        "WEKNORA_ADMIN_USERNAME=operator@example.invalid\n"
        f"WEKNORA_ADMIN_PASSWORD={secrets.token_hex(16)}\n"
        f"WEKNORA_PLATFORM_API_KEY={secrets.token_hex(16)}\n",
        encoding="utf-8",
    )
    target.chmod(0o600)
    record = {
        "run_id": "test",
        "approved": True,
        "live_read": True,
        "actions": ["read", "resource"] if action == "resource-handoff" else ["read"],
        "actor_ref": "unit-test",
        "approval_ref": "local-synthetic-test",
        "candidate_ref": "a" * 64,
        "target_ref": "local-fixture",
        "config_version": "local-fixture",
        "environment_ref": "local-fixture",
        "base_url": url,
        "expires_at": (datetime.now(UTC) + timedelta(minutes=1)).isoformat(),
    }
    if case == "not_approved":
        record["approved"] = False
    elif case == "old_run":
        record["run_id"] = "other"
    elif case == "expired":
        record["expires_at"] = "2000-01-01T00:00:00Z"
    elif case == "missing_expiry":
        del record["expires_at"]
    elif case == "url_drift":
        record["base_url"] = "https://two.example.invalid"
    elif case == "invalid_expiry":
        record["expires_at"] = "not-a-time"
    elif case == "naive_expiry":
        record["expires_at"] = "2099-01-01T00:00:00"
    elif case == "bad_url":
        record["base_url"] = "https://one.example.invalid:65536"
    elif case == "no_url":
        del record["base_url"]
    elif case == "missing_target":
        del record["target_ref"]
    elif case == "wrong_digest":
        record["candidate_ref"] = "b" * 64
    elif case == "unpinned":
        monkeypatch.delenv("WKG_CANDIDATE_DIGEST")
    elif case == "invalid_action":
        record["actions"].append("unsupported")
    elif case == "wrong_scope":
        record["actions"] = ["provision"]
    elif case == "truthy":
        record["live_read"] = "true"
    elif case == "valid":
        record["base_url"] += "/api/v1/"
    content = json.dumps(record)
    if case == "duplicated":
        content = '{"approved":false,' + content[1:]
    permit.write_text(content, encoding="utf-8")
    permit.chmod(0o600)
    seen = []

    def offline(self, request):
        seen.append(request.url.path)
        return httpx.Response(403, json={"success": False})

    def no_socket(*args, **kwargs):
        seen.append("unexpected_network")
        raise AssertionError("The CLI must stop before network access")

    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", offline)
    monkeypatch.setattr(socket, "getaddrinfo", no_socket)
    monkeypatch.setattr(socket.socket, "connect", no_socket)
    args = [
        "wkg",
        action,
        "--env-file",
        str(target),
        "--run-id",
        "test",
        "--approval-file",
        str(permit),
    ]
    if action == "resource-handoff":
        args += ["--mapping-file", str(unused), "--space-name", "synthetic", "--user-id", "test"]
    if action == "workspace-ensure-key":
        args += ["--registry-file", str(unused)]
    monkeypatch.setattr(sys, "argv", args)
    payload = b'{"email":"employee@example.invalid"}'
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(payload)))
    with pytest.raises(SystemExit) as stopped:
        main()
    stdout, stderr = capsys.readouterr()
    if case == "valid":
        assert seen == ["/api/v1/auth/login"]
        assert stopped.value.code == 1
        assert not unused.exists()
        return
    assert not seen, "Approval must be checked before login"
    assert stopped.value.code == 3
    assert not stdout
    assert json.loads(stderr).get("code") in {
        "WAIT_MANUAL_CONFIG",
        "CONFIG_DRIFT",
        "SCOPE_NOT_APPROVED",
        "SCOPE_DENIED",
        "WAIT_RESOURCE_APPROVAL",
    }
    assert not Path(unused).exists()


@pytest.mark.parametrize("stage", ["after_resolve", "before_post", "after_lock"])
def test_approval_change_between_resolution_and_issue(tmp_path, monkeypatch, stage):
    from contextlib import contextmanager

    from test_workspace import Directory, _approval, _write_env

    from wkg.bootstrap import ensure_workspace_key
    from wkg.infrastructure import workspace as storage

    for k in ("WKG_DATABASE_URL", "WKG_DATABASE_URL_FILE", "WKG_RUN_ID"):
        monkeypatch.delenv(k, raising=False)
    env = _write_env(tmp_path / "fake.env")
    registry = tmp_path / "registry.json"
    permit = _approval(tmp_path / "permit.json", actions=["read", "provision"])
    previous = storage.target_lock

    @contextmanager
    def lock(*args):
        with previous(*args):
            if stage == "after_lock":
                env.write_text(env.read_text().replace("https://kb.example", "https://other.invalid"))
            yield

    monkeypatch.setattr(storage, "target_lock", lock)

    class ChangeDuringWork(Directory):
        logins = 0

        def handle_request(self, req):
            if req.url.path.endswith("auth/login"):
                self.logins += 1
            if (stage == "after_resolve" and req.headers.get("x-api-key")) or (
                stage == "before_post" and self.logins == 3
            ):
                _approval(permit, actions=["read"])
            return super().handle_request(req)

    transport = ChangeDuringWork()
    body, code = ensure_workspace_key(
        env,
        {"email": "staff@example.com"},
        "run-1",
        permit,
        transport=transport,
        registry_file=registry,
        simulate=True,
    )
    assert (code, body["code"]) == (3, "CONFIG_DRIFT")
    assert transport.key_posts == 0 and not registry.exists()
    assert not list(tmp_path.glob("*.op"))
    if stage == "before_post":
        assert transport.logins == 3
    else:
        assert transport.logins == 1


@pytest.mark.parametrize(
    "change,expected",
    [
        ({"expires_at": None}, "WAIT_MANUAL_CONFIG"),
        ({"base_url": "https://other.invalid"}, "CONFIG_DRIFT"),
        ({"candidate_ref": "b" * 64}, "SCOPE_NOT_APPROVED"),
        ({"actions": ["read"]}, "SCOPE_DENIED"),
    ],
)
def test_admin_runtime_same_guard(tmp_path, monkeypatch, change, expected):
    from test_workspace import _approval, _write_env

    from wkg.bootstrap import runtime
    from wkg.domain.common import Error

    env = _write_env(tmp_path / "fake.env")
    fields = dict(live_read=True, candidate_ref="a" * 64, actions=["read", "model.configure"])
    permit = _approval(tmp_path / "permit.json", **(fields | change))
    monkeypatch.setenv("WKG_ADMIN_ENV_FILE", str(env))
    monkeypatch.setenv("WKG_APPROVAL_FILE", str(permit))
    monkeypatch.setenv("WKG_RUN_ID", "run-1")
    monkeypatch.setenv("WKG_CANDIDATE_DIGEST", "a" * 64)
    with pytest.raises(Error) as exc:
        runtime("model.configure")
    assert exc.value.code == expected


def test_expiry_after_successful_post_preserves_candidate_without_reissue(tmp_path, monkeypatch):
    from test_workspace import Directory, _approval, _write_env

    from wkg.bootstrap import ensure_workspace_key

    for key in ("WKG_DATABASE_URL", "WKG_DATABASE_URL_FILE"):
        monkeypatch.delenv(key, raising=False)
    env = _write_env(tmp_path / "test.env")
    permit = _approval(tmp_path / "test.json", actions=["read", "provision"])
    registry = tmp_path / "registry.json"

    class ExpireAfterPost(Directory):
        def handle_request(self, req):
            reply = super().handle_request(req)
            if req.url.path.endswith("/api-keys") and req.method == "POST":
                _approval(permit, actions=["read", "provision"], expires_at="2001-01-01T00:00:00Z")
            return reply

    directory = ExpireAfterPost()

    def ensure():
        return ensure_workspace_key(
            env,
            {"email": "staff@example.com"},
            "run-1",
            permit,
            transport=directory,
            simulate=True,
            registry_file=registry,
        )

    body, code = ensure()
    assert code == 3 and body["code"] == "WAIT_MANUAL_CONFIG"
    assert directory.key_posts == 1
    assert json.loads(next(tmp_path.glob("*.op")).read_bytes())["stage"] == "KEY_STORED"
    (candidate,) = json.loads(registry.read_bytes()).values()
    assert candidate["candidate"] is True
    assert not any(r[1].endswith("knowledge-bases") for r in directory.calls)
    _approval(permit, actions=["read", "provision"])
    body, code = ensure()
    assert code == 0 and body["code"] == "KEY_REUSED" and directory.key_posts == 1
