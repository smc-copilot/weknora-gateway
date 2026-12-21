"""Linux acceptance regressions use only synthetic credentials and the isolated database."""

import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx
import pytest
from conftest import Peer, seed
from test_employee import NEW, B, answer, document
from test_employee import svc as _employee_fixture
from test_onboard import _post, onboard_client  # noqa: F401

from wkg.domain.common import uid
from wkg.infrastructure.database import db, one

svc = _employee_fixture


def setup_employee(s, *actions):
    s.actor["actions"].extend(actions)
    s.actor.update(instances=["primary"], recipients=[s.profile["recipient_ref"]], sources=["hr"])
    s.save()


def admin(s, path, **body):
    return _post(s.client, s.admin, path, body)


def ready(s):
    result = s.issue()
    assert s.ack(result).status_code == 200
    assert s.call().json()["code"] == "BUSINESS_READY"
    return result


def headers(token):
    return {"Authorization": "Bearer " + token}


def upload(client, token, op, raw, ext="pdf", **extra):
    mime = {
        "pdf": "application/pdf",
        "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "bad": "text/plain",
    }[ext]
    head = {**headers(token), "Content-Type": mime, **extra}
    if op is not None:
        head["Idempotency-Key"] = op
    return client.post(B + "/documents/upload", headers=head, content=raw)


@pytest.mark.parametrize("ext", ["pdf", "docx"])
def test_public_upload_and_replay(svc, ext):
    s = svc
    key = ready(s)["business_key"]
    op = uid()
    marker = "DOC-" + uid()
    data = document(ext, marker)
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda _: upload(s.client, key, op, data, ext), range(2)))
    assert all(r.json()["code"] in ("ACCEPTED", "SUBMISSION_UNKNOWN") for r in results)
    res = upload(s.client, key, op, data, ext)
    assert res.json()["code"] == "ACCEPTED" and len(s.docs) == 1
    kid = res.json()["knowledge_id"]
    assert res.headers["x-request-id"] == res.json()["request_id"]
    assert upload(s.client, key, op, document(ext, "Different"), ext).status_code == 409
    peer = Peer(s.client, {"token": key})
    assert peer.call("get_document_status", knowledge_id=kid)["parse_status"] == "PARSED"
    assert peer.call("search_knowledge", query=marker)["hits"][0]["knowledge_id"] == kid
    assert peer.call("read_document", knowledge_id=kid)["chunks"][0]["text"] == marker
    assert len(s.docs) == 1


def test_public_staging_is_owned_and_single_use(peer, upstream):
    client = peer.client
    raw = document("docx", "upload-" + uid())
    token = peer.account["token"]
    other = seed("B")["token"]
    opts = {"X-WKG-Upload-Mode": "stage"}
    op = uid()
    first = upload(client, token, op, raw, "docx", **opts).json()
    ref = first["attachment_ref"]
    assert first["code"] == "ATTACHMENT_STAGED" and first["ttl_seconds"] == 600
    assert upload(client, token, op, raw, "docx", **opts).json()["attachment_ref"] == ref
    assert (
        client.post(
            B + "/documents/upload", headers=headers(other), json={"attachment_ref": ref}
        ).json()["code"]
        == "ATTACHMENT_INVALID"
    )
    assert not upstream.posts
    assert peer.call("upload_document", op=uid(), attachment_ref=ref)["code"] == "ACCEPTED"
    assert peer.call("upload_document", op=uid(), attachment_ref=ref)["code"] == "ATTACHMENT_INVALID"
    assert upload(client, token, op, raw, "docx", **opts).json()["code"] == "ATTACHMENT_INVALID"
    assert upstream.posts == 1


def test_expiry_and_large_upload(peer, upstream):
    token = peer.account["token"]
    opts = {"X-WKG-Upload-Mode": "stage"}
    ref = upload(peer.client, token, uid(), document("pdf", "valid"), **opts).json()["attachment_ref"]
    with db() as c:
        c.execute("UPDATE attachments SET expires=now()-interval '1 second' WHERE ref=%s", (ref,))
    assert peer.call("upload_document", attachment_ref=ref)["code"] == "ATTACHMENT_INVALID"
    over = upload(peer.client, token, uid(), b"x" * (20 * 1024**2 + 1))
    assert over.status_code == 413 and over.headers["x-request-id"] and not over.content
    assert upstream.posts == 0


