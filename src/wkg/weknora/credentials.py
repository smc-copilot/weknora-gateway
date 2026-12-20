"""Verify the target and manage dedicated space credentials."""

import httpx

from wkg.domain.workspace import WorkspaceError, _match_user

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
                    revoked=row.get("revoked") is True
                    or row.get("status") in ("revoked", "disabled"),
                )
            )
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


def _probe_key(parsed, token_value, transport, simulate, tenant_id):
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
        for row in data:
            if not isinstance(row, dict) or row.get("tenant_id") not in (
                None,
                int(tenant_id),
                str(tenant_id),
            ):
                return False
        return True
    except (httpx.HTTPError, ValueError, TypeError, AttributeError):
        return False
    finally:
        probe.close()


def issue(parsed, transport, simulate, tenant_id, user_id, caps, kb_ids, *, before_post):

    try:
        with _client(parsed, transport, simulate) as client:
            token, admin_id, cross = _admin_session(client, parsed)
            if not cross:
                return "ADMIN_KEY_DENIED", {}
            _verify_space(client, token, tenant_id, user_id, admin_id, cross)
            before_post()
            created = client.post(
                f"tenants/{tenant_id}/api-keys",
                headers={"Authorization": "Bearer " + token, "X-Tenant-ID": tenant_id},
                json={
                    "name": "gateway",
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
                or not data.get("id")
                or not data.get("token")
                or data.get("full_access") is not False
                or set(data.get("capabilities") or []) != set(caps)
                or not isinstance(data.get("knowledge_base_ids"), list)
                or sorted(data["knowledge_base_ids"]) != sorted(kb_ids)
            ):
                return "PROVISION_UNKNOWN", {}
            return "ISSUED", data
    except (httpx.HTTPError, ValueError, TypeError, AttributeError):
        return "PROVISION_UNKNOWN", {}


def resolve(parsed, transport, simulate, email):
    with _client(parsed, transport, simulate) as client:
        token, admin, cross = _admin_session(client, parsed)
        user, tenant = _match_user(_list_users(client, token, email), email)
        _verify_space(client, token, tenant, user, admin, cross)
        keys = _list_keys(client, token, tenant)
    _platform_check(parsed, tenant, transport, simulate)
    return user, tenant, cross, keys


def create_employee(parsed, transport, simulate, username, email):
    from .users import create_user

    with _client(parsed, transport, simulate) as client:
        token, admin, cross = _admin_session(client, parsed)
        created = create_user(client, token, {"username": username, "email": email})
        _verify_space(client, token, created["tenant_id"], created["user_id"], admin, cross)
        return created


def inspect_keys(parsed, transport, simulate, tenant):
    with _client(parsed, transport, simulate) as client:
        token, _, cross = _admin_session(client, parsed)
        return _list_keys(client, token, tenant), _identity_mode(client, token, tenant), cross
