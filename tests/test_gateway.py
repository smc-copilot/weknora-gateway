import asyncio
import io
import json
import os
import re
import socket
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from pathlib import Path

import httpx
import pytest
import uvicorn
from conftest import Peer, cmd, seed
from fastapi.testclient import TestClient
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

from wkg.application.knowledge import backend, bind, principal
from wkg.bootstrap import apply, knowledge
from wkg.domain.common import Error, now, uid
from wkg.infrastructure.database import db, one, schema
from wkg.infrastructure.files import stage
from wkg.infrastructure.identity import resolve
from wkg.infrastructure.ops import ack, events, gate, metrics
from wkg.server import app


def test_schema(database):
    assert schema(True) == schema()
    with db() as c:
        c.execute("create table drift(id int)")
    try:
        with pytest.raises(Error, match="SCHEMA_DRIFT"):
            schema()
    finally:
        with db() as c:
            c.execute("drop table drift")


def _reset_public():
    from scripts.testdb import reset_public

    reset_public(os.environ["WKG_DATABASE_URL"])


def _v1_database():
    from pathlib import Path

    from wkg.infrastructure.database import mac, sha, shape

    _reset_public()
    sql = (Path(__file__).resolve().parents[1] / "src/wkg/migrations/001.sql").read_bytes()
    with db() as c:
        c.execute(sql.decode())
        c.execute(
            "INSERT INTO wkg_schema VALUES(1,%s,%s,false,%s)",
            (sha(sql), shape(c), mac("schema", 1)),
        )
        c.execute(
            """INSERT INTO subjects VALUES(%s,'iam','person',%s,'',true,1)""",
            ("person-1", "ext-1"),
        )
        c.execute(
            """INSERT INTO connections VALUES(%s,'dev','1','A','bind',true,1)""",
            ("conn-1",),
        )
        c.execute(
            """INSERT INTO grants VALUES(%s,'person-1','conn-1',false,true,ARRAY['a'],NULL,NULL,false,1)""",
            ("grant-1",),
        )
        c.execute(
            """INSERT INTO business_keys VALUES(%s,'digest-1','grant-1','hermes','client',ARRAY['a'],false,now()+interval '1 day','revoked',NULL,1)""",
            ("key-1",),
        )


def test_schema_upgrades_from_version_1(database, monkeypatch):
    from pathlib import Path

    import psycopg

    from wkg.infrastructure.ops import gate

    try:
        _v1_database()
        assert schema()["version"] == 1
        with db() as c:
            assert one(c, "select to_regclass('public.schema_upgrades') AS t")["t"] is None
            assert one(c, "select state from business_keys where id='key-1'")["state"] == "revoked"
            assert one(c, "select ready from wkg_schema")["ready"] is False
        upgraded = schema(True)
        assert upgraded["version"] == 5
        assert schema(True) == upgraded
        with db() as c:
            assert one(c, "select count(*) AS n from schema_upgrades")["n"] == 4
            assert one(c, "select state from business_keys where id='key-1'")["state"] == "revoked"
            assert one(c, "select ready from wkg_schema")["ready"] is False
        original = Path.read_bytes

        def broken(self):
            if self.name == "002.sql":
                return b"SELECT 1/0;\n"
            return original(self)

        monkeypatch.setattr(Path, "read_bytes", broken)
        _v1_database()
        with pytest.raises(psycopg.Error):
            schema(True)
        assert schema()["version"] == 1
    finally:
        monkeypatch.undo()
        _reset_public()
        schema(True)
        gate("open", "test")


def gateway_ports(text):
    lines = text.splitlines()
    start = next(i for i, line in enumerate(lines) if line == "  gateway:")
    block = []
    for line in lines[start + 1 :]:
        if line and not line.startswith(" "):
            break
        if line.startswith("  ") and not line.startswith("    "):
            break
        block.append(line)
    body = "\n".join(block)
    assert "network_mode:" not in body
    assert "0.0.0.0:" not in body and "[::]" not in body
    ports = re.findall(r"ports:\s*\[([^\]]*)\]", body)
    assert len(ports) == 1
    values = re.findall(r'"([^"]+)"', ports[0])
    assert values and all(item.startswith("127.0.0.1:") for item in values)
    return values


