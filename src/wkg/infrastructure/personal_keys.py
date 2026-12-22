"""Personal key custody. A disabled grant prevents all business access before scope is known."""

import hmac

from cryptography.fernet import InvalidToken

from wkg.domain.common import Error, check
from wkg.domain.grants import expiry
from wkg.domain.workspace import instance_id

from . import commands, control, identity
from .audit import audit
from .database import crypt, db, live, lock, mac, one
from .registry import bound


def _row(c, table, name):
    return one(c, f"SELECT * FROM {table} WHERE id=%s FOR UPDATE", name)


def _event(c, flow, action, kid):
    audit(
        c,
        action,
        "OK",
        actor=flow.actor.name,
        operation_id=flow.op,
        target=kid,
        instance_id=instance_id(),
        subject_id=flow.p["subject_id"],
        connection_id=flow.meta["connection"],
    )


def _create(c, flow, state):
    p = flow.p
    sid, gid, kid = p["subject_id"], p["grant_id"], p["key_id"]
    sub = flow.check_subject(c)
    if not sub:
        commands.change(
            c,
            dict(
                action="subject.sync",
                id=sid,
                kind="person",
                source=p["source"],
                external_id=p["employee_ref"],
            ),
            None,
            1,
            None,
            None,
        )
        commands.change(
            c, dict(action="subject.enable", id=sid), _row(c, "subjects", sid), 2, None, None
        )
    else:
        check(sub["enabled"], "ACCESS_DENIED")
    check(not _row(c, "grants", gid) and not _row(c, "business_keys", kid), "RESOURCE_CONFLICT")
    until = expiry(p["expires_at"])
    # NULL alone would mean all libraries. The disabled flag and the read-only key
    # must both change in the same transaction as the exact, probed library scope.
    c.execute(
        """INSERT INTO grants(id,subject_id,connection_id,allow_write,allow_shared_read,
               allowed,default_kb,expires,enabled,version)
               VALUES(%s,%s,%s,false,false,NULL,NULL,%s,false,1)""",
        (gid, sid, flow.meta["connection"], until),
    )
    token = commands.issue_key(
        c, kid, gid, p["app_instance"], p["recipient_ref"], None, True, until, None, 1, state="active"
    )
    _event(c, flow, "employee.key.issue", kid)
    state.update(key_id=kid, kb=None, cipher=crypt("employee-key").encrypt(token.encode()).decode())


def _migrate(c, flow, state):
    """One-time hash-only replacement. No repair path for corrupted or revoked custody."""
    p = flow.p
    rows = c.execute(
        """SELECT actor, result FROM resource_operations
        WHERE status='DONE' AND result->>'code'='BUSINESS_READY'
        AND result->'_control'->>'action'='employee.onboard'
        AND result->'_control'->>'instance'=%s AND result->'_control'->>'email'=%s
        AND result->>'key_id'=%s""",
        (instance_id(), flow.meta["email"], p["key_id"]),
    ).fetchall()
    check(rows, "RECONCILE_REQUIRED")
    for row in rows:
        r = row["result"]
        check(row["actor"] == flow.actor.name, "SCOPE_DENIED")
        check(
            r["_control"]["employee"] == flow.meta["employee"]
            and r["tenant_id"] == flow.tenant
            and r["user_id"] == flow.user
            and r["connection_ref"] == flow.meta["connection"]
            and all(r[k] == p[k] for k in ("subject_id", "grant_id", "app_instance", "recipient_ref"))
            and r["default_write_kb_id"] == rows[0]["result"]["default_write_kb_id"],
            "BINDING_CONFLICT",
        )
    old = _row(c, "business_keys", p["key_id"])
    check(
        old
        and old["state"] == "active"
        and old["grant_id"] == p["grant_id"]
        and old["app"] == p["app_instance"]
        and old["recipient"] == p["recipient_ref"]
        and old["expires"] == expiry(p["expires_at"])
        and not one(
            c, "SELECT 1 FROM business_keys WHERE previous=%s AND state='pending'", old["id"]
        ),
        "DELIVERY_UNKNOWN",
    )
    kb = rows[0]["result"]["default_write_kb_id"]
    check(old["limits"] == [kb] and not old["read_only"], "GRANT_CONFLICT")
    # Never invalidate a working legacy key on a model-only request.
    if flow.action == "employee.models":
        state.update(key_id=old["id"], kb=kb)
        return
    kid = flow.child("legacy-key")
    check(not _row(c, "business_keys", kid), "RECONCILE_REQUIRED")
    token = commands.change(
        c,
        dict(action="key.rotate", id=kid, previous=old["id"], expires_at=p["expires_at"]),
        None,
        1,
        None,
        flow.manager.commands.probe,
    )
    commands.change(
        c,
        dict(action="key.acknowledge", id=kid, recipient_ref=p["recipient_ref"]),
        _row(c, "business_keys", kid),
        2,
        None,
        None,
    )
    _event(c, flow, "employee.key.replace_legacy", kid)
    state.update(key_id=kid, kb=kb, cipher=crypt("employee-key").encrypt(token.encode()).decode())


