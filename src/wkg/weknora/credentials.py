"""Verify the target and manage dedicated space credentials."""

import httpx

from wkg.domain.common import Error, ident
from wkg.domain.workspace import WorkspaceError, _match_user, api_key_name, named_keys

from .client import _admin_session, _client, _platform_check
from .tenants import _verify_space
from .users import _list_users


def probe_admin(rt):
    with _client(rt.parsed, rt.transport) as client:
        _admin_session(client, rt.parsed)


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


def issue(
    parsed, transport, simulate, tenant_id, user_id, caps, kb_ids, *, before_post, email, expires=None
):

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
                    **({"expires_at_unix": expires} if expires is not None else {}),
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
        if expected_username:
            by_name = _list_users(client, token, expected_username)
            if any(
                str(r.get("username", "")).casefold() == expected_username.casefold()
                and r.get("email") != email
                for r in by_name
            ):
                raise WorkspaceError("IDENTITY_CONFLICT")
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


def upgrade(rt, email, user, tenant, item, approval, before_put):
    """Only the verified gateway key. PUT replaces attributes, including expiry."""
    from datetime import datetime
    from hmac import compare_digest

    from wkg.domain.common import check
    from wkg.domain.workspace import _capabilities, _issue_scope, _remote_matches

    conflict = "KEY_RECONCILIATION_REQUIRED"
    parsed = rt.parsed
    key_id = item["key_id"]
    name = api_key_name(parsed)
    with _client(parsed, rt.transport) as client:
        token, admin, cross = _admin_session(client, parsed)
        check(cross, "ADMIN_KEY_DENIED")
        check(
            _match_user(_list_users(client, token, email), email) == (user, tenant),
            "IDENTITY_CONFLICT",
        )
        _verify_space(client, token, tenant, user, admin, cross)
        _platform_check(parsed, tenant, rt.transport)
        check(_identity_mode(client, token, tenant) == item["identity_mode"] == "tenant", conflict)
        rows = named_keys(_list_keys(client, token, tenant), name)
        check(len(rows) == 1, conflict)
        row = rows[0]
        check(
            _remote_matches(item, row, {**approval, "allow_ingest": False})
            and compare_digest(row.get("api_key", "").encode(), item["api_key"].encode()),
            conflict,
        )
        scope = _issue_scope(approval)
        check(_probe_key(parsed, item["api_key"], rt.transport, False, tenant, scope), conflict)
        body = dict(
            name=name,
            full_access=False,
            knowledge_base_ids=scope,
            capabilities=_capabilities(approval),
        )
        if row["expires_at"] is not None:
            expiry = datetime.fromisoformat(str(row["expires_at"]).replace("Z", "+00:00"))
            check(expiry.tzinfo and not expiry.microsecond, conflict)
            body["expires_at_unix"] = int(expiry.timestamp())
        before_put(row["expires_at"])
        try:
            response = client.put(
                f"tenants/{tenant}/api-keys/{key_id}",
                headers={"Authorization": "Bearer " + token, "X-Tenant-ID": tenant},
                json=body,
            )
            payload = response.json()
            check(
                response.status_code == 200
                and payload.get("success") is True
                and str(payload["data"]["id"]) == key_id,
                "KEY_UPGRADE_UNKNOWN",
            )
        except (httpx.HTTPError, KeyError, ValueError, TypeError, AttributeError):
            raise Error("KEY_UPGRADE_UNKNOWN") from None


def retire(rt, email, item, old, guard):
    """Delete only the previously recorded retired ID. Never choose an ID by name."""
    from wkg.domain.common import check

    tenant = item["space_ref"]
    with _client(rt.parsed, rt.transport) as client:
        token, admin, cross = _admin_session(client, rt.parsed)
        check(cross, "ADMIN_KEY_DENIED")
        check(
            _match_user(_list_users(client, token, email), email) == (item["user_id"], tenant),
            "IDENTITY_CONFLICT",
        )
        _verify_space(client, token, tenant, item["user_id"], admin, cross)
        _platform_check(rt.parsed, tenant, rt.transport)
        rows = _list_keys(client, token, tenant)
        before = next((r for r in rows if r["id"] == old["id"]), None)
        active = next((r for r in rows if r["id"] == item["key_id"]), None)
        check(
            active and not active["revoked"] and active["id"] != old["id"],
            "KEY_RECONCILIATION_REQUIRED",
        )
        if before and not before["revoked"]:
            guard(before)
            try:
                result = client.delete(
                    f"tenants/{tenant}/api-keys/{old['id']}",
                    headers={"Authorization": "Bearer " + token, "X-Tenant-ID": tenant},
                )
                check(
                    result.status_code in (200, 204)
                    and (not result.content or result.json().get("success") is True),
                    "KEY_REVOKE_UNKNOWN",
                )
                rows = _list_keys(client, token, tenant)
            except (httpx.HTTPError, ValueError, WorkspaceError):
                raise Error("KEY_REVOKE_UNKNOWN") from None
        check(
            any(r["id"] == item["key_id"] and not r["revoked"] for r in rows)
            and not any(r["id"] == old["id"] and not r["revoked"] for r in rows),
            "KEY_REVOKE_UNKNOWN",
        )
