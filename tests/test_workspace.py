"""Offline email-to-workspace resolution. Synthetic upstream only."""

import json
import os
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest

from wkg.bootstrap import check_instance, ensure_workspace_key, resolve_workspace
from wkg.domain.workspace import parse_email_input


def _write_env(path):
    path.write_text(
        "WEKNORA_BASE_URL=https://kb.example\n"
        "WEKNORA_ADMIN_USERNAME=admin@example.com\n"
        "WEKNORA_ADMIN_PASSWORD=secret-value\n"
        "WEKNORA_PLATFORM_API_KEY=platform-sim\n",
        encoding="utf-8",
    )
    if os.name == "posix":
        path.chmod(0o600)
    return path


def _approval(path, actions=None, **extra):
    body = dict(
        run_id="run-1",
        approved=True,
        actions=actions or ["read"],
        environment_ref="test",
        candidate_ref="c1",
        base_url="https://kb.example",
        expires_at=(datetime.now(UTC) + timedelta(hours=1)).isoformat(),
        approval_ref="test-only",
        config_version="test-1",
        target_ref="test-instance",
        live_read=False,
        actor_ref="tester",
        issue_scope={"mode": "all"},
    )
    body.update(extra)
    path.write_text(json.dumps(body), encoding="utf-8")
    return path


class Directory(httpx.BaseTransport):
    def __init__(self, **opts):
        self.opts = opts
        self.calls = []
        self.key_posts = 0
        self.tenant_posts = 0
        self.user_posts = 0

    def handle_request(self, request):
        path = request.url.path
        query = parse_qs(urlsplit(str(request.url)).query)
        self.calls.append((request.method, path, dict(request.headers), query))
        if path.endswith("/auth/login"):
            return httpx.Response(200, json={"success": True, "token": "jwt-sim"})
        if path.endswith("/auth/me"):
            if request.headers.get("authorization"):
                return httpx.Response(
                    200,
                    json={
                        "success": True,
                        "data": {
                            "user": {
                                "id": "admin-1",
                                "is_system_admin": True,
                                "can_access_all_tenants": self.opts.get("cross_tenant", True),
                            }
                        },
                    },
                )
            api_key = request.headers.get("x-api-key")
            if api_key and api_key != "platform-sim":
                if self.opts.get("probe_me_fail"):
                    return httpx.Response(200, json={"success": False})
                tenant = self.opts.get("probe_tenant")
                if tenant is None and str(api_key).startswith("mock-"):
                    tenant = str(api_key).split("-", 1)[1]
                if tenant is None:
                    users = self.opts.get("users") or [{"tenant_id": 701}]
                    tenant = users[0].get("tenant_id", 701)
                if request.headers.get("x-tenant-id"):
                    return httpx.Response(403, json={"success": False})
                return httpx.Response(
                    200, json={"success": True, "data": {"tenant": {"id": int(tenant)}}}
                )
            tenant = request.headers.get("x-tenant-id") or "1"
            if self.opts.get("platform_mismatch"):
                tenant = "9"
            return httpx.Response(
                200, json={"success": True, "data": {"tenant": {"id": int(tenant)}}}
            )
        if path.endswith("/system/admin/users") and request.method == "GET":
            return self._users(query)
        if path.endswith("/system/admin/users/create"):
            self.user_posts += 1
            return httpx.Response(500, json={"success": False})
        if path.endswith("/tenants") and request.method == "POST":
            self.tenant_posts += 1
            return httpx.Response(500, json={"success": False})
        if path.endswith("/tenants/current"):
            if self.opts.get("target_denied"):
                return httpx.Response(403, json={"success": False})
            tenant = request.headers.get("x-tenant-id")
            return httpx.Response(200, json={"success": True, "data": {"id": int(tenant)}})
        if "/members" in path and request.method == "GET":
            return self._members(query)
        if path.endswith("/api-principal-config"):
            if self.opts.get("mode_unknown"):
                return httpx.Response(404, json={"success": False})
            return httpx.Response(
                200,
                json={
                    "success": True,
                    "data": {"identity_mode": self.opts.get("identity_mode", "tenant")},
                },
            )
        if path.endswith("/api-keys") and request.method == "GET":
            keys = list(self.opts.get("keys") or []) + list(getattr(self, "issued", []))
            return httpx.Response(200, json={"success": True, "data": keys})
        if path.endswith("/api-keys") and request.method == "POST":
            self.key_posts += 1
            self.last_issue = json.loads(request.content.decode() or "{}")
            if self.opts.get("lost_response"):
                raise httpx.ReadTimeout("lost")
            if self.opts.get("issue_denied"):
                return httpx.Response(403, json={"success": False})
            issued = {
                "id": "k-new",
                "scope_type": "tenant",
                "token": "space-secret",
                "full_access": False,
                "capabilities": self.opts.get("created_capabilities")
                or self.last_issue.get("capabilities")
                or ["retrieve"],
                "knowledge_base_ids": self.last_issue.get("knowledge_base_ids"),
            }
            self.issued = [issued]
            return httpx.Response(201, json={"success": True, "data": issued})
        if path.endswith("/shared-knowledge-bases"):
            return httpx.Response(200, json={"success": True, "data": []})
        if path.endswith("/knowledge-bases"):
            if self.opts.get("probe_status"):
                return httpx.Response(self.opts["probe_status"], json={"success": False})
            fails = self.opts.get("probe_fail_times")
            if fails:
                self.opts["probe_fail_times"] = fails - 1
                return httpx.Response(503, json={"success": False})
            if self.opts.get("probe_business_fail"):
                return httpx.Response(200, json={"success": False, "data": []})
            return httpx.Response(200, json={"success": True, "data": []})
        return httpx.Response(404, json={"success": False})

    def _users(self, query):
        q = (query.get("q") or [""])[0]
        offset = int((query.get("offset") or ["0"])[0])
        limit = int((query.get("limit") or ["50"])[0])
        pages = self.opts.get("user_pages")
        if pages is not None:
            if self.opts.get("page_stall"):
                return httpx.Response(
                    200,
                    json={"users": pages[0], "offset": 0, "limit": limit, "has_more": True},
                )
            index = 0 if offset == 0 else 1
            chunk = pages[index] if index < len(pages) else []
            return httpx.Response(
                200,
                json={
                    "users": chunk,
                    "offset": offset,
                    "limit": limit,
                    "has_more": index + 1 < len(pages),
                },
            )
        users = self.opts.get("users")
        if users is None:
            users = [
                {
                    "id": "u1",
                    "email": "staff@example.com",
                    "is_active": True,
                    "tenant_id": 701,
                    "username": "staff",
                }
            ]
        matched = [row for row in users if q.lower() in str(row.get("email", "")).lower() or q.lower() in str(row.get("username", "")).lower()]
        window = matched[offset : offset + limit]
        return httpx.Response(
            200,
            json={
                "users": window,
                "offset": offset,
                "limit": limit,
                "has_more": offset + limit < len(matched),
            },
        )

    def _members(self, query):
        page = int((query.get("page") or ["1"])[0])
        members = self.opts.get("members")
        if members is None:
            members = [
                {"user_id": "u1", "status": "active", "role": "owner"},
                {"user_id": "admin-1", "status": "active", "role": "owner"},
            ]
        if self.opts.get("member_pages"):
            pages = self.opts["member_pages"]
            chunk = pages[page - 1] if page <= len(pages) else []
            total = sum(len(item) for item in pages)
            return httpx.Response(
                200,
                json={"success": True, "data": {"members": chunk, "total": total, "page": page}},
            )
        return httpx.Response(
            200,
            json={"success": True, "data": {"members": members, "total": len(members), "page": page}},
        )


