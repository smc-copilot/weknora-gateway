"""Resolve a registered email to a personal space and manage the gateway key."""

import json
import os
import time
from pathlib import Path

import httpx

from .admin import apply
from .core import Error, db, mac, one, uid
from .instance import load_approval, summary
from .mapping import load_mapping
from .opsenv import parse_env_file

PAGE = 50
MEMBER_PAGE = 100
PURPOSE = "gateway"
INSTANCE = "primary"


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
    if isinstance(raw, str):
        def no_dupes(pairs):
            keys = [key for key, _ in pairs]
            if len(keys) != len(set(keys)):
                raise ValueError("INPUT_INVALID")
            return dict(pairs)

        data = json.loads(raw, object_pairs_hook=no_dupes)
    else:
        data = raw
    if not isinstance(data, dict):
        raise ValueError("INPUT_INVALID")
    if set(data) - {"email"}:
        raise ValueError("INPUT_INVALID")
    email = data.get("email")
    if not isinstance(email, str) or not email.strip() or "," in email or " " in email.strip():
        raise ValueError("WAIT_USER_EMAIL")
    if any(ord(ch) < 32 for ch in email):
        raise ValueError("INPUT_INVALID")
    return email.strip()


def _client(parsed, transport, simulate=False):
    if simulate and transport is None:
        raise WorkspaceError("SIMULATION_TRANSPORT_REQUIRED")
    if not simulate and transport is None and os.environ.get("WKG_BLOCK_DEFAULT_TRANSPORT") == "1":
        raise WorkspaceError("SIMULATION_TRANSPORT_REQUIRED")
    return httpx.Client(
        base_url=parsed["normalized_base_url"] + "/",
        timeout=8,
        follow_redirects=False,
        transport=transport,
        trust_env=False,
    )


class _FileLock:
    def __init__(self, path):
        self.path = Path(path)
        self.fd = None

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.fd = os.open(self.path, os.O_CREAT | os.O_RDWR)
        if os.fstat(self.fd).st_size == 0:
            os.write(self.fd, b"0")
        os.lseek(self.fd, 0, os.SEEK_SET)
        if os.name == "nt":
            import msvcrt

            msvcrt.locking(self.fd, msvcrt.LK_LOCK, 1)
        else:
            import fcntl

            fcntl.flock(self.fd, fcntl.LOCK_EX)
        return self

    def __exit__(self, exc_type, exc, tb):
        if self.fd is None:
            return
        if os.name == "nt":
            import msvcrt

            try:
                msvcrt.locking(self.fd, msvcrt.LK_UNLCK, 1)
            except OSError:
                pass
        else:
            import fcntl

            fcntl.flock(self.fd, fcntl.LOCK_UN)
        os.close(self.fd)
        self.fd = None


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
            row_id = str(row["id"])
            previous = seen.get(row_id)
            snapshot = (row.get("email"), row.get("is_active"), row.get("tenant_id"))
            if previous and previous != snapshot:
                raise WorkspaceError("USER_AMBIGUOUS")
            if previous:
                raise WorkspaceError("UPSTREAM_CONTRACT_MISMATCH", status="FAIL", http=1)
            seen[row_id] = snapshot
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
    seen = set()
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
        current_total = data.get("total")
        if not isinstance(current_total, int) or current_total < 0:
            raise WorkspaceError("UPSTREAM_CONTRACT_MISMATCH", status="FAIL", http=1)
        if total is None:
            total = current_total
        elif current_total != total:
            raise WorkspaceError("UPSTREAM_CONTRACT_MISMATCH", status="FAIL", http=1)
        if not members and len(collected) < total:
            raise WorkspaceError("UPSTREAM_CONTRACT_MISMATCH", status="FAIL", http=1)
        for row in members:
            member_id = str(row.get("user_id") or "")
            if not member_id or member_id in seen:
                raise WorkspaceError("UPSTREAM_CONTRACT_MISMATCH", status="FAIL", http=1)
            seen.add(member_id)
            collected.append(row)
        if len(collected) >= total:
            break
        page += 1
        if page > 1000:
            raise WorkspaceError("UPSTREAM_CONTRACT_MISMATCH", status="FAIL", http=1)
    if len(collected) != total:
        raise WorkspaceError("UPSTREAM_CONTRACT_MISMATCH", status="FAIL", http=1)
    return collected


