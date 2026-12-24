"""HTTP to PostgreSQL and back. The only stand-in is the upstream HTTP peer."""

import json
import os
import zipfile
from datetime import timedelta
from email import policy
from email.parser import BytesParser
from io import BytesIO
from pathlib import Path

import httpx
import pytest
from conftest import Peer
from defusedxml.ElementTree import fromstring
from pypdf import PdfReader, PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject
from test_onboard import _post, onboard_client  # noqa: F401

from wkg.domain.common import now, uid
from wkg.infrastructure.admin_auth import generate
from wkg.infrastructure.database import db, one
from wkg.infrastructure.files import stage

B = "/api/v1/knowledge"
NEW = {"email": "new@example.com"}


def answer(data, status=200, **fields):
    return httpx.Response(status, json={"success": True, "data": data, **fields})


def document(ext, marker):
    buf = BytesIO()
    if ext == "docx":
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr(
                "[Content_Types].xml",
                '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>',
            )
            z.writestr(
                "_rels/.rels",
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>',
            )
            z.writestr(
                "word/document.xml",
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>'
                + marker
                + "</w:t></w:r></w:p></w:body></w:document>",
            )
    else:
        writer = PdfWriter()
        page = writer.add_blank_page(width=420, height=320)
        font = DictionaryObject(
            {
                NameObject(k): NameObject(v)
                for k, v in (("/Type", "/Font"), ("/Subtype", "/Type1"), ("/BaseFont", "/Helvetica"))
            }
        )
        page[NameObject("/Resources")] = DictionaryObject(
            {NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})}
        )
        obj = DecodedStreamObject()
        obj.set_data(f"BT /F1 10 Tf 10 160 Td ({marker}) Tj ET".encode())
        page[NameObject("/Contents")] = writer._add_object(obj)
        writer.write(buf)
    return buf.getvalue()


def extract(r):
    mime = BytesParser(policy=policy.default).parsebytes(
        b"Content-Type: " + r.headers["content-type"].encode() + b"\r\n\r\n" + r.read()
    )
    (part,) = mime.iter_parts()
    assert part.get_param("name", header="content-disposition") == "file"
    raw = BytesIO(part.get_payload(decode=True))
    if part.get_filename().endswith(".pdf"):
        return PdfReader(raw).pages[0].extract_text()
    with zipfile.ZipFile(raw) as z:
        return "".join(fromstring(z.read("word/document.xml")).itertext())


def remote_key(name="wkgateway", number=22, caps=("retrieve", "ingest")):
    return dict(
        name=name,
        id=number,
        capabilities=list(caps),
        full_access=False,
        scope_type="tenant",
        knowledge_base_ids=[],
        api_key="sim-employee-" + str(number),
    )


