"""Use the configured PostgreSQL database. Only intercept the native host."""

import json
import os
import secrets
from datetime import timedelta

import httpx
import pytest
from fastapi.testclient import TestClient

from scripts.testdb import isolate_process_env
from wkg.bootstrap import apply
from wkg.domain.common import now, uid
from wkg.infrastructure.database import schema
from wkg.infrastructure.ops import gate
from wkg.server import app

isolate_process_env()


def database_dsn():
    from scripts.testdb import TestDbUnsafe, isolated_dsn

    try:
        return isolated_dsn()
    except TestDbUnsafe as exc:
        pytest.skip(str(exc))


class Fake:
    def __init__(self):
        self.calls = []
        self.fail = None
        self.docs = {"doc": "a", "shared-doc": "s", "secret": "b"}
        self.content = {}
        self.remove = False
        self.owner = "1"
        self.fail_shared = False
        self.bad_search = False
        self.offset = 0
        self.pages = 2
        self.before = None
        self.posts = 0

    def handle(self, r):
        path = r.url.path.removeprefix("/api/v1")
        self.calls.append((r.method, path, dict(r.headers), r.read()))
        assert r.headers["x-api-key"] in ("native-A", "native-B")
        assert "authorization" not in r.headers and "x-tenant-id" not in r.headers

        def answer(data, **fields):
            return httpx.Response(200, json=dict(success=True, data=data, **fields))

        if path == "/knowledge-bases":
            return answer(
                [
                    dict(id=i, name="duplicate", tenant_id=self.owner, type="document")
                    for i in ("a", "b")
                ]
            )
        if path == "/shared-knowledge-bases":
            if self.fail_shared:
                raise httpx.ReadTimeout("fixture")
            return answer(
                []
                if self.remove
                else [
                    {
                        "knowledge_base": {
                            "id": "s",
                            "name": "duplicate",
                            "tenant_id": "2",
                            "type": "document",
                        }
                    }
                ]
            )
        if path == "/knowledge-search":
            j = json.loads(r.content)
            assert j["knowledge_base_ids"]
            if self.before:
                self.before()
            if self.bad_search:
                return answer(
                    [
                        dict(
                            id="evil",
                            knowledge_base_id="b",
                            knowledge_id="secret",
                            content="do-not-release",
                        )
                    ]
                )
            return answer(
                [
                    dict(
                        id="hit",
                        knowledge_base_id=k,
                        knowledge_id=d,
                        knowledge_title="document",
                        content=self.content.get(d, "text"),
                    )
                    for d, k in list(self.docs.items())
                    if k in j["knowledge_base_ids"] and j["query"] in self.content.get(d, "text")
                ]
            )
        if path.startswith("/knowledge/"):
            doc = path.split("/")[-1]
            if doc not in self.docs:
                return httpx.Response(404)
            return answer(
                dict(
                    id=doc, title="title", knowledge_base_id=self.docs[doc], parse_status="completed"
                )
            )
        if r.method == "POST":
            k = path.split("/")[2]
            self.posts += 1
            doc = uid()
            self.docs[doc] = k
            if path.endswith("/manual"):
                data = json.loads(r.content)
                assert data["status"] == "publish"
                self.content[doc] = data["content"]
            if self.fail == "timeout":
                raise httpx.ReadTimeout("lost reply")
            if self.fail == "invalid":
                return httpx.Response(200, json={"success": False})
            if self.fail == "wrong":
                return answer(dict(id=doc, knowledge_base_id="s"))
            return answer(dict(id=doc, knowledge_base_id=k))
        page = int(r.url.params["page"])
        size = int(r.url.params["page_size"])
        if path.startswith("/chunks/"):
            doc = path.split("/")[-1]
            rows = [
                dict(
                    id="c" + str(i),
                    chunk_index=i,
                    knowledge_base_id=self.docs[doc],
                    knowledge_id=doc,
                    content=self.content.get(doc, "text") + str(i + self.offset),
                )
                for i in range(self.pages)
            ]
        else:
            kb = path.split("/")[2]
            rows = [dict(id=d, knowledge_base_id=k) for d, k in self.docs.items() if k == kb]
        return answer(
            rows[(page - 1) * size : page * size], total=len(rows), page=page, page_size=size
        )


@pytest.fixture(scope="session")
def database(tmp_path_factory):

    from scripts.testdb import reset_public

    dsn = database_dsn()
    reset_public(dsn)
    os.environ.update(WKG_DATABASE_URL=dsn, WKG_MASTER_KEY=secrets.token_urlsafe(48))
    schema(True)
    gate("open", "test")
    yield dsn


