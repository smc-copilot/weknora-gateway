"""Resolve a registered email to a personal space and manage the gateway key."""

import json
import os
from pathlib import Path

import httpx

from .instance import load_approval, summary
from .mapping import load_mapping
from .opsenv import parse_env_file

PAGE = 50
MEMBER_PAGE = 100


class WorkspaceError(Exception):
    def __init__(self, code, status="BLOCKED", http=3, **fields):
        self.code = code
        self.status = status
        self.http = http
        self.fields = fields
        super().__init__(code)


def parse_email_input(raw):
    if isinstance(raw, (bytes, bytearray)):
        raw = raw.decode("utf-8")
    data = json.loads(raw) if isinstance(raw, str) else raw
    if not isinstance(data, dict):
        raise ValueError("INPUT_INVALID")
    if set(data) - {"email"}:
        raise ValueError("INPUT_INVALID")
    email = data.get("email")
    if not isinstance(email, str) or not email.strip() or "," in email or " " in email.strip():
        raise ValueError("WAIT_USER_EMAIL")
    return email.strip()


def _client(parsed, transport):
    return httpx.Client(
        base_url=parsed["normalized_base_url"] + "/",
        timeout=8,
        follow_redirects=False,
        transport=transport,
        trust_env=False,
    )


def _approval_or_wait(approval_file, run_id, simulate):
    approval = load_approval(approval_file or os.environ.get("WKG_APPROVAL_FILE"), run_id)
    if not approval:
        raise WorkspaceError("WAIT_MANUAL_CONFIG")
    if not approval.get("candidate_ref") or not approval.get("environment_ref"):
        raise WorkspaceError("SCOPE_NOT_APPROVED")
    if not simulate and not approval.get("live_read"):
        raise WorkspaceError("WAIT_MANUAL_CONFIG")
    return approval


def _admin_session(client, parsed):
    login = client.post(
        "auth/login",
        json={
            "email": parsed["WEKNORA_ADMIN_USERNAME"],
            "password": parsed["WEKNORA_ADMIN_PASSWORD"],
        },
    )
    if login.status_code != 200 or login.json().get("success") is not True:
        raise WorkspaceError("ADMIN_AUTH_FAILED", status="FAIL", http=1)
    token = login.json().get("token")
    if not token:
        raise WorkspaceError("ADMIN_AUTH_FAILED", status="FAIL", http=1)
    me = client.get("auth/me", headers={"Authorization": "Bearer " + token})
    user = (me.json().get("data") or {}).get("user") or {}
    if me.status_code != 200 or user.get("is_system_admin") is not True:
        raise WorkspaceError("ADMIN_ROLE_INVALID", status="FAIL", http=1)
    admin_id = str(user.get("id") or "")
    if not admin_id:
        raise WorkspaceError("UPSTREAM_CONTRACT_MISMATCH", status="FAIL", http=1)
    return token, admin_id, user.get("can_access_all_tenants") is True


def _positive_id(value):
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return value if value > 0 else 0 if value == 0 else None
    text = str(value)
    if text.isdigit():
        number = int(text)
        return number if number > 0 else 0 if number == 0 else None
    return None


def _list_users(client, token, email):
    headers = {"Authorization": "Bearer " + token}
    offset = 0
    collected = []
    seen = {}
    while True:
        response = client.get(
            "system/admin/users",
            params={"q": email, "offset": offset, "limit": PAGE},
            headers=headers,
        )
        if response.status_code != 200:
            raise WorkspaceError("UPSTREAM_CONTRACT_MISMATCH", status="FAIL", http=1)
        body = response.json()
        users = body.get("users")
        if not isinstance(users, list) or body.get("offset") != offset:
            raise WorkspaceError("UPSTREAM_CONTRACT_MISMATCH", status="FAIL", http=1)
        if not users and body.get("has_more") is True:
            raise WorkspaceError("UPSTREAM_CONTRACT_MISMATCH", status="FAIL", http=1)
        for row in users:
            if not isinstance(row, dict) or not row.get("id"):
                raise WorkspaceError("UPSTREAM_CONTRACT_MISMATCH", status="FAIL", http=1)
            uid = str(row["id"])
            previous = seen.get(uid)
            snapshot = (row.get("email"), row.get("is_active"), row.get("tenant_id"))
            if previous and previous != snapshot:
                raise WorkspaceError("USER_AMBIGUOUS")
            if not previous:
                seen[uid] = snapshot
                collected.append(row)
        if body.get("has_more") is False:
            break
        if body.get("has_more") is not True:
            raise WorkspaceError("UPSTREAM_CONTRACT_MISMATCH", status="FAIL", http=1)
        nxt = offset + int(body.get("limit") or PAGE)
        if nxt <= offset:
            raise WorkspaceError("UPSTREAM_CONTRACT_MISMATCH", status="FAIL", http=1)
        offset = nxt
    return collected