class Service:
    def __init__(self, gateway):
        self.client, self.admin, self.directory, self.row, self.path = gateway
        self.original = self.directory.handle_request
        self.directory.handle_request = self.handle
        self.directory.opts.update(users=[], keys=[remote_key("octop", 18, ("retrieve",))])
        self.models, self.defaults, self.docs = {}, {}, {}
        self.writes, self.bases, self.secrets = [], [], []
        self.lost = None
        self.provider = "provider-" + uid()
        self.receiver = generate()
        self.op = uid()
        self.actor = self.row
        self.actor["actions"] += [
            "employee.onboard",
            "model.configure",
            "kb.create",
            "subject.sync",
            "subject.enable",
            "grant.publish",
            "key.issue",
            "key.upgrade",
        ]
        self.profile = dict(
            employee_ref="emp-new",
            source="hr",
            subject_id="person-" + uid(),
            key_id="key-" + uid(),
            grant_id="grant-" + uid(),
            app_instance="app-" + uid(),
            recipient_ref="receiver-" + uid(),
            expires_at=(now() + timedelta(days=10)).isoformat(),
            revision=1,
            kb_id="existing-docs",
        )
        self.actor.update(
            employee_profiles=[self.profile],
            subjects=[self.profile["subject_id"]],
            apps=[self.profile["app_instance"]],
        )
        self.permit = Path(os.environ["WKG_APPROVAL_FILE"])
        self.env = Path(os.environ["WKG_ADMIN_ENV_FILE"])
        with self.env.open("a") as f:
            f.write(
                "WEKNORA_API_KEY_NAME=wkgateway\nMODEL_BASE_URL=https://models.example/v1\n"
                "MODEL_CHAT=chat\nMODEL_VISION=vision\nMODEL_EMBEDDING=emb\n"
                "MODEL_RERANK=rerank\nMODEL_EMBEDDING_DIMENSION=1024\n"
            )
        self.approval = json.loads(self.permit.read_bytes())
        self.approval.update(allow_ingest=True)
        self.approval["actions"] += ["model.configure", "employee.onboard", "kb.create"]
        self.save()

    def save(self):
        recipient = dict(
            sha256=self.receiver["sha256"],
            enabled=True,
            actor="consumer",
            expires_at=self.actor["expires_at"],
            actions=["key.acknowledge"],
            apps=self.actor["apps"],
            connections=["*"],
            subjects=self.actor["subjects"],
        )
        self.path.write_text(json.dumps({"clients": [self.actor, recipient]}))
        self.permit.write_text(json.dumps(self.approval))

    def call(self, op=None, **body):
        if (
            "kb_id" in self.profile
            and not self.directory.opts["users"]
            and "upgrade_key_id" not in self.profile
        ):
            self.directory.opts.update(
                users=[
                    dict(
                        id="u-new",
                        username="newstaff",
                        email=NEW["email"],
                        tenant_id=909,
                        is_active=True,
                    )
                ],
                members=[dict(user_id="u-new", role="owner", status="active")],
                probe_tenant=909,
            )
        return _post(self.client, self.admin, "/employees/onboard", {**NEW, **body}, op or self.op)

    def issue(self):
        r = self.call(model_api_key=self.provider)
        assert r.status_code == 200, (r.status_code, r.json().get("code"))
        d = r.json()
        assert (
            d["code"] == "DELIVERY_PENDING"
            and not d["complete"]
            and not d["knowledge_write_authorized"]
        )
        return d

    def ack(self, result, recipient=None):
        return _post(
            self.client,
            self.receiver["admin_key"],
            "/keys/acknowledge",
            dict(
                op_id=uid(),
                id=result["key_id"],
                expected_version=result["key_version"],
                recipient_ref=recipient or result["recipient_ref"],
            ),
        )

    def handle(self, r):
        assert r.url.host == "kb.example"
        path = r.url.path.removeprefix("/api/v1/")
        post = r.method == "POST"
        if path.startswith(("auth/", "system/", "tenants/909/members", "tenants/909/api-principal")):
            return self.original(r)
        if path.startswith("tenants/909/api-keys"):
            assert (
                r.headers["authorization"] == "Bearer jwt-sim" and r.headers["x-tenant-id"] == "909"
            )
            if r.method == "GET":
                return self.original(r)
            self.writes.append((r.method, path))
            if post:
                self.original(r)
                self.directory.issued[0].update(id="22", name=self.directory.last_issue["name"])
                return answer(self.directory.issued[0], 201)
            assert r.method == "PUT" and path == "tenants/909/api-keys/22"
            row = self.directory.issued[0]
            assert json.loads(r.content) == dict(
                name="wkgateway",
                full_access=False,
                capabilities=["retrieve", "ingest"],
                knowledge_base_ids=[],
            )
            row.update(json.loads(r.content))
            if self.lost == "upgrade":
                raise httpx.ReadTimeout("response lost")
            return answer(row)
        if path.startswith(("models", "tenants/kv/")) or (
            path == "knowledge-bases" and "authorization" in r.headers
        ):
            assert (
                r.headers["x-tenant-id"] == "909" and r.headers["authorization"] == "Bearer jwt-sim"
            )
            if r.method != "GET":
                self.writes.append((r.method, path))
                body = json.loads(r.content)
            if path == "tenants/kv/default-settings":
                if r.method == "PUT":
                    self.defaults.update(body)
                return answer(self.defaults)
            if path == "knowledge-bases":
                assert r.method == "GET", "employee onboarding must never create a library"
                # Legacy selected-ID fixtures model a previously provisioned library.
                if not self.bases and self.lost not in ("library", "before"):
                    self.bases.append(
                        dict(
                            id="existing-docs",
                            name="Personal documents",
                            type="document",
                            tenant_id=909,
                            creator_id="u-new",
                            summary_model_id=self.defaults["chat_model_id"],
                            embedding_model_id=self.defaults["embedding_model_id"],
                        )
                    )
                return answer(self.bases)
            if path == "models" and post:
                if self.lost == "model":
                    raise httpx.ReadTimeout("outcome unknown")
                mid = uid()
                self.secrets.append(body["parameters"].pop("api_key"))
                self.models[mid] = dict(
                    body,
                    id=mid,
                    tenant_id=909,
                    is_builtin=False,
                    status="active",
                    updated_at="v1",
                    credentials={"api_key": {"configured": True}},
                )
                return answer(self.models[mid], 201)
            if path == "models":
                return answer(list(self.models.values()))
            return answer(self.models[path.split("/")[1]])
        if path == "shared-knowledge-bases":
            assert r.method == "GET" and r.headers.get("x-api-key")
            return answer(getattr(self, "shared", []))
        if not path.startswith(("knowledge", "chunks/")):
            return self.original(r)
        key = next(
            k
            for k in self.directory.opts["keys"] + getattr(self.directory, "issued", [])
            if k["name"] == "wkgateway"
        )
        assert "authorization" not in r.headers and "x-tenant-id" not in r.headers
        assert r.headers["x-api-key"] == (key.get("token") or key.get("api_key"))
        if path == "knowledge-bases":
            return answer(self.bases)
        kb = self.bases[0]["id"]
        if path == "knowledge-search":
            body = json.loads(r.content)
            assert body["knowledge_base_ids"] == [kb] and "retrieve" in key["capabilities"]
            return answer(
                [
                    dict(knowledge_id=i, knowledge_base_id=kb, content=v)
                    for i, v in self.docs.items()
                    if body["query"] in v
                ]
            )
        if path == f"knowledge-bases/{kb}/knowledge/file":
            assert "ingest" in key["capabilities"]
            text = extract(r)
            doc = uid()
            self.docs[doc] = text
            return answer(dict(id=doc, knowledge_base_id=kb), 201)
        doc = path.split("/")[-1]
        assert doc in self.docs
        if path.startswith("knowledge/"):
            return answer(dict(id=doc, knowledge_base_id=kb, parse_status="completed", title="test"))
        assert path.startswith("chunks/")
        return answer(
            [
                dict(
                    id=uid(),
                    knowledge_id=doc,
                    knowledge_base_id=kb,
                    content=self.docs[doc],
                    chunk_index=0,
                )
            ],
            total=1,
            page=1,
            page_size=int(r.url.params["page_size"]),
        )


