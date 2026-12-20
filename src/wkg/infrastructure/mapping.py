"""User-space mapping handed off by resource management. No secrets."""

import json
from pathlib import Path


def load_mapping(path):
    if not path or not Path(path).is_file():
        return None
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    user_id = str(data.get("user_id") or "")
    tenant_id = str(data.get("tenant_id") or "")
    if not user_id or not tenant_id:
        return None
    return dict(
        user_id=user_id,
        tenant_id=tenant_id,
        owner=data.get("owner") is True,
        granted=data.get("granted") is True,
    )


def save_mapping(path, mapping):
    body = dict(
        user_id=str(mapping["user_id"]),
        tenant_id=str(mapping["tenant_id"]),
        owner=mapping.get("owner") is True,
        granted=mapping.get("granted") is True,
    )
    Path(path).write_text(json.dumps(body), encoding="utf-8")
    return body
