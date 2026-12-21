"""Onboard HTTP contract against isolated PostgreSQL and a synthetic directory."""

import json
from datetime import timedelta

import httpx
import pytest
from fastapi.testclient import TestClient
from test_workspace import Directory, _approval, _write_env

from wkg.domain.common import now
from wkg.infrastructure.admin_auth import generate
from wkg.server import app

A = "/api/v1/admin"


class OnboardDirectory(Directory):
    def __init__(self, **opts):
        super().__init__(**opts)
        self.created = []

    def handle_request(self, request):
        path = request.url.path
        if path.endswith("/system/admin/users/create"):
            self.user_posts += 1
            body = json.loads(request.content.decode() or "{}")
            user = {
                "id": "u-new",
                "email": body["email"],
                "username": body["username"],
                "is_active": True,
                "tenant_id": 909,
            }
            self.created.append(user)
            self.opts["users"] = list(self.opts.get("users") or []) + [user]
            self.opts["members"] = [
                {"user_id": "u-new", "status": "active", "role": "owner"},
                {"user_id": "admin-1", "status": "active", "role": "owner"},
            ]
            self.opts["probe_tenant"] = 909
            return httpx.Response(
                201,
                json={"user": {"id": "u-new", "email": body["email"]}, "generated_password": "hide"},
            )
        return super().handle_request(request)


@pytest.fixture
def onboard_client(database, monkeypatch, tmp_path):
    env = _write_env(tmp_path / "ops.env")
    approval = _approval(
        tmp_path / "approval.json",
        actions=["read", "provision", "bind", "user.create"],
        live_read=True,
        candidate_ref="a" * 64,
        base_url="https://kb.example",
        expires_at=(now() + timedelta(hours=1)).isoformat(),
    )
    secret = generate()
    policy = tmp_path / "admin.json"
    row = dict(
        sha256=secret["sha256"],
        actor="ops",
        actions=[
            "workspace.onboard",
            "workspace.ensure",
            "workspace.resolve",
            "user.create",
            "resource.status",
        ],
        enabled=True,
        expires_at=(now() + timedelta(hours=1)).isoformat(),
        emails=["staff@example.com", "new@example.com"],
        subjects=[],
        connections=["*"],
        apps=[],
        independent_spaces=[],
        users=[],
        onboarding_targets=[
            dict(
                target_ref="test-instance",
                employee_ref="emp-new",
                email="new@example.com",
                username="newstaff",
                create_if_missing=True,
            )
        ],
    )
    policy.write_text(json.dumps({"clients": [row]}), encoding="utf-8")
    if __import__("os").name == "posix":
        policy.chmod(0o600)
    registry = tmp_path / "registry.json"
    registry.write_text("{}", encoding="utf-8")
    if __import__("os").name == "posix":
        registry.chmod(0o600)
    for key, value in dict(
        WKG_APPROVAL_FILE=approval,
        WKG_RUN_ID="run-1",
        WKG_CANDIDATE_DIGEST="a" * 64,
        WKG_ADMIN_ENV_FILE=env,
        WKG_REGISTRY=registry,
        WKG_ADMIN_POLICY_FILE=policy,
    ).items():
        monkeypatch.setenv(key, str(value))
    transport = OnboardDirectory()
    original = httpx.HTTPTransport.handle_request

    def send(self, request):
        if request.url.host == "kb.example":
            return transport.handle_request(request)
        return original(self, request)

    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", send)
    with TestClient(app) as client:
        yield client, secret["admin_key"], transport, row, policy


def _post(client, token, path, body, idem=None):
    headers = {"Authorization": "Bearer " + token, "Content-Type": "application/json"}
    if idem:
        headers["Idempotency-Key"] = idem
    return client.post(A + path, json=body, headers=headers)


def test_resolve_does_not_create_missing_user(onboard_client):
    client, token, transport, *_ = onboard_client
    transport.opts["users"] = []
    response = _post(client, token, "/workspaces/resolve", {"email": "new@example.com"})
    assert response.json()["code"] == "USER_NOT_FOUND"
    assert transport.user_posts == 0


def test_onboard_requires_idempotency_key(onboard_client):
    client, token, *_ = onboard_client
    response = _post(client, token, "/workspaces/onboard", {"email": "staff@example.com"})
    body = response.json()
    assert body["complete"] is False
    assert body["code"] in {"INPUT_INVALID", "IDEMPOTENCY_REQUIRED"}
    assert set(body) <= {"request_id", "code", "complete"}