@pytest.fixture
def svc(onboard_client):  # noqa: F811
    service = Service(onboard_client)
    yield service
    with db() as c:
        sid = service.profile["subject_id"]
        c.execute(
            "DELETE FROM sessions WHERE key_id IN (SELECT k.id FROM business_keys k JOIN grants g ON g.id=k.grant_id WHERE g.subject_id=%s)",
            (sid,),
        )
        for table in ("model_rollouts", "grants"):
            if table == "grants":
                c.execute(
                    "DELETE FROM business_keys WHERE grant_id IN (SELECT id FROM grants WHERE subject_id=%s)",
                    (sid,),
                )
            c.execute(f"DELETE FROM {table} WHERE subject_id=%s", (sid,))
        c.execute("DELETE FROM subjects WHERE id=%s", (sid,))


def test_new_employee_roundtrip(svc):
    assert not svc.bases and not svc.directory.opts["users"]
    first = svc.issue()
    token = first.pop("business_key")
    headers = {"Authorization": "Bearer " + token}
    assert svc.client.post(B + "/bases", json={}, headers=headers).status_code == 401
    assert svc.ack(first, "other").json()["code"] == "DELIVERY_UNKNOWN"
    assert svc.call().json()["code"] == "DELIVERY_PENDING"
    assert "business_key" not in svc.call().json()
    assert svc.ack(first).status_code == 200
    ready = svc.call().json()
    assert (
        ready["code"] == "BUSINESS_READY"
        and ready["complete"]
        and ready["knowledge_write_authorized"]
    )
    assert "business_key" not in ready and ready["key_id"] == first["key_id"]
    assert svc.directory.user_posts == 0 and svc.directory.key_posts == 1
    assert svc.directory.last_issue == dict(
        name="wkgateway",
        capabilities=["retrieve", "ingest"],
        full_access=False,
        knowledge_base_ids=[],
    )
    assert svc.directory.opts["keys"] == [remote_key("octop", 18, ("retrieve",))]
    assert len(svc.defaults) == len(svc.secrets) == len(svc.models) == 4 and set(svc.secrets) == {
        svc.provider
    }
    assert len(svc.bases) == 1
    assert svc.client.post(B + "/bases", json={}, headers=headers).json()["bases"] == [
        dict(
            id=ready["default_write_kb_id"],
            name="Personal documents",
            type="document",
            source="own",
            writable=True,
        )
    ]
    peer = Peer(svc.client, dict(token=token))
    for ext in ("pdf", "docx"):
        marker = "employee-" + uid()
        ref = stage(ready["key_id"], "file." + ext, document(ext, marker), "test")["attachment_ref"]
        op = uid()
        payload = {"attachment_ref": ref}

        def rest_upload(payload=payload, op=op):
            return svc.client.post(
                B + "/documents/upload", json=payload, headers={**headers, "Idempotency-Key": op}
            ).json()

        if ext == "pdf":
            receipt = rest_upload()
            replay = peer.call("upload_document", op, **payload)
        else:
            receipt = peer.call("upload_document", op, **payload)
            replay = rest_upload()
        assert receipt["code"] == "ACCEPTED" and not receipt["retrieval_verified"]
        doc = receipt["knowledge_id"]
        assert replay["knowledge_id"] == doc and svc.docs[doc] == marker
        assert peer.call("get_document_status", knowledge_id=doc)["parse_status"] == "PARSED"
        for hits in (
            peer.call("search_knowledge", query=marker),
            svc.client.post(B + "/search", json={"query": marker}, headers=headers).json(),
        ):
            assert [(h["knowledge_id"], h["text"]) for h in hits["hits"]] == [(doc, marker)]
        for result in (
            peer.call("read_document", knowledge_id=doc),
            svc.client.post(
                B + "/documents/read", json={"knowledge_id": doc}, headers=headers
            ).json(),
        ):
            assert result["knowledge_id"] == doc and result["chunks"][0]["text"] == marker
        checked = svc.client.app.state.knowledge.inspect(
            ready["key_id"], op, "test", mode="verify", marker=marker
        )
        assert checked["verified"] and checked["doc"] == doc
        assert peer.call("get_document_status", knowledge_id=doc)["retrieval_verified"]
    assert len(svc.docs) == 2
    with db() as c:
        for kind in ("upload_document", "search_knowledge"):
            assert one(
                c,
                "SELECT 1 FROM events WHERE data->>'key_id'=%s AND data->>'action'=%s AND data->>'connection_id'=%s",
                ready["key_id"],
                kind,
                ready["connection_ref"],
            )
        for table in ("events", "commands", "resource_operations", "model_rollouts"):
            text = str(c.execute(f"SELECT * FROM {table}").fetchall())
            assert all(s not in text for s in (token, svc.provider, "space-secret"))


