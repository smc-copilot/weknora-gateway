"""Actor scope, grant and management command rules."""

from dataclasses import dataclass, field
from datetime import datetime

from .common import check, ident, now

FIELDS = {
    "subject.sync": "source kind external_id display_name",
    "subject.enable": "",
    "subject.disable": "",
    "connection.bind": "proof_ref",
    "connection.freeze": "",
    "connection.resume": "proof_ref",
    "grant.publish": "subject_id connection_id allow_read allow_write allow_shared_read kb_scope_mode allowed_kb_ids default_write_kb_id expires_at",
    "grant.revoke": "",
    "key.issue": "grant_id app_instance recipient_ref expires_at limit_ids read_only",
    "key.rotate": "previous expires_at",
    "key.acknowledge": "recipient_ref",
    "key.revoke": "",
}
TABLES = {
    "subject": "subjects",
    "connection": "connections",
    "grant": "grants",
    "key": "business_keys",
}


def expiry(x):
    if x is None:
        return None
    check(isinstance(x, str) and x.endswith(("Z", "+00:00")))
    dt = datetime.fromisoformat(x)
    check(dt > now(), "EXPIRED")
    return dt


def ids(items):
    check(isinstance(items, list) and 1 <= len(items) <= 200)
    return sorted(set(map(ident, items)))


def scope_spec(d):
    shared, write = d.get("allow_shared_read", False), d.get("allow_write", False)
    check(type(shared) is bool and type(write) is bool)
    mode = d["kb_scope_mode"]
    check(mode == "selected" or (mode == "all" and "allowed_kb_ids" not in d))
    scope = ids(d.get("allowed_kb_ids")) if mode == "selected" else None
    return shared, write, scope


def effective(bases, scope, write, target=None):
    check(not scope or set(scope) <= bases.keys(), "ACCESS_DENIED")
    if target is not None:
        check(
            write and ident(target) in (scope or bases) and bases[target]["writable"],
            "TARGET_INVALID",
        )
    return [bases[k] for k in (scope or sorted(bases))]


@dataclass(frozen=True)
class Actor:
    name: str
    policy: dict = field(repr=False)

    def require(self, dimension, value):
        allowed = self.policy.get(dimension, [])
        check(
            isinstance(allowed, list)
            and isinstance(value, str)
            and value
            and (
                value in allowed
                or ("*" in allowed and dimension not in ("actions", "independent_spaces"))
            ),
            "SCOPE_DENIED",
        )


def fields(body, required, optional=""):
    r = set(required.split())
    check(isinstance(body, dict) and r <= body.keys() and not body.keys() - r - set(optional.split()))


def binding(body):
    fields(
        body,
        "connection_id connection_version subject_id revision billing_ref allocation_ref evidence_ref",
    )
    for k, v in body.items():
        if k in ("connection_version", "revision"):
            check(type(v) is int and 0 <= v < 2**63)
        else:
            ident(v)