@pytest.mark.parametrize(
    "case,code",
    [
        ("read_only", 403),
        ("unknown", 401),
        ("no_id", 400),
        ("shared", 400),
        ("wrong_file", 400),
        ("bad", 415),
        ("path", 400),
        ("injected", 401),
        ("stage_kb", 400),
        ("wrong_format", 400),
        ("duplicate", 400),
    ],
)
def test_binary_rejections(peer, upstream, case, code):
    token = peer.account["token"]
    if case == "read_only":
        token = seed(write=False)["token"]
    if case == "unknown":
        token = "wkg_unauthorized"
    extra = {
        "shared": {"X-Knowledge-Base-Id": "s"},
        "path": {"X-File-Name": "../test.pdf"},
        "injected": {"X-Tenant-Id": "9"},
        "stage_kb": {"X-WKG-Upload-Mode": "stage", "X-Knowledge-Base-Id": "a"},
        "wrong_format": {"X-File-Name": "a.docx"},
        "duplicate": {"idempotency-key": "two"},
    }.get(case, {})
    op = None if case == "no_id" else uid()
    raw = b"broken" if case == "wrong_file" else document("pdf", "ok")
    r = upload(peer.client, token, op, raw, "bad" if case == "bad" else "pdf", **extra)
    assert r.status_code == code and not upstream.posts


def sync_data(s):
    setup_employee(s, "employee.sync")
    body = dict(
        op_id=uid(),
        expected_version=0,
        target=s.actor.pop("onboarding_targets")[0],
        profile=s.actor.pop("employee_profiles")[0],
    )
    s.save()
    return body


def test_directory_sync_no_profile_file(svc):
    s = svc
    data = sync_data(s)
    path = "/employees/sync"
    assert admin(s, path, **data).json()["version"] == 1
    assert admin(s, path, **data).json()["version"] == 1
    assert admin(s, path, **{**data, "op_id": uid()}).status_code == 409
    assert not s.directory.user_posts
    assert "employee_profiles" not in s.path.read_text()
    result = ready(s)
    assert result["subject_id"] == s.profile["subject_id"]
    status = admin(s, "/resources/status", kind="operation", id=s.op)
    assert status.json()["complete"]
    with db() as c:
        dump = str(c.execute("SELECT result FROM resource_operations").fetchall())
        assert s.provider not in dump and NEW["email"] not in dump


@pytest.mark.parametrize(
    "change", ["email", "subject", "source", "recipient", "file", "upgrade", "manager", "identity"]
)
def test_directory_cannot_escalate(svc, change):
    s = svc
    d = sync_data(s)
    p = d["profile"]
    if change == "email":
        d["target"]["email"] = "denied@example.invalid"
    if change == "subject":
        p["subject_id"] = uid()
    if change == "source":
        p["source"] = uid()
    if change == "recipient":
        p["recipient_ref"] = uid()
    if change == "file":
        p["model_key_file"] = "/not/a/real/path"
    if change == "upgrade":
        p["upgrade_key_id"] = "9"
    if change == "manager":
        s.actor["actions"].remove("employee.sync")
        s.save()
    if change == "identity":
        p["employee_ref"] = uid()
    assert admin(s, "/employees/sync", **d).status_code in (400, 403, 409)
    assert not s.directory.user_posts and not s.directory.key_posts


