"""Executable cross-route, failure-recovery and wire-contract checks. Synthetic data only."""

import json
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx
import pytest
from jsonschema import Draft202012Validator
from test_modules import manager as manager
from test_onboard import _post
from test_onboard import onboard_client as onboard_client

from wkg.infrastructure import workspace
from wkg.infrastructure.database import db, one
from wkg.interfaces.rest import ROUTES

DOCS = Path(__file__).resolve().parents[1] / "docs"
SPEC = json.loads((DOCS / "rest-v1.openapi.json").read_bytes())
TOOLS = {t["name"]: t for t in json.loads((DOCS / "tools.json").read_bytes())}
NEW = {"email": "new@example.com"}
ONBOARD = "/workspaces/onboard"
STATUS = "/resources/status"


def validate(response):
    result = SPEC["paths"][response.request.url.path]["post"]["responses"][str(response.status_code)]
    schema = result["content"]["application/json"]["schema"]
    body = response.json()
    validator = Draft202012Validator({**schema, "components": SPEC["components"]})
    assert validator.is_valid(body), (
        response.request.url.path,
        response.status_code,
        body.get("code"),
    )
    return body


def query(client, token, op):
    return _post(client, token, STATUS, {"kind": "operation", "id": op})


def test_explicit_and_automatic_share_employee_lock(onboard_client, monkeypatch):
    client, token, remote, *_ = onboard_client
    remote.opts["users"] = []
    before, release = threading.Event(), threading.Event()
    send = remote.handle_request

    def pause(request):
        if request.url.path.endswith("/system/admin/users/create") and not before.is_set():
            before.set()
            assert release.wait(10)
        return send(request)

    monkeypatch.setattr(remote, "handle_request", pause)
    other = {"op_id": "manual", "username": "newstaff", **NEW}
    with ThreadPoolExecutor(1) as pool:
        first = pool.submit(_post, client, token, ONBOARD, NEW, "automated")
        try:
            assert before.wait(10)
            busy = _post(client, token, "/users/create", other)
            assert busy.status_code == 409 and validate(busy)["code"] == "IN_PROGRESS"
            assert not validate(query(client, token, "automated"))["complete"]
        finally:
            release.set()
        assert validate(first.result())["complete"]
    assert validate(_post(client, token, "/users/create", other))["code"] == "IDENTITY_CONFLICT"
    assert (remote.user_posts, remote.key_posts) == (1, 1)


@pytest.mark.parametrize("wrong_name", [False, True])
def test_lost_create_reply_requires_same_identity(onboard_client, monkeypatch, wrong_name):
    client, token, remote, *_ = onboard_client
    remote.opts["users"] = []
    send = remote.handle_request

    def lose(request):
        res = send(request)
        if request.url.path.endswith("/system/admin/users/create"):
            raise httpx.ReadTimeout("synthetic", request=request)
        return res

    monkeypatch.setattr(remote, "handle_request", lose)
    first = _post(client, token, ONBOARD, NEW, "lost")
    assert first.status_code == 409 and validate(first)["code"] == "USER_CREATE_UNKNOWN"
    assert not validate(query(client, token, "lost"))["complete"]
    assert validate(_post(client, token, ONBOARD, NEW, "different"))["code"] == "RECONCILE_REQUIRED"
    if wrong_name:
        remote.opts["users"][0]["username"] = "unrelated"
    recovered = validate(_post(client, token, ONBOARD, NEW, "lost"))
    assert recovered["complete"] is not wrong_name
    assert (remote.user_posts, remote.key_posts) == (1, int(not wrong_name))


def test_commit_then_failed_confirmation_recovers_same_version(onboard_client, monkeypatch):
    client, token, remote, *_ = onboard_client
    remote.opts["users"] = []
    original = workspace._load_registry
    fault = []

    def once(path):
        if not fault:
            with db() as c:
                pending = one(c, "SELECT * FROM workspace_ops WHERE stage='COMMITTED'")
            if pending:
                fault.append(pending["connection_id"])
                raise OSError("synthetic read failure")
        return original(path)

    monkeypatch.setattr(workspace, "_load_registry", once)
    first = _post(client, token, ONBOARD, NEW, "resume")
    assert first.status_code == 202 and validate(first)["code"] == "CONFIRM_PENDING"
    pending = validate(query(client, token, "resume"))
    assert pending["child_stage"] == "COMMITTED" and not pending["complete"]
    replay = validate(_post(client, token, ONBOARD, NEW, "resume"))
    assert replay["complete"] and replay["connection_ref"] == fault[0]
    assert replay["connection_version"] == 1
    final = validate(query(client, token, "resume"))
    assert (
        final["child_stage"] == "CONFIRMED"
        and final["child_operation_id"] == pending["child_operation_id"]
    )
    assert (remote.user_posts, remote.key_posts) == (1, 1)


