import os
import ssl

import httpx

from wkg.domain.workspace import WorkspaceError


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
        verify=ssl.create_default_context(cafile=os.environ["WKG_CA_FILE"])
        if os.getenv("WKG_CA_FILE")
        else True,
    )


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
    if (
        me.status_code != 200
        or me.json().get("success") is not True
        or user.get("is_system_admin") is not True
    ):
        raise WorkspaceError("ADMIN_ROLE_INVALID", status="FAIL", http=1)
    admin_id = str(user.get("id") or "")
    if not admin_id:
        raise WorkspaceError("UPSTREAM_CONTRACT_MISMATCH", status="FAIL", http=1)
    return token, admin_id, user.get("can_access_all_tenants") is True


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
