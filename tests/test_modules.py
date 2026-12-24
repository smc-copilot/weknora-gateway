"""Offline tests against the actual HTTP routes and an isolated PostgreSQL database."""

import ast
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from pathlib import Path

import httpx
import pytest
from conftest import seed
from fastapi.testclient import TestClient
from test_workspace import Directory, _approval, _write_env

from wkg.domain.common import now, uid
from wkg.domain.contract import TOOLS
from wkg.infrastructure.admin_auth import generate
from wkg.infrastructure.database import db
from wkg.interfaces.admin import ROUTES
from wkg.interfaces.rest import ROUTES as BUSINESS
from wkg.server import app

A = "/api/v1/admin"
B = "/api/v1/knowledge"


def test_layer_imports():
    base = Path(__file__).resolve().parents[1] / "src/wkg"
    assert (base / "domain/contract.py").is_file()
    for area in ("application", "domain", "interfaces"):
        files = set((base / area).glob("*.py"))
        assert files and not any(
            d.is_dir() and d.name != "__pycache__" for d in (base / area).iterdir()
        )
        if area == "interfaces":
            assert {"mcp", "rest", "admin", "http", "tools", "cli", "ops"} <= {p.stem for p in files}
            files.remove(base / "interfaces/cli.py")
        for f in files:
            tree = ast.parse(f.read_text(encoding="utf-8"))
            for n in ast.walk(tree):
                if isinstance(n, ast.ImportFrom):
                    modules = [n.module or ""]
                elif isinstance(n, ast.Import):
                    modules = [a.name for a in n.names]
                else:
                    continue
                for name in modules:
                    assert not name.startswith(
                        (
                            "httpx",
                            "psycopg",
                            "wkg.infrastructure",
                            "wkg.weknora",
                            "wkg.bootstrap",
                            "wkg.infrastructure.database",
                        )
                    ), f
                    if area in ("domain", "application"):
                        assert not name.startswith(
                            ("mcp", "fastapi", "starlette", "wkg.interfaces")
                        ), f
                    if area == "domain":
                        assert not name.startswith("wkg.application"), f
                    if area == "interfaces" and f.stem in ("mcp", "tools"):
                        assert not name.startswith("wkg.interfaces.rest"), f
                    if area == "interfaces" and f.stem in ("rest", "admin"):
                        assert not name.startswith("wkg.interfaces.mcp"), f
            assert '.execute("SELECT ' not in f.read_text(encoding="utf-8")
    assert set(BUSINESS.values()) == set(TOOLS)
    assert ROUTES["/employees/onboard"] == "employee.onboard"
    assert len(ROUTES) == len(set(ROUTES.values())) == 40


def auth(token):
    return {"Authorization": "Bearer " + token}


def test_protocol_equivalence_and_single_submission(peer, upstream):
    def rest(path, body, **headers):
        return peer.client.post(
            B + path, json=body, headers={**auth(peer.account["token"]), **headers}
        )

    for path, args in [
        ("/bases", {}),
        ("/search", {"query": "text"}),
        ("/documents/list", {}),
        ("/documents/read", {"knowledge_id": "doc"}),
        ("/documents/status", {"knowledge_id": "doc"}),
    ]:
        mcp = peer.call(BUSINESS[path], **args)
        http = rest(path, args)
        assert http.status_code == 200
        result = http.json()
        assert result.pop("request_id") != mcp.pop("request_id")
        assert result == mcp
    args = dict(title="note", content="message")
    first = peer.call("write_knowledge", op="cross", **args)
    assert first["code"] == "ACCEPTED"
    duplicate = rest("/documents/text", args, **{"Idempotency-Key": "cross"})
    assert duplicate.status_code == 200 and duplicate.json()["knowledge_id"] == first["knowledge_id"]
    assert (
        rest(
            "/documents/text", {**args, "title": "changed"}, **{"Idempotency-Key": "cross"}
        ).status_code
        == 409
    )
    assert upstream.posts == 1