def _verify_space(client, token, tenant_id, user_id, admin_id, cross_tenant):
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
    for row in members:
        member_id = str(row.get("user_id") or "")
        if member_id == user_id:
            employee = row
        elif member_id == admin_id and cross_tenant:
            continue
        elif row.get("status") == "active":
            raise WorkspaceError("PERSONAL_SPACE_CONFLICT")
    if not employee or employee.get("status") != "active" or employee.get("role") != "owner":
        raise WorkspaceError("PERSONAL_SPACE_CONFLICT")
    return True


def _platform_check(parsed, tenant_id, transport, simulate=False):
    client = _client(parsed, transport, simulate=simulate)
    try:
        response = client.get(
            "auth/me",
            headers={"X-API-Key": parsed["WEKNORA_PLATFORM_API_KEY"], "X-Tenant-ID": tenant_id},
        )
        payload = response.json() if response.content else {}
        tenant = ((payload.get("data") or {}).get("tenant") or {}).get("id")
        if (
            response.status_code != 200
            or payload.get("success") is not True
            or str(tenant) != tenant_id
        ):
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
                dict(
                    id=str(row["id"]),
                    name=row.get("name"),
                    scope_type=row.get("scope_type"),
                    capabilities=row.get("capabilities"),
                    knowledge_base_ids=row.get("knowledge_base_ids"),
                    full_access=row.get("full_access"),
                    expires_at=row.get("expires_at") or row.get("expired_at"),
                    revoked=row.get("revoked") is True or row.get("status") in ("revoked", "disabled"),
                )
            )
    return cleaned


def _identity_mode(client, token, tenant_id):
    response = client.get(
        f"tenants/{tenant_id}/api-principal-config",
        headers={"Authorization": "Bearer " + token, "X-Tenant-ID": tenant_id},
    )
    if response.status_code == 404:
        raise WorkspaceError("IDENTITY_MODE_UNKNOWN", status="BLOCKED", http=3)
    if response.status_code != 200 or response.json().get("success") is not True:
        raise WorkspaceError("IDENTITY_MODE_UNKNOWN", status="BLOCKED", http=3)
    data = response.json().get("data") or {}
    mode = data.get("identity_mode") or data.get("mode") or data.get("auth_mode")
    mapping = {
        "tenant": "tenant",
        "direct": "direct",
        "direct_header": "direct",
        "signed": "signed",
        "signed_token": "signed",
    }
    resolved = mapping.get(str(mode or ""))
    if not resolved:
        raise WorkspaceError("IDENTITY_MODE_UNKNOWN", status="BLOCKED", http=3)
    if resolved != "tenant":
        raise WorkspaceError("IDENTITY_MODE_UNSUPPORTED", status="BLOCKED", http=3)
    return resolved


def _issue_scope(approval):
    scope = approval.get("issue_scope")
    if not isinstance(scope, dict) or not scope.get("mode"):
        raise WorkspaceError("ISSUE_SCOPE_MISSING")
    mode = scope.get("mode")
    if mode == "deny":
        raise WorkspaceError("ISSUE_SCOPE_DENIED")
    if mode == "selected":
        ids = scope.get("kb_ids")
        if not isinstance(ids, list) or not ids:
            raise WorkspaceError("ISSUE_SCOPE_EMPTY")
        return [str(item) for item in ids]
    if mode == "all":
        return []
    raise WorkspaceError("ISSUE_SCOPE_MISSING")


def _capabilities(approval):
    caps = ["retrieve"]
    if approval.get("allow_ingest") is True:
        caps.append("ingest")
    return caps


