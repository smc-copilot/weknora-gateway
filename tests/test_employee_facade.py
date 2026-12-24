"""NocoBase contract. Exercise the two HTTP entry points with no low-level client permissions."""

import json
from concurrent.futures import ThreadPoolExecutor
from threading import Event

import httpx
import pytest
from conftest import Peer
from test_employee import B, answer, document
from test_employee import svc as _service
from test_onboard import _post, onboard_client  # noqa: F401
from test_rm03 import headers, upload

from wkg.domain.common import uid
from wkg.infrastructure.admin_auth import generate
from wkg.infrastructure.database import db, one

svc = _service
STAFF = dict(employee_no="DEPT-049", email="new@example.com")
ENSURE = "/employees/ensure"
MODELS = "/employees/models"


def register_site(s):
    # The portal retains its two actions. Only the temporary deployment identity can register.
    operator = generate()
    original = s.path.read_bytes()
    client = dict(
        actor="registrar",
        enabled=True,
        expires_at=s.actor["expires_at"],
        sha256=operator["sha256"],
        actions=["instance.register"],
        instances=["primary"],
    )
    try:
        s.path.write_text(json.dumps({"clients": [client]}))
        r = _post(
            s.client,
            operator["admin_key"],
            "/instances/register",
            dict(op_id=uid(), expected_version=0),
        )
        assert r.status_code == 200, r.json()["code"]
    finally:
        s.path.write_bytes(original)


@pytest.fixture(autouse=True)
def registered_instance(svc):
    register_site(svc)


def request(s, path=ENSURE, staff=STAFF, token=None, **extra):
    body = {**staff, **extra}
    if token is not None:
        body["model_api_key"] = token
    return _post(s.client, s.admin, path, body)


def ensure(s, staff=STAFF):
    r = request(s, staff=staff)
    a = r.json()
    assert r.status_code == 200 and a["complete"] and a["code"] == "USER_READY", a["code"]
    assert set(a) == {
        "employee_no",
        "email",
        "created",
        "code",
        "request_id",
        "complete",
        "business_key",
        "access_mode",
        "access_ready",
    }
    assert a["business_key"].startswith("wkg_") and r.headers["cache-control"] == "no-store"
    return a


def configure(s, staff=STAFF, token=None):
    r = request(s, MODELS, staff, token or s.provider)
    a = r.json()
    assert r.status_code == 200 and a["code"] == "MODELS_READY", a["code"]
    assert a == dict(
        **staff,
        code="MODELS_READY",
        complete=True,
        request_id=r.headers["x-request-id"],
        confirmed_defaults=4,
        access_ready=True,
        access_mode="legacy" if s.actor.get("employee_profiles") else "employee_dynamic",
    )
    return a


@pytest.fixture
def fac(svc):
    s = svc
    s.actor.update(
        actions=["employee.ensure", "employee.models"],
        employee_profiles=[],
        onboarding_targets=[],
        subjects=["*"],
        apps=["personal"],
        sources=["hr"],
        recipients=["ops"],
    )
    s.save()
    # This fixture uses stable IDs, so clean its own rows after each synthetic directory.
    with db() as c:
        keep = [r["id"] for r in c.execute("SELECT id FROM subjects")]
        prior = [r["operation_id"] for r in c.execute("SELECT operation_id FROM model_rollouts")]
    yield s
    with db() as c:
        c.execute("DELETE FROM model_rollouts WHERE NOT(operation_id=ANY(%s))", (prior,))
        gids = [
            r["id"] for r in c.execute("SELECT id FROM grants WHERE NOT(subject_id=ANY(%s))", (keep,))
        ]
        c.execute(
            "DELETE FROM sessions WHERE key_id IN (SELECT id FROM business_keys WHERE grant_id=ANY(%s))",
            (gids,),
        )
        c.execute("DELETE FROM business_keys WHERE grant_id=ANY(%s)", (gids,))
        c.execute("DELETE FROM grants WHERE id=ANY(%s)", (gids,))
        c.execute("DELETE FROM subjects WHERE NOT(id=ANY(%s))", (keep,))