def _resolve(tmp_path, email="staff@example.com", transport=None, approval=None, mapping=None):
    env = _write_env(tmp_path / "ops.env")
    approval = approval or _approval(tmp_path / "approval.json")
    return resolve_workspace(
        env,
        {"email": email} if email is not None else {},
        "run-1",
        approval,
        transport=transport or Directory(),
        simulate=True,
        mapping_file=mapping,
        registry_file=tmp_path / "registry.json",
    )


def test_parse_email_rejects_extra_fields():
    with pytest.raises(ValueError):
        parse_email_input(b'{"email":"staff@example.com","tenant_id":"701"}')
    with pytest.raises(ValueError):
        parse_email_input(b'{"email":""}')
    assert parse_email_input(b'{"email":" staff@example.com "}') == "staff@example.com"


def test_missing_email_waits(tmp_path):
    body, code = _resolve(tmp_path, email=None)
    assert code == 3 and body["code"] == "WAIT_USER_EMAIL"
    assert body.get("user_id") in (None, "")


def test_resolve_without_mapping_or_registry(tmp_path):
    transport = Directory()
    body, code = _resolve(tmp_path, transport=transport)
    assert code == 0
    assert body["user_id"] == "u1"
    assert body["tenant_id"] == "701"
    assert body["space_verified"] is True
    assert body["key_status"] == "UNKNOWN"
    assert body["consistency"] == "UNKNOWN"
    assert "REGISTRY_NOT_FOUND" in body["reason_codes"]
    assert "operation_id" in body
    assert body["knowledge_write_authorized"] is False
    empty = tmp_path / "registry.json"
    empty.write_text("{}", encoding="utf-8")
    if os.name == "posix":
        empty.chmod(0o600)
    body, code = _resolve(tmp_path, transport=Directory())
    assert code == 0
    assert body["key_status"] == "WAIT_PROVISION_APPROVAL"
    assert transport.tenant_posts == 0 and transport.user_posts == 0 and transport.key_posts == 0
    default_space = [
        call for call in transport.calls if call[1].endswith("/tenants/current") and call[3] == {}
        and call[2].get("x-tenant-id") not in ("701",)
    ]
    assert default_space == []


def test_plus_email_second_page(tmp_path):
    transport = Directory(
        user_pages=[
            [{"id": "other", "email": "plus@example.com.extra", "username": "staff+ops@example.com", "is_active": True, "tenant_id": 1}],
            [{"id": "u2", "email": "staff+ops@example.com", "username": "ops", "is_active": True, "tenant_id": 802}],
        ],
        members=[
            {"user_id": "u2", "status": "active", "role": "owner"},
            {"user_id": "admin-1", "status": "active", "role": "owner"},
        ],
    )
    body, code = _resolve(tmp_path, email="staff+ops@example.com", transport=transport)
    assert code == 0 and body["user_id"] == "u2" and body["tenant_id"] == "802"
    queries = [call[3].get("q", [""])[0] for call in transport.calls if call[1].endswith("/system/admin/users")]
    assert queries[0] == "staff+ops@example.com"
    offsets = [call[3].get("offset", ["0"])[0] for call in transport.calls if call[1].endswith("/system/admin/users")]
    assert "0" in offsets and "50" in offsets