def test_draft_scope_and_publish(svc):
    s = svc
    setup_employee(
        s, "grant.draft", "grant.publish_draft", "grant.preview", "grant.revoke", "connection.inspect"
    )
    r = ready(s)
    con = r["connection_ref"]
    kb = r["default_write_kb_id"]
    result = admin(s, "/connections/inspect", connection_id=con).json()
    assert result["visible_count"] == 1 and result["business_key_ids"] == [r["key_id"]]
    d = dict(
        op_id=uid(),
        id=r["grant_id"],
        expected_version=1,
        subject_id=r["subject_id"],
        connection_id=con,
        allow_read=True,
        allow_write=False,
        allow_shared_read=False,
        kb_scope_mode="selected",
        allowed_kb_ids=[kb],
        expires_at=s.profile["expires_at"],
    )
    assert (
        admin(s, "/grants/draft", **{**d, "default_write_kb_id": kb}).json()["code"]
        == "TARGET_INVALID"
    )
    draft = admin(s, "/grants/draft", **d).json()
    assert draft["effective_ids"] == [kb]

    def writable():
        return s.client.post(B + "/bases", json={}, headers=headers(r["business_key"])).json()[
            "bases"
        ][0]["writable"]

    assert writable()

    def publish():
        return admin(
            s, "/grants/publish-draft", draft_id=draft["draft_id"], op_id=uid(), expected_version=1
        )

    with ThreadPoolExecutor(2) as pool:
        assert sorted(list(pool.map(lambda _: publish().status_code, range(2)))) == [200, 409]
    assert not writable()
    assert admin(s, "/grants/revoke", id=d["id"], op_id=uid(), expected_version=2).status_code == 200
    s.actor["actions"].append("grant.restore")
    s.save()
    assert (
        admin(
            s, "/grants/publish-draft", draft_id=d["op_id"], op_id=uid(), expected_version=3
        ).status_code
        == 409
    )
    assert s.client.post(B + "/bases", json={}, headers=headers(r["business_key"])).status_code == 401
    s.actor["actions"].append("ops.events")
    s.save()
    events = admin(s, "/operations/events", limit=200, operation_id=d["op_id"]).json()["items"]
    assert events and any(e["action"] == "grant.draft" for e in events)


def test_audit_correlation_and_readiness(svc):
    s = svc
    setup_employee(s, "ops.metrics", "ops.events")
    r = ready(s)
    s.actor["connections"] = [r["connection_ref"]]
    s.save()
    body = upload(s.client, r["business_key"], uid(), document("pdf", "audit-check")).json()
    qid = body["request_id"]
    args = dict(connection_id=r["connection_ref"], request_id=qid)
    log = admin(s, "/operations/events", **args).json()["items"]
    assert any(i["code"] == "ACCEPTED" and i["duration_ms"] is not None for i in log)
    own = admin(s, "/operations/events", limit=200).json()["items"]
    assert any(
        x["protocol"] == "admin" and x["stage"] == "end" and isinstance(x["duration_ms"], int)
        for x in own
    )
    assert all(x not in str(own) for x in (s.admin, r["business_key"], s.provider, "audit-check"))
    report = admin(s, "/operations/metrics", minutes=10).json()
    assert report["requests"] > 0 and report["unavailable"] == 0
    path = Path(os.environ["WKG_REGISTRY"])
    path.write_text("{}")
    report = admin(s, "/operations/metrics").json()
    assert (
        report["unavailable"] > 0
        and report["degraded"]
        and s.client.get("/readyz").status_code == 503
    )