@pytest.fixture(autouse=True)
def hide_runtime_db_unless_needed(request):
    needed = {"database", "upstream", "client", "peer", "protocol_stack"}
    if needed & set(getattr(request, "fixturenames", ())):
        if "database" in request.fixturenames:
            request.getfixturevalue("database")
            from wkg.infrastructure.database import db, one

            with db() as c:
                if one(c, "select to_regclass('public.workspace_ops') AS t")["t"]:
                    c.execute("DELETE FROM workspace_ops")
        # Each synthetic directory starts empty. Remove only this case's own primary
        # bindings and operation records, preserving the rest of the session fixture.
        isolated = "database" in request.fixturenames and (
            "onboard_client" in request.fixturenames
            or request.module.__name__.split(".")[-1] == "test_workspace"
        )
        if not isolated:
            yield
            return
        with db() as c:
            keep = [r["op"] for r in c.execute("SELECT op FROM resource_operations")]
            original = [r["id"] for r in c.execute("SELECT id FROM connections")]
        try:
            yield
        finally:
            with db() as c:
                c.execute("DELETE FROM resource_operations WHERE NOT (op = ANY(%s))", (keep,))
                c.execute(
                    """DELETE FROM connections WHERE instance_id='primary' AND NOT(id=ANY(%s))
                         AND id IN (SELECT connection_id FROM workspace_ops)
                         AND NOT EXISTS (SELECT 1 FROM grants WHERE connection_id=connections.id)
                         AND NOT EXISTS (SELECT 1 FROM usage_routes WHERE connection_id=connections.id)""",
                    (original,),
                )
        return
    saved = {
        key: os.environ.pop(key)
        for key in ("WKG_DATABASE_URL", "WKG_MASTER_KEY")
        if key in os.environ
    }
    yield
    os.environ.update(saved)


@pytest.fixture
def upstream(monkeypatch, tmp_path, database):
    fake = Fake()
    original = httpx.HTTPTransport.handle_request

    def send(self, request):
        if request.url.host == "native.test":
            return fake.handle(request)
        assert request.url.host in ("127.0.0.1", "localhost")
        return original(self, request)

    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", send)
    path = tmp_path / "registry.json"
    path.write_text(
        json.dumps(
            {
                k: dict(
                    api_key="native-" + k,
                    instance_id="dev",
                    space_ref="1",
                    base_url="https://native.test/api/v1",
                    identity_mode="tenant",
                    secret_version=1,
                    verified_write_ids=["a"],
                    fetch_policy_verified=True,
                    url_hosts=["example.com"],
                    purpose="gateway",
                    user_id="u-" + k.lower(),
                    key_id="kid-" + k.lower(),
                )
                for k in "AB"
            }
        )
    )
    if os.name == "posix":
        os.chmod(path, 0o600)
    monkeypatch.setenv("WKG_REGISTRY", str(path))
    return fake


def cmd(action, id, ver=0, **extra):
    return apply(
        {"op_id": uid(), "action": action, "id": id, "expected_version": ver, **extra}, "admin"
    )


def seed(ref="A", write=True, shared=True):
    s, c, g, k = [uid() for _ in range(4)]
    cmd("subject.sync", s, source="iam", kind="person", external_id=uid())
    cmd("subject.enable", s, 1)
    cmd("connection.bind", c, proof_ref=ref)
    # Synthetic per-subject attribution for this isolated fixture only.
    from wkg.infrastructure.billing import confirm

    confirm(
        "test",
        dict(
            connection_id=c,
            connection_version=1,
            subject_id=s,
            revision=0,
            billing_ref="fixture-" + s,
            allocation_ref="fixture-" + c,
            evidence_ref="offline-test",
        ),
    )
    policy = dict(
        subject_id=s,
        connection_id=c,
        allow_read=True,
        allow_write=write,
        allow_shared_read=shared,
        kb_scope_mode="selected",
        allowed_kb_ids=["a", "s"] if shared else ["a"],
    )
    cmd("grant.publish", g, **policy)
    expire = (now() + timedelta(days=1)).isoformat()
    args = dict(grant_id=g, app_instance="hermes", recipient_ref="client", expires_at=expire)
    token = cmd("key.issue", k, **args)["business_key"]
    cmd("key.acknowledge", k, 1, recipient_ref="client")
    return dict(s=s, c=c, g=g, k=k, token=token, policy=policy, args=args)


class Peer:
    def __init__(self, client, account):
        self.client = client
        self.account = account
        self.h = {
            "authorization": "Bearer " + account["token"],
            "accept": "application/json, text/event-stream",
        }
        self.counter = 0
        res = self.post(
            "initialize",
            {
                "protocolVersion": "2025-11-25",
                "capabilities": {},
                "clientInfo": {"name": "test", "version": "1"},
            },
        )
        assert res.status_code == 200, res.text
        self.h.update(
            {"mcp-session-id": res.headers["mcp-session-id"], "mcp-protocol-version": "2025-11-25"}
        )
        assert self.post("notifications/initialized", {}).status_code == 202

    def post(self, method, params, **headers):
        self.counter += 1
        d = dict(jsonrpc="2.0", method=method, params=params)
        if not method.startswith("notifications/"):
            d["id"] = self.counter
        return self.client.post("/mcp", json=d, headers={**self.h, **headers})

    def call(self, name, op=None, **kwargs):
        h = {"Idempotency-Key": op} if op else {}
        r = self.post("tools/call", dict(name=name, arguments=kwargs), **h)
        assert r.status_code == 200, r.text
        j = r.json()
        assert "result" in j, j
        value = j["result"]
        assert json.loads(value["content"][0]["text"]) == value["structuredContent"]
        return value["structuredContent"]


@pytest.fixture
def client(upstream):
    with TestClient(app) as c:
        yield c


@pytest.fixture
def peer(client):
    return Peer(client, seed())