def test_rest_rejections(peer, upstream):
    h = auth(peer.account["token"])
    for path, args in [
        ("text", dict(title="x", content="y")),
        ("upload", dict(attachment_ref="missing")),
        ("import-url", dict(url="https://example.com")),
    ]:
        r = peer.client.post(
            B + "/documents/" + path, json=dict(knowledge_base_id="s", **args), headers=h
        )
        assert r.json()["code"] == "TARGET_INVALID"
    assert upstream.posts == 0
    for headers, body in [
        ({**h, "x-tenant-id": "1"}, {}),
        (h, {"tenant_id": "1"}),
        (h, {"scope": None}),
    ]:
        assert peer.client.post(B + "/bases", json=body, headers=headers).status_code in (400, 401)
    upstream.fail_shared = True
    assert (
        peer.client.post(B + "/search", json={"query": "x"}, headers=h).json()["code"]
        == "SCOPE_INCOMPLETE"
    )
    assert peer.client.post(B + "/bases", json={"scope": "own"}, headers=h).json()["complete"] is True
    assert peer.client.post(A + "/workspaces/resolve", json={}, headers=h).status_code == 401


def test_rest_cannot_read_after_revoke(client, upstream):
    from conftest import cmd

    account = seed(write=False)
    h = auth(account["token"])
    assert (
        client.post(B + "/documents/text", json=dict(title="x", content="y"), headers=h).status_code
        == 403
    )
    cmd("key.revoke", account["k"], 2)
    assert client.post(B + "/bases", json={}, headers=h).status_code == 401


def test_cross_protocol_concurrent(peer, upstream):
    args = {"title": "one", "content": "one"}
    with ThreadPoolExecutor(max_workers=2) as workers:
        x = workers.submit(peer.call, "write_knowledge", "race", **args)
        y = workers.submit(
            peer.client.post,
            B + "/documents/text",
            json=args,
            headers={**auth(peer.account["token"]), "Idempotency-Key": "race"},
        )
        outcomes = [x.result()["code"], y.result().json()["code"]]
    assert "ACCEPTED" in outcomes and set(outcomes) <= {"ACCEPTED", "SUBMISSION_UNKNOWN"}
    assert upstream.posts == 1


class ModelFixture(Directory):
    def __init__(self):
        super().__init__()
        self.models = {}
        self.defaults = {}
        self.mutations = []
        self.lost = False
        self.fail_rotation = False
        self.tokens = {}
        self.added = False
        self.member_role = "viewer"
        self.created_user = False
        self.captured = []

    def handle_request(self, request):
        path = request.url.path.removeprefix("/api/v1/")
        method = request.method
        tenant = request.headers.get("x-tenant-id")
        self.captured.append((method, path))
        assert request.url.host == "kb.example"
        if path == "system/admin/users/create":
            self.created_user = True
            return httpx.Response(
                201,
                json={
                    "user": {"id": "u1", "email": "staff@example.com"},
                    "generated_password": "never-return",
                },
            )
        if path == "tenants" and method == "POST":
            return httpx.Response(
                201, json={"success": True, "data": {"id": 999, "api_key": "must-hide"}}
            )
        if path == "tenants/999/members/u1":
            if method == "PUT":
                self.member_role = json.loads(request.content)["role"]
            else:
                assert method == "DELETE"
                self.added = False
            return httpx.Response(200, json={"success": True})
        if path == "tenants/999/members":
            if method == "POST":
                assert json.loads(request.content) == {"email": "staff@example.com", "role": "viewer"}
                self.added = True
                return httpx.Response(201, json={"success": True})
            members = [{"user_id": "admin-1", "role": "owner", "status": "active"}]
            if self.added:
                members.append({"user_id": "u1", "role": self.member_role, "status": "active"})
            return httpx.Response(
                200, json={"success": True, "data": {"members": members, "total": len(members)}}
            )
        if not (path.startswith("models") or path == "tenants/kv/default-settings"):
            if path == "system/admin/users":
                self.opts["users"] = [
                    dict(id="u1", tenant_id=701, email="staff@example.com", is_active=True),
                    dict(id="u2", tenant_id=802, email="b@example.com", is_active=True),
                ]
            if path.endswith("/members"):
                self.opts["members"] = [
                    dict(user_id="u1" if tenant == "701" else "u2", status="active", role="owner")
                ]
            return super().handle_request(request)
        assert (
            request.headers["authorization"] == "Bearer jwt-sim"
            and "x-api-key" not in request.headers
        )
        assert tenant in ("701", "802")
        assert "debug" not in path
        rows = self.models.setdefault(tenant, {})
        defaults = self.defaults.setdefault(
            tenant, dict(utility_model_id="private", asr_model_id="asr")
        )

        def answer(data, code=200):
            return httpx.Response(code, json={"success": True, "data": data})

        if method != "GET":
            self.mutations.append((tenant, method, path))
            body = json.loads(request.content)
        if path == "tenants/kv/default-settings":
            if method == "PUT":
                defaults.update(body)
            return answer(defaults)
        if path == "models" and method == "GET":
            return answer(list(rows.values()))
        if path == "models" and method == "POST":
            i = uid()
            self.tokens[i] = body["parameters"].pop("api_key")
            rows[i] = dict(
                id=i,
                tenant_id=int(tenant),
                updated_at="v1",
                is_builtin=False,
                status="active",
                credentials={"api_key": {"configured": True}},
                **body,
            )
            if self.lost:
                self.lost = False
                raise httpx.ReadTimeout("lost response")
            return answer(rows[i], 201)
        i = path.split("/")[1]
        if method == "GET":
            return answer(rows[i])
        if path.endswith("/credentials"):
            if self.fail_rotation:
                self.fail_rotation = False
                return httpx.Response(503)
            self.tokens[i] = body["api_key"]
            rows[i]["updated_at"] = "v2"
            return answer({"fields": {"api_key": {"configured": True}}})
        assert "api_key" not in body["parameters"]
        rows[i].update(body)
        return answer(rows[i])