@pytest.mark.parametrize(
    "case,expected",
    [
        ("ingest", "WAIT_WRITE_APPROVAL"),
        ("missing", "WAIT_WRITE_APPROVAL"),
        ("permission", "SCOPE_DENIED"),
        ("kb", "TARGET_INVALID"),
        ("app", "SCOPE_DENIED"),
        ("no_key", "MODEL_KEY_REQUIRED"),
        ("invalid_key", "INVALID_CREDENTIAL"),
        ("profile", "EMPLOYEE_PROFILE_CONFLICT"),
        ("recipient", "INVALID_INPUT"),
        ("body", "INVALID_INPUT"),
        ("disabled", "ACCESS_DENIED"),
        ("scope", "ISSUE_SCOPE_EMPTY"),
        ("selected", "TARGET_INVALID"),
        ("idem", "IDEMPOTENCY_REQUIRED"),
        ("grant", "SCOPE_DENIED"),
    ],
)
def test_preflight_without_side_effects(svc, case, expected):
    body = {**NEW, "model_api_key": svc.provider}
    if case == "ingest":
        svc.approval["allow_ingest"] = False
    if case == "missing":
        del svc.approval["allow_ingest"]
    if case == "permission":
        svc.actor["actions"].remove("key.issue")
    if case == "grant":
        svc.actor["actions"].remove("grant.publish")
    if case == "scope":
        svc.approval["issue_scope"] = dict(mode="selected", kb_ids=[])
    if case == "selected":
        svc.approval["issue_scope"] = dict(mode="selected", kb_ids=["old"])
    if case == "kb":
        svc.profile.pop("kb_id")
        svc.profile["kb_name"] = "unsupported"
    if case == "app":
        svc.actor["apps"] = []
    if case == "no_key":
        del body["model_api_key"]
        with svc.env.open("a") as f:
            f.write("MODEL_API_KEY=not-for-staff\n")
    if case == "invalid_key":
        body["model_api_key"] = None
    if case == "profile":
        svc.actor["employee_profiles"].append(dict(svc.profile))
    if case == "recipient":
        svc.profile.pop("recipient_ref")
    if case == "body":
        body["tenant_id"] = "909"
    if case == "disabled":
        assert (
            _post(
                svc.client,
                svc.admin,
                "/subjects/sync",
                dict(
                    op_id=uid(),
                    id=svc.profile["subject_id"],
                    source="hr",
                    external_id="emp-new",
                    kind="person",
                    expected_version=0,
                ),
            ).status_code
            == 200
        )
    svc.save()
    r = _post(svc.client, svc.admin, "/employees/onboard", body, None if case == "idem" else svc.op)
    assert r.json()["code"] == expected and not r.json()["complete"]
    assert not svc.directory.calls and not svc.writes and not svc.directory.user_posts
    with db() as c:
        assert not one(c, "SELECT 1 FROM resource_operations WHERE op=%s", svc.op)