def test_compose_binds_loopback():
    text = Path("compose.yaml").read_text(encoding="utf-8")
    assert gateway_ports(text) == ["127.0.0.1:${WKG_PORT:-8765}:8080"]
    assert gateway_ports('  gateway:\n    ports: ["127.0.0.1:9000:8080"]\n') == [
        "127.0.0.1:9000:8080"
    ]
    with pytest.raises(AssertionError):
        gateway_ports('  gateway:\n    ports: ["0.0.0.0:8765:8080"]\n')
    with pytest.raises(AssertionError):
        gateway_ports('  gateway:\n    ports: ["8080:8080"]\n')
    with pytest.raises(AssertionError):
        gateway_ports("  gateway:\n    network_mode: host\n    ports: []\n")


def test_registry_must_be_private(tmp_path, monkeypatch):
    from wkg.infrastructure.database import assert_private

    path = tmp_path / "registry.json"
    path.write_text("{}", encoding="utf-8")
    monkeypatch.setattr("wkg.infrastructure.database.os.name", "posix")
    modes = iter([0o100644, 0o100600, 0o100400])
    monkeypatch.setattr("wkg.infrastructure.database.file_mode", lambda p: next(modes))
    with pytest.raises(Error) as caught:
        assert_private(path)
    assert caught.value.code == "PRIVATE_FILE"
    assert_private(path)
    assert_private(path)


def test_startup_rejects_wide_config(tmp_path, monkeypatch):
    registry = tmp_path / "registry.json"
    dsn = tmp_path / "dsn"
    registry.write_text("{}", encoding="utf-8")
    dsn.write_text("postgresql://invalid", encoding="utf-8")
    monkeypatch.setenv("WKG_REGISTRY", str(registry))
    monkeypatch.setenv("WKG_DATABASE_URL_FILE", str(dsn))
    monkeypatch.setattr("wkg.infrastructure.database.os.name", "posix")
    monkeypatch.setattr(
        "wkg.infrastructure.database.file_mode",
        lambda path: 0o100644 if str(path).endswith("dsn") else 0o100600,
    )
    with pytest.raises(Error) as caught:
        with TestClient(app):
            pass
    assert caught.value.code == "PRIVATE_FILE"


def test_http(peer):
    assert peer.client.get("/mcp", headers=peer.h).status_code == 405
    assert peer.client.get("/mcp").status_code == 401
    assert peer.post("tools/list", {}, origin="https://wrong.test").status_code == 403
    assert peer.post("tools/list", {}, **{"mcp-protocol-version": "1"}).status_code == 400
    assert peer.post("tools/list", {}, **{"x-tenant-id": "9"}).status_code == 401
    assert len(peer.post("tools/list", {}).json()["result"]["tools"]) == 8
    assert peer.post("xyz", {}).json()["error"]["code"] == -32601
    assert peer.client.delete("/mcp", headers=peer.h).status_code == 204
    assert peer.post("tools/list", {}).status_code == 404


@pytest.mark.parametrize(
    "bad",
    [
        {"scope": None},
        {"tenant_id": "22"},
        {"knowledge_base_ids": []},
        {"match_count": 0},
        {"query": " "},
        {"query": "foo", "api_key": "fake"},
    ],
)
def test_unknown_params(peer, bad):
    assert (
        peer.post(
            "tools/call", dict(name="search_knowledge", arguments={"query": "text", **bad})
        ).json()["error"]["code"]
        == -32602
    )


def test_selected(peer, upstream):
    assert [x["id"] for x in peer.call("list_knowledge_bases")["bases"]] == ["a", "s"]
    assert (
        peer.call("search_knowledge", query="text", knowledge_base_ids=["a", "b"])["code"]
        == "ACCESS_DENIED"
    )
    assert not any(p == "/knowledge-search" for _, p, _, _ in upstream.calls)
    assert peer.call("search_knowledge", query="missing")["code"] == "NO_MATCH"
    assert len(peer.call("search_knowledge", query="text")["hits"]) == 2
    assert peer.call("read_document", knowledge_id="secret")["code"] == "ACCESS_DENIED"
    assert not any(p == "/chunks/secret" for _, p, _, _ in upstream.calls)
    upstream.bad_search = True
    value = peer.call("search_knowledge", query="text")
    assert value["code"] == "ACCESS_DENIED" and "do-not-release" not in str(value)


