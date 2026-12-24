import secrets

from psycopg.types.json import Jsonb

from wkg.domain.common import Error, check, ident, now
from wkg.domain.grants import FIELDS, TABLES, effective, expiry, ids, scope_spec  # noqa: F401
from wkg.domain.workspace import instance_id
from wkg.infrastructure.audit import audit
from wkg.infrastructure.database import db, lock, mac, one
from wkg.infrastructure.registry import registry


def active(c, table, id):
    row = one(c, f"SELECT * FROM {table} WHERE id=%s FOR SHARE", ident(id))
    check(
        row and row["enabled"] and (not row.get("expires") or row["expires"] > now()), "ACCESS_DENIED"
    )
    return row


def issue_key(c, id, gid, app, recipient, limits, ro, until, previous, n, *, state="pending"):
    token = "wkg_" + secrets.token_urlsafe(32)
    c.execute(
        "INSERT INTO business_keys VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
        (id, mac("key", token), gid, app, recipient, limits, ro, until, state, previous, n),
    )
    return token


def change(c, d, old, n, runtime, probe):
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
        if (runtime or {}).get("workspace_op"):
            from .database import live

            live(c)
            runtime["recheck"]()
            check(
                binding == runtime["expected_binding"]
                and not one(
                    c,
                    "SELECT 1 FROM connections WHERE proof_ref=%s OR (instance_id=%s AND space_ref=%s)",
                    ref,
                    inst,
                    space,
                ),
                "BINDING_CONFLICT",
            )
            changed = c.execute(
                """UPDATE workspace_ops SET stage='COMMITTED',connection_id=%s,
                 candidate_ref=%s,updated=now(),version=version+1
                 WHERE operation_id=%s AND instance_id=%s AND user_id=%s AND space_ref=%s
                 AND key_id=%s AND stage='KEY_STORED' AND connection_id IS NULL""",
                (id, ref, runtime["workspace_op"], inst, item["user_id"], space, item["key_id"]),
            )
            check(changed.rowcount == 1, "BINDING_CONFLICT")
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
        check(not old or old["scope_kind"] == "legacy", "GRANT_CONFLICT")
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
        shared, write, scope = scope_spec(d)
        bases = probe({**con, "subject_id": sid}, shared, write, runtime=runtime)
        target = d.get("default_write_kb_id")
        effective(bases, scope, write, target)
        c.execute(
            """INSERT INTO grants(id,subject_id,connection_id,allow_write,allow_shared_read,allowed,default_kb,expires,enabled,version) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,true,%s)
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
        check(g.get("scope_kind", "legacy") == "legacy" or action == "key.rotate", "GRANT_CONFLICT")
        active(c, "subjects", g["subject_id"])
        con = active(c, "connections", g["connection_id"])
        if limits:
            bases = probe(
                {**con, "subject_id": g["subject_id"]}, g["allow_shared_read"], runtime=runtime
            )
            check(
                set(limits) <= bases.keys()
                and (not g["allowed"] or set(limits) <= set(g["allowed"])),
                "ACCESS_DENIED",
            )
        until = expiry(d["expires_at"])
        check(until and (not g["expires"] or until <= g["expires"]), "EXPIRED")
        return issue_key(c, id, gid, app, recipient, limits, ro, until, previous, n)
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


def transact(d, actor, probe, runtime=None, guard=None):
    op, id, act, ver = d["op_id"], d["id"], d["action"], d["expected_version"]
    table = TABLES[act.split(".")[0]]
    fingerprint = mac("op", [actor, d])
    with db() as c:
        lock(c, "management")
        if guard:
            guard(c, d)
        seen = one(c, "SELECT * FROM commands WHERE op=%s", op)
        if seen:
            check(fingerprint == seen["fingerprint"], "CONFLICT")
            return {**seen["result"], "replayed": True}
        old = one(c, f"SELECT * FROM {table} WHERE id=%s FOR UPDATE", id)
        check(ver == (old["version"] if old else 0), "VERSION_CONFLICT")
        token = change(c, d, old, ver + 1, runtime, probe)
        result = dict(id=id, version=ver + 1, op_id=op)
        c.execute("INSERT INTO commands VALUES(%s,%s,%s)", (op, fingerprint, Jsonb(result)))
        audit(
            c,
            act,
            "OK",
            operation_id=op,
            actor=actor,
            target=id,
            instance_id=instance_id() if guard else None,
            from_version=ver,
            to_version=ver + 1,
            previous=d.get("previous"),
        )
        if token:
            result.update(business_key=token)
        return result
