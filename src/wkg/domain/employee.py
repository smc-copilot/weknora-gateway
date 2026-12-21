"""Policy of the dedicated employee product. No downstream scope overrides."""

from .common import check, ident
from .grants import expiry, fields
from .workspace import _issue_scope

ACTIONS = {
    "workspace.onboard",
    "workspace.ensure",
    "model.configure",
    "subject.sync",
    "subject.enable",
    "grant.publish",
    "key.issue",
}
REQUIRED = "employee_ref source subject_id grant_id key_id app_instance recipient_ref"


def profile(actor, target, record):
    check(target is not None, "WAIT_TRUSTED_USERNAME")
    check(
        {"provision", "bind", "model.configure", "employee.onboard"} <= set(record["actions"])
        and record.get("allow_ingest") is True,
        "WAIT_WRITE_APPROVAL",
    )
    for action in ACTIONS:
        actor.require("actions", action)
    candidates = [
        r
        for r in actor.policy.get("onboarding_targets", [])
        if isinstance(r, dict) and r.get("employee_ref") == target["employee_ref"]
    ]
    check(len(candidates) == 1, "EMPLOYEE_PROFILE_CONFLICT")
    rows = actor.policy.get("employee_profiles")
    check(isinstance(rows, list), "EMPLOYEE_PROFILE_REQUIRED")
    matches = [
        r for r in rows if isinstance(r, dict) and r.get("employee_ref") == target["employee_ref"]
    ]
    check(len(matches) == 1, "EMPLOYEE_PROFILE_CONFLICT")
    p = matches[0]
    fields(p, REQUIRED + " revision expires_at", "kb_id kb_name upgrade_key_id model_key_file")
    for k in REQUIRED.split():
        ident(p[k])
    actor.require("subjects", p["subject_id"])
    actor.require("apps", p["app_instance"])
    check(expiry(p["expires_at"]) is not None, "EXPIRED")
    check(type(p["revision"]) is int and 0 < p["revision"] < 2**63)
    check(("kb_id" in p) != ("kb_name" in p), "TARGET_INVALID")
    allowed = _issue_scope(record)
    if "kb_id" in p:
        ident(p["kb_id"])
        check(not allowed or p["kb_id"] in allowed, "TARGET_INVALID")
    else:
        name = p["kb_name"]
        check(
            isinstance(name, str)
            and 0 < len(name) <= 128
            and name == name.strip()
            and name.isprintable(),
            "TARGET_INVALID",
        )
        check(not allowed and "kb.create" in record["actions"], "WAIT_KB_APPROVAL")
        actor.require("actions", "kb.create")
    if "upgrade_key_id" in p:
        key = ident(p["upgrade_key_id"])
        check(key.isdecimal() and 0 < int(key) < 2**64 and str(int(key)) == key)
    return p


def library(rows, p, tenant, ids, marker):
    """Explicit existing id or uniquely marked WKG library. Names alone never prove ownership."""
    check(isinstance(rows, list) and all(isinstance(r, dict) for r in rows), "UPSTREAM_INVALID")
    if "kb_id" in p:
        hits = [r for r in rows if r.get("id") == p["kb_id"]]
    else:
        hits = [r for r in rows if r.get("name") == p["kb_name"] or r.get("description") == marker]
        if not hits:
            return None
        check(
            all(r.get("name") == p["kb_name"] and r.get("description") == marker for r in hits),
            "KB_CONFLICT",
        )
    check(len(hits) == 1, "KB_CONFLICT")
    kb = hits[0]
    check(
        str(kb.get("tenant_id")) == tenant
        and kb.get("type") == "document"
        and kb.get("writable") is not False
        and kb.get("is_shared") is not True
        and kb.get("embedding_model_id") == ids["embedding"]
        and kb.get("summary_model_id") == ids["chat"],
        "TARGET_INVALID",
    )
    return ident(kb.get("id"))