def own(s, kid="doc-kb"):
    kb = dict(id=kid, type="document", tenant_id=909, creator_id="u-new", name="My KB")
    s.bases.append(kb)
    return kb


def test_no_template_required_and_no_default_write(fac):
    s = fac
    s.env.write_text(s.env.read_text().split("MODEL_BASE_URL=")[0])
    s.approval["actions"].remove("model.configure")
    s.approval["actions"].remove("kb.create")
    s.save()
    a = ensure(s)
    assert a["created"] and not s.bases and not s.models and not s.secrets
    assert s.directory.user_posts == s.directory.key_posts == 1
    assert s.directory.last_issue["capabilities"] == ["retrieve", "ingest"]
    assert s.directory.opts["keys"][0]["name"] == "octop"
    second = ensure(s)
    assert not second["created"] and second["business_key"] == a["business_key"]
    assert (
        upload(s.client, a["business_key"], uid(), document("pdf", "forbidden")).json()["code"]
        == "TARGET_REQUIRED"
    )
    assert not s.docs and s.directory.user_posts == s.directory.key_posts == 1


def test_facade_roundtrip(fac, caplog, capsys, monkeypatch):
    s = fac
    s.permit.unlink()
    for key in ("WKG_APPROVAL_FILE", "WKG_RUN_ID", "WKG_CANDIDATE_DIGEST"):
        monkeypatch.delenv(key, raising=False)
    key = ensure(s)["business_key"]
    configure(s)
    before = list(s.writes)
    configure(s)
    assert s.writes == before and ensure(s)["business_key"] == key
    assert not s.bases and len(s.defaults) == 4 and set(s.secrets) == {s.provider}
    kb = own(s)
    assert s.client.post(B + "/bases", headers=headers(key), json={}).json()["bases"] == [
        dict(id=kb["id"], name="My KB", type="document", source="own", writable=True)
    ]
    peer = Peer(s.client, {"token": key})
    markers = []
    for ext in ("pdf", "docx"):
        op = uid()
        marker = "marker-" + uid()
        markers.append(marker)
        raw = document(ext, marker)
        receipt = upload(s.client, key, op, raw, ext, **{"X-Knowledge-Base-Id": kb["id"]}).json()
        assert receipt["code"] == "ACCEPTED"
        kid = receipt["knowledge_id"]
        assert (
            upload(s.client, key, op, raw, ext, **{"X-Knowledge-Base-Id": kb["id"]}).json()[
                "knowledge_id"
            ]
            == kid
        )
        assert s.docs[kid] == marker
        assert peer.call("get_document_status", knowledge_id=kid)["parse_status"] == "PARSED"
        for result in (
            peer.call("search_knowledge", query=marker),
            s.client.post(B + "/search", json={"query": marker}, headers=headers(key)).json(),
        ):
            assert [(x["knowledge_id"], x["text"]) for x in result["hits"]] == [(kid, marker)]
        for result in (
            peer.call("read_document", knowledge_id=kid),
            s.client.post(
                B + "/documents/read", json={"knowledge_id": kid}, headers=headers(key)
            ).json(),
        ):
            assert result["knowledge_id"] == kid and result["chunks"][0]["text"] == marker
    assert len(s.docs) == 2 and s.directory.user_posts == s.directory.key_posts == 1
    captured = capsys.readouterr()
    logs = caplog.text + captured.err + captured.out
    with db() as c:
        for table in ("business_keys", "events", "resource_operations", "commands", "model_rollouts"):
            logs += str(c.execute(f"SELECT * FROM {table}").fetchall())
    assert not any(x in logs for x in [s.provider, key, s.admin, *markers, "space-secret", "jwt-sim"])


