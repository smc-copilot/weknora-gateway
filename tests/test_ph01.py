"""PH-01 D1 offline checks. Synthetic fixtures only."""

import io
import os
from pathlib import Path

import httpx
import pytest
from conftest import Peer, cmd
from pypdf import PdfWriter

from wkg.bootstrap import check_instance, knowledge
from wkg.infrastructure import receipts as write
from wkg.infrastructure.config import ConfigError, check_config, parse_env_file
from wkg.infrastructure.database import db, one
from wkg.infrastructure.files import stage
from wkg.server import housekeeping


def _write_env(path, **extra):
    values = dict(
        WEKNORA_BASE_URL="https://kb.example",
        WEKNORA_ADMIN_USERNAME="admin@example.com",
        WEKNORA_ADMIN_PASSWORD="secret-value",
        WEKNORA_PLATFORM_API_KEY="platform-sim",
    )
    values.update(extra)
    path.write_text("".join(f"{k}={v}\n" for k, v in values.items()), encoding="utf-8")
    if os.name == "posix":
        path.chmod(0o600)
    return path


def test_a_rel_001(tmp_path):
    path = _write_env(tmp_path / "ops.env")
    first = check_config(path)
    second = check_config(path)
    assert first == second
    assert first["code"] == "CONFIG_VALID"
    parsed = parse_env_file(path)
    assert parsed["normalized_base_url"] == "https://kb.example/api/v1"
    assert parsed["WEKNORA_API_KEY_NAME"] == "gateway"
    named = tmp_path / "named.env"
    named.write_text(path.read_text(encoding="utf-8") + "WEKNORA_API_KEY_NAME=wkgateway\n", encoding="utf-8")
    named.chmod(0o600)
    assert parse_env_file(named)["WEKNORA_API_KEY_NAME"] == "wkgateway"
    quoted = _write_env(tmp_path / "quoted.env", WEKNORA_ADMIN_PASSWORD="'p$ ss'")
    assert parse_env_file(quoted)["WEKNORA_ADMIN_PASSWORD"] == "p$ ss"
    doubled = tmp_path / "double.env"
    doubled.write_text(
        'WEKNORA_BASE_URL="https://kb.example.invalid:8088"\n'
        'WEKNORA_ADMIN_USERNAME="admin@example.invalid"\n'
        'WEKNORA_ADMIN_PASSWORD="sample#literal"\n'
        'WEKNORA_PLATFORM_API_KEY="synthetic-test-value"\n',
        encoding="utf-8",
    )
    doubled.chmod(0o600)
    parsed = parse_env_file(doubled)
    assert parsed["WEKNORA_ADMIN_PASSWORD"] == "sample#literal"
    assert parsed["normalized_base_url"] == "https://kb.example.invalid:8088/api/v1"
    spaced = tmp_path / "space.env"
    spaced.write_text(
        'WEKNORA_BASE_URL="https://kb.example"\n'
        'WEKNORA_ADMIN_USERNAME="admin@example.com"\n'
        'WEKNORA_ADMIN_PASSWORD="a b$c ${X}"\n'
        'WEKNORA_PLATFORM_API_KEY="synthetic-test-value"\n',
        encoding="utf-8",
    )
    spaced.chmod(0o600)
    assert parse_env_file(spaced)["WEKNORA_ADMIN_PASSWORD"] == "a b$c ${X}"
    compose = Path("compose.yaml").read_text(encoding="utf-8")
    assert "WEKNORA_" not in compose and "env_file" not in compose
    dockerfile = Path("Dockerfile").read_text(encoding="utf-8")
    assert ".env" not in dockerfile