def test_source_failure(peer, upstream):
    upstream.fail_shared = True
    assert peer.call("list_knowledge_bases")["complete"] is False
    assert peer.call("search_knowledge", query="text")["code"] == "SCOPE_INCOMPLETE"
    assert peer.call("search_knowledge", query="text", scope="own")["code"] == "OK"


def test_shared_revoke(peer, upstream):
    assert peer.call("read_document", knowledge_id="shared-doc")["source"] == "shared"
    upstream.remove = True
    assert peer.call("get_document_status", knowledge_id="shared-doc")["code"] == "ACCESS_DENIED"


def test_paging(peer, upstream):
    upstream.docs["next"] = "a"
    page = peer.call("list_documents", page_size=1)
    assert len(page["pages"]) == 2
    assert [
        x["knowledge_base_id"]
        for x in peer.call("list_documents", page_size=1, cursor=page["next_cursor"])["pages"]
    ] == ["a"]
    cursor = peer.call("read_document", knowledge_id="doc", page_size=1)["next_cursor"]
    assert (
        peer.call("read_document", knowledge_id="doc", page_size=1, cursor=cursor)["chunks"][0][
            "chunk_index"
        ]
        == 1
    )
    upstream.offset = 4
    assert (
        peer.call("read_document", knowledge_id="doc", page_size=1, cursor=cursor)["code"]
        == "CURSOR_INVALID"
    )


def test_large_text(peer, upstream):
    upstream.content["doc"] = "中" * 90000
    r = peer.call("read_document", knowledge_id="doc", page_size=1)
    assert r["truncated"] and len(r["chunks"][0]["text"].encode()) <= 262144
    s = peer.call("read_document", knowledge_id="doc", page_size=1, cursor=r["next_cursor"])
    assert r["chunks"][0]["text"] + s["chunks"][0]["text"] == "中" * 90000 + "0"


def test_shared_no_post(peer, upstream):
    for name, args in [
        ("write_knowledge", dict(title="x", content="y")),
        ("upload_document", dict(attachment_ref="missing")),
        ("import_url", dict(url="https://example.com")),
    ]:
        assert peer.call(name, knowledge_base_id="s", **args)["code"] == "TARGET_INVALID"
    assert upstream.posts == 0


def test_read_only(client, upstream):
    peer = Peer(client, seed(write=False, shared=False))
    assert len(peer.post("tools/list", {}).json()["result"]["tools"]) == 5
    assert peer.call("write_knowledge", title="x", content="y")["code"] == "ACCESS_DENIED"
    assert peer.call("list_knowledge_bases", scope="shared")["code"] == "ACCESS_DENIED"
    assert upstream.posts == 0


def test_write_readback(peer, upstream):
    args = dict(title="t", content="unique_marker")
    r = peer.call("write_knowledge", "op1", **args)
    d = r["knowledge_id"]
    assert r["code"] == "ACCEPTED" and r["knowledge_base_id"] == "a"
    assert peer.call("write_knowledge", "op1", **args)["knowledge_id"] == d
    assert (
        peer.call("write_knowledge", "op1", title="t", content="new")["code"]
        == "IDEMPOTENCY_CONFLICT"
    )
    assert upstream.posts == 1
    assert not peer.call("get_document_status", knowledge_id=d)["retrieval_verified"]
    assert knowledge.inspect(peer.account["k"], "op1", "qa", "verify", marker="unique_marker")[
        "verified"
    ]
    assert peer.call("get_document_status", knowledge_id=d)["retrieval_verified"]