def test_secondary_instance_isolated(svc, tmp_path, monkeypatch):
    """Same upstream employee and tenant IDs. Different trusted endpoint and registry entry."""
    from wkg.infrastructure.admin_auth import generate

    s = svc
    setup_employee(s, "instance.register", "instance.set", "instance.status", "instance.probe")
    result = ready(s)
    token = result["business_key"]
    cfg = tmp_path / "secondary.env"
    permit = tmp_path / "secondary.json"
    manifest = tmp_path / "directory.json"
    hostname = "secondary.invalid"
    url = "https://" + hostname
    cfg.write_text(s.env.read_text().replace("https://kb.example", url))
    permit.write_text(json.dumps(dict(s.approval, instance_id="east", base_url=url)))
    manifest.write_text(
        json.dumps(
            {"instances": {"east": dict(base_url=url, approval_file=str(permit), env_file=str(cfg))}}
        )
    )
    for path in (cfg, permit, manifest):
        path.chmod(0o600)
    monkeypatch.setenv("WKG_INSTANCE_CATALOG_FILE", str(manifest))
    keys = generate()
    policy = json.loads(s.path.read_bytes())
    policy["clients"].append(
        dict(
            s.actor,
            actor="secondary-issuer",
            actions=[*s.actor["actions"], "connection.inspect"],
            instance_id="east",
            instances=["east"],
            sha256=keys["sha256"],
        )
    )
    s.path.write_text(json.dumps(policy))

    def secondary(path, body, op=None):
        return _post(s.client, keys["admin_key"], path, body, op)

    calls = []
    down = False
    dispatch = httpx.HTTPTransport.handle_request

    def send(self, req):
        if req.url.host != hostname:
            return dispatch(self, req)
        calls.append(req.url.path)
        if req.url.path.endswith("/api-keys"):
            assert req.method == "GET"
            return answer([{**s.directory.issued[0], "token": "secondary-only"}])
        assert req.headers.get("x-api-key") != "space-secret"
        if req.url.path.endswith("knowledge-bases"):
            assert req.headers.get("x-api-key") == "secondary-only"
            if down:
                return httpx.Response(503, json={"success": False})
            return answer(
                [dict(id=s.bases[0]["id"], name="Secondary", type="document", tenant_id=909)]
            )
        return s.original(req)

    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", send)
    assert secondary("/instances/probe", {}).json()["code"] == "INSTANCE_DISABLED"
    assert calls == []
    assert admin(s, "/instances/register", op_id=uid(), expected_version=0).status_code == 200
    assert secondary("/instances/register", dict(op_id=uid(), expected_version=0)).status_code == 200
    assert secondary("/instances/probe", {}).json()["verified"]
    assert secondary("/instances/status", {}).json()["enabled"]
    other = secondary("/workspaces/onboard", NEW, uid()).json()
    assert other["code"] == "CONNECTION_BOUND" and other["tenant_id"] == "909"
    assert other["connection_ref"] != result["connection_ref"]
    target = dict(connection_id=other["connection_ref"])
    assert secondary("/connections/inspect", target).json()["visible_count"] == 1
    down = True
    assert secondary("/connections/inspect", target).status_code != 200
    assert (
        s.client.post(B + "/bases", headers=headers(token), json={}).json()["bases"][0]["name"]
        != "Secondary"
    )
    down = False
    assert (
        secondary(
            "/resources/status", dict(kind="connection", id=result["connection_ref"])
        ).status_code
        == 403
    )
    assert (
        admin(s, "/resources/status", kind="connection", id=other["connection_ref"]).status_code
        == 403
    )
    entries = json.loads(Path(os.environ["WKG_REGISTRY"]).read_bytes())
    assert {i["instance_id"] for i in entries.values()} == {"primary", "east"}
    assert len(entries) == 2 and {i["api_key"] for i in entries.values()} == {
        "secondary-only",
        "space-secret",
    }
    assert (
        secondary(
            "/instances/set-enabled", dict(op_id=uid(), expected_version=1, enabled=False)
        ).status_code
        == 200
    )
    count = len(calls)
    assert secondary("/workspaces/resolve", NEW).json()["code"] == "INSTANCE_DISABLED"
    assert (
        s.client.post(B + "/bases", headers=headers(token), json={}).json()["bases"][0]["id"]
        == s.bases[0]["id"]
    )
    assert len(calls) == count
    with db() as c:
        c.execute(
            "DELETE FROM connections WHERE id=%s AND instance_id='east'", (other["connection_ref"],)
        )


def test_instance_disable_stops_existing_key(svc):
    s = svc
    setup_employee(s, "instance.register", "instance.set", "instance.status", "instance.probe")
    result = ready(s)
    assert admin(s, "/instances/register", op_id=uid(), expected_version=0).json()["version"] == 1
    assert (
        admin(s, "/instances/set-enabled", op_id=uid(), expected_version=1, enabled=False).status_code
        == 200
    )
    count = len(s.directory.calls)
    assert (
        s.client.post(B + "/bases", headers=headers(result["business_key"]), json={}).status_code
        == 503
    )
    assert len(s.directory.calls) == count
    assert (
        admin(s, "/instances/set-enabled", op_id=uid(), expected_version=1, enabled=True).status_code
        == 409
    )
    assert (
        admin(s, "/instances/set-enabled", op_id=uid(), expected_version=2, enabled=True).json()[
            "version"
        ]
        == 3
    )
    assert (
        s.client.post(B + "/bases", headers=headers(result["business_key"]), json={}).status_code
        == 200
    )
    s.approval["base_url"] = "https://unexpected.invalid"
    s.env.write_text(s.env.read_text().replace("kb.example", "unexpected.invalid"))
    s.save()
    assert admin(s, "/instances/probe").json()["code"] == "CONFIG_DRIFT"


