"""Phase 1 local operator interface. Never registered as a transport route."""

import secrets
from datetime import datetime

from .core import Error, Jsonb, audit, check, db, ident, lock, mac, now, one
from .native import Native, catalog, registry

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


def active(c, table, id):
    row = one(c, f"SELECT * FROM {table} WHERE id=%s FOR SHARE", ident(id))
    check(
        row and row["enabled"] and (not row.get("expires") or row["expires"] > now()), "ACCESS_DENIED"
    )
    return row


def probe(p, shared=False, write=False, runtime=None):
    params = {**p, "allow_shared_read": shared, "allow_write": write}
    if runtime:
        params.update(runtime)
    api = Native(params)
    try:
        return catalog(params, api)[0]
    finally:
        api.close()


def change(c, d, old, n, runtime=None):
    action = d["action"]
    table = TABLES[action.split(".")[0]]
    id = d["id"]
    if action == "subject.sync":
        abc = ident(d["source"]), d["kind"], ident(d["external_id"])
        check(abc[1] in ("person", "application") and isinstance(d.get("display_name", ""), str))
        check(
            not old or abc == tuple(old[k] for k in ("source", "kind", "external_id")),
            "IDENTITY_CONFLICT",
        )
        existing = one(
            c, "SELECT id FROM subjects WHERE source=%s AND kind=%s AND external_id=%s", *abc
        )
        check(not existing or existing["id"] == id, "IDENTITY_CONFLICT")
        c.execute(
            """INSERT INTO subjects(id,source,kind,external_id,display_name,version) VALUES(%s,%s,%s,%s,%s,%s)
          ON CONFLICT(id) DO UPDATE SET display_name=excluded.display_name,version=excluded.version""",
            (id, *abc, d.get("display_name", ""), n),
        )
    elif action in ("subject.enable", "subject.disable", "connection.freeze", "grant.revoke"):
        check(old and (action != "grant.revoke" or old["enabled"]), "NOT_ACTIVE")
        c.execute(
            f"UPDATE {table} SET enabled=%s,version=%s WHERE id=%s",
            (action == "subject.enable", n, id),
        )
    elif action in ("connection.bind", "connection.resume"):
        check(
            (not old and action == "connection.bind")
            or (old and action == "connection.resume" and not old["enabled"]),
            "BINDING_CONFLICT",
        )
        ref = ident(d["proof_ref"])
        item = registry(ref, (runtime or {}).get("registry_file"))
        inst, space = ident(item["instance_id"]), ident(item["space_ref"])
        check(not old or (old["instance_id"] == inst and old["space_ref"] == space), "SPACE_MISMATCH")
        binding = mac("resource", item)
        if not (runtime or {}).get("probed"):
            probe(
                dict(
                    proof_ref=ref,
                    binding=binding,
                    instance_id=inst,
                    space_ref=space,
                    subject_id=item.get("subject_id"),
                ),
                runtime=runtime,
            )
        c.execute(
            """INSERT INTO connections VALUES(%s,%s,%s,%s,%s,true,%s)
          ON CONFLICT(id) DO UPDATE SET proof_ref=excluded.proof_ref,binding=excluded.binding,enabled=true,version=excluded.version""",
            (id, inst, space, ref, binding, n),
        )
    elif action == "grant.publish":
        sid, cid = ident(d["subject_id"]), ident(d["connection_id"])
        check(
            not old
            or (
                old["enabled"]
                and old["subject_id"] == sid
                and old["connection_id"] == cid
                and (not old["expires"] or old["expires"] > now())
            ),
            "BINDING_CONFLICT",
        )
        active(c, "subjects", sid)
        con = active(c, "connections", cid)
        check(d.get("allow_read") is True)
        shared, write = d.get("allow_shared_read", False), d.get("allow_write", False)
        check(type(shared) is bool and type(write) is bool)
        mode = d["kb_scope_mode"]
        check(mode == "selected" or (mode == "all" and "allowed_kb_ids" not in d))
        scope = ids(d.get("allowed_kb_ids")) if mode == "selected" else None
        bases = probe({**con, "subject_id": sid}, shared, write, runtime=runtime)
        check(not scope or set(scope) <= bases.keys(), "ACCESS_DENIED")
        target = d.get("default_write_kb_id")
        if target is not None:
            check(
                write and ident(target) in (scope or bases) and bases[target]["writable"],
                "TARGET_INVALID",
            )
        c.execute(
            """INSERT INTO grants VALUES(%s,%s,%s,%s,%s,%s,%s,%s,true,%s)
          ON CONFLICT(id) DO UPDATE SET allow_write=excluded.allow_write,allow_shared_read=excluded.allow_shared_read,allowed=excluded.allowed,default_kb=excluded.default_kb,expires=excluded.expires,version=excluded.version""",
            (id, sid, cid, write, shared, scope, target, expiry(d.get("expires_at")), n),
        )
    elif action in ("key.issue", "key.rotate"):
        check(not old, "KEY_EXISTS")
        previous = None
        if action == "key.rotate":
            previous = ident(d["previous"])
            k = one(
                c,
                "SELECT * FROM business_keys WHERE id=%s AND state='active' AND expires>now() FOR UPDATE",
                previous,
            )
            check(k, "NOT_ACTIVE")
            gid, app, recipient, limits, ro = [
                k[i] for i in ("grant_id", "app", "recipient", "limits", "read_only")
            ]
        else:
            gid, app, recipient = map(ident, [d["grant_id"], d["app_instance"], d["recipient_ref"]])
            limits = ids(d["limit_ids"]) if "limit_ids" in d else None
            ro = d.get("read_only", False)
            check(type(ro) is bool)
        g = active(c, "grants", gid)
        active(c, "subjects", g["subject_id"])
        con = active(c, "connections", g["connection_id"])
        if limits:
            bases = probe({**con, "subject_id": g["subject_id"]}, g["allow_shared_read"], runtime=runtime)
            check(
                set(limits) <= bases.keys()
                and (not g["allowed"] or set(limits) <= set(g["allowed"])),
                "ACCESS_DENIED",
            )
        until = expiry(d["expires_at"])
        check(until and (not g["expires"] or until <= g["expires"]), "EXPIRED")
        token = "wkg_" + secrets.token_urlsafe(32)
        c.execute(
            "INSERT INTO business_keys VALUES(%s,%s,%s,%s,%s,%s,%s,%s,'pending',%s,%s)",
            (id, mac("key", token), gid, app, recipient, limits, ro, until, previous, n),
        )
        return token
    elif action == "key.acknowledge":
        check(
            old
            and old["state"] == "pending"
            and old["expires"] > now()
            and old["recipient"] == d["recipient_ref"],
            "DELIVERY_UNKNOWN",
        )
        g = active(c, "grants", old["grant_id"])
        active(c, "subjects", g["subject_id"])
        active(c, "connections", g["connection_id"])
        if old["previous"]:
            check(
                c.execute(
                    "UPDATE business_keys SET state='revoked',version=version+1 WHERE id=%s AND state='active' AND expires>now()",
                    (old["previous"],),
                ).rowcount
                == 1,
                "NOT_ACTIVE",
            )
        c.execute("UPDATE business_keys SET state='active',version=%s WHERE id=%s", (n, id))
    elif action == "key.revoke":
        check(old and old["state"] != "revoked", "NOT_ACTIVE")
        c.execute(
            "UPDATE business_keys SET state='revoked',version=version+1 WHERE id=%s OR (previous=%s AND state='pending')",
            (id, id),
        )
    else:
        raise Error("INVALID_INPUT")