@pytest.fixture
def manager(database, monkeypatch, tmp_path):
    with db() as c:
        c.execute("DELETE FROM model_rollouts")
        c.execute("DELETE FROM resource_operations")
        c.execute(
            "DELETE FROM connections WHERE instance_id='primary' AND id NOT IN (SELECT connection_id FROM grants)"
        )
    env = _write_env(tmp_path / "ops.env")
    with env.open("a") as f:
        f.write(
            "MODEL_BASE_URL=https://llm.example/v1\nMODEL_API_KEY=not-for-employees\nMODEL_CHAT=chat\nMODEL_VISION=chat\nMODEL_EMBEDDING=embedding\nMODEL_RERANK=rerank\n"
        )
    approval = _approval(
        tmp_path / "approval.json",
        actions=[
            "read",
            "provision",
            "bind",
            "model.configure",
            "user.create",
            "space.create",
            "member.add",
            "member.role",
            "member.remove",
        ],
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
        actions=list(ROUTES.values()),
        enabled=True,
        expires_at=(now() + timedelta(hours=1)).isoformat(),
        emails=["staff@example.com", "b@example.com"],
        subjects=["s1", "s2"],
        connections=["*"],
        apps=["app"],
        independent_spaces=["999"],
        users=["u1"],
    )
    policy.write_text(json.dumps({"clients": [row]}))
    policy.chmod(0o600)
    for k, v in dict(
        WKG_APPROVAL_FILE=approval,
        WKG_RUN_ID="run-1",
        WKG_CANDIDATE_DIGEST="a" * 64,
        WKG_ADMIN_ENV_FILE=env,
        WKG_REGISTRY=tmp_path / "registry.json",
        WKG_ADMIN_POLICY_FILE=policy,
    ).items():
        monkeypatch.setenv(k, str(v))
    fake = ModelFixture()
    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", lambda _, r: fake.handle_request(r))
    with TestClient(app) as client:

        def call(path, body):
            return client.post(A + path, json=body, headers=auth(secret["admin_key"]))

        yield call, fake, client, secret["admin_key"], row, policy
    with db() as c:
        c.execute(
            "delete from business_keys where grant_id in (select id from grants where subject_id='s1')"
        )
        c.execute("delete from grants where subject_id='s1'")
        c.execute("delete from subjects where id='s1'")
        c.execute(
            "delete from connections where instance_id='primary' and space_ref IN ('701','802')"
        )


STAFF = {"email": "staff@example.com"}
CONFIG = dict(
    **STAFF,
    api_key="synthetic-employee-A",
    op_id="one",
    revision=1,
    subject_id="s1",
    embedding_dimension=1024,
)