def key_fixture(s, mode="normal"):
    setup_employee(s, "space_key.rotate", "space_key.revoke", "space_key.preview")
    result = ready(s)
    cid = result["connection_ref"]
    s.approval.update(credential_target=dict(connection_id=cid, key_id="22"))
    s.approval["actions"] += ["space_key.rotate", "space_key.revoke"]
    s.save()
    calls = []
    old = s.directory.issued[0]
    state = {"mode": mode}

    def dispatch(r):
        path = r.url.path
        if path.endswith("/api-keys") and r.method == "POST":
            calls.append("issue")
            p = json.loads(r.content)
            assert p["name"].startswith("wkgateway-r-") and p["full_access"] is False
            assert p["knowledge_base_ids"] == [] and p["capabilities"] == ["retrieve", "ingest"]
            new = dict(p, scope_type="tenant", tenant_id="909", token="other-synthetic-key", id="23")
            if state["mode"] == "escalated":
                new["full_access"] = True
            s.directory.issued.append(new)
            if state["mode"] == "lost":
                raise httpx.ReadTimeout("synthetic")
            return answer(new, 201)
        if r.method == "DELETE":
            assert path.endswith("/api-keys/22")
            calls.append("retire")
            s.directory.issued.remove(old)
            if state["mode"] == "delete_lost":
                raise httpx.ReadTimeout("synthetic")
            return answer({})
        if r.headers.get("x-api-key") == "other-synthetic-key":
            if path.endswith("auth/me"):
                return answer({"tenant": {"id": 123 if state["mode"] == "wrong" else 909}})
            if path.endswith("knowledge-bases"):
                return answer(s.bases)
            if path.endswith("knowledge-search"):
                return answer([])
        return s.handle(r)

    s.directory.handle_request = dispatch
    body = dict(**NEW, connection_id=cid, key_id="22", expected_version=1, op_id=uid())
    return result, body, calls, state


@pytest.mark.parametrize("mode", ["normal", "delete_lost"])
def test_space_rotation_and_retirement(svc, mode):
    s = svc
    result, d, calls, state = key_fixture(s, mode)
    p = admin(s, "/space-keys/preview", **NEW, connection_id=d["connection_id"]).json()
    assert p["key_id"] == "22" and p["business_key_ids"] == [result["key_id"]]
    assert not calls
    r = admin(s, "/space-keys/rotate", **d)
    assert r.status_code == 200 and r.json()["key_id"] == "23" and r.json()["version"] == 2, (
        r.json().get("code")
    )
    assert "other-synthetic-key" not in r.text
    assert admin(s, "/space-keys/rotate", **d).json()["key_id"] == "23"
    assert calls == ["issue"]
    assert (
        s.client.post(
            B + "/search", headers=headers(result["business_key"]), json={"query": "test"}
        ).json()["code"]
        == "NO_MATCH"
    )
    assert (
        admin(
            s, "/space-keys/revoke", **{**d, "op_id": uid(), "expected_version": 2, "key_id": "18"}
        ).status_code
        == 403
    )
    retire = dict(d, expected_version=2, op_id=uid())
    if mode == "delete_lost":
        assert admin(s, "/space-keys/revoke", **retire).json()["code"] == "KEY_REVOKE_UNKNOWN"
    assert admin(s, "/space-keys/revoke", **retire).json()["code"] == "SPACE_KEY_REVOKED"
    assert calls == ["issue", "retire"]
    assert s.directory.opts["keys"][0]["name"] == "octop"
    assert (
        s.client.post(B + "/bases", headers=headers(result["business_key"]), json={}).status_code
        == 200
    )
    assert admin(s, "/workspaces/resolve", **NEW).json()["consistency"] == "CONSISTENT"
    registry = json.loads(Path(os.environ["WKG_REGISTRY"]).read_bytes())
    assert len(registry) == 1 and next(iter(registry.values()))["secret_version"] == 2
    status = s.call().json()
    assert status["code"] == "BUSINESS_READY" and status["connection_version"] == 2, status["code"]
    assert "business_key" not in status and calls == ["issue", "retire"]