def test_a_rel_002(tmp_path):
    good = _write_env(tmp_path / "good.env")
    cases = []
    missing = tmp_path / "missing.env"
    cases.append(missing)
    empty = tmp_path / "empty.env"
    empty.write_text("WEKNORA_BASE_URL=\n", encoding="utf-8")
    cases.append(empty)
    blank = _write_env(tmp_path / "blank.env", WEKNORA_ADMIN_PASSWORD="")
    cases.append(blank)
    placeholder = _write_env(tmp_path / "ph.env", WEKNORA_PLATFORM_API_KEY="CHANGEME")
    cases.append(placeholder)
    dup = tmp_path / "dup.env"
    dup.write_text(good.read_text(encoding="utf-8") + "WEKNORA_BASE_URL=https://kb.example\n")
    cases.append(dup)
    unknown = tmp_path / "unk.env"
    unknown.write_text(good.read_text(encoding="utf-8") + "WEKNORA_EXTRA=1\n")
    cases.append(unknown)
    http = _write_env(tmp_path / "http.env", WEKNORA_BASE_URL="http://kb.example")
    cases.append(http)
    userinfo = _write_env(tmp_path / "user.env", WEKNORA_BASE_URL="https://u:p@kb.example")
    cases.append(userinfo)
    traversal = _write_env(tmp_path / "dot.env", WEKNORA_BASE_URL="https://kb.example/../api/v1")
    cases.append(traversal)
    unclosed = tmp_path / "unclosed.env"
    unclosed.write_text(
        'WEKNORA_BASE_URL="https://kb.example\n'
        "WEKNORA_ADMIN_USERNAME=admin@example.com\n"
        "WEKNORA_ADMIN_PASSWORD=secret-value\n"
        "WEKNORA_PLATFORM_API_KEY=platform-sim\n",
        encoding="utf-8",
    )
    cases.append(unclosed)
    ambiguous = _write_env(tmp_path / "amb.env", WEKNORA_ADMIN_PASSWORD="secret #comment")
    cases.append(ambiguous)
    if os.name == "posix":
        wide = _write_env(tmp_path / "wide.env")
        wide.chmod(0o644)
        cases.append(wide)
        link = tmp_path / "link.env"
        link.symlink_to(good)
        cases.append(link)
    rejected = 0
    for case in cases:
        with pytest.raises((ConfigError, FileNotFoundError, OSError)):
            parse_env_file(case)
        rejected += 1
    assert rejected >= 9
    os.environ["WEKNORA_ADMIN_PASSWORD"] = "other"
    try:
        with pytest.raises(ConfigError):
            parse_env_file(good)
    finally:
        os.environ.pop("WEKNORA_ADMIN_PASSWORD", None)


def _pdf():
    writer = PdfWriter()
    writer.add_blank_page(width=100, height=100)
    data = io.BytesIO()
    writer.write(data)
    return data.getvalue()


def _state(ref):
    with db() as c:
        return one(
            c,
            "SELECT payload IS NULL AS cleared FROM attachments WHERE ref=%s",
            ref,
        )


@pytest.mark.parametrize(
    ("case", "expected"),
    [
        ("explicit_shared", "TARGET_INVALID"),
        ("default_disappears", "TARGET_INVALID"),
        ("shared_timeout", "SCOPE_INCOMPLETE"),
    ],
)
def test_rejected_file_is_cleared(peer, upstream, monkeypatch, case, expected):
    account = peer.account
    if case == "default_disappears":
        cmd("grant.publish", account["g"], 1, **account["policy"], default_write_kb_id="a")
        peer = Peer(peer.client, account)
    pdf = _pdf()
    ref = stage(account["k"], "probe.pdf", pdf, "qa")["attachment_ref"]
    unrelated = stage(account["k"], "unrelated.pdf", pdf, "qa")["attachment_ref"]
    if case == "default_disappears":
        original = upstream.handle

        def no_own_bases(request):
            if request.url.path == "/api/v1/knowledge-bases":
                return httpx.Response(200, json={"success": True, "data": []})
            return original(request)

        monkeypatch.setattr(upstream, "handle", no_own_bases)
        args = {}
    elif case == "shared_timeout":
        upstream.fail_shared = True
        args = {"knowledge_base_id": "a"}
    else:
        args = {"knowledge_base_id": "s"}

    def forbid_consume(*args, **kwargs):
        pytest.fail("a rejected target must not read the file")

    monkeypatch.setattr(write, "consume", forbid_consume)
    out = peer.call("upload_document", attachment_ref=ref, **args)
    assert out["code"] == expected
    assert upstream.posts == 0
    assert _state(unrelated)["cleared"] is False
    assert _state(ref)["cleared"] is True


def test_cancel_before_consume_clears(peer, upstream, monkeypatch):
    import threading

    from wkg.domain.common import Error
    from wkg.infrastructure.identity import resolve
    from wkg.weknora.knowledge import Native

    pdf = _pdf()
    ref = stage(peer.account["k"], "probe.pdf", pdf, "qa")["attachment_ref"]
    monkeypatch.setattr(write, "consume", lambda *a, **k: pytest.fail("consumed"))
    with db() as c:
        principal = resolve(c, kid=peer.account["k"])
    principal["cancel"] = threading.Event()
    principal["cancel"].set()
    api = Native(principal)
    try:
        with pytest.raises(Error, match="CANCELLED"):
            knowledge.write(
                api,
                principal,
                "upload_document",
                {"attachment_ref": ref, "knowledge_base_id": "a"},
                None,
            )
    finally:
        api.close()
    assert _state(ref)["cleared"] is True
    assert upstream.posts == 0