def test_admin_boundaries(manager, monkeypatch):
    call, fake, client, token, row, path = manager
    assert client.post(B + "/bases", json={}, headers=auth(token)).status_code == 401
    assert call("/workspaces/resolve", dict(email="unassigned@example.com")).status_code == 403
    assert call("/workspaces/ensure", dict(**STAFF, tenant_id="701")).status_code == 400
    row["actions"] = ["workspace.resolve"]
    path.write_text(json.dumps({"clients": [row]}))
    assert call("/models/configure", CONFIG).status_code == 403
    monkeypatch.delenv("WKG_APPROVAL_FILE")
    assert call("/workspaces/resolve", STAFF).json()["code"] == "WAIT_MANUAL_CONFIG"
    assert not fake.captured


def test_email_and_model_replay(manager):
    call, fake, *_ = manager
    for _ in range(2):
        r = call("/workspaces/ensure", STAFF)
        assert r.status_code == 200 and r.json()["code"] == "CONNECTION_BOUND", r.text
        assert "space-secret" not in r.text
    assert fake.key_posts == 1
    result = call("/models/configure", CONFIG)
    assert result.json()["code"] == "CONFIGURED", result.text
    assert result.json()["confirmed_defaults"] == 4
    assert len(fake.models["701"]) == 3
    assert set(fake.tokens.values()) == {"synthetic-employee-A"}
    assert (
        fake.defaults["701"]["utility_model_id"] == "private"
        and fake.defaults["701"]["asr_model_id"] == "asr"
    )
    assert fake.defaults["701"]["vlm_model_id"] == fake.defaults["701"]["chat_model_id"]
    before = len(fake.mutations)
    assert call("/models/configure", CONFIG).json()["replayed"]
    assert call("/models/status", STAFF).json()["confirmed_defaults"] == 4
    assert len(fake.mutations) == before
    assert call("/models/configure", {**CONFIG, "api_key": "changed"}).status_code == 409
    with db() as c:
        raw = str(c.execute("SELECT * FROM model_rollouts").fetchall()) + str(
            c.execute("SELECT * FROM events").fetchall()
        )
    assert all(
        s not in result.text + raw
        for s in ("jwt-sim", "space-secret", "synthetic-employee-A", "not-for-employees")
    )


def test_no_global_fallback_and_separate_spaces(manager):
    call, fake, *_ = manager
    assert call("/models/configure", {**CONFIG, "api_key": ""}).status_code == 400
    assert (
        call(
            "/models/configure", {k: v for k, v in CONFIG.items() if k != "embedding_dimension"}
        ).json()["code"]
        == "EMBEDDING_DIMENSION_REQUIRED"
    )
    assert not fake.mutations
    assert call("/models/configure", CONFIG).status_code == 200
    second = {
        **CONFIG,
        "subject_id": "s2",
        "op_id": "two",
        "email": "b@example.com",
    }
    assert call("/models/configure", second).json()["code"] == "CREDENTIAL_REUSED"
    assert call("/models/configure", {**second, "api_key": "employee-B"}).status_code == 200
    assert {fake.tokens[i] for i in fake.models["802"]} == {"employee-B"}
    assert {fake.tokens[i] for i in fake.models["701"]} == {"synthetic-employee-A"}


def test_partial_recovery_rotation_and_drift(manager):
    call, fake, *_ = manager
    fake.lost = True
    assert call("/models/configure", CONFIG).json()["code"] == "UPSTREAM_UNKNOWN"
    assert call("/models/configure", CONFIG).json()["code"] == "CONFIGURED"
    assert len(fake.models["701"]) == 3
    newer = {
        **CONFIG,
        "api_key": "rotated",
        "revision": 2,
        "op_id": "rotate",
    }
    fake.fail_rotation = True
    assert call("/models/configure", newer).status_code == 502
    assert call("/models/configure", newer).json()["code"] == "CONFIGURED"
    assert all(v == "rotated" for v in fake.tokens.values())
    assert call("/models/configure", CONFIG).json()["code"] == "VERSION_CONFLICT"
    fake.defaults["701"]["rerank_model_id"] = "unknown"
    assert call("/models/status", STAFF).json()["code"] == "MODEL_DRIFT"
    assert call("/models/status", STAFF).json()["code"] == "DRIFT"


def test_parallel_model_delivery(manager):
    call, fake, *_ = manager
    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(lambda _: call("/models/configure", CONFIG), range(2)))
    assert sorted(x.json()["replayed"] for x in responses) == [False, True]
    assert len(fake.models["701"]) == 3