def _load_registry(path):
    if not path or not Path(path).is_file():
        return {}
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _write_private(path, payload):
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name(target.name + "." + uid() + ".tmp")
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY
    fd = os.open(tmp, flags, 0o600)
    try:
        os.write(fd, json.dumps(payload).encode("utf-8"))
        os.fsync(fd)
    finally:
        os.close(fd)
    tmp.replace(target)
    if os.name == "posix":
        target.chmod(0o600)


def _managed_entry(registry, tenant_id, user_id, include_candidate=False):
    found = []
    candidates = []
    for ref, item in registry.items():
        if not isinstance(item, dict):
            continue
        if (
            str(item.get("space_ref")) == tenant_id
            and item.get("user_id") == user_id
            and item.get("purpose") == PURPOSE
            and item.get("api_key")
        ):
            if item.get("candidate"):
                candidates.append((ref, item))
            else:
                found.append((ref, item))
    if len(found) > 1:
        return None, None
    if found:
        return found[0]
    if include_candidate and len(candidates) == 1:
        return candidates[0]
    return None, None


def _merge_registry(path, updates, deletes=()):
    with _FileLock(str(path) + ".lock"):
        current = _load_registry(path)
        for key in deletes:
            current.pop(key, None)
        current.update(updates)
        _write_private(path, current)
        return current


def _op_sidecar(registry_file, tenant_id, user_id):
    return Path(str(registry_file) + f".{tenant_id}.{user_id}.op")


def _db_available():
    return bool(os.environ.get("WKG_DATABASE_URL") or os.environ.get("WKG_DATABASE_URL_FILE"))


def _file_ops_allowed(simulate):
    return bool(simulate) and not _db_available()


def _load_op(registry_file, tenant_id, user_id, simulate=False):
    if _db_available():
        with db() as c:
            return one(
                c,
                """SELECT * FROM workspace_ops
                   WHERE instance_id=%s AND user_id=%s AND space_ref=%s AND purpose=%s""",
                INSTANCE,
                user_id,
                tenant_id,
                PURPOSE,
            )
    if not _file_ops_allowed(simulate):
        raise WorkspaceError("DATABASE_REQUIRED", status="FAIL", http=1)
    path = _op_sidecar(registry_file, tenant_id, user_id)
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    return None


def _save_op(registry_file, tenant_id, user_id, record, simulate=False):
    record = dict(record)
    record.update(
        instance_id=INSTANCE,
        user_id=user_id,
        space_ref=tenant_id,
        purpose=PURPOSE,
    )
    if _db_available():
        with db() as c:
            from .core import lock

            lock(c, f"workspace:{INSTANCE}:{user_id}:{tenant_id}:{PURPOSE}")
            current = one(
                c,
                """SELECT * FROM workspace_ops
                   WHERE instance_id=%s AND user_id=%s AND space_ref=%s AND purpose=%s
                   FOR UPDATE""",
                INSTANCE,
                user_id,
                tenant_id,
                PURPOSE,
            )
            if not current:
                c.execute(
                    """INSERT INTO workspace_ops(
                           operation_id,instance_id,user_id,space_ref,purpose,stage,key_id,candidate_ref,connection_id,remote_ref,version
                       ) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,1)""",
                    (
                        record["operation_id"],
                        INSTANCE,
                        user_id,
                        tenant_id,
                        PURPOSE,
                        record.get("stage"),
                        record.get("key_id"),
                        record.get("candidate_ref"),
                        record.get("connection_id"),
                        record.get("remote_ref"),
                    ),
                )
                return
            if current["operation_id"] != record["operation_id"] and current["stage"] in (
                "ISSUING",
                "PROVISION_UNKNOWN",
            ):
                raise WorkspaceError("PROVISION_UNKNOWN", status="FAIL", http=1)
            if current["operation_id"] != record["operation_id"] and record.get("stage") == "ISSUING":
                raise WorkspaceError("PROVISION_UNKNOWN", status="FAIL", http=1)
            updated = c.execute(
                """UPDATE workspace_ops SET
                       operation_id=%s, stage=%s, key_id=%s, candidate_ref=%s, connection_id=%s, remote_ref=%s,
                       version=version+1, updated=now()
                   WHERE operation_id=%s AND version=%s""",
                (
                    record["operation_id"]
                    if current["stage"] not in ("ISSUING", "PROVISION_UNKNOWN")
                    else current["operation_id"],
                    record.get("stage"),
                    record.get("key_id"),
                    record.get("candidate_ref"),
                    record.get("connection_id"),
                    record.get("remote_ref"),
                    current["operation_id"],
                    current["version"],
                ),
            )
            if updated.rowcount != 1:
                raise WorkspaceError("PROVISION_UNKNOWN", status="FAIL", http=1)
        return
    if not simulate:
        raise WorkspaceError("DATABASE_REQUIRED", status="FAIL", http=1)
    _write_private(_op_sidecar(registry_file, tenant_id, user_id), record)


