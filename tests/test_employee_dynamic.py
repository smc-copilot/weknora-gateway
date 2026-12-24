"""RM05 r02 acceptance: HTTP/MCP, real PostgreSQL and observable fake upstream."""

import json

import pytest

# ruff: noqa: F811
from conftest import Peer
from test_employee import B, answer, document
from test_employee_facade import (  # noqa: F401
    MODELS,
    STAFF,
    configure,
    ensure,
    fac,
    own,
    registered_instance,
    request,
    svc,
)  # noqa: F401
from test_onboard import onboard_client  # noqa: F401
from test_rm03 import headers, upload

from wkg.domain.common import Error, uid
from wkg.infrastructure import control
from wkg.infrastructure.database import db, mac, one
from wkg.infrastructure.employee_scope import change_scope


def connect(s):
    a = ensure(s)
    assert a["access_ready"] and a["access_mode"] == "employee_dynamic"
    return Peer(s.client, dict(token=a["business_key"]))


def listed(peer, scope="own"):
    response = peer.call("list_knowledge_bases", scope=scope)
    assert response["complete"]
    return {b["id"]: b["writable"] for b in response["bases"]}


def share():
    return dict(
        share_id="direct1",
        organization_id="org",
        source_tenant_id=703,
        permission="editor",
        knowledge_base=dict(
            id="shared", tenant_id=703, type="document", name="shared", writable=True
        ),
    )


def test_01_empty_repeat(fac):
    from test_employee_facade import test_concurrent_ensure_is_single_flight

    test_concurrent_ensure_is_single_flight(fac)
    a = ensure(fac)
    assert ensure(fac)["business_key"] == a["business_key"]
    assert not fac.bases and fac.directory.user_posts == fac.directory.key_posts == 1
    with db() as c:
        assert one(c, "SELECT count(*) n FROM employee_grant_binding WHERE space_ref='909'")["n"] == 1


def test_02_pre_model_mcp(fac):
    peer = connect(fac)
    own(fac)
    assert listed(peer) == {"doc-kb": True} and not fac.models


def test_03_empty_not_error(fac):
    peer = connect(fac)
    v = peer.call("list_knowledge_bases", scope="own")
    assert v["complete"] and v["code"] == "NO_AVAILABLE_KB" and v["bases"] == []
    original = fac.directory.handle_request

    def fail(r):
        if r.url.path.endswith("/knowledge-bases"):
            return answer([], 500)
        return original(r)

    fac.directory.handle_request = fail
    assert not peer.call("list_knowledge_bases", scope="own")["complete"]


def test_04_models_independent(fac):
    peer = connect(fac)
    configure(fac)
    before = list(fac.writes)
    configure(fac)
    assert fac.writes == before and not fac.bases and ("POST", "knowledge-bases") not in before
    assert not request(fac, MODELS).json()["complete"]
    own(fac)
    assert listed(peer) == {"doc-kb": True}


def test_05_three_to_two(fac):
    number, token, gid = legacy(fac)
    pre = change_scope(number)
    change_scope(number, action="apply", expected=pre["versions"])
    peer = Peer(fac.client, dict(token=token))
    fac.bases.clear()
    expected = {
        "8e2db052-1751-45b6-b066-606871bba978": True,
        "99876985-f5e5-4833-859e-bcd343b36f1d": True,
    }
    for kid in expected:
        own(fac, kid)
    own(fac, "2525090b-30ba-4a28-97c2-b12f1484e709")["creator_id"] = "admin-1"
    previous = list(fac.writes)
    assert listed(peer) == expected
    assert fac.writes == previous and fac.bases[-1]["creator_id"] == "admin-1"
    r = fac.client.post(
        B + "/bases", headers=headers(peer.account["token"]), json={"scope": "own"}
    ).json()
    assert r["complete"] and {x["id"]: x["writable"] for x in r["bases"]} == expected


def test_06_live_directory(fac):
    peer = connect(fac)
    assert listed(peer) == {}
    item = own(fac)
    assert listed(peer) == {"doc-kb": True}
    item["name"] = "changed"
    assert peer.call("list_knowledge_bases")["bases"][0]["name"] == "changed"
    original = fac.directory.handle_request

    def paged(r):
        if r.url.path.endswith("/knowledge-bases"):
            page = int(r.url.params["page"])
            return answer([dict(item, id="page" + str(page))], page=page, total=2)
        return original(r)

    fac.directory.handle_request = paged
    assert listed(peer) == {"page1": True, "page2": True}
    fac.directory.handle_request = original
    fac.bases.clear()
    assert not listed(peer) and fac.directory.key_posts == 1