@pytest.mark.parametrize("mode", ["lost", "wrong", "escalated", "stale", "no_permit", "bad_user"])
def test_rotation_fail_closed(svc, mode):
    s = svc
    result, d, calls, state = key_fixture(s, mode)
    if mode == "stale":
        d["expected_version"] = 2
    if mode == "no_permit":
        s.approval["actions"].remove("space_key.rotate")
        s.save()
    if mode == "bad_user":
        d["email"] = "staff@example.com"
    for _ in range(2):
        r = admin(s, "/space-keys/rotate", **d)
        assert r.status_code != 200
    assert len(calls) == int(mode in ("lost", "wrong", "escalated"))
    with db() as c:
        assert (
            one(c, "SELECT version FROM connections WHERE id=%s", d["connection_id"])["version"] == 1
        )
    assert (
        s.client.post(B + "/bases", headers=headers(result["business_key"]), json={}).status_code
        == 200
    )
    if mode == "wrong":
        state["mode"] = "normal"
        assert admin(s, "/space-keys/rotate", **d).json()["code"] == "SPACE_KEY_SWITCHED"
        assert calls == ["issue"]


def test_cutover_cleanup_and_replay(svc, monkeypatch):
    from wkg.infrastructure import workspace

    result, d, calls, _ = key_fixture(svc)
    write = workspace._write_private

    def fail(path, payload):
        if len(payload) == 1 and next(iter(payload.values()))["key_id"] == "23":
            raise OSError("temporary")
        write(path, payload)

    monkeypatch.setattr(workspace, "_write_private", fail)
    assert admin(svc, "/space-keys/rotate", **d).json()["code"] == "RECONCILE_REQUIRED"
    monkeypatch.setattr(workspace, "_write_private", write)
    assert admin(svc, "/space-keys/rotate", **d).json()["code"] == "SPACE_KEY_SWITCHED"
    assert len(json.loads(Path(os.environ["WKG_REGISTRY"]).read_bytes())) == 1 and calls == ["issue"]
    assert (
        svc.client.post(B + "/bases", headers=headers(result["business_key"]), json={}).status_code
        == 200
    )


def test_management_credential_change(svc):
    from wkg.infrastructure.admin_auth import generate

    s = svc
    setup_employee(s, "instance.status")
    result = ready(s)
    new = generate()
    s.actor["sha256"] = new["sha256"]
    s.save()
    assert admin(s, "/instances/status").status_code == 401
    assert _post(s.client, new["admin_key"], "/instances/status", {}).status_code == 200
    assert (
        s.client.post(B + "/bases", headers=headers(result["business_key"]), json={}).status_code
        == 200
    )


def test_revoked_employee_status_cannot_revive(svc):
    s = svc
    setup_employee(s, "subject.disable", "key.revoke")
    first = ready(s)

    def status():
        return admin(s, "/resources/status", id=s.op, kind="operation").json()

    assert status()["complete"]
    assert (
        admin(
            s, "/subjects/disable", id=first["subject_id"], op_id=uid(), expected_version=2
        ).status_code
        == 200
    )
    assert not status()["complete"]
    assert (
        admin(s, "/keys/revoke", id=first["key_id"], op_id=uid(), expected_version=2).status_code
        == 200
    )
    assert (
        admin(
            s, "/subjects/enable", id=first["subject_id"], op_id=uid(), expected_version=3
        ).status_code
        == 200
    )
    assert status()["code"] == "RECONCILE_REQUIRED"
    before = len(s.directory.calls)
    assert (
        s.client.post(B + "/bases", json={}, headers=headers(first["business_key"])).status_code
        == 401
    )
    assert len(s.directory.calls) == before