def test_scope_must_cover_new_connection_before_create(onboard_client):
    client, token, remote, row, policy = onboard_client
    row["connections"] = []
    policy.write_text(json.dumps({"clients": [row]}))
    remote.opts["users"] = []
    denied = _post(client, token, ONBOARD, NEW, "scope")
    assert denied.status_code == 403 and validate(denied)["code"] == "SCOPE_DENIED"
    assert not (remote.user_posts or remote.key_posts)


def test_operation_status_rechecks_scope_and_current_connection(onboard_client):
    client, token, remote, row, policy = onboard_client
    remote.opts["users"] = []
    cid = validate(_post(client, token, ONBOARD, NEW, "admin-view"))["connection_ref"]
    with db() as c:
        c.execute("UPDATE connections SET enabled=false,version=version+1 WHERE id=%s", (cid,))
    status = query(client, token, "admin-view")
    assert status.status_code == 200
    data = validate(status)
    assert (
        not data["complete"] and data["connection_ref"] is None and data["code"] == "BINDING_CONFLICT"
    )
    row["emails"] = []
    policy.write_text(json.dumps({"clients": [row]}))
    denied = query(client, token, "admin-view")
    assert denied.status_code == 403 and set(validate(denied)) == {"code", "complete", "request_id"}


def test_member_status_retains_scoped_visibility(manager):
    call, _, _, _, row, policy = manager
    payload = dict(
        op_id="member-view", tenant_id="999", user_id="u1", email="staff@example.com", role="viewer"
    )
    assert validate(call("/members/add", payload))["complete"]
    assert validate(call("/members/add", payload))["replayed"]
    req = {"kind": "operation", "id": "member-view"}
    assert validate(call(STATUS, req))["complete"]
    row["users"] = []
    policy.write_text(json.dumps({"clients": [row]}))
    assert validate(call(STATUS, req))["code"] == "SCOPE_DENIED"


def test_wire_contract_rejects_mutated_output(peer):
    assert len(TOOLS) == len(ROUTES) == 8
    for route, name in ROUTES.items():
        op = SPEC["paths"]["/api/v1/knowledge" + route]["post"]
        assert (
            op["requestBody"]["content"]["application/json"]["schema"] == TOOLS[name]["inputSchema"]
        )
        assert not Draft202012Validator(TOOLS[name]["outputSchema"]).is_valid({"code": "OK"})
    for route, args, field in [
        ("/bases", {}, "bases"),
        ("/search", {"query": "text"}, "hits"),
        ("/documents/list", {}, "pages"),
        ("/documents/read", {"knowledge_id": "doc"}, "chunks"),
        ("/documents/status", {"knowledge_id": "doc"}, "parse_status"),
        ("/documents/text", {"title": "n", "content": "contract"}, "knowledge_id"),
    ]:
        response = peer.client.post(
            "/api/v1/knowledge" + route,
            json=args,
            headers={"Authorization": peer.h["authorization"], "Idempotency-Key": "result-test"}
            if route.endswith("text")
            else {"Authorization": peer.h["authorization"]},
        )
        assert response.status_code == 200
        data = validate(response)
        validator = Draft202012Validator(TOOLS[ROUTES[route]]["outputSchema"])
        assert validator.is_valid(data)
        assert not validator.is_valid({**data, "internal": "unexpected"})
        assert not validator.is_valid({**data, field: False})
        del data[field]
        assert not validator.is_valid(data)


def test_child_confirmation_rolls_back_when_parent_cannot_commit(onboard_client, monkeypatch):
    from wkg.infrastructure import onboard

    client, token, remote, *_ = onboard_client
    remote.opts["users"] = []
    write = onboard.record
    seen = []

    def fail_parent(actor, op, meta, status, result, **kwargs):
        if status == "DONE" and not seen:
            tx = kwargs["transaction"]
            seen.append(
                one(tx, "SELECT stage FROM workspace_ops WHERE operation_id=%s", meta["child"])[
                    "stage"
                ]
            )
            raise OSError("synthetic parent write failure")
        return write(actor, op, meta, status, result, **kwargs)

    monkeypatch.setattr(onboard, "record", fail_parent)
    pending = validate(_post(client, token, ONBOARD, NEW, "atomic"))
    assert seen == ["CONFIRMED"] and pending["code"] == "CONFIRM_PENDING"
    status = validate(query(client, token, "atomic"))
    assert not status["complete"] and status["child_stage"] == "COMMITTED"
    assert validate(_post(client, token, ONBOARD, NEW, "atomic"))["complete"]
    assert validate(query(client, token, "atomic"))["child_stage"] == "CONFIRMED"
    assert (remote.user_posts, remote.key_posts) == (1, 1)