def test_resource_mutations_are_explicit(manager):
    call, fake, *_ = manager
    op = dict(op_id="create", username="staff", **STAFF)
    result = call("/users/create", op)
    assert result.json()["code"] == "USER_CREATED" and "never-return" not in result.text
    assert call("/users/create", op).json()["replayed"]
    created = call("/spaces/create", dict(op_id="space", name="team"))
    assert created.json()["tenant_id"] == "999" and "must-hide" not in created.text
    added = call(
        "/members/add", dict(op_id="member", tenant_id="999", **STAFF, role="viewer", user_id="u1")
    )
    assert added.json()["code"] == "MEMBERSHIP_CONFIRMED"
    target = dict(tenant_id="999", user_id="u1")
    assert (
        call(
            "/members/role", dict(op_id=uid(), **target, expected_role="viewer", role="admin")
        ).json()["role"]
        == "admin"
    )
    assert (
        call("/members/remove", dict(op_id=uid(), **target, expected_role="admin")).json()["code"]
        == "MEMBERSHIP_CONFIRMED"
    )
    assert not fake.added


def test_full_management_business_lifecycle(manager):
    call, fake, client, _, _, _ = manager

    def ok(path, **d):
        res = call(path, d)
        assert res.status_code == 200, (path, res.text)
        return res.json()

    def command(path, target, ver=0, **d):
        return ok(path, id=target, op_id=uid(), expected_version=ver, **d)

    cid = ok("/workspaces/ensure", **STAFF)["connection_ref"]
    subject = "s1"
    command("/subjects/sync", subject, kind="person", external_id="employee", source="hr")
    command("/subjects/enable", subject, 1)
    ok("/models/configure", **CONFIG)
    policy = dict(
        subject_id=subject,
        connection_id=cid,
        allow_write=False,
        allow_shared_read=True,
        kb_scope_mode="all",
    )
    assert ok("/grants/preview", **policy)["bases"] == []
    gid, kid = uid(), uid()
    command("/grants/publish", gid, allow_read=True, **policy)
    request = dict(
        id=kid,
        op_id=uid(),
        expected_version=0,
        grant_id=gid,
        app_instance="app",
        recipient_ref="app",
        expires_at=(now() + timedelta(hours=1)).isoformat(),
    )
    secret = ok("/keys/issue", **request)["business_key"]
    assert "business_key" not in ok("/keys/issue", **request)

    def search():
        return client.post(B + "/search", headers=auth(secret), json={"query": "query"})

    assert search().status_code == 401
    command("/keys/acknowledge", kid, 1, recipient_ref="app")
    assert search().json()["code"] == "NO_AVAILABLE_KB"
    assert ok("/resources/status", kind="key", id=kid)["state"] == "active"
    newer = {
        **CONFIG,
        "api_key": "different",
        "revision": 2,
        "op_id": "rotate",
    }
    ok("/models/configure", **newer)
    assert search().json()["code"] == "NO_AVAILABLE_KB"
    assert ok("/models/status", **STAFF)["revision"] == 2
    new_id = uid()
    issued = command("/keys/rotate", new_id, previous=kid, expires_at=request["expires_at"])
    assert search().json()["code"] == "NO_AVAILABLE_KB"
    command("/keys/acknowledge", new_id, 1, recipient_ref="app")
    assert search().status_code == 401
    secret = issued["business_key"]
    assert search().json()["code"] == "NO_AVAILABLE_KB"
    command("/connections/freeze", cid, 1)
    assert search().status_code == 401
    command("/connections/resume", cid, 2)
    assert search().json()["code"] == "NO_AVAILABLE_KB"
    command("/keys/revoke", new_id, 2)
    assert search().status_code == 401
    command("/grants/revoke", gid, 1)
    command("/subjects/disable", subject, 2)
    assert not ok("/resources/status", kind="subject", id=subject)["enabled"]


def test_missing_identity_and_unknown_response(manager):
    call, fake, *_ = manager
    fake.opts["lost_response"] = True
    first = call("/workspaces/ensure", STAFF)
    assert first.json()["code"] == "PROVISION_UNKNOWN"
    assert call("/workspaces/ensure", STAFF).json()["code"] == "PROVISION_UNKNOWN"
    assert fake.key_posts == 1
    fake.opts["platform_mismatch"] = True
    assert call("/models/configure", CONFIG).json()["code"] == "PLATFORM_CHECK_FAILED"
    assert len(fake.mutations) == 0


