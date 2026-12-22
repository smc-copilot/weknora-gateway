"""Desired state for workspace-owned models. No environment or secrets."""

import json
from urllib.parse import urlsplit

from .common import check

SLOTS = {
    "chat": "chat_model_id",
    "vision": "vlm_model_id",
    "embedding": "embedding_model_id",
    "rerank": "rerank_model_id",
}
KINDS = {"chat": "KnowledgeQA", "vision": "VLLM", "embedding": "Embedding", "rerank": "Rerank"}


def embedding_compat(template):
    raw = template.get("MODEL_EMBEDDING_CONFIG")
    if not raw:
        return None
    check(isinstance(raw, str) and raw == raw.strip() and raw.isprintable(), "MODEL_CONFIG_INVALID")
    try:
        value = json.loads(raw)
    except (TypeError, ValueError):
        check(False, "MODEL_CONFIG_INVALID")
    check(isinstance(value, dict) and value, "MODEL_CONFIG_INVALID")
    return {"compat": value}


def plan(template, dimension, *, dedicated_vision=False):
    url = template["MODEL_BASE_URL"].rstrip("/")
    u = urlsplit(url)
    check(
        u.scheme in ("http", "https")
        and u.hostname
        and u.username is None
        and u.password is None
        and not u.query
        and not u.fragment
        and not any(ch.isspace() for ch in url),
        "MODEL_CONFIG_INVALID",
    )
    check(type(dimension) is int and 0 < dimension <= 65536, "EMBEDDING_DIMENSION_REQUIRED")
    roles = {}
    specs = {}
    for role, slot in SLOTS.items():
        name = template["MODEL_" + role.upper()]
        check(
            isinstance(name, str)
            and name == name.strip()
            and 0 < len(name) <= 255
            and name.isprintable(),
            "MODEL_CONFIG_INVALID",
        )
        # An explicit equal chat and vision template declares one multimodal selection.
        if role == "vision" and name == template["MODEL_CHAT"] and not dedicated_vision:
            specs["chat"]["parameters"]["supports_vision"] = True
            roles[slot] = "chat"
            continue
        params = {
            "base_url": url,
            "provider": template.get("MODEL_PROVIDER", "openai"),
            "supports_vision": role == "vision",
        }
        if role == "embedding":
            params["embedding_parameters"] = {"dimension": dimension}
            compat = embedding_compat(template)
            if compat:
                params["spec"] = compat
        specs[role] = {"name": name, "source": "remote", "type": KINDS[role], "parameters": params}
        roles[slot] = role
    return specs, roles


def owned(row, tenant, marker, model_id, kind):
    check(
        isinstance(row, dict)
        and str(row.get("tenant_id")) == tenant
        and row.get("description") == marker
        and row.get("id") == model_id
        and row.get("is_builtin") is False
        and not row.get("managed_by")
        and row.get("type") == kind
        and row.get("source") == "remote"
        and row.get("status") == "active",
        "MODEL_DRIFT",
    )


def allowed_override(params, expected):
    return not any(params.get(k) for k in ("custom_headers", "extra_config", "app_id")) and (
        params.get("spec") or None
    ) == (expected.get("spec") or None)


def matches(row, spec):
    p = row.get("parameters") or {}
    expected = spec["parameters"]
    return (
        allowed_override(p, expected)
        and row.get("name") == spec["name"]
        and p.get("provider") == expected["provider"]
        and str(p.get("base_url", "")).rstrip("/") == expected["base_url"]
        and bool(p.get("supports_vision")) == expected["supports_vision"]
        and (
            spec["type"] != "Embedding"
            or (p.get("embedding_parameters") or {}).get("dimension")
            == expected["embedding_parameters"]["dimension"]
        )
    )


def configured(row):
    return ((row.get("credentials") or {}).get("api_key") or {}).get("configured") is True