@pytest.mark.parametrize(
    "path,extra",
    [
        (ENSURE, {"op_id": "x"}),
        (ENSURE, {"model_api_key": "bad"}),
        (ENSURE, {"kb_name": "override"}),
        (ENSURE, {"subject_id": "x"}),
        (MODELS, {"dimension": 7}),
        (MODELS, {"revision": 1}),
        (MODELS, {"model_base_url": "invalid"}),
        (MODELS, {"MODEL_CHAT": "chat"}),
    ],
)
def test_extra_fields_rejected(fac, path, extra):
    if path == MODELS:
        extra["model_api_key"] = fac.provider
    r = request(fac, path, **extra)
    assert r.status_code == 400 and r.json()["code"] == "INVALID_INPUT"
    assert not fac.writes and not fac.directory.user_posts


def test_models_first_same_key_and_missing_token(fac):
    s = fac
    assert request(s, MODELS).status_code == 400
    assert not s.directory.user_posts
    configure(s)
    assert s.directory.user_posts == s.directory.key_posts == 1
    key = ensure(s)["business_key"]
    assert key == ensure(s)["business_key"] and not s.bases
    own(s)
    assert s.client.post(B + "/bases", json={}, headers=headers(key)).json()["bases"][0]["writable"]


def test_manager_bound_no_cross_use(fac):
    s = fac
    key = ensure(s)["business_key"]
    assert _post(s.client, key, ENSURE, STAFF).status_code == 401
    assert _post(s.client, key, MODELS, dict(**STAFF, model_api_key=s.provider)).status_code == 401
    assert s.client.post(B + "/bases", json={}, headers=headers(s.admin)).status_code == 401
    other = generate()
    policy = json.loads(s.path.read_text())
    policy["clients"].append(
        dict(s.actor, actor="other", sha256=other["sha256"], recipients=["other"])
    )
    s.path.write_text(json.dumps(policy))
    r = _post(s.client, other["admin_key"], ENSURE, STAFF)
    assert r.status_code == 403 and "business_key" not in r.json()
    assert ensure(s)["business_key"] == key


def test_mismatched_employee_number(fac):
    s = fac
    ensure(s)
    old = list(s.writes)
    for staff in (dict(STAFF, employee_no="another"), dict(STAFF, email="staff@example.com")):
        r = request(s, staff=staff)
        assert r.json()["code"] == "IDENTITY_CONFLICT"
        assert "business_key" not in r.json()
    assert old == s.writes and s.directory.user_posts == 1


def test_remote_number_conflict(fac):
    s = fac
    s.directory.opts.update(
        users=[
            dict(
                id="usr",
                email="other@example.org",
                username=STAFF["employee_no"],
                is_active=True,
                tenant_id=909,
            )
        ]
    )
    assert request(s).json()["code"] == "IDENTITY_CONFLICT"
    assert not s.directory.user_posts and not s.writes


def test_existing_email_other_username(fac):
    s = fac
    s.directory.opts.update(
        users=[
            dict(
                id="usr", email=STAFF["email"], username="someone-else", is_active=True, tenant_id=909
            )
        ]
    )
    assert request(s).json()["code"] == "IDENTITY_CONFLICT"
    assert not s.directory.user_posts and not s.writes


def test_concurrent_ensure_is_single_flight(fac):
    s = fac
    entered, release = Event(), Event()
    original = s.directory.handle_request

    def hold(r):
        if r.url.path.endswith("/users/create"):
            entered.set()
            assert release.wait(15)
        return original(r)

    s.directory.handle_request = hold
    with ThreadPoolExecutor(2) as pool:
        ongoing = pool.submit(ensure, s)
        try:
            assert entered.wait(10)
            other = pool.submit(request, s).result(10)
            assert other.status_code == 202 and other.json()["code"] == "IN_PROGRESS"
            assert not other.json()["complete"] and "business_key" not in other.json()
        finally:
            release.set()
        assert ongoing.result()["business_key"] == ensure(s)["business_key"]
    assert s.directory.key_posts == s.directory.user_posts == 1


def test_lost_user_response_does_not_create_twice(fac):
    s = fac
    original = s.directory.handle_request

    def lose(r):
        out = original(r)
        if r.url.path.endswith("/users/create"):
            raise httpx.ReadTimeout("after commit")
        return out

    s.directory.handle_request = lose
    assert request(s).json()["code"] == "USER_CREATE_UNKNOWN"
    first = ensure(s)
    assert not first["created"] and ensure(s)["business_key"] == first["business_key"]
    assert s.directory.key_posts == s.directory.user_posts == 1