@pytest.mark.parametrize("mode", ["invalid", "wrong", "timeout"])
def test_unknown(peer, upstream, mode):
    upstream.fail = mode
    r = [peer.call("write_knowledge", title="n", content="new") for _ in range(2)]
    assert [x["code"] for x in r] == ["SUBMISSION_UNKNOWN"] * 2
    assert r[0]["operation_id"] == r[1]["operation_id"]
    assert upstream.posts == 1
    with pytest.raises(Error, match="PROOF_REQUIRED"):
        knowledge.inspect(peer.account["k"], r[0]["operation_id"], "qa", "not-sent")


def test_parallel(client, upstream):
    peers = [Peer(client, seed(k)) for k in "AB"]
    assert (
        peers[0].post("tools/list", {}, authorization=peers[1].h["authorization"]).status_code == 404
    )
    with ThreadPoolExecutor(8) as pool:
        results = list(
            pool.map(
                lambda i: peers[i % 2].call("write_knowledge", "once", title="t", content="parallel"),
                range(12),
            )
        )
    assert all(r["code"] in ("ACCEPTED", "SUBMISSION_UNKNOWN") for r in results)
    assert upstream.posts == 2
    assert {header["x-api-key"] for method, _, header, _ in upstream.calls if method == "POST"} == {
        "native-A",
        "native-B",
    }


def test_context_reset(peer):
    with db() as c:
        p = resolve(c, kid=peer.account["k"])
    from wkg.weknora.knowledge import Native

    with bind(p, Native):
        client = backend()
        assert backend() is client
    assert client.client.is_closed
    with pytest.raises(PermissionError):
        principal()


def test_disable_during_search(peer, upstream):
    upstream.before = lambda: cmd("subject.disable", peer.account["s"], 2)
    v = peer.call("search_knowledge", query="text")
    assert "hits" not in v
    assert peer.post("tools/list", {}).status_code == 401


def test_rotation(peer):
    a = peer.account
    k = uid()
    d = dict(
        id=k,
        op_id=uid(),
        action="key.rotate",
        expected_version=0,
        previous=a["k"],
        expires_at=a["args"]["expires_at"],
    )
    token = apply(d, "admin")["business_key"]
    assert "business_key" not in apply(d, "admin")
    assert peer.post("tools/list", {}, authorization="Bearer " + token).status_code == 401
    assert peer.post("tools/list", {}).status_code == 200
    cmd("key.acknowledge", k, 1, recipient_ref="client")
    assert peer.post("tools/list", {}).status_code == 401
    assert Peer(peer.client, dict(token=token)).post("tools/list", {}).status_code == 200


def test_grant_scope(peer):
    a = peer.account
    with pytest.raises(Error, match="VERSION_CONFLICT"):
        cmd("grant.revoke", a["g"], 0)
    policy = {**a["policy"], "allowed_kb_ids": ["a"]}
    cmd("grant.publish", a["g"], 1, **policy)
    assert peer.post("tools/list", {}).status_code == 404
    assert Peer(peer.client, a).call("list_knowledge_bases", scope="shared")["bases"] == []
    cmd("grant.revoke", a["g"], 2)
    assert peer.post("tools/list", {}).status_code == 401


def test_rejected_upload_clears_payload(peer, client, upstream):
    from pypdf import PdfWriter

    from wkg.server import maintain

    writer = PdfWriter()
    writer.add_blank_page(width=100, height=100)
    data = io.BytesIO()
    writer.write(data)
    pdf = data.getvalue()
    ref = stage(peer.account["k"], "blank.pdf", pdf, "qa")["attachment_ref"]
    kept = stage(peer.account["k"], "keep.pdf", pdf, "qa")["attachment_ref"]
    other = stage(Peer(client, seed(ref="B")).account["k"], "blank.pdf", pdf, "qa")["attachment_ref"]
    with db() as c:
        assert one(c, "SELECT payload FROM attachments WHERE ref=%s", ref)["payload"] is not None
    assert (
        peer.call("upload_document", attachment_ref=ref, knowledge_base_id="s")["code"]
        == "TARGET_INVALID"
    )
    assert upstream.posts == 0
    with db() as c:
        assert one(c, "SELECT payload FROM attachments WHERE ref=%s", ref)["payload"] is None
        assert one(c, "SELECT payload FROM attachments WHERE ref=%s", kept)["payload"] is not None
        assert one(c, "SELECT payload FROM attachments WHERE ref=%s", other)["payload"] is not None
    maintain()
    with db() as c:
        assert one(c, "SELECT payload FROM attachments WHERE ref=%s", ref)["payload"] is None
        assert one(c, "SELECT payload FROM attachments WHERE ref=%s", kept)["payload"] is not None


