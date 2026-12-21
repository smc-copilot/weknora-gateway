"""Provider ownership, legacy upgrade and independent knowledge access."""

import json
from pathlib import Path

import pytest
from conftest import Peer, seed
from fastapi.testclient import TestClient
from test_modules import CONFIG, STAFF
from test_modules import manager as _manager_fixture

from scripts.testdb import reset_public
from wkg.infrastructure import database as core
from wkg.infrastructure.audit import verify_chain
from wkg.infrastructure.database import db, one, schema
from wkg.infrastructure.ops import gate
from wkg.server import app

manager = _manager_fixture

REMOVED = {
    "billing_ref",
    "billing_revision",
    "billing_status",
    "allocation_ref",
    "evidence_ref",
    "usage_ref",
}


def test_unmanaged_connection_dispatches_without_model_rows(peer, upstream):
    with db() as c:
        assert not one(c, "SELECT 1 FROM model_rollouts WHERE instance_id='dev' AND space_ref='1'")
    upstream.calls.clear()
    assert peer.call("search_knowledge", query="text")["code"] == "OK"
    assert peer.call("write_knowledge", title="fixture", content="local")["code"] == "ACCEPTED"
    assert upstream.calls and upstream.posts == 1


def test_technical_audit_keeps_request_and_subject(peer):
    result = peer.call("search_knowledge", query="text")
    assert result["code"] == "OK"
    with db() as c:
        event = one(
            c,
            "SELECT data FROM events WHERE data->>'request_id'=%s ORDER BY seq DESC LIMIT 1",
            result["request_id"],
        )["data"]
        assert (
            event["subject_id"] == peer.account["s"] and event["connection_id"] == peer.account["c"]
        )
        assert not (set(event) & (REMOVED | {"amount", "price", "charged", "api_key"}))


@pytest.mark.parametrize("name", ["confirm", "usage", "reconcile"])
def test_retired_apis_are_absent(manager, name):
    call, fake, *_ = manager
    assert call("/billing/" + name, {}).status_code == 404
    assert not fake.mutations


@pytest.mark.parametrize("name", sorted(REMOVED))
def test_model_requests_reject_unrecognized_metadata(manager, name):
    call, fake, *_ = manager
    r = call("/models/configure", {**CONFIG, name: "not-accepted"})
    assert r.status_code == 400 and r.json()["code"] == "INVALID_INPUT"
    assert not fake.mutations


def test_no_obsolete_contract_or_storage(database):
    root = Path(__file__).resolve().parents[1]
    for fname in ("rest-v1.openapi.json", "tools.json"):
        doc = json.loads((root / "docs" / fname).read_bytes())
        assert not any(t in json.dumps(doc).lower() for t in REMOVED | {"billing", "usage_routes"})
    assert not (root / "src/wkg/infrastructure/billing.py").exists()
    with db() as c:
        assert one(c, "SELECT to_regclass('public.usage_routes') AS t")["t"] is None
        assert not c.execute(
            """SELECT 1 FROM information_schema.columns WHERE table_schema='public'
            AND column_name = ANY(%s)""",
            (list(REMOVED),),
        ).fetchall()


def test_space_key_rotation_is_local_and_status_is_redacted(manager):
    call, fake, *_ = manager
    assert call("/models/configure", CONFIG).status_code == 200
    second = dict(
        CONFIG, subject_id="s2", op_id="two", email="b@example.com", api_key="other-private"
    )
    assert call("/models/configure", second).status_code == 200
    other = fake.defaults["802"].copy()
    assert (
        call("/models/configure", dict(CONFIG, op_id="wrong", subject_id="s2", revision=2)).json()[
            "code"
        ]
        == "BINDING_CONFLICT"
    )
    assert (
        call(
            "/models/configure", dict(CONFIG, op_id="revise", revision=2, api_key="new-private")
        ).status_code
        == 200
    )
    assert {fake.tokens[i] for i in fake.models["802"]} == {"other-private"}
    assert {fake.tokens[i] for i in fake.models["701"]} == {"new-private"}
    assert fake.defaults["802"] == other
    for request, revision in [(STAFF, 2), ({"email": second["email"]}, 1)]:
        status = call("/models/status", request)
        assert status.status_code == 200 and status.json()["revision"] == revision
        assert status.json()["confirmed_defaults"] == 4 and not REMOVED.intersection(status.json())
        assert all(k not in status.text for k in ("new-private", "other-private", CONFIG["api_key"]))
    with db() as c:
        for table in ("model_rollouts", "events", "resource_operations"):
            dump = str(c.execute(f"SELECT * FROM {table}").fetchall())
            assert all(k not in dump for k in ("new-private", "other-private", CONFIG["api_key"]))