def test_one_missing_binding_is_local(svc):
    s = svc
    setup_employee(s, "ops.metrics")
    r = ready(s)
    bad = uid()
    with db() as c:
        c.execute(
            """INSERT INTO connections(id,instance_id,space_ref,proof_ref,binding,enabled,version)
              VALUES(%s,'primary',%s,%s,%s,true,1)""",
            (bad, uid(), uid(), "a" * 64),
        )
    try:
        assert s.client.get("/readyz").status_code == 200
        assert admin(s, "/operations/metrics", connection_id=bad).json()["unavailable"] == 1
        clean = admin(s, "/operations/metrics", connection_id=r["connection_ref"]).json()
        assert not clean["degraded"] and clean["connections"] == 1
        assert (
            s.client.post(B + "/bases", json={}, headers=headers(r["business_key"])).status_code
            == 200
        )
        s.actor["connections"] = [r["connection_ref"]]
        s.save()
        assert admin(s, "/operations/metrics", connection_id=bad).status_code == 403
    finally:
        with db() as c:
            c.execute("DELETE FROM connections WHERE id=%s", (bad,))


def test_preview_restrictions_do_not_expose_metadata(svc):
    s = svc
    setup_employee(s, "grant.preview")
    r = ready(s)
    requested = dict(
        connection_id=r["connection_ref"],
        subject_id=r["subject_id"],
        kb_scope_mode="selected",
        allowed_kb_ids=[r["default_write_kb_id"], "not-mine"],
        allow_write=True,
        allow_shared_read=False,
    )
    assert admin(s, "/grants/preview", **requested).status_code == 403
    result = admin(s, "/grants/preview", **requested, details=True).json()
    assert result["restrictions"] == [dict(id="not-mine", reason="NOT_VISIBLE")]
    assert [b["id"] for b in result["bases"]] == [r["default_write_kb_id"]]
    assert (
        admin(s, "/grants/preview", **{**requested, "allowed_kb_ids": []}, details=True).status_code
        == 400
    )


def test_metrics_open_unknown_and_recovery(svc):
    from wkg.infrastructure.identity import resolve

    s = svc
    setup_employee(s, "ops.metrics")
    r = ready(s)
    op = uid()
    with db() as c:
        p = resolve(c, token=r["business_key"])
        c.execute(
            """INSERT INTO receipts(domain,op,intent,implicit,target,tool,state)
            VALUES(%s,%s,%s,false,%s,'upload_document','UNKNOWN')""",
            (p["domain"], op, "a" * 64, r["default_write_kb_id"]),
        )

    def metrics():
        return admin(s, "/operations/metrics", connection_id=r["connection_ref"]).json()

    m = metrics()
    assert m["degraded"] and m["open_unknown_now"] == 1
    with db() as c:
        c.execute("UPDATE receipts SET state='REJECTED' WHERE domain=%s AND op=%s", (p["domain"], op))
    assert not metrics()["degraded"]


def test_disabled_admin_does_not_disable_others(svc):
    from wkg.infrastructure.admin_auth import generate

    s = svc
    setup_employee(s, "instance.status")
    r = ready(s)
    other = generate()
    rules = json.loads(s.path.read_bytes())
    rules["clients"].append(
        dict(s.actor, sha256=other["sha256"], actor="ops-b", actions=["instance.status"])
    )
    rules["clients"][0]["enabled"] = False
    s.path.write_text(json.dumps(rules))
    assert admin(s, "/instances/status").status_code == 401
    assert _post(s.client, other["admin_key"], "/instances/status", {}).status_code == 200
    assert (
        _post(
            s.client,
            other["admin_key"],
            "/keys/revoke",
            dict(id=r["key_id"], expected_version=2, op_id=uid()),
        ).status_code
        == 403
    )
    assert s.client.post(B + "/bases", headers=headers(r["business_key"]), json={}).status_code == 200


def test_documented_examples_are_valid():
    from jsonschema import Draft202012Validator

    from scripts.export_openapi import document

    doc = document()
    for entry in doc["paths"].values():
        post = entry["post"]
        body = post["requestBody"]["content"]["application/json"]
        if "example" in body:
            Draft202012Validator(body["schema"]).validate(body["example"])
    op = doc["paths"][B + "/documents/upload"]["post"]
    assert set(op["requestBody"]["content"]) == {
        "application/json",
        "application/pdf",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    }
    response = op["responses"]["200"]["content"]["application/json"]
    assert set(response["examples"]) == {"stage", "submit"}
    validator = Draft202012Validator({**response["schema"], "components": doc["components"]})
    for example in response["examples"].values():
        validator.validate(example["value"])
    assert all("X-Request-Id" in r["headers"] for r in op["responses"].values())