@pytest.mark.parametrize("loss", ["library", "before", "model"])
def test_interrupted_setup_never_duplicates(fac, loss):
    s = fac
    key = ensure(s)["business_key"]
    s.lost = loss
    if loss == "model":
        assert not request(s, MODELS, token=s.provider).json()["complete"]
        s.lost = None
        assert request(s, MODELS, token=s.provider).json()["code"] == "RECONCILE_REQUIRED"
    else:
        configure(s)
        assert not s.bases
    assert ("POST", "knowledge-bases") not in s.writes
    assert ensure(s)["business_key"] == key


def test_shared_upload_has_zero_upstream_posts(fac):
    s = fac
    key = ensure(s)["business_key"]
    configure(s)
    seen = []
    original = s.directory.handle_request

    def trace(r):
        if "knowledge/file" in r.url.path:
            seen.append(r.url.path)
        return original(r)

    s.directory.handle_request = trace
    res = upload(s.client, key, uid(), document("pdf", "shared"), **{"X-Knowledge-Base-Id": "shared"})
    assert not res.json()["complete"] and not s.docs and not seen
    own(s)["is_shared"] = True
    configure(s)
    assert not seen
    denied = upload(s.client, key, uid(), document("pdf", "no-shared-fallback"))
    assert denied.json()["code"] == "TARGET_REQUIRED" and not seen


@pytest.mark.parametrize("fault", ["revoked", "disabled", "expired", "damaged", "missing", "binding"])
def test_no_implicit_replacement(fac, fault):
    s = fac
    first = ensure(s)
    with db() as c:
        kid = one(
            c,
            "SELECT k.id FROM business_keys k JOIN grants g ON k.grant_id=g.id JOIN connections t ON g.connection_id=t.id WHERE t.space_ref='909' AND t.instance_id='primary'",
        )["id"]
        statement = {
            "revoked": "UPDATE business_keys SET state='revoked' WHERE id=%s",
            "disabled": "UPDATE subjects SET enabled=false WHERE id IN (SELECT g.subject_id FROM grants g JOIN business_keys k ON k.grant_id=g.id WHERE k.id=%s)",
            "expired": "UPDATE business_keys SET expires=now()-interval '1 hour' WHERE id=%s",
            "damaged": "UPDATE resource_operations SET result=result-'cipher' WHERE result->>'key_id'=%s",
            "missing": "DELETE FROM resource_operations WHERE result->>'key_id'=%s",
            "binding": "UPDATE business_keys SET digest='broken' WHERE id=%s",
        }[fault]
        assert c.execute(statement, (kid,)).rowcount == 1
    result = request(s)
    assert not result.json()["complete"] and "business_key" not in result.json()
    assert first["business_key"] not in result.text
    with db() as c:
        assert not one(c, "SELECT 1 FROM business_keys WHERE previous=%s", kid)
    assert s.directory.key_posts == 1


def test_legacy_employee_one_time_reissue(svc):
    s = svc
    original = s.issue()
    assert s.ack(original).status_code == 200 and s.call().json()["code"] == "BUSINESS_READY"
    s.actor.update(recipients=[s.profile["recipient_ref"]], sources=["hr"])
    s.actor["actions"] += ["employee.ensure", "employee.models"]
    s.save()
    staff = dict(STAFF, employee_no="newstaff")
    old = original["business_key"]
    configure(s, staff)
    assert s.client.post(B + "/bases", headers=headers(old), json={}).status_code == 200
    key = ensure(s, staff)["business_key"]
    assert key != old and ensure(s, staff)["business_key"] == key
    assert s.client.post(B + "/bases", headers=headers(old), json={}).status_code == 401
    assert s.client.post(B + "/bases", headers=headers(key), json={}).status_code == 200
    before = list(s.writes)
    configure(s, staff)
    assert s.writes == before and len(s.bases) == 1
    with db() as c:
        keys = c.execute(
            "SELECT state FROM business_keys WHERE grant_id=%s ORDER BY state",
            (s.profile["grant_id"],),
        ).fetchall()
        assert [k["state"] for k in keys] == ["active", "revoked"]