def _clear_op(registry_file, tenant_id, user_id, simulate=False):
    if _db_available():
        with db() as c:
            c.execute(
                """DELETE FROM workspace_ops
                   WHERE instance_id=%s AND user_id=%s AND space_ref=%s AND purpose=%s""",
                INSTANCE,
                user_id,
                tenant_id,
                PURPOSE,
            )
        return
    if not simulate:
        raise WorkspaceError("DATABASE_REQUIRED", status="FAIL", http=1)
    path = _op_sidecar(registry_file, tenant_id, user_id)
    if path.is_file():
        path.unlink()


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
            operation_id=fields.get("operation_id"),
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
        client = _client(parsed, transport, simulate=simulate)
        try:
            token, admin_id, cross_tenant = _admin_session(client, parsed)
            user_id, tenant_id = _match_user(_list_users(client, token, email), email)
            mapped = load_mapping(mapping_file) if mapping_file else None
            if mapped and (mapped["user_id"] != user_id or mapped["tenant_id"] != tenant_id):
                raise WorkspaceError("BINDING_CONFLICT", user_id=user_id, tenant_id=tenant_id)
            _verify_space(client, token, tenant_id, user_id, admin_id, cross_tenant)
            keys = _list_keys(client, token, tenant_id)
        finally:
            client.close()
        _platform_check(parsed, tenant_id, transport, simulate=simulate)
        registry = _load_registry(registry_file)
        ref, item = _managed_entry(registry, tenant_id, user_id)
        issuer_ok = cross_tenant is True
        managed_ids = {str(item.get("key_id"))} if item else set()
        unknown = [row for row in keys if row["id"] not in managed_ids]
        if item:
            key_status = "KEY_PRESENT"
            key_id = item.get("key_id")
        elif unknown:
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
            connection_ref=None,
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
    existing = _load_op(registry_file, tenant_id, user_id, simulate=simulate)
    if existing and existing.get("stage") in ("PROVISION_UNKNOWN", "ISSUING"):
        body["code"] = "PROVISION_UNKNOWN"
        body["status"] = "FAIL"
        body["key_status"] = "PROVISION_UNKNOWN"
        body["operation_id"] = existing.get("operation_id")
        return body, 1
    lock = _FileLock(str(registry_file) + f".{tenant_id}.{user_id}.lock")
    with lock:
        return _ensure_locked(
            env_file,
            body,
            approval,
            tenant_id,
            user_id,
            registry_file,
            transport,
            simulate,
        )


def _runtime(registry_file, transport, simulate):
    return {"registry_file": str(registry_file), "transport": transport, "simulate": simulate}