def test_email_only_with_individual_private_input(svc, tmp_path):
    secret = tmp_path / "upstream-issued.txt"
    secret.write_text(svc.provider + "\n")
    secret.chmod(0o600)
    svc.profile["model_key_file"] = str(secret)
    svc.save()
    assert svc.call(model_api_key=uid()).status_code == 400
    pending = svc.call().json()
    assert pending["code"] == "DELIVERY_PENDING" and svc.ack(pending).status_code == 200
    assert svc.call().json()["code"] == "BUSINESS_READY" and set(svc.secrets) == {svc.provider}


@pytest.mark.parametrize(
    "case", ["unique", "duplicate", "hidden", "wrong_scope", "excess", "expired"]
)
def test_remote_resource_conflicts(svc, case):
    keys = svc.directory.opts["keys"]
    same = remote_key()
    keys.append(same)
    if case == "duplicate":
        keys.append(remote_key(number=23))
    elif case == "hidden":
        del same["api_key"]
    elif case == "wrong_scope":
        same["knowledge_base_ids"] = ["private"]
    elif case == "excess":
        same["capabilities"].append("manage_kbs")
    elif case == "expired":
        same["expires_at"] = "2021-01-01T00:00:00Z"
    r = svc.call(model_api_key=svc.provider).json()
    assert not svc.directory.key_posts and keys[0] == remote_key("octop", 18, ("retrieve",))
    if case == "unique":
        assert r["code"] == "DELIVERY_PENDING" and not any(
            "api-keys" in path for _, path in svc.writes
        )
        assert svc.ack(r).status_code == 200 and svc.call().json()["code"] == "BUSINESS_READY"
    else:
        assert r["code"] == "KEY_RECONCILIATION_REQUIRED" and not svc.writes
        assert not json.loads(Path(os.environ["WKG_REGISTRY"]).read_bytes())