def _validate(c, flow, state):
    p = flow.p
    check(
        state["owner"] == flow.actor.name
        and state["employee"] == flow.meta["employee"]
        and state["email"] == flow.meta["email"],
        "SCOPE_DENIED",
    )
    check(
        state["binding"]
        == [
            flow.user,
            flow.tenant,
            flow.meta["connection"],
            p["subject_id"],
            p["grant_id"],
            p["app_instance"],
            p["recipient_ref"],
        ],
        "BINDING_CONFLICT",
    )
    sub = flow.check_subject(c)
    check(sub and sub["enabled"], "ACCESS_DENIED")
    grant = _row(c, "grants", p["grant_id"])
    key = _row(c, "business_keys", state["key_id"])
    kb = state["kb"]
    scope = [kb] if kb else None
    check(
        grant
        and grant["subject_id"] == sub["id"]
        and grant["connection_id"] == flow.meta["connection"]
        and not grant["allow_shared_read"]
        and grant["allow_write"] == bool(kb)
        and grant["enabled"] == bool(kb)
        and grant["default_kb"] == kb
        and grant["allowed"] == scope
        and grant["expires"] == expiry(p["expires_at"]),
        "GRANT_CONFLICT",
    )
    check(
        key
        and key["state"] == "active"
        and hmac.compare_digest(state["digest"], key["digest"])
        and key["grant_id"] == grant["id"]
        and key["app"] == p["app_instance"]
        and key["recipient"] == p["recipient_ref"]
        and key["limits"] == scope
        and key["read_only"] == (not kb)
        and key["expires"] == grant["expires"],
        "DELIVERY_UNKNOWN",
    )
    if kb:
        identity.resolve(c, kid=key["id"], locked=True)
    return key, grant


def _publish(c, flow, state, grant, key, kb):
    p = flow.p
    check(not state["kb"] and grant["version"] == key["version"] == 1, "GRANT_CONFLICT")
    # The disabled reservation was locked and validated above. Run the same catalog,
    # writable-target and expiry checks as grant.publish before enabling it.
    request = dict(
        action="grant.publish",
        id=grant["id"],
        subject_id=p["subject_id"],
        connection_id=grant["connection_id"],
        allow_read=True,
        allow_write=True,
        allow_shared_read=False,
        kb_scope_mode="selected",
        allowed_kb_ids=[kb],
        default_write_kb_id=kb,
        expires_at=p["expires_at"],
    )
    c.execute("UPDATE grants SET enabled=true WHERE id=%s", (grant["id"],))
    commands.change(c, request, _row(c, "grants", grant["id"]), 2, None, flow.manager.commands.probe)
    c.execute(
        "UPDATE business_keys SET limits=%s,read_only=false,version=version+1 WHERE id=%s",
        ([kb], key["id"]),
    )
    state["kb"] = kb
    _event(c, flow, "employee.key.scope", key["id"])
    _validate(c, flow, state)


def custody(flow, *, kb=None):
    """Lock, check authority and commit the key digest, encrypted copy and grant together."""
    flow.guard()
    p = flow.p
    ref = control.ref("personal-key", instance_id(), flow.meta["employee"])
    with db() as c:
        live(c)
        lock(c, "management")
        conn = commands.active(c, "connections", flow.meta["connection"])
        check(
            conn["instance_id"] == instance_id()
            and conn["space_ref"] == flow.tenant
            and conn["version"] == flow.meta["version"]
            and bound({**conn, "subject_id": p["subject_id"]}).get("user_id") == flow.user,
            "BINDING_CONFLICT",
        )
        state = control.read(c, ref)
        if state is None:
            state = dict(
                owner=flow.actor.name,
                employee=flow.meta["employee"],
                email=flow.meta["email"],
                binding=[
                    flow.user,
                    flow.tenant,
                    conn["id"],
                    p["subject_id"],
                    p["grant_id"],
                    p["app_instance"],
                    p["recipient_ref"],
                ],
            )
            if _row(c, "business_keys", p["key_id"]):
                _migrate(c, flow, state)
            else:
                check(not kb and not flow.legacy_ready, "RECONCILE_REQUIRED")
                _create(c, flow, state)
            state["digest"] = _row(c, "business_keys", state["key_id"])["digest"]
            if "cipher" in state:
                control.put(c, ref, flow.actor.name, state)
        key, grant = _validate(c, flow, state)
        if kb:
            check(not state["kb"] or kb == state["kb"], "KB_CONFLICT")
            if not state["kb"]:
                _publish(c, flow, state, grant, key, kb)
                control.put(c, ref, flow.actor.name, state)
        flow.guard()
        if flow.action == "employee.ensure":
            try:
                token = crypt("employee-key").decrypt(state["cipher"].encode()).decode("ascii")
            except (InvalidToken, KeyError, ValueError, AttributeError):
                raise Error("CUSTODY_CONFLICT") from None
            check(hmac.compare_digest(mac("key", token), key["digest"]), "CUSTODY_CONFLICT")
            _event(c, flow, "employee.key.read", key["id"])
            return token
        return state["kb"]