def test_direct_ensure_revocation_prevents_dispatch(onboard_client, monkeypatch):
    client, token, remote, row, policy = onboard_client
    send = remote.handle_request
    revoked = []

    def change(request):
        response = send(request)
        if request.url.path.endswith("/api-principal-config") and not revoked:
            row["enabled"] = False
            policy.write_text(json.dumps({"clients": [row]}))
            revoked.append(True)
        return response

    monkeypatch.setattr(remote, "handle_request", change)
    denied = _post(client, token, "/workspaces/ensure", {"email": "staff@example.com"})
    assert revoked and denied.status_code == 403
    assert set(validate(denied)) == {"code", "complete", "request_id"}
    assert remote.key_posts == 0


@pytest.mark.parametrize("case", ["database", "different_store", "same_store"])
def test_local_audit_has_explicit_evidence_boundaries(upstream, monkeypatch, tmp_path, case):
    import os

    from conftest import seed

    from wkg.domain.common import uid
    from wkg.infrastructure.custody_audit import audit_workspace

    path = Path(os.environ["WKG_REGISTRY"])
    entry = json.loads(path.read_bytes())["A"]
    entry["instance_id"] = uid()
    path.write_text(json.dumps({"A": entry}))
    record = seed("A")
    if case == "database":
        monkeypatch.setenv("WKG_AUDIT_DATABASE", "wrong_target")
    else:
        copy = tmp_path / "copy.json"
        copy.write_bytes(path.read_bytes())
        copy.chmod(0o600)
        monkeypatch.setenv("WKG_AUDIT_BUSINESS_REGISTRY", str(path))
        monkeypatch.setenv(
            "WKG_AUDIT_ADMIN_REGISTRY", str(copy if case == "different_store" else path)
        )
    result, rc = audit_workspace({"business_key_id": record["k"]})
    if case == "same_store":
        assert rc == 0 and result["same_store"] is True and not result["history_coverage"]
    elif case == "database":
        assert rc == 3 and result["code"] == "DB_TARGET_MISMATCH" and result["same_store"] is None
    else:
        assert rc == 3 and result["code"] == "REGISTRY_SOURCE_CONFLICT" and not result["same_store"]
    assert not result["remote_checked"]


def test_read_only_resolve_contract_before_and_after_binding(onboard_client):
    client, token, remote, *_ = onboard_client
    payload = {"email": "staff@example.com"}
    path = "/workspaces/resolve"
    initial = _post(client, token, path, payload)
    assert initial.status_code == 200 and validate(initial)["space_verified"]
    assert remote.key_posts == 0
    created = validate(_post(client, token, ONBOARD, payload, "confirm-read-only"))
    assert created["complete"]
    result = _post(client, token, path, payload)
    assert result.status_code == 200 and validate(result)["consistency"] == "CONSISTENT"
    assert (remote.key_posts, remote.user_posts) == (1, 0)
    with db() as c:
        assert (
            one(c, "SELECT version FROM connections WHERE id=%s", created["connection_ref"])[
                "version"
            ]
            == 1
        )


def test_attachment_and_url_receipts_validate_on_both_protocols(peer, upstream, monkeypatch):
    import io
    import socket

    from pypdf import PdfWriter

    from wkg.infrastructure.files import stage

    stream = io.BytesIO()
    writer = PdfWriter()
    writer.add_blank_page(width=100, height=100)
    writer.write(stream)
    ref = stage(peer.account["k"], "fixture.pdf", stream.getvalue(), "qa")["attachment_ref"]
    monkeypatch.setattr(
        socket, "getaddrinfo", lambda *a, **kw: [(2, 1, 6, "", ("93.184.216.34", 443))]
    )
    for route, args in [
        ("/documents/upload", {"attachment_ref": ref}),
        ("/documents/import-url", {"url": "https://example.com/article"}),
    ]:
        name = ROUTES[route]
        before = upstream.posts
        key = "contract-" + name
        response = peer.client.post(
            "/api/v1/knowledge" + route,
            json=args,
            headers={"Authorization": peer.h["authorization"], "Idempotency-Key": key},
        )
        assert response.status_code == 200
        data = validate(response)
        assert data["submission"] == "ACCEPTED" and data["knowledge_id"]
        replay = peer.call(name, op=key, **args)
        assert Draft202012Validator(TOOLS[name]["outputSchema"]).is_valid(replay)
        assert replay["operation_id"] == data["operation_id"]
        assert replay["knowledge_id"] == data["knowledge_id"]
        assert upstream.posts == before + 1