def test_lookup_failures_do_not_write(tmp_path):
    cases = [
        (Directory(users=[]), "USER_NOT_FOUND"),
        (
            Directory(
                users=[
                    {"id": "u1", "email": "staff@example.com", "is_active": True, "tenant_id": 701},
                    {"id": "u9", "email": "staff@example.com", "is_active": True, "tenant_id": 702},
                ]
            ),
            "USER_AMBIGUOUS",
        ),
        (
            Directory(users=[{"id": "u1", "email": "Staff@example.com", "is_active": True, "tenant_id": 701}]),
            "EMAIL_CASE_MISMATCH",
        ),
        (
            Directory(users=[{"id": "u1", "email": "staff@example.com", "is_active": False, "tenant_id": 701}]),
            "USER_DISABLED",
        ),
        (
            Directory(users=[{"id": "u1", "email": "staff@example.com", "is_active": True, "tenant_id": 0}]),
            "USER_HOME_SPACE_MISSING",
        ),
        (Directory(page_stall=True, user_pages=[[{"id": "u1", "email": "x", "is_active": True, "tenant_id": 1}]]), "UPSTREAM_CONTRACT_MISMATCH"),
    ]
    for transport, expected in cases:
        body, code = _resolve(tmp_path, transport=transport)
        assert body["code"] == expected
        assert code in (1, 3)
        assert transport.key_posts == 0 and transport.tenant_posts == 0 and transport.user_posts == 0


def test_owner_and_target_failures(tmp_path):
    body, code = _resolve(
        tmp_path,
        transport=Directory(members=[{"user_id": "u1", "status": "active", "role": "viewer"}]),
    )
    assert body["code"] == "PERSONAL_SPACE_CONFLICT" and code == 3
    body, code = _resolve(tmp_path, transport=Directory(target_denied=True))
    assert body["code"] == "ADMIN_TARGET_DENIED" and code == 1


def test_admin_not_owner_blocks_provision(tmp_path):
    env = _write_env(tmp_path / "ops.env")
    approval = _approval(tmp_path / "approval.json", actions=["read", "provision"])
    transport = Directory(
        members=[{"user_id": "u1", "status": "active", "role": "owner"}],
        cross_tenant=False,
    )
    body, code = ensure_workspace_key(
        env,
        {"email": "staff@example.com"},
        "run-1",
        approval,
        transport=transport,
        simulate=True,
        registry_file=tmp_path / "registry.json",
    )
    assert code == 3 and body["code"] == "WAIT_OWNER"
    assert body["user_id"] == "u1" and body["tenant_id"] == "701"
    assert transport.key_posts == 0


def test_super_admin_can_issue_without_owner_membership(tmp_path):
    env = _write_env(tmp_path / "ops.env")
    approval = _approval(tmp_path / "approval.json", actions=["read", "provision"])
    transport = Directory(members=[{"user_id": "u1", "status": "active", "role": "owner"}])
    body, code = ensure_workspace_key(
        env,
        {"email": "staff@example.com"},
        "run-1",
        approval,
        transport=transport,
        simulate=True,
        registry_file=tmp_path / "registry.json",
    )
    assert code == 0 and body["code"] == "KEY_STORED"
    assert transport.key_posts == 1


def test_read_only_keeps_verified_ids(tmp_path):
    env = _write_env(tmp_path / "ops.env")
    approval = _approval(tmp_path / "approval.json", actions=["read"])
    transport = Directory()
    body, code = ensure_workspace_key(
        env,
        {"email": "staff@example.com"},
        "run-1",
        approval,
        transport=transport,
        simulate=True,
        registry_file=tmp_path / "registry.json",
    )
    assert code == 3 and body["code"] == "WAIT_PROVISION_APPROVAL"
    assert body["user_id"] == "u1" and body["tenant_id"] == "701"
    assert transport.key_posts == 0
    assert not (tmp_path / "registry.json").exists()


def test_provision_reuse_and_concurrency(tmp_path):
    env = _write_env(tmp_path / "ops.env")
    approval = _approval(tmp_path / "approval.json", actions=["read", "provision"])
    transport = Directory()
    registry = tmp_path / "registry.json"
    body, code = ensure_workspace_key(
        env,
        {"email": "staff@example.com"},
        "run-1",
        approval,
        transport=transport,
        simulate=True,
        registry_file=registry,
    )
    assert code == 0 and body["code"] in ("KEY_ISSUED", "CONNECTION_BOUND", "KEY_STORED")
    assert body["key_id"] == "k-new"
    assert transport.key_posts == 1
    stored = json.loads(registry.read_text(encoding="utf-8"))
    assert stored
    proof = next(iter(stored))
    assert stored[proof]["space_ref"] == "701"
    assert stored[proof]["api_key"] == "space-secret"
    body, code = ensure_workspace_key(
        env,
        {"email": "staff@example.com"},
        "run-1",
        approval,
        transport=transport,
        simulate=True,
        registry_file=registry,
    )
    assert code == 0 and body["code"] in ("KEY_REUSED", "CONNECTION_BOUND")
    assert transport.key_posts == 1


def test_simulate_requires_transport(tmp_path):
    env = _write_env(tmp_path / "ops.env")
    approval = _approval(tmp_path / "approval.json")
    body, code = resolve_workspace(
        env,
        {"email": "staff@example.com"},
        "run-1",
        approval,
        transport=None,
        simulate=True,
    )
    assert code == 3 and body["code"] == "SIMULATION_TRANSPORT_REQUIRED"