def old_readonly(svc):
    svc.approval["allow_ingest"] = False
    svc.save()
    old = _post(svc.client, svc.admin, "/workspaces/onboard", NEW, uid()).json()
    assert old["code"] == "CONNECTION_BOUND" and not old["knowledge_write_authorized"]
    assert svc.directory.issued[0]["capabilities"] == ["retrieve"]
    p = svc.profile
    old_grant, old_key = uid(), uid()

    def send(path, obj, ver=0, **extra):
        r = _post(
            svc.client, svc.admin, path, dict(op_id=uid(), id=obj, expected_version=ver, **extra)
        )
        assert r.status_code == 200, r.json().get("code")
        return r.json()

    send("/subjects/sync", p["subject_id"], source="hr", kind="person", external_id="emp-new")
    send("/subjects/enable", p["subject_id"], 1)
    send(
        "/grants/publish",
        old_grant,
        subject_id=p["subject_id"],
        connection_id=old["connection_ref"],
        allow_read=True,
        allow_write=False,
        allow_shared_read=False,
        kb_scope_mode="all",
    )
    issued = send(
        "/keys/issue",
        old_key,
        grant_id=old_grant,
        read_only=True,
        app_instance=p["app_instance"],
        recipient_ref=p["recipient_ref"],
        expires_at=p["expires_at"],
    )
    ack = _post(
        svc.client,
        svc.receiver["admin_key"],
        "/keys/acknowledge",
        dict(op_id=uid(), id=old_key, expected_version=1, recipient_ref=p["recipient_ref"]),
    )
    assert ack.status_code == 200
    svc.approval["allow_ingest"] = True
    p["upgrade_key_id"] = "22"
    svc.approval["actions"].append("key.upgrade")
    svc.save()
    return old, issued["business_key"]


@pytest.mark.parametrize(
    "case",
    [
        "normal",
        "lost",
        "unapproved",
        "wrong_id",
        "ambiguous",
        "secret",
        "renamed",
        "scope",
        "rejected",
    ],
)
def test_existing_read_only_upgrades(svc, case):
    old, previous = old_readonly(svc)
    registry = Path(os.environ["WKG_REGISTRY"])
    snapshot = registry.read_bytes()
    current = svc.directory.issued[0]
    if case == "lost":
        svc.lost = "upgrade"
    if case == "unapproved":
        svc.approval["actions"].remove("key.upgrade")
    if case == "wrong_id":
        svc.profile["upgrade_key_id"] = "18"
    if case == "ambiguous":
        svc.directory.opts["keys"].append(remote_key(number=23))
    if case == "secret":
        current["token"] = "unrelated"
    if case == "renamed":
        current["name"] = "other"
    if case == "scope":
        current["knowledge_base_ids"] = ["kb-other"]
    if case == "rejected":
        svc.actor["actions"].remove("key.upgrade")
    svc.save()
    response = svc.call(model_api_key=svc.provider)
    writes = [p for m, p in svc.writes if m == "PUT" and "api-keys" in p]
    if case not in ("normal", "lost"):
        assert not writes and not svc.models
        assert response.json()["code"] == {
            "unapproved": "WAIT_KEY_UPGRADE_APPROVAL",
            "rejected": "SCOPE_DENIED",
        }.get(case, "KEY_RECONCILIATION_REQUIRED")
        assert registry.read_bytes() == snapshot
        return
    if case == "lost":
        assert response.json()["code"] == "KEY_UPGRADE_UNKNOWN"
        assert svc.call(op=uid(), model_api_key=svc.provider).json()["code"] == "RECONCILE_REQUIRED"
        response = svc.call(model_api_key=svc.provider)
    pending = response.json()
    assert pending["code"] == "DELIVERY_PENDING" and svc.ack(pending).status_code == 200
    ready = svc.call().json()
    assert ready["code"] == "BUSINESS_READY"
    assert old["connection_ref"] == ready["connection_ref"] and registry.read_bytes() == snapshot
    assert svc.directory.key_posts == 1 and len(svc.directory.issued) == 1
    assert [p for m, p in svc.writes if m == "PUT" and "api-keys" in p] == ["tenants/909/api-keys/22"]
    assert current["capabilities"] == ["retrieve", "ingest"] and current["id"] == "22"
    assert svc.directory.opts["keys"] == [remote_key("octop", 18, ("retrieve",))]
    for token, writable in ((previous, False), (pending["business_key"], True)):
        bases = svc.client.post(
            B + "/bases", headers={"Authorization": "Bearer " + token}, json={}
        ).json()["bases"]
        assert bases[0]["writable"] is writable
    assert (
        svc.client.post(
            B + "/documents/text",
            json=dict(title="no", content="old"),
            headers={"Authorization": "Bearer " + previous},
        ).json()["code"]
        == "ACCESS_DENIED"
    )