def _match_user(rows, email):
    exact = [row for row in rows if row.get("email") == email]
    if not exact:
        if any(str(row.get("email") or "").lower() == email.lower() for row in rows):
            raise WorkspaceError("EMAIL_CASE_MISMATCH")
        raise WorkspaceError("USER_NOT_FOUND")
    ids = {str(row["id"]) for row in exact}
    if len(ids) != 1:
        raise WorkspaceError("USER_AMBIGUOUS")
    user = exact[0]
    if user.get("is_active") is not True:
        raise WorkspaceError("USER_DISABLED")
    tenant = _positive_id(user.get("tenant_id"))
    if tenant is None:
        raise WorkspaceError("UPSTREAM_CONTRACT_MISMATCH", status="FAIL", http=1)
    if tenant == 0:
        raise WorkspaceError("USER_HOME_SPACE_MISSING")
    return str(user["id"]), str(tenant)


def _members(client, token, tenant_id):
    headers = {"Authorization": "Bearer " + token, "X-Tenant-ID": tenant_id}
    page = 1
    collected = []
    total = None
    while True:
        response = client.get(
            f"tenants/{tenant_id}/members",
            params={"page": page, "page_size": MEMBER_PAGE},
            headers=headers,
        )
        if response.status_code in (401, 403):
            raise WorkspaceError("ADMIN_TARGET_DENIED", status="FAIL", http=1)
        if response.status_code != 200 or response.json().get("success") is not True:
            raise WorkspaceError("UPSTREAM_CONTRACT_MISMATCH", status="FAIL", http=1)
        data = response.json().get("data") or {}
        members = data.get("members")
        if not isinstance(members, list):
            raise WorkspaceError("UPSTREAM_CONTRACT_MISMATCH", status="FAIL", http=1)
        if total is None:
            total = data.get("total")
            if not isinstance(total, int) or total < 0:
                raise WorkspaceError("UPSTREAM_CONTRACT_MISMATCH", status="FAIL", http=1)
        collected.extend(members)
        if len(collected) >= total:
            break
        if not members:
            raise WorkspaceError("UPSTREAM_CONTRACT_MISMATCH", status="FAIL", http=1)
        page += 1
    return collected


def _verify_space(client, token, tenant_id, user_id, admin_id):
    headers = {"Authorization": "Bearer " + token, "X-Tenant-ID": tenant_id}
    current = client.get("tenants/current", headers=headers)
    if current.status_code in (401, 403):
        raise WorkspaceError("ADMIN_TARGET_DENIED", status="FAIL", http=1)
    data = current.json().get("data") or {}
    if current.status_code != 200 or current.json().get("success") is not True:
        raise WorkspaceError("UPSTREAM_CONTRACT_MISMATCH", status="FAIL", http=1)
    if str(data.get("id")) != tenant_id:
        raise WorkspaceError("ADMIN_TARGET_DENIED", status="FAIL", http=1)
    members = _members(client, token, tenant_id)
    employee = None
    admin = None
    for row in members:
        uid = str(row.get("user_id") or "")
        if uid == user_id:
            employee = row
        elif uid == admin_id:
            admin = row
        elif row.get("status") == "active":
            raise WorkspaceError("PERSONAL_SPACE_CONFLICT")
    if not employee or employee.get("status") != "active" or employee.get("role") != "owner":
        raise WorkspaceError("PERSONAL_SPACE_CONFLICT")
    admin_owner = bool(admin and admin.get("status") == "active" and admin.get("role") == "owner")
    return admin_owner


def _platform_check(parsed, tenant_id, transport):
    client = _client(parsed, transport)
    try:
        response = client.get(
            "auth/me",
            headers={"X-API-Key": parsed["WEKNORA_PLATFORM_API_KEY"], "X-Tenant-ID": tenant_id},
        )
        tenant = ((response.json().get("data") or {}).get("tenant") or {}).get("id")
        if response.status_code != 200 or str(tenant) != tenant_id:
            raise WorkspaceError("PLATFORM_CHECK_FAILED", status="FAIL", http=1)
    finally:
        client.close()