def test_reuse_requires_remote_key_and_probe(tmp_path):
    env = _write_env(tmp_path / "ops.env")
    approval = _approval(tmp_path / "approval.json", actions=["read", "provision"])
    registry = tmp_path / "registry.json"
    registry.touch(mode=0o600,exist_ok=True)
    registry.write_text(
        json.dumps(
            {
                "proof-701": {
                    "space_ref": "701",
                    "user_id": "u1",
                    "purpose": "gateway",
                    "api_key": "space-secret",
                    "key_id": "k-missing",
                }
            }
        ),
        encoding="utf-8",
    )
    body, code = ensure_workspace_key(
        env,
        {"email": "staff@example.com"},
        "run-1",
        approval,
        transport=Directory(),
        simulate=True,
        registry_file=registry,
    )
    assert code == 3 and body["code"] == "KEY_RECONCILIATION_REQUIRED"


def test_unknown_key_requires_reconciliation(tmp_path):
    env = _write_env(tmp_path / "ops.env")
    approval = _approval(tmp_path / "approval.json", actions=["read", "provision"])
    transport = Directory(keys=[{"id": "k-old", "name": "gateway", "scope_type": "tenant"}])
    body, code = ensure_workspace_key(
        env,
        {"email": "staff@example.com"},
        "run-1",
        approval,
        transport=transport,
        simulate=True,
        registry_file=tmp_path / "registry.json",
    )
    assert code == 3 and body["code"] == "KEY_RECONCILIATION_REQUIRED"
    assert transport.key_posts == 0


def test_lost_issue_response_is_unknown(tmp_path):
    env = _write_env(tmp_path / "ops.env")
    approval = _approval(tmp_path / "approval.json", actions=["read", "provision"])
    transport = Directory(lost_response=True)
    body, code = ensure_workspace_key(
        env,
        {"email": "staff@example.com"},
        "run-1",
        approval,
        transport=transport,
        simulate=True,
        registry_file=tmp_path / "registry.json",
    )
    assert code == 1 and body["code"] == "PROVISION_UNKNOWN"
    body, code = ensure_workspace_key(
        env,
        {"email": "staff@example.com"},
        "run-1",
        approval,
        transport=transport,
        simulate=True,
        registry_file=tmp_path / "registry.json",
    )
    assert transport.key_posts == 1
    assert body["code"] == "PROVISION_UNKNOWN"


def test_outputs_redact_secrets(tmp_path):
    body, code = _resolve(tmp_path)
    dumped = json.dumps(body)
    assert "secret-value" not in dumped
    assert "jwt-sim" not in dumped
    assert "platform-sim" not in dumped
    assert "staff@example.com" not in dumped
    assert "space-secret" not in dumped


def test_instance_check_without_email_waits_for_email(tmp_path):
    env = _write_env(tmp_path / "ops.env")
    approval = _approval(tmp_path / "bare.json")
    body, code = check_instance(
        env, None, "run-1", approval, transport=Directory(), simulate=True
    )
    assert code == 3 and body["code"] == "WAIT_USER_EMAIL"


def test_two_employees_isolated(tmp_path):
    users = [
        {"id": "u1", "email": "a@example.com", "is_active": True, "tenant_id": 701},
        {"id": "u2", "email": "b@example.com", "is_active": True, "tenant_id": 802},
    ]
    first, code1 = _resolve(
        tmp_path,
        email="a@example.com",
        transport=Directory(
            users=users,
            members=[
                {"user_id": "u1", "status": "active", "role": "owner"},
                {"user_id": "admin-1", "status": "active", "role": "owner"},
            ],
        ),
    )
    second_dir = tmp_path / "b"
    second_dir.mkdir()
    second, code2 = _resolve(
        second_dir,
        email="b@example.com",
        transport=Directory(
            users=users,
            members=[
                {"user_id": "u2", "status": "active", "role": "owner"},
                {"user_id": "admin-1", "status": "active", "role": "owner"},
            ],
        ),
    )
    assert code1 == 0 and first["tenant_id"] == "701"
    assert code2 == 0 and second["tenant_id"] == "802"


def _bind_env(monkeypatch, registry, transport):
    original = httpx.HTTPTransport.handle_request

    def send(self, request):
        if request.url.host == "kb.example":
            return transport.handle_request(request)
        return original(self, request)

    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", send)
    monkeypatch.setenv("WKG_REGISTRY", str(registry))


def test_unrelated_remote_keys_do_not_block_provision(tmp_path):
    env = _write_env(tmp_path / "ops.env")
    approval = _approval(tmp_path / "approval.json", actions=["read", "provision"])
    transport = Directory(
        keys=[{"id": "k-other", "name": "octop-new-a-query", "scope_type": "tenant"}]
    )
    registry = tmp_path / "registry.json"
    body, code = ensure_workspace_key(
        env,
        {"email": "staff@example.com"},
        "run-1",
        approval,
        transport=transport,
        simulate=True,
        registry_file=registry,
    )
    assert code == 0 and body["code"] == "KEY_STORED"
    assert transport.key_posts == 1
    assert transport.last_issue["name"] == "gateway"