def test_housekeeping_retries_within_sixty_seconds(monkeypatch):
    seen = []

    async def stop_after_delay(delay):
        seen.append(delay)
        raise __import__("asyncio").CancelledError

    monkeypatch.setattr("wkg.server.maintain", lambda: None)
    monkeypatch.setattr("wkg.server.asyncio.sleep", stop_after_delay)
    with pytest.raises(__import__("asyncio").CancelledError):
        __import__("asyncio").run(housekeeping())
    assert seen == [30]


class _Sim(httpx.BaseTransport):
    def __init__(self, fail=None):
        self.fail = fail

    def handle_request(self, request):
        if self.fail == "login" and request.url.path.endswith("/auth/login"):
            return httpx.Response(401, json={"success": False})
        if request.url.path.endswith("/auth/login"):
            return httpx.Response(200, json={"success": True, "token": "jwt-sim"})
        if request.url.path.endswith("/auth/me"):
            if request.headers.get("authorization"):
                admin = self.fail != "role"
                return httpx.Response(
                    200,
                    json={
                        "success": True,
                        "data": {
                            "user": {
                                "id": "admin-1",
                                "is_system_admin": admin,
                                "can_access_all_tenants": True,
                            }
                        },
                    },
                )
            tenant = "9" if self.fail == "tenant" else request.headers.get("x-tenant-id") or "1"
            return httpx.Response(
                200, json={"success": True, "data": {"tenant": {"id": tenant}}}
            )
        if request.url.path.endswith("/system/admin/users"):
            return httpx.Response(
                200,
                json={
                    "users": [
                        {
                            "id": "u1",
                            "email": "staff@example.com",
                            "is_active": True,
                            "tenant_id": 1,
                        }
                    ],
                    "offset": 0,
                    "limit": 50,
                    "has_more": False,
                },
            )
        if request.url.path.endswith("/tenants/current"):
            tenant = request.headers.get("x-tenant-id") or "1"
            return httpx.Response(200, json={"success": True, "data": {"id": int(tenant)}})
        if "/members" in request.url.path:
            return httpx.Response(
                200,
                json={
                    "success": True,
                    "data": {
                        "members": [
                            {"user_id": "u1", "status": "active", "role": "owner"},
                            {"user_id": "admin-1", "status": "active", "role": "owner"},
                        ],
                        "total": 2,
                    },
                },
            )
        if request.url.path.endswith("/api-keys"):
            return httpx.Response(200, json={"success": True, "data": []})
        if request.url.path.endswith("/knowledge-bases"):
            return httpx.Response(200, json={"success": True, "data": []})
        return httpx.Response(404)


def test_h1_blocks_without_approval(tmp_path):
    env = _write_env(tmp_path / "ops.env")
    body, code = check_instance(env, "proof1", "run-1", approval_file=None, simulate=True)
    assert code == 3 and body["code"] == "WAIT_MANUAL_CONFIG"


def test_simulated_identity_and_failures(tmp_path):
    env = _write_env(tmp_path / "ops.env")
    approval = tmp_path / "approval.json"
    approval.write_text(
        '{"run_id":"run-1","approved":true,"actions":["read"],'
        '"base_url":"https://kb.example","expires_at":"2099-01-01T00:00:00Z",'
        '"environment_ref":"test","candidate_ref":"c1","space_ref":"1",'
        '"proof_ref":"proof1","space_key_proved":true}',
        encoding="utf-8",
    )
    body, code = check_instance(
        env, "proof1", "run-1", approval, transport=_Sim(), simulate=True, email="staff@example.com"
    )
    assert code == 0 and body["status"] == "PASS"
    body, code = check_instance(
        env, "proof1", "run-1", approval, transport=_Sim("login"), simulate=True, email="staff@example.com"
    )
    assert code == 1 and body["code"] == "ADMIN_AUTH_FAILED"
    body, code = check_instance(
        env, "proof1", "run-1", approval, transport=_Sim("role"), simulate=True, email="staff@example.com"
    )
    assert code == 1 and body["code"] == "ADMIN_ROLE_INVALID"
    body, code = check_instance(
        env, "proof1", "run-1", approval, transport=_Sim("tenant"), simulate=True, email="staff@example.com"
    )
    assert code == 1 and body["code"] == "PLATFORM_CHECK_FAILED"
    bare = tmp_path / "bare.json"
    bare.write_text(
        '{"run_id":"run-1","approved":true,"actions":["read"],'
        '"base_url":"https://kb.example","expires_at":"2099-01-01T00:00:00Z",'
        '"environment_ref":"test","candidate_ref":"c1"}',
        encoding="utf-8",
    )
    body, code = check_instance(env, None, "run-1", bare, transport=_Sim(), simulate=True)
    assert code == 3 and body["code"] == "WAIT_USER_EMAIL"
    body, code = check_instance(
        env,
        None,
        "run-1",
        bare,
        transport=_Sim(),
        simulate=True,
        email="staff@example.com",
    )
    assert code == 0 and body["code"] == "ADMIN_PLATFORM_OK"


