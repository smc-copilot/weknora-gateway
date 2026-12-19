"""Use the configured PostgreSQL database. Only intercept the native host."""

import json
import os
import secrets
from datetime import timedelta
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from wkg.admin import apply
from wkg.core import now, schema, uid
from wkg.ops import gate
from wkg.server import app


def _load_env():
    path = Path(__file__).resolve().parents[1] / ".env"
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key, value = key.strip(), value.strip().strip('"').strip("'")
        if key == "DATABASE_URL":
            os.environ[key] = value
        elif not key.startswith("WEKNORA_"):
            os.environ.setdefault(key, value)


_load_env()
for _secret in (
    "WEKNORA_ADMIN_USERNAME",
    "WEKNORA_ADMIN_PASSWORD",
    "WEKNORA_PLATFORM_API_KEY",
    "WEKNORA_BASE_URL",
):
    os.environ.pop(_secret, None)


def database_dsn():
    raw = os.environ.get("DATABASE_URL") or os.environ.get("WKG_DATABASE_URL")
    if not raw:
        raise RuntimeError("DATABASE_URL is required")
    dsn = raw.replace("postgresql+asyncpg://", "postgresql://", 1)
    from psycopg.conninfo import conninfo_to_dict

    info = conninfo_to_dict(dsn)
    if info.get("dbname") != os.environ.get("WKG_TEST_DBNAME", "wk_gateway"):
        raise RuntimeError("TEST_DB_UNSAFE")
    return dsn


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
    import psycopg

    dsn = database_dsn()
    with psycopg.connect(dsn, autocommit=True) as c:
        c.execute("DROP SCHEMA IF EXISTS public CASCADE")
        c.execute("CREATE SCHEMA public")
    os.environ.update(WKG_DATABASE_URL=dsn, WKG_MASTER_KEY=secrets.token_urlsafe(48))
    schema(True)
    gate("open", "test")
    yield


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