def test_ensure_without_bind_does_not_write_connection(tmp_path, database, monkeypatch):
    from wkg.infrastructure.database import db

    env = _write_env(tmp_path / "ops.env")
    approval = _approval(tmp_path / "approval.json", actions=["read", "provision"])
    transport = Directory()
    registry = tmp_path / "registry.json"
    _bind_env(monkeypatch, registry, transport)
    with db() as c:
        before = {row["id"] for row in c.execute("SELECT id FROM connections").fetchall()}
    body, code = ensure_workspace_key(
        env,
        {"email": "staff@example.com"},
        "run-1",
        approval,
        transport=transport,
        simulate=True,
        registry_file=registry,
    )
    assert code == 0 and body["code"] == "KEY_STORED"
    assert body.get("connection_ref") in (None, "")
    with db() as c:
        after = {row["id"] for row in c.execute("SELECT id FROM connections").fetchall()}
    assert after == before


def test_ensure_with_bind_reads_back_connection(tmp_path, database, monkeypatch):
    from wkg.infrastructure.database import db

    env = _write_env(tmp_path / "ops.env")
    approval = _approval(tmp_path / "approval.json", actions=["read", "provision", "bind"])
    transport = Directory()
    registry = tmp_path / "registry.json"
    _bind_env(monkeypatch, registry, transport)
    body, code = ensure_workspace_key(
        env,
        {"email": "staff@example.com"},
        "run-1",
        approval,
        transport=transport,
        simulate=True,
        registry_file=registry,
    )
    assert code == 0 and body["code"] == "CONNECTION_BOUND"
    assert body["connection_ref"] and body["connection_ref"] != "proof-701"
    with db() as c:
        row = c.execute(
            "SELECT id, instance_id, space_ref, proof_ref, enabled FROM connections WHERE id=%s",
            (body["connection_ref"],),
        ).fetchone()
    assert row["enabled"] is True
    assert row["space_ref"] == "701"
    assert row["proof_ref"] == "proof-701"
    again, again_code = ensure_workspace_key(
        env,
        {"email": "staff@example.com"},
        "run-1",
        approval,
        transport=transport,
        simulate=True,
        registry_file=registry,
    )
    assert again_code == 0 and again["code"] == "CONNECTION_BOUND"
    assert again["connection_ref"] == body["connection_ref"]
    assert transport.key_posts == 1


def test_issue_scope_missing_deny_and_empty_do_not_post(tmp_path):
    env = _write_env(tmp_path / "ops.env")
    for scope in (None, {"mode": "deny"}, {"mode": "selected", "kb_ids": []}):
        approval = _approval(
            tmp_path / "approval.json",
            actions=["read", "provision"],
            issue_scope=scope,
        )
        transport = Directory()
        body, code = ensure_workspace_key(
            env,
            {"email": "staff@example.com"},
            "run-1",
            approval,
            transport=transport,
            simulate=True,
            registry_file=tmp_path / "registry.json",
        )
        assert code == 3
        assert body["code"] in ("ISSUE_SCOPE_MISSING", "ISSUE_SCOPE_DENIED", "ISSUE_SCOPE_EMPTY")
        assert transport.key_posts == 0


def test_selected_scope_posts_exact_ids(tmp_path):
    env = _write_env(tmp_path / "ops.env")
    approval = _approval(
        tmp_path / "approval.json",
        actions=["read", "provision"],
        issue_scope={"mode": "selected", "kb_ids": ["kb-1", "kb-2"]},
    )
    transport = Directory()
    body, code = ensure_workspace_key(
        env,
        {"email": "staff@example.com"},
        "run-1",
        approval,
        transport=transport,
        simulate=True,
        registry_file=tmp_path / "registry.json",
    )
    assert code == 0 and body["code"] == "KEY_STORED"
    assert transport.last_issue["knowledge_base_ids"] == ["kb-1", "kb-2"]
    assert transport.last_issue["full_access"] is False
    assert transport.last_issue["capabilities"] == ["retrieve"]


def test_probe_requires_space_auth_me_before_directory(tmp_path):
    env = _write_env(tmp_path / "ops.env")
    approval = _approval(tmp_path / "approval.json", actions=["read", "provision"])
    transport = Directory(probe_me_fail=True)
    body, code = ensure_workspace_key(
        env,
        {"email": "staff@example.com"},
        "run-1",
        approval,
        transport=transport,
        simulate=True,
        registry_file=tmp_path / "registry.json",
    )
    assert code == 1 and body["code"] == "WAIT_SECRET_BINDING"
    me_calls = [
        call
        for call in transport.calls
        if call[1].endswith("/auth/me") and call[2].get("x-api-key") == "space-secret"
    ]
    kb_after_failed_me = [
        call
        for call in transport.calls
        if call[1].endswith("/knowledge-bases") and call[2].get("x-api-key") == "space-secret"
    ]
    assert me_calls
    assert kb_after_failed_me == []


def test_ensure_without_bind_keeps_candidate(tmp_path, database, monkeypatch):
    env = _write_env(tmp_path / "ops.env")
    approval = _approval(tmp_path / "approval.json", actions=["read", "provision"])
    transport = Directory()
    registry = tmp_path / "registry.json"
    _bind_env(monkeypatch, registry, transport)
    body, code = ensure_workspace_key(
        env,
        {"email": "staff@example.com"},
        "run-1",
        approval,
        transport=transport,
        simulate=True,
        registry_file=registry,
    )
    assert code == 0 and body["code"] == "KEY_STORED"
    stored = json.loads(registry.read_text(encoding="utf-8"))
    assert stored
    assert all(item.get("candidate") is True for item in stored.values())