def _bind_connection(body, approval, registry_file, proof_ref, tenant_id, transport, simulate):
    actions = approval.get("actions") or []
    body["connection_ref"] = None
    if "bind" not in actions:
        return body, 0
    actor = approval.get("actor_ref") or "workspace"
    runtime = _runtime(registry_file, transport, simulate)
    try:
        registry = _load_registry(registry_file)
        item = registry.get(proof_ref)
        if not item:
            body.update(code="WAIT_SECRET_BINDING", status="FAIL", connection_ref=None)
            return body, 1
        binding = mac("resource", item)
        from .admin import probe

        probe(
            dict(
                proof_ref=proof_ref,
                binding=binding,
                instance_id=INSTANCE,
                space_ref=tenant_id,
                subject_id=item.get("subject_id"),
            ),
            runtime=runtime,
        )
        runtime["probed"] = True
        with db() as c:
            old = one(
                c,
                "SELECT * FROM connections WHERE proof_ref=%s OR (instance_id=%s AND space_ref=%s)",
                proof_ref,
                INSTANCE,
                tenant_id,
            )
        if old and not old["enabled"]:
            body.update(code="BINDING_CONFLICT", status="BLOCKED", connection_ref=None)
            return body, 3
        if old:
            connection_id = old["id"]
        else:
            connection_id = os.environ.get("WKG_CONNECTION_ID") or uid()
            apply(
                {
                    "op_id": body.get("operation_id") or uid(),
                    "action": "connection.bind",
                    "id": connection_id,
                    "expected_version": 0,
                    "proof_ref": proof_ref,
                },
                actor,
                runtime=runtime,
            )
        try:
            with db() as c:
                row = one(c, "SELECT * FROM connections WHERE id=%s", connection_id)
                registry = _load_registry(registry_file)
                item = registry.get(proof_ref)
                expected = mac("resource", item) if item else None
        except Error:
            body.update(code="CONFIRM_PENDING", status="BLOCKED", connection_ref=None)
            return body, 3
        if (
            not row
            or not item
            or not expected
            or row["enabled"] is not True
            or row["proof_ref"] != proof_ref
            or row["space_ref"] != tenant_id
            or row["instance_id"] != INSTANCE
            or row["binding"] != expected
        ):
            body.update(code="WAIT_SECRET_BINDING", status="FAIL", connection_ref=None)
            return body, 1
        body.update(
            code="CONNECTION_BOUND",
            status="PASS",
            connection_ref=row["id"],
            stage="CONNECTION_BOUND",
        )
        return body, 0
    except Error as exc:
        if str(exc) == "SIMULATION_TRANSPORT_REQUIRED":
            body.update(code="SIMULATION_TRANSPORT_REQUIRED", status="BLOCKED", connection_ref=None)
            return body, 3
        body.update(code="WAIT_SECRET_BINDING", status="FAIL", connection_ref=None)
        return body, 1


def _probe_key(parsed, token_value, transport, simulate, tenant_id):
    probe = _client(parsed, transport, simulate=simulate)
    try:
        listed = probe.get("knowledge-bases", headers={"X-API-Key": token_value})
        payload = listed.json() if listed.content else {}
        data = payload.get("data")
        if listed.status_code != 200 or payload.get("success") is not True or not isinstance(data, list):
            return False
        for row in data:
            if isinstance(row, dict) and row.get("tenant_id") not in (None, int(tenant_id), str(tenant_id)):
                return False
        return True
    except (httpx.HTTPError, ValueError):
        return False
    finally:
        probe.close()


def _expired(value):
    if value in (None, ""):
        return False
    from datetime import UTC, datetime

    try:
        stamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return True
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=UTC)
    return stamp <= datetime.now(UTC)


def _remote_matches(item, remote_row, approval):
    if not remote_row or remote_row.get("revoked"):
        return False
    if _expired(remote_row.get("expires_at")):
        return False
    if remote_row.get("scope_type") not in (None, "tenant"):
        return False
    expected_caps = set(_capabilities(approval))
    caps = remote_row.get("capabilities")
    if caps is not None and set(caps) != expected_caps:
        return False
    try:
        wanted = _issue_scope(approval)
    except WorkspaceError:
        return False
    remote_ids = remote_row.get("knowledge_base_ids")
    if remote_ids is not None and list(remote_ids) != list(wanted):
        return False
    if remote_row.get("full_access") is True:
        return False
    return str(item.get("key_id")) == remote_row["id"]