@pytest.mark.parametrize("lost", ["library", "before"])
def test_unknown_library_is_not_duplicated(svc, lost):
    svc.lost = lost
    first = svc.call(model_api_key=svc.provider)
    assert first.json()["code"] == "KB_CONFLICT"
    with db() as c:
        assert not one(c, "SELECT 1 FROM business_keys WHERE id=%s", svc.profile["key_id"])
    assert not svc.call().json()["complete"]
    assert ("POST", "knowledge-bases") not in svc.writes and svc.directory.key_posts == 1


def test_concurrent_employee_calls(svc):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event

    waiting, release = Event(), Event()
    original = svc.directory.handle_request

    def hold(r):
        if r.url.path.endswith("/api-keys") and r.method == "POST":
            waiting.set()
            assert release.wait(15)
        return original(r)

    svc.directory.handle_request = hold
    with ThreadPoolExecutor(max_workers=2) as pool:
        future = pool.submit(svc.issue)
        try:
            assert waiting.wait(12)
            for op in (svc.op, uid()):
                duplicate = svc.call(op=op, model_api_key=svc.provider)
                assert duplicate.status_code == 202 and duplicate.json()["code"] == "IN_PROGRESS"
        finally:
            release.set()
        first = future.result()
    assert svc.directory.user_posts == 0 and svc.directory.key_posts == 1
    assert svc.ack(first).status_code == 200
    assert svc.call().json()["code"] == "BUSINESS_READY"


def test_changed_intent_and_reduced_rights(svc):
    first = svc.issue()
    writes = svc.writes.copy()
    assert svc.call(model_api_key=uid()).json()["code"] == "IDEMPOTENCY_CONFLICT"
    svc.profile["app_instance"] = uid()
    svc.actor["apps"] = [svc.profile["app_instance"]]
    svc.save()
    assert svc.call(model_api_key=svc.provider).json()["code"] == "IDEMPOTENCY_CONFLICT"
    svc.profile["app_instance"] = first["app_instance"]
    svc.actor["apps"] = [first["app_instance"]]
    svc.save()
    status = _post(svc.client, svc.admin, "/resources/status", dict(kind="operation", id=svc.op))
    assert status.json()["stage"] == "DELIVERY" and first["business_key"] not in status.text
    svc.actor["subjects"] = []
    svc.save()
    assert (
        _post(
            svc.client, svc.admin, "/resources/status", dict(kind="operation", id=svc.op)
        ).status_code
        == 403
    )
    assert svc.call().status_code == 403 and svc.writes == writes


@pytest.mark.parametrize(
    "case",
    ["model", "grant", "key", "tenant", "remote", "secret", "library", "ownership", "connection"],
)
def test_ready_recheck_is_not_a_cached_flag(svc, case):
    first = svc.issue()
    assert svc.ack(first).status_code == 200
    assert svc.call().json()["code"] == "BUSINESS_READY"
    writes = svc.writes.copy()
    if case == "model":
        svc.defaults["chat_model_id"] = "unrelated"
    if case == "grant":
        with db() as c:
            c.execute("UPDATE grants SET allow_write=false WHERE id=%s", (first["grant_id"],))
    if case == "key":
        with db() as c:
            c.execute("UPDATE business_keys SET state='revoked' WHERE id=%s", (first["key_id"],))
    if case == "tenant":
        svc.directory.opts["users"][0]["tenant_id"] = 10001
    if case == "remote":
        svc.directory.issued[0]["capabilities"] = ["retrieve"]
    if case == "secret":
        path = Path(os.environ["WKG_REGISTRY"])
        obj = json.loads(path.read_bytes())
        obj["proof-909"]["api_key"] = "wrong-secret"
        path.write_text(json.dumps(obj))
    if case == "library":
        svc.bases[0]["tenant_id"] = 700
    if case == "ownership":
        with db() as c:
            c.execute(
                "UPDATE model_rollouts SET credential_tag='changed' WHERE subject_id=%s",
                (first["subject_id"],),
            )
    if case == "connection":
        with db() as c:
            c.execute("UPDATE connections SET enabled=false WHERE id=%s", (first["connection_ref"],))
    result = svc.call()
    assert not result.json()["complete"] and result.status_code in (403, 409, 502)
    assert "business_key" not in result.json() and svc.writes == writes


