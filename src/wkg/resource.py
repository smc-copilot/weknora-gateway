"""Resource handoff: Admin JWT creates space, grants access, then maps to gateway."""

import httpx

from .instance import summary
from .mapping import load_mapping, save_mapping
from .opsenv import parse_env_file


def _admin_token(client, parsed):
    login = client.post(
        "auth/login",
        json={
            "email": parsed["WEKNORA_ADMIN_USERNAME"],
            "password": parsed["WEKNORA_ADMIN_PASSWORD"],
        },
    )
    if login.status_code != 200 or login.json().get("success") is not True:
        return None
    token = login.json().get("token")
    if not token:
        return None
    me = client.get("auth/me", headers={"Authorization": "Bearer " + token})
    user = (me.json().get("data") or {}).get("user") or {}
    if me.status_code != 200 or user.get("is_system_admin") is not True:
        return None
    return token, user


def handoff_mapping(
    env_file,
    mapping_file,
    approval,
    user_id,
    space_name,
    transport=None,
    simulate=False,
):
    existing = load_mapping(mapping_file)
    if existing and existing.get("granted"):
        return summary(status="PASS", code="MAPPING_REUSED", stage="RESOURCE"), 0, existing
    actions = (approval or {}).get("actions") or []
    if "resource" not in actions:
        return summary(status="BLOCKED", code="WAIT_RESOURCE_APPROVAL", stage="RESOURCE"), 3, None
    if not user_id or not space_name:
        return summary(status="BLOCKED", code="WAIT_USER_EMAIL", stage="RESOURCE"), 3, None
    if simulate:
        tenant_id = str((approval or {}).get("simulate_tenant_id") or "1")
        mapping = save_mapping(
            mapping_file,
            dict(user_id=user_id, tenant_id=tenant_id, owner=True, granted=True),
        )
        return summary(status="PASS", code="MAPPING_SAVED", stage="RESOURCE"), 0, mapping
    parsed = parse_env_file(env_file)
    client = httpx.Client(
        base_url=parsed["normalized_base_url"] + "/",
        timeout=8,
        follow_redirects=False,
        transport=transport,
        trust_env=False,
    )
    try:
        auth = _admin_token(client, parsed)
        if not auth:
            return summary(status="FAIL", code="ADMIN_AUTH_FAILED", stage="RESOURCE"), 1, None
        token, _user = auth
        headers = {"Authorization": "Bearer " + token}
        created = client.post("tenants", json={"name": space_name}, headers=headers)
        data = created.json().get("data") or {}
        tenant_id = data.get("id")
        if created.status_code not in (200, 201) or not tenant_id:
            return summary(status="FAIL", code="SPACE_CREATE_FAILED", stage="RESOURCE"), 1, None
        granted = client.post(
            f"tenants/{tenant_id}/members",
            json={"user_id": user_id, "role": "owner"},
            headers={**headers, "X-Tenant-ID": str(tenant_id)},
        )
        if granted.status_code not in (200, 201):
            return summary(status="FAIL", code="SPACE_GRANT_FAILED", stage="RESOURCE"), 1, None
        mapping = save_mapping(
            mapping_file,
            dict(user_id=user_id, tenant_id=str(tenant_id), owner=True, granted=True),
        )
        return summary(status="PASS", code="MAPPING_SAVED", stage="RESOURCE"), 0, mapping
    except httpx.HTTPError:
        return summary(status="FAIL", code="UPSTREAM_CONTRACT_MISMATCH", stage="RESOURCE"), 1, None
    finally:
        client.close()