def test_probe_business_failure_does_not_bind(tmp_path):
    env = _write_env(tmp_path / "ops.env")
    approval = _approval(tmp_path / "approval.json", actions=["read", "provision"])
    transport = Directory(probe_business_fail=True)
    body, code = ensure_workspace_key(
        env,
        {"email": "staff@example.com"},
        "run-1",
        approval,
        transport=transport,
        simulate=True,
        registry_file=tmp_path / "registry.json",
    )
    assert code == 1 and body["code"] == "WAIT_SECRET_BINDING"
    assert body.get("connection_ref") in (None, "")


def test_duplicate_member_page_rejected(tmp_path):
    transport = Directory(
        member_pages=[
            [{"user_id": "u1", "status": "active", "role": "owner"}],
            [{"user_id": "u1", "status": "active", "role": "owner"}],
        ]
    )
    body, code = _resolve(tmp_path, transport=transport)
    assert body["code"] == "UPSTREAM_CONTRACT_MISMATCH"
    assert code == 1


def test_simulate_bind_requires_nested_transport(tmp_path, monkeypatch):
    env = _write_env(tmp_path / "ops.env")
    approval = _approval(tmp_path / "approval.json", actions=["read", "provision", "bind"])
    transport = Directory()
    registry = tmp_path / "registry.json"
    original = httpx.HTTPTransport.handle_request
    hits = {"n": 0}

    def send(self, request):
        hits["n"] += 1
        return original(self, request)

    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", send)
    body, code = ensure_workspace_key(
        env,
        {"email": "staff@example.com"},
        "run-1",
        approval,
        transport=transport,
        simulate=True,
        registry_file=registry,
    )
    assert hits["n"] == 0
    assert body["code"] in ("CONNECTION_BOUND", "WAIT_SECRET_BINDING", "KEY_STORED", "DATABASE_REQUIRED")
    if code == 0:
        assert body["code"] == "CONNECTION_BOUND"


def test_peer_unknown_does_not_block_other_employee(tmp_path):
    env = _write_env(tmp_path / "ops.env")
    approval = _approval(tmp_path / "approval.json", actions=["read", "provision"])
    users = [
        {"id": "u1", "email": "a@example.com", "is_active": True, "tenant_id": 701},
        {"id": "u2", "email": "b@example.com", "is_active": True, "tenant_id": 802},
    ]
    first = Directory(
        users=users,
        members=[{"user_id": "u1", "status": "active", "role": "owner"}],
        lost_response=True,
    )
    body, code = ensure_workspace_key(
        env,
        {"email": "a@example.com"},
        "run-1",
        approval,
        transport=first,
        simulate=True,
        registry_file=tmp_path / "registry.json",
    )
    assert code == 1 and body["code"] == "PROVISION_UNKNOWN"
    second = Directory(
        users=users,
        members=[{"user_id": "u2", "status": "active", "role": "owner"}],
        probe_tenant=802,
    )
    body, code = ensure_workspace_key(
        env,
        {"email": "b@example.com"},
        "run-1",
        approval,
        transport=second,
        simulate=True,
        registry_file=tmp_path / "registry.json",
    )
    assert code == 0 and body["code"] == "KEY_STORED"
    assert second.key_posts == 1
    assert first.key_posts == 1


def _compete_worker(env, approval, registry, barrier, queue):
    from wkg.bootstrap import ensure_workspace_key as ensure

    transport = Directory()
    barrier.wait()
    body, code = ensure(
        env,
        {"email": "staff@example.com"},
        "run-1",
        approval,
        transport=transport,
        simulate=True,
        registry_file=registry,
    )
    queue.put((code, body.get("code"), transport.key_posts))


def test_two_processes_issue_once(tmp_path):
    import multiprocessing as mp

    env = str(_write_env(tmp_path / "ops.env"))
    approval = str(_approval(tmp_path / "approval.json", actions=["read", "provision"]))
    registry = str(tmp_path / "registry.json")
    barrier = mp.Barrier(2)
    queue = mp.Queue()
    workers = [
        mp.Process(target=_compete_worker, args=(env, approval, registry, barrier, queue))
        for _ in range(2)
    ]
    for proc in workers:
        proc.start()
    for proc in workers:
        proc.join(20)
        assert proc.exitcode == 0
    results = [queue.get(timeout=5) for _ in range(2)]
    assert sum(item[2] for item in results) == 1
    stored = json.loads(Path(registry).read_text(encoding="utf-8"))
    held = [item for item in stored.values() if isinstance(item, dict) and item.get("api_key")]
    assert len(held) == 1
    assert held[0].get("candidate") is True


def test_f3_probe_retry_does_not_reissue(tmp_path):
    env = _write_env(tmp_path / "ops.env")
    approval = _approval(tmp_path / "approval.json", actions=["read", "provision"])
    transport = Directory(probe_fail_times=2)
    registry = tmp_path / "registry.json"
    first, code1 = ensure_workspace_key(
        env, {"email": "staff@example.com"}, "run-1", approval,
        transport=transport, simulate=True, registry_file=registry,
    )
    second, code2 = ensure_workspace_key(
        env, {"email": "staff@example.com"}, "run-1", approval,
        transport=transport, simulate=True, registry_file=registry,
    )
    third, code3 = ensure_workspace_key(
        env, {"email": "staff@example.com"}, "run-1", approval,
        transport=transport, simulate=True, registry_file=registry,
    )
    assert code1 == 1 and first["code"] == "WAIT_SECRET_BINDING"
    assert code2 == 1 and second["code"] == "WAIT_SECRET_BINDING"
    assert code3 == 0 and third["code"] in ("KEY_STORED", "KEY_REUSED")
    assert transport.key_posts == 1