def test_space_ensure_reuse_and_wait(tmp_path):
    from wkg.infrastructure.provision import ensure_space_key

    store = tmp_path / "store.json"
    mapping = {"tenant_id": "1", "user_id": "u1", "owner": True}
    body, code = ensure_space_key(mapping, store, {"actions": ["read"]}, simulate=True)
    assert code == 3 and body["code"] == "WAIT_PROVISION_APPROVAL"
    body, code = ensure_space_key(
        mapping, store, {"actions": ["provision"], "simulate_issue": {"key_id": "k1"}}, simulate=True
    )
    assert code == 0 and body["code"] == "KEY_ISSUED"
    body, code = ensure_space_key(mapping, store, {"actions": ["provision"]}, simulate=True)
    assert code == 0 and body["code"] == "KEY_REUSED"
    body, code = ensure_space_key({}, store, {"actions": ["provision"]}, simulate=True)
    assert code == 3 and body["code"] == "WAIT_USER_EMAIL"


def test_resource_handoff_simulate_and_wait(tmp_path):
    from wkg.weknora.tenants import handoff_mapping

    env = _write_env(tmp_path / "ops.env")
    mapping = tmp_path / "mapping.json"
    body, code, saved = handoff_mapping(
        env, mapping, {"actions": ["read"]}, "u1", "space-a", simulate=True
    )
    assert code == 3 and body["code"] == "WAIT_RESOURCE_APPROVAL" and saved is None
    body, code, saved = handoff_mapping(
        env,
        mapping,
        {"actions": ["resource"], "simulate_tenant_id": "7"},
        "u1",
        "space-a",
        simulate=True,
    )
    assert code == 0 and body["code"] == "MAPPING_SAVED"
    assert saved["user_id"] == "u1" and saved["tenant_id"] == "7" and saved["granted"] is True
    body, code, saved = handoff_mapping(
        env, mapping, {"actions": ["resource"]}, "u1", "space-a", simulate=True
    )
    assert code == 0 and body["code"] == "MAPPING_REUSED"


def test_a_rel_007_dbname_guard(monkeypatch):
    from scripts.testdb import TestDbUnsafe, isolated_dsn

    monkeypatch.delenv("WKG_TEST_DATABASE_URL", raising=False)
    monkeypatch.setenv("DATABASE_URL", "postgresql://runtime/wkg_runtime")
    with pytest.raises(TestDbUnsafe, match="TEST_DB_REQUIRED"):
        isolated_dsn()
    monkeypatch.setenv("WKG_TEST_DATABASE_URL", "postgresql://tester@localhost/wk_gateway")
    monkeypatch.setenv("WKG_TEST_DBNAME", "not_the_test_db")
    monkeypatch.setenv("WKG_TEST_ROLE", "tester")
    monkeypatch.setenv("WKG_TEST_CLUSTER", "localhost")
    monkeypatch.setenv("WKG_TEST_DISPOSABLE", "1")
    monkeypatch.setenv("WKG_RUNTIME_DBNAME", "wkg_runtime")
    with pytest.raises(TestDbUnsafe, match="TEST_DB_UNSAFE"):
        isolated_dsn()


def test_verify_install_reads_only_explicit_dsn():
    text = Path("scripts/verify_install.py").read_text(encoding="utf-8")
    assert 'ROOT / ".env"' not in text
    assert "WEKNORA_ADMIN" not in text


def test_gate_checks_frozen_snapshots():
    from scripts.gate import check_snapshots

    check_snapshots()