def _list_keys(client, token, tenant_id):
    response = client.get(
        f"tenants/{tenant_id}/api-keys",
        headers={"Authorization": "Bearer " + token, "X-Tenant-ID": tenant_id},
    )
    if response.status_code in (401, 403):
        raise WorkspaceError("ADMIN_KEY_DENIED", status="FAIL", http=1)
    if response.status_code != 200 or response.json().get("success") is not True:
        raise WorkspaceError("UPSTREAM_CONTRACT_MISMATCH", status="FAIL", http=1)
    rows = response.json().get("data")
    if not isinstance(rows, list):
        raise WorkspaceError("UPSTREAM_CONTRACT_MISMATCH", status="FAIL", http=1)
    cleaned = []
    for row in rows:
        if isinstance(row, dict) and row.get("id"):
            cleaned.append(
                dict(id=str(row["id"]), name=row.get("name"), scope_type=row.get("scope_type"))
            )
    return cleaned


def _load_registry(path):
    if not path or not Path(path).is_file():
        return {}
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _write_private(path, payload):
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(target.suffix + ".tmp")
    tmp.write_text(json.dumps(payload), encoding="utf-8")
    if os.name == "posix":
        tmp.chmod(0o600)
    tmp.replace(target)
    if os.name == "posix":
        target.chmod(0o600)


def _managed_entry(registry, tenant_id, user_id):
    for ref, item in registry.items():
        if (
            str(item.get("space_ref")) == tenant_id
            and item.get("user_id") == user_id
            and item.get("purpose") == "gateway"
            and item.get("api_key")
        ):
            return ref, item
    return None, None


def _pending_path(registry_file):
    return Path(str(registry_file) + ".pending")


def _result(approval, run_id, code, http, status, **fields):
    body = summary(
        run_id=run_id,
        environment_ref=(approval or {}).get("environment_ref"),
        candidate_ref=(approval or {}).get("candidate_ref"),
        stage=fields.pop("stage", "RESOLVING_USER"),
        status=status,
        code=code,
    )
    body.update(
        dict(
            user_id=fields.get("user_id"),
            tenant_id=fields.get("tenant_id"),
            space_verified=fields.get("space_verified", False),
            key_status=fields.get("key_status", code),
            key_id=fields.get("key_id"),
            connection_ref=fields.get("connection_ref"),
            knowledge_write_authorized=False,
        )
    )
    return body, http


def resolve_workspace(
    env_file,
    payload,
    run_id,
    approval_file=None,
    transport=None,
    simulate=False,
    mapping_file=None,
    registry_file=None,
):
    approval = None
    try:
        approval = _approval_or_wait(approval_file, run_id, simulate)
        try:
            email = parse_email_input(payload if payload else {})
        except (ValueError, json.JSONDecodeError):
            raise WorkspaceError("WAIT_USER_EMAIL") from None
        parsed = parse_env_file(env_file)
        client = _client(parsed, transport)
        try:
            token, admin_id, cross_tenant = _admin_session(client, parsed)
            user_id, tenant_id = _match_user(_list_users(client, token, email), email)
            mapped = load_mapping(mapping_file) if mapping_file else None
            if mapped and (mapped["user_id"] != user_id or mapped["tenant_id"] != tenant_id):
                raise WorkspaceError("BINDING_CONFLICT", user_id=user_id, tenant_id=tenant_id)
            admin_owner = _verify_space(client, token, tenant_id, user_id, admin_id)
            keys = _list_keys(client, token, tenant_id)
        finally:
            client.close()
        _platform_check(parsed, tenant_id, transport)
        registry = _load_registry(registry_file)
        ref, item = _managed_entry(registry, tenant_id, user_id)
        issuer_ok = admin_owner or cross_tenant
        if item:
            key_status = "KEY_REUSED"
            key_id = item.get("key_id")
        elif keys:
            key_status = "KEY_RECONCILIATION_REQUIRED"
            key_id = None
        elif not issuer_ok:
            key_status = "WAIT_OWNER"
            key_id = None
        else:
            key_status = "WAIT_PROVISION_APPROVAL"
            key_id = None
        return _result(
            approval,
            run_id,
            "WORKSPACE_RESOLVED" if key_status != "KEY_RECONCILIATION_REQUIRED" else key_status,
            0 if key_status != "KEY_RECONCILIATION_REQUIRED" else 3,
            "PASS" if key_status != "KEY_RECONCILIATION_REQUIRED" else "BLOCKED",
            user_id=user_id,
            tenant_id=tenant_id,
            space_verified=True,
            key_status=key_status,
            key_id=key_id,
            connection_ref=ref,
            stage="VERIFY_IDENTITY",
        )
    except WorkspaceError as exc:
        return _result(
            approval,
            run_id,
            exc.code,
            exc.http,
            exc.status,
            **exc.fields,
        )