def test_005_upgrade_preserves_existing_access_models_and_audit(database, upstream, monkeypatch):
    """Run only in the disposable fixture. Retain a real synthetic grant, token and event chain."""
    paths = core.script_paths()
    try:
        reset_public(database)
        with monkeypatch.context() as m:
            m.setattr(core, "script_paths", lambda: paths[:5])
            assert schema(True)["version"] == 5
            gate("open", "test")
            a = seed()
            with db() as c:
                c.execute(
                    """INSERT INTO model_rollouts VALUES
                    ('dev','1',1,'u-a',%s,'ref-old','allocation-old','old-op','fingerprint','old-tag','CONFIGURED',
                     '{"ids":{"chat":"preserved"}}'::jsonb,now())""",
                    (a["s"],),
                )
                c.execute(
                    """INSERT INTO usage_routes VALUES(%s,1,%s,1,'ref-old','allocation-old','legacy','synthetic',now())""",
                    (a["c"], a["s"]),
                )
                baseline = c.execute("SELECT seq,checksum FROM events ORDER BY seq").fetchall()
                assert baseline
        first = schema(True)
        assert first["ready"] and first["version"] == 6 and schema(True) == first
        with db() as c:
            row = one(c, "SELECT * FROM model_rollouts WHERE instance_id='dev' AND space_ref='1'")
            assert row["subject_id"] == a["s"] and row["credential_tag"] == "old-tag"
            assert row["progress"]["ids"]["chat"] == "preserved" and not REMOVED.intersection(row)
            assert c.execute("SELECT seq,checksum FROM events ORDER BY seq").fetchall() == baseline
            verify_chain(c)
            archived = c.execute(
                "SELECT origin,payload FROM legacy_005_archive ORDER BY origin"
            ).fetchall()
            assert [r["origin"] for r in archived] == ["model_refs", "route"]
            assert archived[1]["payload"]["connection_id"] == a["c"]
            assert all(r["payload"]["billing_ref"] == "ref-old" for r in archived)
            assert "old-tag" not in str(archived) and a["token"] not in str(archived)
            assert one(c, "SELECT to_regclass('public.usage_routes') AS t")["t"] is None
        with TestClient(app) as client:
            existing = Peer(client, a)
            assert existing.call("search_knowledge", query="text")["code"] == "OK"
            assert (
                existing.call("write_knowledge", title="after", content="upgraded")["code"]
                == "ACCEPTED"
            )
    finally:
        reset_public(database)
        schema(True)
        gate("open", "test")


def test_006_abort_restores_005_in_one_transaction(database, monkeypatch, tmp_path):
    import psycopg

    paths = core.script_paths()
    try:
        reset_public(database)
        with monkeypatch.context() as m:
            m.setattr(core, "script_paths", lambda: paths[:5])
            before = schema(True)
        failure = tmp_path / "006.sql"
        failure.write_bytes(paths[-1].read_bytes() + b"\nSELECT 1 / 0;")
        with monkeypatch.context() as m:
            m.setattr(core, "script_paths", lambda: [*paths[:5], failure])
            with pytest.raises(psycopg.errors.DivisionByZero):
                schema(True)
        assert schema() == before and before["version"] == 5
        with db() as c:
            assert one(c, "SELECT to_regclass('public.usage_routes') IS NOT NULL AS ok")["ok"]
            assert one(c, "SELECT to_regclass('public.legacy_005_archive') AS t")["t"] is None
        assert schema(True)["version"] == 6
    finally:
        reset_public(database)
        schema(True)
        gate("open", "test")


def test_current_management_examples_and_closed_employee_profile():
    from jsonschema import Draft202012Validator as Validator

    from scripts.export_openapi import document

    paths = document()["paths"]
    for path, field in (
        ("employees/onboard", "model_api_key"),
        ("models/configure", "api_key"),
        ("employees/sync", None),
    ):
        payload = paths["/api/v1/admin/" + path]["post"]["requestBody"]["content"]["application/json"]
        schema = payload["schema"]
        data = payload["example"]
        check = Validator(schema)
        assert check.is_valid(data)
        if field:
            assert schema["properties"][field]["writeOnly"]
            assert not check.is_valid(dict(data, **{field: ""}))
        else:
            for name in REMOVED:
                assert not check.is_valid(dict(data, profile={**data["profile"], name: "obsolete"}))