def test_changed_template_and_token_update_in_place(fac):
    s = fac
    k = ensure(s)["business_key"]
    configure(s)
    mids = set(s.models)
    old = own(s)["id"]
    before = s.directory.handle_request
    credentials = {}

    def update(r):
        if r.method == "PUT" and "/models/" in r.url.path:
            mid = r.url.path.split("/models/")[1].split("/")[0]
            d = json.loads(r.content)
            row = s.models[mid]
            row["updated_at"] = uid()
            if r.url.path.endswith("/credentials"):
                credentials[mid] = d["api_key"]
                return answer({"fields": {"api_key": {"configured": True}}})
            assert "api_key" not in d["parameters"]
            row.update(d)
            return answer(row)
        return before(r)

    s.directory.handle_request = update
    s.env.write_text(
        s.env.read_text().replace("MODEL_CHAT=chat", "MODEL_CHAT=chat-next")
        + 'MODEL_EMBEDDING_CONFIG={"text_as_messages":false}\n'
    )
    replacement = "rotated-" + uid()
    configure(s, token=replacement)
    assert credentials == {k: replacement for k in mids}
    assert set(s.models) == mids and s.models[s.defaults["chat_model_id"]]["name"] == "chat-next"
    assert [b["id"] for b in s.bases] == [old] and ensure(s)["business_key"] == k
    assert s.directory.key_posts == 1


def test_two_employees_interleaved_on_one_instance(fac):
    """One newly created employee and one existing Owner on the same gateway."""
    from test_employee import remote_key

    s = fac
    staff2 = {"email": "staff@example.com", "employee_no": "DEPT-050"}
    original = s.directory.handle_request
    other = remote_key(number=61)
    defaults, models, bases, tokens = {}, {}, [], []

    def route(r):
        path = r.url.path.removeprefix("/api/v1/")
        if path == "system/admin/users" and r.url.params.get("q") in staff2.values():
            return httpx.Response(
                200,
                json={
                    "users": [
                        dict(
                            id="u2",
                            tenant_id=910,
                            is_active=True,
                            email=staff2["email"],
                            username=staff2["employee_no"],
                        )
                    ],
                    "offset": 0,
                    "has_more": False,
                },
            )
        if r.headers.get("x-api-key") == other["api_key"]:
            if path == "auth/me":
                return answer({"tenant": {"id": 910}})
            if path == "shared-knowledge-bases":
                return answer([])
            assert path == "knowledge-bases"
            return answer(bases)
        if r.headers.get("x-tenant-id") != "910" or path in ("auth/me", "tenants/current"):
            return original(r)
        assert r.headers["authorization"] == "Bearer jwt-sim"
        if path == "tenants/910/members":
            return answer(
                {"members": [dict(user_id="u2", role="owner", status="active")], "total": 1}
            )
        if path == "tenants/910/api-keys":
            assert r.method == "GET"
            return answer([other])
        if path == "tenants/910/api-principal-config":
            return answer({"identity_mode": "tenant"})
        if path == "models":
            if r.method == "POST":
                d = json.loads(r.content)
                tokens.append(d["parameters"].pop("api_key"))
                mid = uid()
                models[mid] = dict(
                    d,
                    id=mid,
                    is_builtin=False,
                    status="active",
                    tenant_id=910,
                    credentials={"api_key": {"configured": True}},
                    updated_at="v1",
                )
                return answer(models[mid], 201)
            return answer(list(models.values()))
        if path.startswith("models/"):
            return answer(models[path.split("/")[1]])
        if path == "tenants/kv/default-settings":
            if r.method == "PUT":
                defaults.update(json.loads(r.content))
            return answer(defaults)
        assert path == "knowledge-bases"
        if r.method == "POST":
            bases.append(dict(json.loads(r.content), tenant_id=910, id="other-kb"))
            return answer(bases[0], 201)
        return answer(bases)

    s.directory.handle_request = route
    a = ensure(s)
    b = ensure(s, staff2)
    assert a["created"] and not b["created"] and a["business_key"] != b["business_key"]
    assert s.directory.user_posts == 1 and s.directory.key_posts == 1
    configure(s, staff2, "other-employee-token")
    blocked = request(s, MODELS, token="other-employee-token")
    assert blocked.json()["code"] == "CREDENTIAL_REUSED" and not s.models and not s.bases
    configure(s)
    configure(s, staff2, "other-employee-token")
    assert set(tokens) == {"other-employee-token"} and set(s.secrets) == {s.provider}
    assert set(models).isdisjoint(s.models) and not bases and not s.bases
    own(s)
    bases.append(dict(id="other-kb", type="document", creator_id="u2", tenant_id=910))
    for employee, account, items in [(STAFF, a, s.bases), (staff2, b, bases)]:
        key = ensure(s, employee)["business_key"]
        assert key == account["business_key"]
        result = s.client.post(B + "/bases", headers=headers(key), json={}).json()
        assert [x["id"] for x in result["bases"]] == [items[0]["id"]]


