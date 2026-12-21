"""Versioned control records in the schema 005 operation journal.
The ':' namespace cannot be submitted as a public operation identifier.
"""

from psycopg.types.json import Jsonb

from wkg.domain.common import check, ident
from wkg.domain.workspace import instance_id

from .audit import audit
from .database import live, lock, mac, one


def ref(kind, *parts):
    return "rm03:" + kind + ":" + mac("control-ref", [kind, *parts])


def read(c, key):
    row = one(c, "SELECT actor, fingerprint, result FROM resource_operations WHERE op=%s", key)
    if not row:
        return None
    check(
        row["fingerprint"] == mac("control-state", [key, row["actor"], row["result"]]),
        "CONTROL_CONFLICT",
    )
    return row["result"]


def put(c, key, owner, result):
    digest = mac("control-state", [key, owner, result])
    c.execute(
        """INSERT INTO resource_operations(op,actor,fingerprint,status,result) VALUES(%s,%s,%s,'RECORDED',%s)
    ON CONFLICT(op) DO UPDATE SET actor=EXCLUDED.actor,fingerprint=EXCLUDED.fingerprint,
      result=EXCLUDED.result,updated=clock_timestamp()""",
        (key, owner, digest, Jsonb(result)),
    )


def begin(c, actor, action, data, *, reserve=False):
    op = ident(data["op_id"])
    live(c)
    lock(c, "management")
    key = ref("action", op)
    signature = mac("control-action", [actor.name, instance_id(), action, data])
    receipt = read(c, key)
    if receipt is not None:
        check(receipt["signature"] == signature, "IDEMPOTENCY_CONFLICT")
        return receipt.get("public")
    if reserve:
        put(c, key, actor.name, dict(signature=signature))
    return None


def finish(c, actor, action, data, public):
    op = data["op_id"]
    put(
        c,
        ref("action", op),
        actor.name,
        dict(
            signature=mac("control-action", [actor.name, instance_id(), action, data]), public=public
        ),
    )
    audit(
        c,
        action,
        "OK",
        actor=actor.name,
        operation_id=op,
        instance_id=instance_id(),
        target=data.get("connection_id") or data.get("id"),
    )
    return public


def follows_rotation(c, cid, original, active):
    # Only a contiguous series of confirmed credential-only changes may advance a binding.
    if original == active:
        return True
    if not isinstance(original, int) or original >= active:
        return False
    edge = read(c, ref("rollover", instance_id(), cid, active))
    return bool(edge and edge["start"] <= original < active)


def version(d):
    n = d["expected_version"]
    check(type(n) is int and 0 <= n < 2**63 - 1)
    return n
