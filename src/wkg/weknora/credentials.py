"""Verify the target and manage dedicated space credentials."""

import httpx

from wkg.domain.common import Error, ident
from wkg.domain.workspace import WorkspaceError, _match_user, api_key_name, named_keys

from .client import _admin_session, _client, _platform_check
from .tenants import _verify_space
from .users import _list_users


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
        if isinstance(row, dict) and type(row.get("id")) in (str, int) and row.get("id"):
            item = dict(
                id=str(row["id"]),
                name=row.get("name"),
                scope_type=row.get("scope_type"),
                capabilities=row.get("capabilities"),
                knowledge_base_ids=row.get("knowledge_base_ids"),
                full_access=row.get("full_access"),
                expires_at=row.get("expires_at") or row.get("expired_at"),
                revoked=row.get("revoked", False) is not False
                or row.get("status") not in (None, "active", "enabled")
                or row.get("enabled", True) is not True
                or row.get("is_active", True) is not True
                or row.get("revoked_at") is not None
                or str(row.get("tenant_id", tenant_id)) != tenant_id,
            )
            secret = row.get("api_key") or row.get("token")
            if isinstance(secret, str) and secret:
                item["api_key"] = secret
            cleaned.append(item)
    if len(cleaned) != len(rows) or len({r["id"] for r in cleaned}) != len(cleaned):
        raise WorkspaceError("UPSTREAM_CONTRACT_MISMATCH")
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


def _probe_key(parsed, token_value, transport, simulate, tenant_id, kb_ids):
    probe = _client(parsed, transport, simulate=simulate)
    try:
        me = probe.get("auth/me", headers={"X-API-Key": token_value})
        identity = me.json() if me.content else {}
        tenant = ((identity.get("data") or {}).get("tenant") or {}).get("id")
        if (
            me.status_code != 200
            or identity.get("success") is not True
            or str(tenant) != str(tenant_id)
        ):
            return False
        listed = probe.get("knowledge-bases", headers={"X-API-Key": token_value})
        payload = listed.json() if listed.content else {}
        data = payload.get("data")
        if (
            listed.status_code != 200
            or payload.get("success") is not True
            or not isinstance(data, list)
        ):
            return False
        allowed = set(kb_ids)
        seen = set()
        for row in data:
            if not isinstance(row, dict):
                return False
            kb = ident(row.get("id"))
            if kb in seen or (allowed and kb not in allowed):
                return False
            seen.add(kb)
            if row.get("tenant_id") not in (
                None,
                int(tenant_id),
                str(tenant_id),
            ):
                return False
        return True
    except (Error, httpx.HTTPError, ValueError, TypeError, AttributeError):
        return False
    finally:
        probe.close()


def issue(parsed, transport, simulate, tenant_id, user_id, caps, kb_ids, *, before_post, email):

    try:
        with _client(parsed, transport, simulate) as client:
            token, admin_id, cross = _admin_session(client, parsed)
            if not cross:
                return "ADMIN_KEY_DENIED", {}
            if _match_user(_list_users(client, token, email), email) != (user_id, tenant_id):
                raise WorkspaceError("IDENTITY_CONFLICT")
            _verify_space(client, token, tenant_id, user_id, admin_id, cross)
            if named_keys(_list_keys(client, token, tenant_id), api_key_name(parsed)):
                raise WorkspaceError("KEY_RECONCILIATION_REQUIRED")
            before_post()
            created = client.post(
                f"tenants/{tenant_id}/api-keys",
                headers={"Authorization": "Bearer " + token, "X-Tenant-ID": tenant_id},
                json={
                    "name": api_key_name(parsed),
                    "full_access": False,
                    "capabilities": caps,
                    "knowledge_base_ids": kb_ids,
                },
            )

            if created.status_code in (401, 403):
                return "ADMIN_KEY_DENIED", {}
            payload = created.json()
            data = payload.get("data") or {}
            if (
                created.status_code != 201
                or payload.get("success") is not True
                or data.get("scope_type") != "tenant"
                or type(data.get("id")) not in (str, int)
                or not data.get("id")
                or str(data.get("tenant_id", tenant_id)) != tenant_id
                or not isinstance(data.get("token"), str)
                or not data["token"].isascii()
                or not data["token"].isprintable()
                or not data["token"]
                or not isinstance(data.get("capabilities"), list)
                or len(data["capabilities"]) != len(caps)
                or data.get("full_access") is not False
                or set(data.get("capabilities") or []) != set(caps)
                or not isinstance(data.get("knowledge_base_ids"), list)
                or sorted(data["knowledge_base_ids"]) != sorted(kb_ids)
            ):
                return "PROVISION_UNKNOWN", {}
            return "ISSUED", data
    except (httpx.HTTPError, ValueError, TypeError, AttributeError):
        return "PROVISION_UNKNOWN", {}


def resolve(parsed, transport, simulate, email, *, expected_username=None):
    with _client(parsed, transport, simulate) as client:
        token, admin, cross = _admin_session(client, parsed)
        rows = _list_users(client, token, email)
        user, tenant = _match_user(rows, email)
        if expected_username and not any(
            str(row.get("id")) == user
            and row.get("username") == expected_username
            and row.get("email") == email
            for row in rows
        ):
            raise WorkspaceError("IDENTITY_CONFLICT")
        _verify_space(client, token, tenant, user, admin, cross)
        keys = _list_keys(client, token, tenant)
    _platform_check(parsed, tenant, transport, simulate)
    return user, tenant, cross, keys


def create_employee(parsed, transport, simulate, username, email, *, before_post):
    from .users import create_user

    with _client(parsed, transport, simulate) as client:
        token, admin, cross = _admin_session(client, parsed)
        if not cross:
            raise WorkspaceError("WAIT_OWNER")
        before_post()
        created = create_user(client, token, {"username": username, "email": email})
        _verify_space(client, token, created["tenant_id"], created["user_id"], admin, cross)
        return created


def inspect_keys(parsed, transport, simulate, tenant):
    with _client(parsed, transport, simulate) as client:
        token, _, cross = _admin_session(client, parsed)
        return _list_keys(client, token, tenant), _identity_mode(client, token, tenant), cross