def test_f4_expired_key_is_not_reused(tmp_path):
    env = _write_env(tmp_path / "ops.env")
    approval = _approval(tmp_path / "approval.json", actions=["read", "provision"])
    registry = tmp_path / "registry.json"
    registry.touch(mode=0o600,exist_ok=True)
    registry.write_text(
        json.dumps(
            {
                "proof-701": {
                    "space_ref": "701",
                    "user_id": "u1",
                    "purpose": "gateway",
                    "api_key": "space-secret",
                    "key_id": "k-old",
                    "base_url": "https://kb.example/api/v1",
                }
            }
        ),
        encoding="utf-8",
    )
    transport = Directory(
        keys=[{
            "id": "k-old",
            "name": "gateway",
            "scope_type": "tenant",
            "capabilities": ["retrieve"],
            "expires_at": "2020-01-01T00:00:00+00:00",
        }]
    )
    body, code = ensure_workspace_key(
        env, {"email": "staff@example.com"}, "run-1", approval,
        transport=transport, simulate=True, registry_file=registry,
    )
    assert code == 3 and body["code"] == "KEY_RECONCILIATION_REQUIRED"
    assert transport.key_posts == 0


def test_f5_revoked_without_scope_is_not_reused(tmp_path):
    env = _write_env(tmp_path / "ops.env")
    approval = _approval(tmp_path / "approval.json", actions=["read", "provision"], issue_scope=None)
    registry = tmp_path / "registry.json"
    registry.touch(mode=0o600,exist_ok=True)
    registry.write_text(
        json.dumps(
            {
                "proof-701": {
                    "space_ref": "701",
                    "user_id": "u1",
                    "purpose": "gateway",
                    "api_key": "space-secret",
                    "key_id": "k-old",
                    "base_url": "https://kb.example/api/v1",
                }
            }
        ),
        encoding="utf-8",
    )
    transport = Directory(
        keys=[{"id": "k-old", "scope_type": "tenant", "revoked": True, "capabilities": ["retrieve"]}]
    )
    body, code = ensure_workspace_key(
        env, {"email": "staff@example.com"}, "run-1", approval,
        transport=transport, simulate=True, registry_file=registry,
    )
    assert code == 3 and body["code"] == "KEY_RECONCILIATION_REQUIRED"
    assert transport.key_posts == 0


def test_f6_address_drift_does_not_reuse(tmp_path):
    env = _write_env(tmp_path / "ops.env")
    approval = _approval(tmp_path / "approval.json", actions=["read", "provision"])
    registry = tmp_path / "registry.json"
    registry.touch(mode=0o600,exist_ok=True)
    registry.write_text(
        json.dumps(
            {
                "proof-701": {
                    "space_ref": "701",
                    "user_id": "u1",
                    "purpose": "gateway",
                    "api_key": "space-secret",
                    "key_id": "k-old",
                    "base_url": "https://old.example/api/v1",
                }
            }
        ),
        encoding="utf-8",
    )
    transport = Directory(keys=[{"id": "k-old", "scope_type": "tenant", "capabilities": ["retrieve"]}])
    body, code = ensure_workspace_key(
        env, {"email": "staff@example.com"}, "run-1", approval,
        transport=transport, simulate=True, registry_file=registry,
    )
    assert code == 3 and body["code"] == "KEY_RECONCILIATION_REQUIRED"
    assert transport.key_posts == 0
    assert not any(call[1].endswith("/knowledge-bases") for call in transport.calls)


def test_f7_capability_shrink_is_not_success(tmp_path):
    env = _write_env(tmp_path / "ops.env")
    approval = _approval(
        tmp_path / "approval.json",
        actions=["read", "provision"],
        allow_ingest=True,
    )
    transport = Directory(created_capabilities=["retrieve"])
    body, code = ensure_workspace_key(
        env, {"email": "staff@example.com"}, "run-1", approval,
        transport=transport, simulate=True, registry_file=tmp_path / "registry.json",
    )
    assert code == 1 and body["code"] == "PROVISION_UNKNOWN"
    assert transport.key_posts == 1


def test_f1_two_employees_keep_both_registry_entries(tmp_path):
    env = _write_env(tmp_path / "ops.env")
    approval = _approval(tmp_path / "approval.json", actions=["read", "provision"])
    registry = tmp_path / "registry.json"
    registry.touch(mode=0o600,exist_ok=True)
    registry.write_text(json.dumps({"sentinel": {"purpose": "keep", "api_key": "keep"}}), encoding="utf-8")
    users = [
        {"id": "u1", "email": "a@example.com", "is_active": True, "tenant_id": 701},
        {"id": "u2", "email": "b@example.com", "is_active": True, "tenant_id": 802},
    ]
    first, code1 = ensure_workspace_key(
        env, {"email": "a@example.com"}, "run-1", approval,
        transport=Directory(
            users=users,
            members=[{"user_id": "u1", "status": "active", "role": "owner"}],
        ),
        simulate=True, registry_file=registry,
    )
    second, code2 = ensure_workspace_key(
        env, {"email": "b@example.com"}, "run-1", approval,
        transport=Directory(
            users=users,
            members=[{"user_id": "u2", "status": "active", "role": "owner"}],
            probe_tenant=802,
        ),
        simulate=True, registry_file=registry,
    )
    stored = json.loads(registry.read_text(encoding="utf-8"))
    assert code1 == 0 and code2 == 0
    assert first["tenant_id"] == "701" and second["tenant_id"] == "802"
    assert "sentinel" in stored
    spaces = {item.get("space_ref") for item in stored.values() if isinstance(item, dict)}
    assert {"701", "802"} <= spaces