def test_07_explicit_upload_search_read(fac):
    peer = connect(fac)
    own(fac)
    marker = "probe-" + uid()
    result = upload(
        fac.client,
        peer.account["token"],
        uid(),
        document("pdf", marker),
        **{"X-Knowledge-Base-Id": "doc-kb"},
    ).json()
    assert result["code"] == "ACCEPTED"
    hit = peer.call("search_knowledge", query=marker)["hits"][0]
    assert hit["knowledge_base_id"] == "doc-kb" and hit["knowledge_id"] == result["knowledge_id"]
    assert marker in peer.call("read_document", knowledge_id=hit["knowledge_id"])["chunks"][0]["text"]

    original = fac.directory.handle_request

    def manual(r):
        if r.url.path.endswith("/knowledge-bases/doc-kb/knowledge/manual"):
            fac.docs["manual"] = json.loads(r.content)["content"]
            return answer(dict(id="manual", knowledge_base_id="doc-kb"), 201)
        return original(r)

    fac.directory.handle_request = manual
    text = "text-" + uid()
    assert (
        peer.call("write_knowledge", knowledge_base_id="doc-kb", title="memo", content=text)["code"]
        == "ACCEPTED"
    )
    assert peer.call("search_knowledge", query=text)["hits"][0]["knowledge_id"] == "manual"
    assert text in peer.call("read_document", knowledge_id="manual")["chunks"][0]["text"]


def test_08_explicit_required(fac):
    peer = connect(fac)
    for i in range(3):
        assert peer.call("write_knowledge", title="no", content="no")["code"] == "TARGET_REQUIRED"
        own(fac, "k" + str(i))
    assert not fac.docs


def test_09_shared_read(fac):
    peer = connect(fac)
    fac.shared = [share()]
    assert listed(peer) == {} and listed(peer, "all") == listed(peer, "shared") == {"shared": False}
    original = fac.directory.handle_request

    def read(r):
        path = r.url.path
        if path.endswith("/knowledge-search"):
            return answer([dict(knowledge_id="sd", knowledge_base_id="shared", content="marker")])
        if path.endswith("/knowledge/sd"):
            return answer(dict(id="sd", knowledge_base_id="shared", parse_status="completed"))
        if path.endswith("/chunks/sd"):
            return answer(
                [
                    dict(
                        id="c1",
                        knowledge_id="sd",
                        knowledge_base_id="shared",
                        content="marker",
                        chunk_index=0,
                    )
                ],
                total=1,
                page=1,
                page_size=20,
            )
        return original(r)

    fac.directory.handle_request = read
    assert (
        peer.call("search_knowledge", query="marker", scope="shared")["hits"][0]["source"] == "shared"
    )
    assert peer.call("read_document", knowledge_id="sd")["chunks"][0]["text"] == "marker"
    fac.shared.clear()
    assert peer.call("read_document", knowledge_id="sd")["code"] == "ACCESS_DENIED"


def test_10_no_shared_post(fac, monkeypatch):
    from wkg.infrastructure import identity

    original_bound = identity.bound
    monkeypatch.setattr(
        identity,
        "bound",
        lambda p: dict(original_bound(p), url_hosts=["example.org"], fetch_policy_verified=True),
    )
    peer = connect(fac)
    fac.shared = [share()]
    original = fac.directory.handle_request
    sent = []

    def observe(r):
        if r.method == "POST" and not r.url.path.endswith("/auth/login"):
            sent.append(r.url.path)
        return original(r)

    fac.directory.handle_request = observe
    for name, args in [
        ("write_knowledge", dict(title="x", content="y")),
        ("upload_document", dict(attachment_ref="ref")),
        ("import_url", dict(url="https://example.org/")),
    ]:
        for _ in range(2):
            assert peer.call(name, knowledge_base_id="shared", **args)["code"] == "TARGET_INVALID"
    assert not sent


def test_11_exclude_others(fac):
    peer = connect(fac)
    own(fac, "other")["creator_id"] = "admin-1"
    fac.docs["private"] = "hidden"
    assert listed(peer) == {}
    assert (
        peer.call("search_knowledge", query="hidden", knowledge_base_ids=["other"])["code"]
        == "ACCESS_DENIED"
    )
    for name in ("get_document_status", "read_document"):
        assert peer.call(name, knowledge_id="private")["code"] == "ACCESS_DENIED"
    assert (
        peer.call("write_knowledge", knowledge_base_id="other", title="x", content="y")["code"]
        == "TARGET_INVALID"
    )


def test_12_unverified_and_revoked(fac):
    peer = connect(fac)
    old = fac.directory.handle_request

    def revoked(r):
        if r.url.path.endswith("/members"):
            return answer(dict(members=[], total=0))
        return old(r)

    fac.directory.handle_request = revoked
    assert peer.call("list_knowledge_bases", scope="own")["code"] == "ACCESS_DENIED"
    fac.directory.handle_request = old
    own(fac).pop("creator_id")
    assert not peer.call("list_knowledge_bases", scope="own")["complete"]
    fac.shared = [dict(share(), source_from_agent=True)]
    assert not peer.call("list_knowledge_bases", scope="shared")["complete"]
    with db() as c:
        c.execute("UPDATE subjects SET enabled=false WHERE external_id=%s", (STAFF["employee_no"],))
    assert peer.post("tools/list", {}).status_code in (401, 403)


