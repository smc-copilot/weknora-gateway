"""Space API key ensure/reuse. Live POST stays closed without provision approval."""

import json
from pathlib import Path

from wkg.infrastructure.approval import summary


def _load(path):
    if not path or not Path(path).is_file():
        return {}
    return json.loads(Path(path).read_text(encoding="utf-8"))


def ensure_space_key(mapping, store_path, approval, transport=None, simulate=False):
    tenant = str((mapping or {}).get("tenant_id") or "")
    user_id = str((mapping or {}).get("user_id") or "")
    if not tenant or not user_id:
        return summary(status="BLOCKED", code="WAIT_USER_EMAIL", stage="SPACE_INIT"), 3
    store = _load(store_path)
    current = store.get(tenant) or {}
    if (
        current.get("purpose") == "gateway"
        and current.get("scope_type") == "tenant"
        and current.get("token_present") is True
        and current.get("valid") is True
        and current.get("user_id") == user_id
    ):
        return summary(status="PASS", code="KEY_REUSED", stage="SPACE_INIT"), 0
    actions = (approval or {}).get("actions") or []
    if "provision" not in actions:
        return summary(status="BLOCKED", code="WAIT_PROVISION_APPROVAL", stage="SPACE_INIT"), 3
    if (mapping or {}).get("owner") is not True:
        return summary(status="BLOCKED", code="WAIT_OWNER", stage="SPACE_INIT"), 3
    if not simulate:
        return summary(status="BLOCKED", code="WAIT_MANUAL_CONFIG", stage="SPACE_INIT"), 3
    issued = (approval or {}).get("simulate_issue") or {}
    if issued.get("lost_response"):
        return summary(status="FAIL", code="PROVISION_UNKNOWN", stage="SPACE_INIT"), 1
    if issued.get("store_fail"):
        return summary(status="FAIL", code="WAIT_SECRET_BINDING", stage="SPACE_INIT"), 1
    if transport is not None:
        pass
    record = dict(
        purpose="gateway",
        scope_type="tenant",
        token_present=True,
        valid=True,
        user_id=user_id,
        key_id=issued.get("key_id") or "sim-key",
        proof_ref=f"proof-{tenant}",
        posts=1,
    )
    store[tenant] = record
    Path(store_path).write_text(json.dumps(store), encoding="utf-8")
    return summary(status="PASS", code="KEY_ISSUED", stage="SPACE_INIT"), 0