def ensure_workspace_key(
    env_file,
    payload,
    run_id,
    approval_file=None,
    transport=None,
    simulate=False,
    mapping_file=None,
    registry_file=None,
):
    body, code = resolve_workspace(
        env_file,
        payload,
        run_id,
        approval_file,
        transport=transport,
        simulate=simulate,
        mapping_file=mapping_file,
        registry_file=registry_file,
    )
    if code not in (0, 3) or not body.get("space_verified"):
        return body, code
    approval = load_approval(approval_file or os.environ.get("WKG_APPROVAL_FILE"), run_id) or {}
    tenant_id = body["tenant_id"]
    user_id = body["user_id"]
    pending = _pending_path(registry_file)
    if pending.is_file():
        body["code"] = "PROVISION_UNKNOWN"
        body["status"] = "FAIL"
        body["key_status"] = "PROVISION_UNKNOWN"
        return body, 1
    registry = _load_registry(registry_file)
    ref, item = _managed_entry(registry, tenant_id, user_id)
    if item:
        body.update(code="KEY_REUSED", status="PASS", key_status="KEY_REUSED", key_id=item.get("key_id"), connection_ref=ref)
        return body, 0
    if body.get("key_status") == "KEY_RECONCILIATION_REQUIRED":
        body["code"] = "KEY_RECONCILIATION_REQUIRED"
        return body, 3
    if body.get("key_status") == "WAIT_OWNER":
        body["code"] = "WAIT_OWNER"
        return body, 3
    actions = approval.get("actions") or []
    if "provision" not in actions:
        body["code"] = "WAIT_PROVISION_APPROVAL"
        body["status"] = "BLOCKED"
        body["key_status"] = "WAIT_PROVISION_APPROVAL"
        return body, 3
    parsed = parse_env_file(env_file)
    client = _client(parsed, transport)
    try:
        token, _admin_id, _cross = _admin_session(client, parsed)
        try:
            created = client.post(
                f"tenants/{tenant_id}/api-keys",
                headers={"Authorization": "Bearer " + token, "X-Tenant-ID": tenant_id},
                json={
                    "name": "gateway",
                    "full_access": False,
                    "capabilities": ["retrieve"],
                    "knowledge_base_ids": [],
                },
            )
        except httpx.HTTPError:
            _write_private(pending, {"tenant_id": tenant_id, "user_id": user_id})
            body.update(code="PROVISION_UNKNOWN", status="FAIL", key_status="PROVISION_UNKNOWN")
            return body, 1
        data = created.json().get("data") or {}
        token_value = data.get("token")
        if (
            created.status_code != 201
            or created.json().get("success") is not True
            or data.get("scope_type") != "tenant"
            or not data.get("id")
            or not token_value
        ):
            if created.status_code in (401, 403):
                body.update(code="ADMIN_KEY_DENIED", status="FAIL", key_status="ADMIN_KEY_DENIED")
                return body, 1
            _write_private(pending, {"tenant_id": tenant_id, "user_id": user_id})
            body.update(code="PROVISION_UNKNOWN", status="FAIL", key_status="PROVISION_UNKNOWN")
            return body, 1
        proof_ref = f"proof-{tenant_id}"
        registry[proof_ref] = dict(
            instance_id="primary",
            space_ref=tenant_id,
            identity_mode="tenant",
            base_url=parsed["normalized_base_url"],
            api_key=token_value,
            secret_version=1,
            verified_write_ids=[],
            url_hosts=[],
            fetch_policy_verified=False,
            purpose="gateway",
            user_id=user_id,
            key_id=str(data["id"]),
        )
        _write_private(registry_file, registry)
        probe = httpx.Client(
            base_url=parsed["normalized_base_url"] + "/",
            timeout=8,
            follow_redirects=False,
            transport=transport,
            trust_env=False,
        )
        try:
            listed = probe.get("knowledge-bases", headers={"X-API-Key": token_value})
            if listed.status_code != 200:
                body.update(
                    code="WAIT_SECRET_BINDING",
                    status="FAIL",
                    key_status="KEY_STORED",
                    key_id=str(data["id"]),
                    connection_ref=proof_ref,
                )
                return body, 1
        finally:
            probe.close()
        body.update(
            code="KEY_STORED",
            status="PASS",
            key_status="KEY_STORED",
            key_id=str(data["id"]),
            connection_ref=proof_ref,
            stage="SPACE_INIT",
        )
        return body, 0
    finally:
        client.close()