def test_files(peer, upstream):
    from pypdf import PdfWriter

    writer = PdfWriter()
    writer.add_blank_page(width=100, height=100)
    data = io.BytesIO()
    writer.write(data)
    with pytest.raises(Error):
        stage(peer.account["k"], "not.pdf", b"random", "qa")
    ref = stage(peer.account["k"], "blank.pdf", data.getvalue(), "qa")["attachment_ref"]
    assert peer.call("upload_document", "file", attachment_ref=ref)["code"] == "ACCEPTED"
    assert peer.call("upload_document", "file", attachment_ref=ref)["code"] == "ACCEPTED"
    assert upstream.posts == 1
    with db() as c:
        assert one(c, "SELECT payload FROM attachments WHERE ref=%s", ref)["payload"] is None


def test_url(peer, upstream, monkeypatch):
    for url in (
        "http://example.com",
        "https://example.com/?token=secret",
        "https://localhost",
        "https://example.com@localhost",
    ):
        assert peer.call("import_url", url=url)["code"] == "URL_DENIED"
    for host, want in (("127.0.0.1", "URL_DENIED"), ("93.184.216.34", "ACCEPTED")):
        monkeypatch.setattr(
            socket, "getaddrinfo", lambda *a, host=host, **kw: [(2, 1, 6, "", (host, 443))]
        )
        assert peer.call("import_url", url="https://example.com/a")["code"] == want
    assert upstream.posts == 1


def test_audit(peer):
    peer.call("write_knowledge", title="not-in-events", content="super-private-text")
    mark = gate("checkpoint", "qa")
    log = json.dumps(events(0, 1000))
    assert all(
        x not in log
        for x in ("super-private-text", "not-in-events", "native-A", peer.account["token"])
    )
    assert ack(**mark["head"])["ack"] > 0
    assert metrics((now() - timedelta(days=1)).isoformat(), now().isoformat())["requests"] > 0
    gate("close", "qa")
    assert peer.client.get("/readyz").status_code == 503
    with pytest.raises(Error):
        gate("open", "qa", {"head": mark["head"], "proof": "invalid"})
    gate("open", "qa", mark)
    assert peer.post("tools/list", {}).status_code == 404


def test_real_sdk(upstream):
    """A real MCP SDK client and HTTP socket. Only the WeKnora side is simulated."""
    a = seed()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        srv = uvicorn.Server(uvicorn.Config(app, log_level="error", ws="none", loop="asyncio"))
        worker = threading.Thread(target=srv.run, kwargs={"sockets": [sock]}, daemon=True)
        worker.start()
        try:
            for _ in range(150):
                if srv.started:
                    break
                time.sleep(0.02)
            assert srv.started

            async def run():
                async with (
                    httpx.AsyncClient(
                        headers={"Authorization": "Bearer " + a["token"]}, trust_env=False
                    ) as client,
                    streamable_http_client(f"http://127.0.0.1:{port}/mcp", http_client=client) as (
                        r,
                        w,
                        _,
                    ),
                    ClientSession(r, w) as session,
                ):
                    info = await session.initialize()
                    assert info.serverInfo.version == "0.3.0rc3"
                    assert len((await session.list_tools()).tools) == 8
                    data = await session.call_tool("list_knowledge_bases", {})
                    assert not data.isError and len(data.structuredContent["bases"]) == 2

            asyncio.run(run())
        finally:
            srv.should_exit = True
            worker.join(4)