def test_unconfirmed_create_does_not_post_twice(manager):
    call, fake, *_ = manager
    fake.lost = True
    assert call("/models/configure", CONFIG).status_code == 409
    fake.models["701"].clear()
    assert call("/models/configure", CONFIG).json()["code"] == "RECONCILE_REQUIRED"
    assert len(fake.mutations) == 1


def test_v4_upgrade_retains_workspace_and_gate(database, monkeypatch):
    from scripts.testdb import reset_public
    from wkg.infrastructure import database as core
    from wkg.infrastructure.database import one, schema
    from wkg.infrastructure.ops import gate

    scripts = core.script_paths()
    assert [s.name for s in scripts] == [
        "001.sql",
        "002.sql",
        "003.sql",
        "004.sql",
        "005.sql",
        "006.sql",
        "007.sql",
    ]
    try:
        reset_public(database)
        with monkeypatch.context() as sandbox:
            sandbox.setattr(core, "script_paths", lambda: scripts[:4])
            assert schema(True)["version"] == 4
            with db() as c:
                c.execute(
                    "INSERT INTO connections VALUES('kept','primary','99','proof','marker',false,4)"
                )
                c.execute(
                    "INSERT INTO workspace_ops(operation_id,instance_id,user_id,space_ref,purpose,stage) VALUES('op','primary','usr','99','gateway','PROVISION_UNKNOWN')"
                )
        assert schema(True)["version"] == 7
        assert schema() == schema(True)
        with db() as c:
            assert one(c, "SELECT enabled FROM connections WHERE id='kept'")["enabled"] is False
            assert (
                one(c, "SELECT stage FROM workspace_ops WHERE operation_id='op'")["stage"]
                == "PROVISION_UNKNOWN"
            )
            assert one(c, "SELECT to_regclass('public.usage_routes') AS t")["t"] is None
    finally:
        reset_public(database)
        schema(True)
        gate("open", "test")


def test_simultaneous_ensure_two_staff(manager, monkeypatch):
    """Two workers per target, with distinct upstream and stored credentials."""
    import os
    from threading import Barrier

    call, fake, *_ = manager
    per_space = {"701": Directory(), "802": Directory()}

    def send(_transport, req):
        if req.url.path.endswith("/api-keys"):
            directory = per_space[req.headers["x-tenant-id"]]
            result = directory.handle_request(req)
            if req.method == "POST":
                data = directory.issued[0]
                data.update(
                    id="id-" + req.headers["x-tenant-id"], token="mock-" + req.headers["x-tenant-id"]
                )
                return httpx.Response(201, json={"success": True, "data": data})
            return result
        return fake.handle_request(req)

    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", send)
    barrier = Barrier(2, timeout=6)
    for email, tenant in [("staff@example.com", "701"), ("b@example.com", "802")]:

        def ensure(_, email=email):
            barrier.wait()
            return call("/workspaces/ensure", dict(email=email)).json()

        with ThreadPoolExecutor(max_workers=2) as workers:
            replies = list(workers.map(ensure, range(2)))
        assert all(r["code"] == "CONNECTION_BOUND" and r["tenant_id"] == tenant for r in replies), (
            replies
        )
        assert len({r["connection_ref"] for r in replies}) == 1
        assert per_space[tenant].key_posts == 1
    registry = json.loads(Path(os.environ["WKG_REGISTRY"]).read_text())
    assert {x["space_ref"]: x["api_key"] for x in registry.values()} == {
        "701": "mock-701",
        "802": "mock-802",
    }
    with db() as c:
        assert (
            len(
                c.execute(
                    "SELECT 1 FROM connections WHERE instance_id='primary' AND space_ref IN ('701','802')"
                ).fetchall()
            )
            == 2
        )


def _refresh_policy(policy, row, key_file, email="staff@example.com", employee="e1", subject="s1"):
    row = {
        **row,
        "actions": list({*row["actions"], "model.refresh"}),
        "onboarding_targets": [
            {
                "target_ref": "t1",
                "employee_ref": employee,
                "email": email,
                "username": "staff",
                "create_if_missing": False,
            }
        ],
        "employee_profiles": [
            {
                "employee_ref": employee,
                "source": "hr",
                "subject_id": subject,
                "grant_id": "g1",
                "key_id": "k1",
                "app_instance": "app",
                "recipient_ref": "r1",
                "revision": 1,
                "expires_at": "2027-12-31T00:00:00Z",
                "kb_name": "docs",
                "model_key_file": str(key_file),
            }
        ],
    }
    policy.write_text(json.dumps({"clients": [row]}))
    policy.chmod(0o600)
    return row