def _ensure_locked(
    env_file, body, approval, tenant_id, user_id, registry_file, transport, simulate
):
    registry = _load_registry(registry_file)
    ref, item = _managed_entry(registry, tenant_id, user_id, include_candidate=True)
    parsed = parse_env_file(env_file)
    if item:
        if item.get("base_url") and item.get("base_url").rstrip("/") != parsed["normalized_base_url"]:
            body.update(
                code="KEY_RECONCILIATION_REQUIRED",
                status="BLOCKED",
                key_status="KEY_RECONCILIATION_REQUIRED",
            )
            return body, 3
        client = _client(parsed, transport, simulate=simulate)
        try:
            token, _admin_id, _cross = _admin_session(client, parsed)
            remote = _list_keys(client, token, tenant_id)
        finally:
            client.close()
        remote_row = next((row for row in remote if row["id"] == str(item.get("key_id"))), None)
        if remote_row is None or not _remote_matches(item, remote_row, approval):
            body.update(
                code="KEY_RECONCILIATION_REQUIRED",
                status="BLOCKED",
                key_status="KEY_RECONCILIATION_REQUIRED",
            )
            return body, 3
        if not _probe_key(parsed, item.get("api_key"), transport, simulate, tenant_id):
            body.update(
                code="WAIT_SECRET_BINDING",
                status="FAIL",
                key_status="KEY_STORED",
                key_id=item.get("key_id"),
                connection_ref=None,
            )
            return body, 1
        body.update(
            code="KEY_REUSED",
            status="PASS",
            key_status="KEY_REUSED",
            key_id=item.get("key_id"),
            connection_ref=None,
        )
        if item.get("candidate"):
            active = dict(item)
            active.pop("candidate", None)
            proof_ref = f"proof-{tenant_id}-{item.get('secret_version', 1)}"
            _merge_registry(registry_file, {proof_ref: active}, deletes=(ref,))
            ref = proof_ref
        return _bind_connection(body, approval, registry_file, ref, tenant_id, transport, simulate)
    if body.get("key_status") == "KEY_RECONCILIATION_REQUIRED":
        body["code"] = "KEY_RECONCILIATION_REQUIRED"
        return body, 3
    parsed = parse_env_file(env_file)
    client = _client(parsed, transport, simulate=simulate)
    try:
        token, _admin_id, cross = _admin_session(client, parsed)
        remote = _list_keys(client, token, tenant_id)
        mode = _identity_mode(client, token, tenant_id)
    finally:
        client.close()
    managed_ids = set()
    unknown = [row for row in remote if row["id"] not in managed_ids]
    if unknown:
        body.update(
            code="KEY_RECONCILIATION_REQUIRED",
            status="BLOCKED",
            key_status="KEY_RECONCILIATION_REQUIRED",
        )
        return body, 3
    if body.get("key_status") == "WAIT_OWNER" or not cross:
        body["code"] = "WAIT_OWNER"
        return body, 3
    actions = approval.get("actions") or []
    if "provision" not in actions:
        body["code"] = "WAIT_PROVISION_APPROVAL"
        body["status"] = "BLOCKED"
        body["key_status"] = "WAIT_PROVISION_APPROVAL"
        return body, 3
    try:
        kb_ids = _issue_scope(approval)
    except WorkspaceError as exc:
        body.update(code=exc.code, status="BLOCKED", key_status=exc.code)
        return body, 3
    operation_id = uid()
    body["operation_id"] = operation_id
    try:
        _save_op(
            registry_file,
            tenant_id,
            user_id,
            {"operation_id": operation_id, "stage": "ISSUING"},
            simulate=simulate,
        )
    except Exception:
        body.update(code="PROVISION_UNKNOWN", status="FAIL", key_status="PROVISION_UNKNOWN")
        return body, 1
    client = _client(parsed, transport, simulate=simulate)
    try:
        token, _admin_id, _cross = _admin_session(client, parsed)
        try:
            created = client.post(
                f"tenants/{tenant_id}/api-keys",
                headers={"Authorization": "Bearer " + token, "X-Tenant-ID": tenant_id},
                json={
                    "name": "gateway",
                    "full_access": False,
                    "capabilities": _capabilities(approval),
                    "knowledge_base_ids": kb_ids,
                },
            )
        except httpx.HTTPError:
            _save_op(
                registry_file,
                tenant_id,
                user_id,
                {"operation_id": operation_id, "stage": "PROVISION_UNKNOWN"},
                simulate=simulate,
            )
            body.update(code="PROVISION_UNKNOWN", status="FAIL", key_status="PROVISION_UNKNOWN")
            return body, 1
        data = created.json().get("data") or {}
        token_value = data.get("token")
        if created.status_code in (401, 403):
            _clear_op(registry_file, tenant_id, user_id, simulate=simulate)
            body.update(code="ADMIN_KEY_DENIED", status="FAIL", key_status="ADMIN_KEY_DENIED")
            return body, 1
        if (
            created.status_code != 201
            or created.json().get("success") is not True
            or data.get("scope_type") != "tenant"
            or not data.get("id")
            or not token_value
        ):
            _save_op(
                registry_file,
                tenant_id,
                user_id,
                {
                    "operation_id": operation_id,
                    "stage": "PROVISION_UNKNOWN",
                    "remote_ref": str(data.get("id") or ""),
                },
                simulate=simulate,
            )
            body.update(code="PROVISION_UNKNOWN", status="FAIL", key_status="PROVISION_UNKNOWN")
            return body, 1
        wanted_caps = _capabilities(approval)
        if data.get("capabilities") is not None and set(data.get("capabilities")) != set(wanted_caps):
            _save_op(
                registry_file,
                tenant_id,
                user_id,
                {
                    "operation_id": operation_id,
                    "stage": "PROVISION_UNKNOWN",
                    "remote_ref": str(data.get("id") or ""),
                },
                simulate=simulate,
            )
            body.update(code="PROVISION_UNKNOWN", status="FAIL", key_status="PROVISION_UNKNOWN")
            return body, 1
        proof_ref = f"proof-{tenant_id}"
        candidate_ref = f"cand-{operation_id}"
        candidate = dict(
            instance_id=INSTANCE,
            space_ref=tenant_id,
            identity_mode=mode,
            base_url=parsed["normalized_base_url"],
            api_key=token_value,
            secret_version=1,
            verified_write_ids=[],
            url_hosts=[],
            fetch_policy_verified=False,
            purpose=PURPOSE,
            user_id=user_id,
            key_id=str(data["id"]),
            candidate=True,
        )
        _merge_registry(registry_file, {candidate_ref: candidate})
        if not _probe_key(parsed, token_value, transport, simulate, tenant_id):
            _save_op(
                registry_file,
                tenant_id,
                user_id,
                {
                    "operation_id": operation_id,
                    "stage": "KEY_STORED",
                    "key_id": str(data["id"]),
                    "candidate_ref": candidate_ref,
                },
                simulate=simulate,
            )
            body.update(
                code="WAIT_SECRET_BINDING",
                status="FAIL",
                key_status="KEY_STORED",
                key_id=str(data["id"]),
                connection_ref=None,
            )
            return body, 1
        active = dict(candidate)
        active.pop("candidate", None)
        _merge_registry(registry_file, {proof_ref: active}, deletes=(candidate_ref,))
        _save_op(
            registry_file,
            tenant_id,
            user_id,
            {
                "operation_id": operation_id,
                "stage": "KEY_STORED",
                "key_id": str(data["id"]),
                "candidate_ref": proof_ref,
            },
            simulate=simulate,
        )
        body.update(
            code="KEY_STORED",
            status="PASS",
            key_status="KEY_STORED",
            key_id=str(data["id"]),
            connection_ref=None,
            stage="SPACE_INIT",
        )
        return _bind_connection(body, approval, registry_file, proof_ref, tenant_id, transport, simulate)
    finally:
        client.close()