def legacy(s):
    key = ensure(s)["business_key"]
    number = STAFF["employee_no"]
    ref = control.ref("personal-key", "primary", mac("employee", ["primary", number]))
    with db() as c:
        state = control.read(c, ref)
        state.pop("policy")
        state["kb"] = "old"
        control.put(c, ref, state["owner"], state)
        gid = state["binding"][4]
        c.execute("DELETE FROM employee_grant_binding WHERE grant_id=%s", (gid,))
        c.execute(
            "UPDATE grants SET scope_kind='legacy',version=2,allowed=ARRAY['old'],default_kb='old',allow_shared_read=false WHERE id=%s",
            (gid,),
        )
        c.execute("UPDATE business_keys SET version=2,limits=ARRAY['old'] WHERE grant_id=%s", (gid,))
    own(s, "old")["creator_id"] = "admin-1"
    own(s, "new")
    return number, key, gid


def test_13_double_limits_and_conversion(fac):
    n, k, g = legacy(fac)
    peer = Peer(fac.client, dict(token=k))
    for table, field, col in [("grants", "allowed", "id"), ("business_keys", "limits", "grant_id")]:
        with db() as c:
            c.execute(f"UPDATE {table} SET {field}=NULL WHERE {col}=%s", (g,))
        assert listed(Peer(fac.client, dict(token=k))) == {"old": True}
        with db() as c:
            c.execute(f"UPDATE {table} SET {field}=ARRAY['old'] WHERE {col}=%s", (g,))
    with db() as c:
        c.execute("UPDATE business_keys SET limits=ARRAY['manual'] WHERE grant_id=%s", (g,))
    with pytest.raises(Error, match="GRANT_CONFLICT"):
        change_scope(n)
    with db() as c:
        c.execute("UPDATE business_keys SET limits=ARRAY['old'] WHERE grant_id=%s", (g,))
    pre = change_scope(n)
    assert pre["mode"] == "legacy" and not pre["changed"]
    assert change_scope(n, action="apply", expected=pre["versions"])["changed"]
    assert not change_scope(n, action="apply", expected=pre["versions"])["changed"]
    assert peer.post("tools/list", {}).status_code != 200
    assert listed(Peer(fac.client, dict(token=k))) == {"new": True}
    assert ensure(fac)["business_key"] == k


def test_14_rollback_and_conflict(fac, monkeypatch):
    n, k, g = legacy(fac)
    before = change_scope(n)
    with pytest.raises(Error, match="VERSION_CONFLICT"):
        change_scope(n, action="apply", expected=[1] * 4)

    def fail(*args, **kwargs):
        raise RuntimeError("audit")

    with monkeypatch.context() as m:
        m.setattr("wkg.infrastructure.employee_scope.audit", fail)
        with pytest.raises(RuntimeError, match="audit"):
            change_scope(n, action="apply", expected=before["versions"])
    assert change_scope(n) == before
    current = change_scope(n, action="apply", expected=before["versions"])
    back = change_scope(n, action="rollback", expected=current["versions"])
    assert back["mode"] == "legacy" and ensure(fac)["business_key"] == k
    with db() as c:
        c.execute("UPDATE grants SET enabled=false WHERE id=%s", (g,))
    with pytest.raises(Error, match="BINDING_CONFLICT"):
        change_scope(n, action="apply", expected=back["versions"])

    # Separately recreate an RM04 reservation, before models were configured.
    ref = control.ref("personal-key", "primary", mac("employee", ["primary", n]))
    with db() as c:
        state = control.read(c, ref)
        state["kb"] = None
        state.pop("rollback_versions")
        state.pop("rollback_source")
        control.put(c, ref, state["owner"], state)
        c.execute(
            "UPDATE grants SET version=1,allowed=NULL,default_kb=NULL,allow_write=false WHERE id=%s",
            (g,),
        )
        c.execute(
            "UPDATE business_keys SET version=1,limits=NULL,read_only=true WHERE grant_id=%s", (g,)
        )
    assert not ensure(fac)["access_ready"]
    pending = change_scope(n)
    assert not pending["access_ready"]
    activated = change_scope(n, action="apply", expected=pending["versions"])
    assert activated["access_ready"] and ensure(fac)["business_key"] == k
    assert not change_scope(n, action="rollback", expected=activated["versions"])["access_ready"]
    assert not ensure(fac)["access_ready"]
