from wkg.domain.common import check, uid
from wkg.infrastructure.database import live, mac, one
from wkg.infrastructure.registry import bound

QUERY = """SELECT k.id key_id, k.app,k.version key_version,k.limits,k.read_only,
g.scope_kind,g.id grant_id,g.version grant_version,g.subject_id,g.allowed,g.default_kb,
g.allow_write AND NOT k.read_only AS allow_write,g.allow_shared_read,
s.kind,s.version subject_version,c.id connection_id,c.version connection_version,
c.instance_id,c.space_ref,c.proof_ref,c.binding
FROM business_keys k JOIN grants g ON k.grant_id=g.id
JOIN subjects s ON s.id=g.subject_id JOIN connections c ON c.id=g.connection_id
WHERE k.state='active' AND s.enabled AND c.enabled AND g.enabled
AND k.expires>clock_timestamp() AND (g.expires IS NULL OR g.expires>clock_timestamp()) """


def resolve(c, token=None, kid=None, locked=False):
    live(c)
    if token is not None:
        check(token.startswith("wkg_") and len(token) < 160, "UNAUTHORIZED")
        where = "AND k.digest=%s"
        value = mac("key", token)
    else:
        where = "AND k.id=%s"
        value = kid
    p = one(c, QUERY + where + (" FOR SHARE" if locked else ""), value)
    check(p, "UNAUTHORIZED")
    from .instances import available

    resource = bound(p)
    if p["scope_kind"] == "employee_dynamic":
        binding = one(
            c,
            "SELECT * FROM employee_grant_binding WHERE grant_id=%s"
            + (" FOR SHARE" if locked else ""),
            p["grant_id"],
        )
        check(
            binding
            and p["kind"] == "person"
            and not p["default_kb"]
            and binding["instance_id"] == p["instance_id"]
            and binding["space_ref"] == p["space_ref"]
            and binding["upstream_user_id"] == resource.get("user_id")
            and resource.get("purpose") == "gateway",
            "ACCESS_DENIED",
        )
        p.update(employee_user=binding["upstream_user_id"], binding_version=binding["version"])
    stamp = available(c, p["instance_id"], resource["base_url"])
    if stamp:
        p["instance_version"] = stamp
    p["url_enabled"] = bool(
        resource.get("url_hosts") and resource.get("fetch_policy_verified") is True
    )
    p["credential_version"] = resource["secret_version"]
    p["stamp"] = mac("session", p)
    p["domain"] = mac("domain", [p[k] for k in ("subject_id", "app", "grant_id", "connection_id")])
    p["request_id"] = uid()
    return p


def recheck(c, p, locked=False):
    check(resolve(c, kid=p["key_id"], locked=locked)["stamp"] == p["stamp"], "ACCESS_DENIED")