@pytest.mark.parametrize("mode", ["tenant", "direct", "signed"])
def test_identity_mode(upstream, mode):
    import os
    from pathlib import Path

    import jwt

    from wkg.infrastructure.database import mac
    from wkg.infrastructure.registry import registry
    from wkg.weknora.knowledge import Native

    path = Path(os.environ["WKG_REGISTRY"])
    item = json.loads(path.read_text())["A"]
    item.update(identity_mode=mode, external_user_id="user01", subject_id="s1", signing_key="t" * 48)
    path.write_text(json.dumps({"A": item}))
    p = dict(
        proof_ref="A",
        instance_id="dev",
        space_ref="1",
        subject_id="s1",
        binding=mac("resource", registry("A")),
    )
    api = Native(p)
    try:
        api.list_knowledge_bases()
    finally:
        api.close()
    h = upstream.calls[-1][2]
    if mode == "tenant":
        assert not any(k.startswith("x-external") for k in h)
    if mode == "direct":
        assert h["x-external-user-id"] == "user01"
    if mode == "signed":
        claims = jwt.decode(
            h["x-external-user-token"], "t" * 48, algorithms=["HS256"], audience="weknora"
        )
        assert claims["tenant_id"] == "1" and claims["sub"] == "user01"
    if mode != "tenant":
        with pytest.raises(Error):
            Native({**p, "subject_id": "s2"})


def test_missing_connection(peer, upstream):
    import os
    from pathlib import Path

    Path(os.environ["WKG_REGISTRY"]).write_text("{}")
    previous = len(upstream.calls)
    assert peer.post("tools/list", {}).status_code == 503
    assert previous == len(upstream.calls)


def test_mismatched_tenant(upstream):
    upstream.owner = "9"
    with pytest.raises(Error, match="SPACE_MISMATCH"):
        cmd("connection.bind", uid(), proof_ref="A")


def test_freeze_resume(peer):
    a = peer.account
    cmd("connection.freeze", a["c"], 1)
    assert peer.post("tools/list", {}).status_code == 401
    cmd("connection.resume", a["c"], 2, proof_ref="B")
    assert peer.post("tools/list", {}).status_code == 404
    assert Peer(peer.client, a).call("list_knowledge_bases")["code"] == "OK"


def test_key_scope(peer):
    a = peer.account
    kid = uid()
    t = cmd("key.issue", kid, **a["args"], limit_ids=["s"], read_only=True)
    cmd("key.acknowledge", kid, 1, recipient_ref="client")
    scoped = Peer(peer.client, dict(token=t["business_key"]))
    assert scoped.call("list_knowledge_bases", scope="own")["bases"] == []
    assert (
        scoped.call("search_knowledge", knowledge_base_ids=["s", "a"], query="text")["code"]
        == "ACCESS_DENIED"
    )
    cmd("key.revoke", kid, 2)
    assert scoped.post("tools/list", {}).status_code == 401
    assert peer.post("tools/list", {}).status_code == 200


def test_cursor_across_peers(peer):
    c = peer.call("read_document", knowledge_id="doc", page_size=1)["next_cursor"]
    other = Peer(peer.client, seed("B"))
    assert (
        other.call("read_document", knowledge_id="doc", page_size=1, cursor=c)["code"]
        == "CURSOR_INVALID"
    )


def test_dedup_after_default_change(peer, upstream):
    a = peer.account
    r = peer.call("write_knowledge", title="t", content="body")
    cmd(
        "grant.publish",
        a["g"],
        1,
        **{**a["policy"], "allowed_kb_ids": ["a", "b"], "default_write_kb_id": "b"},
    )
    other = Peer(peer.client, a)
    assert (
        other.call("write_knowledge", title="t", content="body")["knowledge_id"] == r["knowledge_id"]
    )
    assert other.call("write_knowledge", title="t", content="new")["knowledge_base_id"] == "b"
    assert upstream.posts == 2


def test_oracles():
    from scripts.gate import evaluate, read_specs

    assert len(read_specs()) == 78
    evaluate(
        {
            "all": [
                ["a", "eq", {"ref": "T0"}],
                ["b", "set_eq", ["x", "y"]],
                ["c", "subset_or_member", ["y"]],
            ]
        },
        {"a": 1, "b": ["y", "x"], "c": ["y"]},
        {"T0": 1},
    )
    with pytest.raises(ValueError):
        evaluate({"all": [["a", "eq", True]]}, {"a": 1}, {})