def test_onboard_existing_user_binds_without_create(onboard_client):
    client, token, transport, *_ = onboard_client
    response = _post(
        client, token, "/workspaces/onboard", {"email": "staff@example.com"}, idem="op-exist-1"
    )
    body = response.json()
    assert response.status_code == 200, response.text
    assert body["code"] == "CONNECTION_BOUND"
    assert body["complete"] is True
    assert body["user_status"] == "EXISTING"
    assert body["knowledge_write_authorized"] is False
    assert transport.user_posts == 0
    assert transport.key_posts == 1
    replay = _post(
        client, token, "/workspaces/onboard", {"email": "staff@example.com"}, idem="op-exist-1"
    )
    assert replay.json()["connection_ref"] == body["connection_ref"]
    assert transport.key_posts == 1


def test_onboard_missing_user_without_target_waits_for_username(onboard_client):
    client, token, transport, row, policy = onboard_client
    transport.opts["users"] = []
    row["onboarding_targets"] = []
    policy.write_text(json.dumps({"clients": [row]}), encoding="utf-8")
    response = _post(
        client, token, "/workspaces/onboard", {"email": "new@example.com"}, idem="op-miss-1"
    )
    assert response.json()["code"] == "WAIT_TRUSTED_USERNAME"
    assert transport.user_posts == 0
    assert transport.key_posts == 0


def test_onboard_creates_missing_user_once(onboard_client):
    client, token, transport, *_ = onboard_client
    transport.opts["users"] = []
    response = _post(
        client, token, "/workspaces/onboard", {"email": "new@example.com"}, idem="op-new-1"
    )
    body = response.json()
    assert response.status_code == 200, response.text
    assert body["code"] == "CONNECTION_BOUND"
    assert body["user_status"] == "CREATED"
    assert body["complete"] is True
    assert transport.user_posts == 1
    assert "hide" not in response.text
    replay = _post(
        client, token, "/workspaces/onboard", {"email": "new@example.com"}, idem="op-new-1"
    )
    assert replay.json()["user_id"] == body["user_id"]
    assert transport.user_posts == 1
    status = _post(client, token, "/resources/status", {"kind": "operation", "id": "op-new-1"})
    assert status.status_code == 200
    assert status.json()["op"] == "op-new-1"


def test_onboard_same_key_different_email_conflicts(onboard_client):
    client, token, transport, *_ = onboard_client
    first = _post(
        client, token, "/workspaces/onboard", {"email": "staff@example.com"}, idem="op-conflict-1"
    )
    assert first.json()["code"] == "CONNECTION_BOUND"
    second = _post(
        client, token, "/workspaces/onboard", {"email": "new@example.com"}, idem="op-conflict-1"
    )
    assert second.json()["code"] == "IDEMPOTENCY_CONFLICT"
    assert transport.user_posts == 0


def test_onboard_without_bind_does_not_create_or_issue(onboard_client, tmp_path, monkeypatch):
    client, token, transport, *_ = onboard_client
    approval = tmp_path / "approval.json"
    body = json.loads(approval.read_text(encoding="utf-8"))
    body["actions"] = ["read", "provision", "user.create"]
    approval.write_text(json.dumps(body), encoding="utf-8")
    transport.opts["users"] = []
    response = _post(
        client, token, "/workspaces/onboard", {"email": "new@example.com"}, idem="op-nobind-1"
    )
    assert response.json()["code"] == "WAIT_BIND_APPROVAL"
    assert transport.user_posts == 0
    assert transport.key_posts == 0


def test_onboard_does_not_publish_grant_or_business_key(onboard_client):
    from wkg.infrastructure.database import db

    client, token, *_ = onboard_client
    with db() as c:
        before_grants = c.execute("SELECT count(*) AS n FROM grants").fetchone()["n"]
        before_keys = c.execute("SELECT count(*) AS n FROM business_keys").fetchone()["n"]
    response = _post(
        client, token, "/workspaces/onboard", {"email": "staff@example.com"}, idem="op-nogrant-1"
    )
    assert response.json()["code"] == "CONNECTION_BOUND"
    with db() as c:
        grants = c.execute("SELECT count(*) AS n FROM grants").fetchone()["n"]
        keys = c.execute("SELECT count(*) AS n FROM business_keys").fetchone()["n"]
    assert grants == before_grants and keys == before_keys
    denied = client.post("/api/v1/knowledge/bases", json={})
    assert denied.status_code in {401, 403}
