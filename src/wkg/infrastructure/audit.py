"""Transactional audit chain and backup verification."""
from psycopg.types.json import Jsonb

from wkg.domain.common import check, now, uid

from .database import lock, mac, one


def head(c):
    return one(c, "SELECT seq,checksum FROM events ORDER BY seq DESC LIMIT 1") or {
        "seq": 0,
        "checksum": "0" * 64,
    }


def audit(c, action, code, p=None, stage="end", **fields):
    p = p or {}
    event = {
        k: p.get(k)
        for k in (
            "request_id",
            "subject_id",
            "app",
            "grant_id",
            "connection_id",
            "key_id",
            "grant_version",
            "credential_version",
            "instance_id",
            "space_ref",
            "connection_version",
            "protocol",
            "billing_ref",
            "billing_revision",
            "allocation_ref",
        )
    }
    event.update(
        action=action,
        code=code,
        stage=stage,
        channel="business" if p else "management",
        ts=now().isoformat(),
    )
    event.update(fields)
    if not event["request_id"]:
        event["request_id"] = uid()
    event.setdefault("operation_id", event["request_id"])
    lock(c, "audit")
    prev = head(c)
    seq = prev["seq"] + 1
    c.execute(
        "INSERT INTO events(seq,data,checksum) VALUES(%s,%s,%s)",
        (seq, Jsonb(event), mac("event", [prev["checksum"], seq, event])),
    )


def verify_chain(c, checkpoint=None):
    last = "0" * 64
    seq = 0
    for row in c.execute("select * from events order by seq"):
        seq += 1
        last = mac("event", [last, seq, row["data"]])
        check(row["seq"] == seq and row["checksum"] == last, "AUDIT_GAP")
        if checkpoint and checkpoint["seq"] == seq:
            check(last == checkpoint["checksum"], "CHECKPOINT_MISMATCH")
    check(not checkpoint or seq >= checkpoint["seq"], "STALE_BACKUP")
    return {"seq": seq, "checksum": last}