@pytest.mark.parametrize("path", [ENSURE, MODELS])
def test_oversize_has_error_contract(fac, path):
    r = request(fac, path, extra="x" * (2 * 1024**2))
    assert r.status_code == 413 and r.json() == dict(
        request_id=r.headers["x-request-id"], code="PAYLOAD_TOO_LARGE", complete=False
    )
    assert not fac.directory.user_posts


def test_daily_ensure_and_models_do_not_need_h1(fac, monkeypatch):
    s = fac
    s.permit.unlink()
    monkeypatch.delenv("WKG_APPROVAL_FILE", raising=False)
    monkeypatch.delenv("WKG_RUN_ID", raising=False)
    monkeypatch.delenv("WKG_CANDIDATE_DIGEST", raising=False)
    a = ensure(s)
    configure(s)
    assert a["business_key"].startswith("wkg_")
    s.actor["actions"] = ["employee.ensure"]
    s.save()
    denied = request(s, MODELS, token=s.provider)
    assert denied.status_code == 403 and denied.json()["code"] == "SCOPE_DENIED"


def test_missing_dimension_and_no_global_token_fallback(fac):
    s = fac
    s.env.write_text(
        s.env.read_text().replace("MODEL_EMBEDDING_DIMENSION=1024", "MODEL_API_KEY=disabled-global")
    )
    assert request(s, MODELS, token=s.provider).json()["code"] == "EMBEDDING_DIMENSION_REQUIRED"
    assert request(s, MODELS, token="").json()["code"] == "INVALID_CREDENTIAL"
    assert not s.models and not s.directory.user_posts
    assert ensure(s)["created"]


def test_models_independent_of_library_changes(fac):
    s = fac
    key = ensure(s)["business_key"]
    kb = own(s)
    kb.update(writable=False, description="changed")
    configure(s)
    assert not s.client.post(B + "/bases", json={}, headers=headers(key)).json()["bases"][0][
        "writable"
    ]
    s.bases.clear()
    configure(s)
    assert not s.bases


def test_lost_response_after_local_key_commit_recovers_same_digest(fac, monkeypatch):
    from wkg.domain.common import Error
    from wkg.infrastructure import facade
    from wkg.infrastructure.database import mac

    s = fac
    original = facade.record

    def interrupted(*args, **kwargs):
        raise Error("AUDIT_UNAVAILABLE")

    monkeypatch.setattr(facade, "record", interrupted)
    failed = request(s)
    assert "business_key" not in failed.json() and failed.json()["code"] == "AUDIT_UNAVAILABLE"
    with db() as c:
        digest = one(
            c,
            """SELECT k.digest FROM business_keys k JOIN grants g ON g.id=k.grant_id
                       JOIN connections t ON t.id=g.connection_id WHERE t.space_ref='909'""",
        )["digest"]
    monkeypatch.setattr(facade, "record", original)
    assert mac("key", ensure(s)["business_key"]) == digest
    assert s.directory.user_posts == s.directory.key_posts == 1