def apply(d, actor, runtime=None):
    act = d["action"]
    check(
        act in FIELDS
        and not set(d) - set(FIELDS[act].split()) - {"op_id", "action", "expected_version", "id"}
    )
    op, id, actor = map(ident, (d["op_id"], d["id"], actor))
    ver = d["expected_version"]
    check(type(ver) is int and ver >= 0)
    table = TABLES[act.split(".")[0]]
    fingerprint = mac("op", [actor, d])
    with db() as c:
        lock(c, "management")
        seen = one(c, "SELECT * FROM commands WHERE op=%s", op)
        if seen:
            check(fingerprint == seen["fingerprint"], "CONFLICT")
            return {**seen["result"], "replayed": True}
        old = one(c, f"SELECT * FROM {table} WHERE id=%s FOR UPDATE", id)
        check(ver == (old["version"] if old else 0), "VERSION_CONFLICT")
        token = change(c, d, old, ver + 1, runtime=runtime)
        result = dict(id=id, version=ver + 1, op_id=op)
        c.execute("INSERT INTO commands VALUES(%s,%s,%s)", (op, fingerprint, Jsonb(result)))
        audit(
            c,
            act,
            "OK",
            operation_id=op,
            actor=actor,
            target=id,
            from_version=ver,
            to_version=ver + 1,
            previous=d.get("previous"),
        )
        if token:
            result.update(business_key=token)
        return result