def test_checkpoint_gap(database):
    from wkg.infrastructure.database import mac

    h = gate("checkpoint", "qa")["head"]
    bad = dict(seq=h["seq"] + 10, checksum=h["checksum"])
    with pytest.raises(Error, match="STALE_BACKUP"):
        gate("open", "qa", dict(head=bad, proof=mac("checkpoint", bad)))


def test_interrupted_delivery(peer, upstream):
    from wkg.server import maintain

    upstream.fail = "timeout"
    result = peer.call("write_knowledge", title="t", content="x")
    with db() as c:
        c.execute(
            "UPDATE receipts SET state='SENDING',created=now()-interval '1 hour' WHERE op=%s",
            (result["operation_id"],),
        )
    maintain()
    assert peer.call("write_knowledge", title="t", content="x")["code"] == "SUBMISSION_UNKNOWN"
    assert upstream.posts == 1


def test_inspect_and_reconcile(peer, upstream):
    upstream.fail = "timeout"
    r = peer.call("write_knowledge", title="t", content="x")
    doc = list(upstream.docs)[-1]
    receipt = knowledge.inspect(
        peer.account["k"], r["operation_id"], "qa", "accept", evidence="a" * 64, doc=doc
    )
    assert receipt["state"] == "ACCEPTED"
    assert peer.call("write_knowledge", title="t", content="x")["knowledge_id"] == doc
    assert upstream.posts == 1


def test_private_inventory(peer):
    from wkg.infrastructure.ops import inventory

    data = inventory("ops")
    assert any(row["id"] == peer.account["k"] and row["state"] == "active" for row in data["keys"])
    assert not any(
        s in json.dumps(data) for s in (peer.account["token"], "native-A", "digest", "binding")
    )


def test_collision_stops_write(peer, upstream, monkeypatch):
    from wkg.weknora.knowledge import Native

    monkeypatch.setattr(
        Native,
        "list_shared_knowledge_bases",
        lambda self: {"data": [{"knowledge_base": {"id": "a", "name": "collision"}}]},
    )
    assert (
        peer.call("write_knowledge", title="t", content="body", knowledge_base_id="a")["code"]
        == "SCOPE_INCOMPLETE"
    )
    assert not upstream.posts


def test_unverified_egress_hides_url(client, upstream):
    import os
    from pathlib import Path

    path = Path(os.environ["WKG_REGISTRY"])
    reg = json.loads(path.read_text())
    reg["A"].update(fetch_policy_verified=False)
    path.write_text(json.dumps(reg))
    peer = Peer(client, seed())
    assert len(peer.post("tools/list", {}).json()["result"]["tools"]) == 7
    assert peer.call("import_url", url="https://example.com/page")["code"] == "URL_DISABLED"
    assert not upstream.posts


def test_application_no_spoof(client, upstream):
    from datetime import timedelta

    sid, cid, gid, kid = (uid() for i in range(4))
    cmd("subject.sync", sid, source="service", external_id=uid(), kind="application")
    cmd("subject.enable", sid, 1)
    cmd("connection.bind", cid, proof_ref="A")
    cmd(
        "grant.publish",
        gid,
        subject_id=sid,
        connection_id=cid,
        allow_read=True,
        allow_shared_read=True,
        kb_scope_mode="selected",
        allowed_kb_ids=["s"],
    )
    token = cmd(
        "key.issue",
        kid,
        grant_id=gid,
        app_instance="dify",
        recipient_ref="dify",
        expires_at=(now() + timedelta(days=1)).isoformat(),
    )["business_key"]
    cmd("key.acknowledge", kid, 1, recipient_ref="dify")
    peer = Peer(client, dict(token=token))
    assert [b["id"] for b in peer.call("list_knowledge_bases")["bases"]] == ["s"]
    assert peer.post("tools/list", {}, **{"X-External-User-ID": "evil"}).status_code == 401
    assert (
        peer.post(
            "tools/call", {"name": "list_knowledge_bases", "arguments": {"user_id": "evil"}}
        ).json()["error"]["code"]
        == -32602
    )
    assert peer.call("read_document", knowledge_id="doc")["code"] == "ACCESS_DENIED"