def test_write_scope_denied_without_dispatch(svc):
    pending = svc.issue()
    assert svc.ack(pending).status_code == 200
    token = pending["business_key"]
    h = {"Authorization": "Bearer " + token}
    assert svc.client.post(B + "/bases", headers=h, json=dict(scope="shared")).status_code == 403
    assert (
        svc.client.post(
            B + "/search", headers=h, json=dict(query="x", knowledge_base_ids=["other"])
        ).status_code
        == 403
    )
    for target in ("other", "shared"):
        ref = stage(pending["key_id"], "attachment.pdf", document("pdf", uid()), "qa")
        r = svc.client.post(
            B + "/documents/upload",
            headers=h,
            json=dict(attachment_ref=ref["attachment_ref"], knowledge_base_id=target),
        )
        assert r.json()["code"] == "TARGET_INVALID"
    assert not svc.docs
    assert _post(svc.client, token, "/employees/onboard", NEW, uid()).status_code == 401
    assert (
        svc.client.post(
            B + "/bases", headers={"Authorization": "Bearer " + svc.admin}, json={}
        ).status_code
        == 401
    )


def test_model_approval_revoked_during_operation(svc):
    original = svc.directory.handle_request

    def intercept(r):
        result = original(r)
        if r.url.path.endswith("/models") and r.method == "POST":
            svc.approval["approved"] = False
            svc.save()
        return result

    svc.directory.handle_request = intercept
    r = svc.call(model_api_key=svc.provider)
    assert r.json()["code"] == "WAIT_MANUAL_CONFIG"
    assert len(svc.models) == 1 and not svc.defaults and not svc.bases
    svc.directory.handle_request = original
    svc.approval["approved"] = True
    svc.save()
    assert svc.issue()["code"] == "DELIVERY_PENDING" and len(svc.models) == 4


def test_unconfirmed_model_post_prevents_duplicate(svc):
    svc.lost = "model"
    assert svc.call(model_api_key=svc.provider).json()["code"] == "UPSTREAM_UNKNOWN"
    svc.lost = None
    assert svc.call(model_api_key=svc.provider).json()["code"] == "RECONCILE_REQUIRED"
    assert svc.writes.count(("POST", "models")) == 1 and not svc.bases and not svc.defaults


def test_ambiguous_employee_mapping_fails_before_create(svc):
    svc.actor["onboarding_targets"].append(
        dict(svc.actor["onboarding_targets"][0], email="conflict@example.com")
    )
    svc.save()
    assert svc.call(model_api_key=svc.provider).json()["code"] == "EMPLOYEE_PROFILE_CONFLICT"
    assert not svc.directory.calls and not svc.writes


def test_account_disappeared_does_not_recreate_for_key_upgrade(svc):
    svc.profile.update(upgrade_key_id="22")
    svc.approval["actions"].append("key.upgrade")
    svc.save()
    assert svc.call(model_api_key=svc.provider).json()["code"] == "IDENTITY_CONFLICT"
    assert not svc.directory.user_posts and not svc.writes


def test_collision_on_an_existing_library_name_is_not_a_claim(svc):
    svc.bases.append(dict(id="existing", name="Personal documents", tenant_id=909, type="document"))
    assert svc.call(model_api_key=svc.provider).json()["code"] == "KB_CONFLICT"
    assert len(svc.bases) == 1 and ("POST", "knowledge-bases") not in svc.writes
    with db() as c:
        assert not one(c, "SELECT 1 FROM grants WHERE id=%s", svc.profile["grant_id"])


def test_remote_key_create_reply_lost_is_not_a_license_to_reissue(svc):
    svc.directory.opts["lost_response"] = True
    first = svc.call(model_api_key=svc.provider)
    assert first.json()["code"] == "PROVISION_UNKNOWN"
    svc.directory.opts["lost_response"] = False
    assert svc.call(model_api_key=svc.provider).json()["code"] == "PROVISION_UNKNOWN"
    assert svc.directory.key_posts == 1 and not svc.bases and not svc.models