def test_f8_missing_proof_cannot_confirm_bind(tmp_path, database, monkeypatch):
    from wkg.infrastructure.database import db

    env = _write_env(tmp_path / "ops.env")
    approval = _approval(tmp_path / "approval.json", actions=["read", "provision", "bind"])
    transport = Directory()
    registry = tmp_path / "registry.json"
    _bind_env(monkeypatch, registry, transport)
    body, code = ensure_workspace_key(
        env, {"email": "staff@example.com"}, "run-1", approval,
        transport=transport, simulate=True, registry_file=registry,
    )
    assert code == 0 and body["code"] == "CONNECTION_BOUND"
    registry.touch(mode=0o600,exist_ok=True)
    registry.write_text("{}", encoding="utf-8")
    again, again_code = ensure_workspace_key(
        env, {"email": "staff@example.com"}, "run-1", approval,
        transport=transport, simulate=True, registry_file=registry,
    )
    assert again_code != 0
    assert again["code"] != "CONNECTION_BOUND"
    with db() as c:
        rows = c.execute("SELECT enabled FROM connections WHERE space_ref='701'").fetchall()
    assert rows


def _named_key(**extra):
    row = {
        "id": "k-named",
        "name": "wkgateway",
        "scope_type": "tenant",
        "capabilities": ["retrieve"],
        "knowledge_base_ids": [],
        "full_access": False,
        "api_key": "space-secret",
    }
    row.update(extra)
    return row


def test_unrelated_remote_key_does_not_block_named_issue(tmp_path):
    env = _write_env(tmp_path / "ops.env")
    env.write_text(env.read_text(encoding="utf-8") + "WEKNORA_API_KEY_NAME=wkgateway\n", encoding="utf-8")
    approval = _approval(tmp_path / "approval.json", actions=["read", "provision"])
    transport = Directory(
        keys=[
            {
                "id": "k-octop",
                "name": "octop",
                "scope_type": "tenant",
                "capabilities": ["retrieve", "chat", "read_agents"],
                "knowledge_base_ids": [],
                "full_access": False,
                "api_key": "other-secret",
            }
        ]
    )
    body, code = ensure_workspace_key(
        env,
        {"email": "staff@example.com"},
        "run-1",
        approval,
        transport=transport,
        simulate=True,
        registry_file=tmp_path / "registry.json",
    )
    assert code == 0 and body["code"] == "KEY_STORED"
    assert transport.key_posts == 1
    assert transport.last_issue["name"] == "wkgateway"


def test_named_remote_key_is_imported_without_reissue(tmp_path):
    env = _write_env(tmp_path / "ops.env")
    env.write_text(env.read_text(encoding="utf-8") + "WEKNORA_API_KEY_NAME=wkgateway\n", encoding="utf-8")
    approval = _approval(tmp_path / "approval.json", actions=["read", "provision"])
    registry = tmp_path / "registry.json"
    transport = Directory(keys=[_named_key()])
    body, code = ensure_workspace_key(
        env,
        {"email": "staff@example.com"},
        "run-1",
        approval,
        transport=transport,
        simulate=True,
        registry_file=registry,
    )
    assert code == 0 and body["code"] == "KEY_STORED"
    assert transport.key_posts == 0
    stored = json.loads(registry.read_text(encoding="utf-8"))
    item = next(iter(stored.values()))
    assert item["key_id"] == "k-named"
    assert item["api_key"] == "space-secret"


def test_duplicate_named_remote_keys_require_reconciliation(tmp_path):
    env = _write_env(tmp_path / "ops.env")
    env.write_text(env.read_text(encoding="utf-8") + "WEKNORA_API_KEY_NAME=wkgateway\n", encoding="utf-8")
    approval = _approval(tmp_path / "approval.json", actions=["read", "provision"])
    transport = Directory(keys=[_named_key(), _named_key(id="k-named-2", api_key="space-secret-2")])
    body, code = ensure_workspace_key(
        env,
        {"email": "staff@example.com"},
        "run-1",
        approval,
        transport=transport,
        simulate=True,
        registry_file=tmp_path / "registry.json",
    )
    assert code == 3 and body["code"] == "KEY_RECONCILIATION_REQUIRED"
    assert transport.key_posts == 0


def test_named_remote_key_without_secret_requires_reconciliation(tmp_path):
    env = _write_env(tmp_path / "ops.env")
    env.write_text(env.read_text(encoding="utf-8") + "WEKNORA_API_KEY_NAME=wkgateway\n", encoding="utf-8")
    approval = _approval(tmp_path / "approval.json", actions=["read", "provision"])
    transport = Directory(keys=[_named_key(api_key="")])
    body, code = ensure_workspace_key(
        env,
        {"email": "staff@example.com"},
        "run-1",
        approval,
        transport=transport,
        simulate=True,
        registry_file=tmp_path / "registry.json",
    )
    assert code == 3 and body["code"] == "KEY_RECONCILIATION_REQUIRED"
    assert transport.key_posts == 0