def test_model_refresh_updates_configured_employee(manager, tmp_path):
    from wkg.infrastructure.database import restrict_private

    call, fake, *_, policy = manager
    env = Path(policy).with_name("ops.env")
    key = tmp_path / "staff.key"
    key.write_text("synthetic-employee-A", encoding="ascii")
    restrict_private(key)
    _refresh_policy(policy, json.loads(policy.read_text())["clients"][0], key)
    env.write_text(
        env.read_text(encoding="utf-8") + "MODEL_EMBEDDING_DIMENSION=1024\n", encoding="utf-8"
    )
    assert call("/workspaces/ensure", STAFF).status_code == 200
    assert call("/models/configure", CONFIG).json()["code"] == "CONFIGURED"
    before = {i: row["name"] for i, row in fake.models["701"].items()}
    env.write_text(
        env.read_text(encoding="utf-8")
        .replace("MODEL_CHAT=chat", "MODEL_CHAT=chat-v2")
        .replace("MODEL_VISION=chat", "MODEL_VISION=chat-v2")
        + 'MODEL_EMBEDDING_CONFIG={"text_as_messages": false}\n',
        encoding="utf-8",
    )
    result = call("/models/refresh", {"email": STAFF["email"], "op_id": "refresh-1"})
    assert result.status_code == 200 and result.json()["code"] == "CONFIGURED", result.text
    assert result.json()["revision"] == 2
    assert result.json()["confirmed_defaults"] == 4
    names = {row["name"] for row in fake.models["701"].values()}
    assert names == {"chat-v2", "embedding", "rerank"}
    assert set(before) == set(fake.models["701"])
    embedding = next(row for row in fake.models["701"].values() if row["name"] == "embedding")
    assert embedding["parameters"]["spec"] == {"compat": {"text_as_messages": False}}
    again = call("/models/refresh", {"email": STAFF["email"], "op_id": "refresh-1"})
    assert again.json()["replayed"] is True
    latest = call("/models/refresh", {"email": STAFF["email"], "op_id": "refresh-2"})
    assert latest.json()["replayed"] is True and latest.json()["revision"] == 2


def test_model_refresh_rejects_unconfigured_and_missing_key(manager, tmp_path):
    from wkg.infrastructure.database import restrict_private

    call, fake, *_, policy = manager
    assert call("/workspaces/ensure", STAFF).status_code == 200
    missing = call("/models/refresh", {"email": STAFF["email"], "op_id": "refresh-missing"})
    assert missing.status_code == 404 and missing.json()["code"] == "NOT_FOUND"
    assert call("/models/configure", CONFIG).status_code == 200
    nokey = call("/models/refresh", {"email": STAFF["email"], "op_id": "refresh-nokey"})
    assert nokey.json()["code"] == "MODEL_KEY_REQUIRED"
    key = tmp_path / "staff.key"
    key.write_text("synthetic-employee-A", encoding="ascii")
    restrict_private(key)
    _refresh_policy(policy, json.loads(policy.read_text())["clients"][0], key)
    second = {
        **CONFIG,
        "subject_id": "s2",
        "op_id": "two",
        "email": "b@example.com",
        "api_key": "employee-B",
    }
    assert call("/models/configure", second).status_code == 200
    other = {i: fake.tokens[i] for i in fake.models["802"]}
    env = Path(policy).with_name("ops.env")
    env.write_text(
        env.read_text(encoding="utf-8").replace("MODEL_RERANK=rerank", "MODEL_RERANK=rerank-v2")
        + "MODEL_EMBEDDING_DIMENSION=1024\n",
        encoding="utf-8",
    )
    refreshed = call("/models/refresh", {"email": STAFF["email"], "op_id": "refresh-staff"})
    assert refreshed.status_code == 200 and refreshed.json()["revision"] == 2
    assert {fake.tokens[i] for i in fake.models["701"]} == {"synthetic-employee-A"}
    assert {i: fake.tokens[i] for i in fake.models["802"]} == other
    assert {row["name"] for row in fake.models["802"].values()} == {"chat", "embedding", "rerank"}
