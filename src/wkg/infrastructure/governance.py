"""Versioned, immutable draft snapshots and projections scoped to the caller."""

from wkg.domain.common import check, ident
from wkg.domain.grants import effective, expiry, fields, scope_spec
from wkg.domain.workspace import instance_id

from . import control, resources
from .commands import active
from .database import db, one


def stage(manager, actor, d):
    fields(
        d,
        "op_id id expected_version subject_id connection_id allow_read allow_write allow_shared_read kb_scope_mode",
        "allowed_kb_ids default_write_kb_id expires_at",
    )
    ver = control.version(d)
    gid = ident(d["id"])
    op = ident(d["op_id"])
    check(d["allow_read"] is True)
    actor.require("actions", "grant.preview")
    actor.require("subjects", ident(d["subject_id"]))
    manager.runtime("read")
    shared, write, scope = scope_spec(d)
    expiry(d.get("expires_at"))
    with db() as c:
        conn = resources.connection(actor, c, d["connection_id"])
        existing = control.begin(c, actor, "grant.draft", d)
        if existing:
            return existing
        row = one(c, "SELECT * FROM grants WHERE id=%s", gid)
        check(ver == (row["version"] if row else 0), "VERSION_CONFLICT")
        check(
            not row
            or (
                row["enabled"]
                and row["subject_id"] == d["subject_id"]
                and row["connection_id"] == conn["id"]
            ),
            "BINDING_CONFLICT",
        )
        check(conn["enabled"], "ACCESS_DENIED")
        active(c, "subjects", d["subject_id"])
        bases = manager.commands.probe({**conn, "subject_id": d["subject_id"]}, shared, write)
        valid = effective(bases, scope, write, d.get("default_write_kb_id"))
        control.put(
            c,
            control.ref("draft", instance_id(), actor.name, op),
            actor.name,
            dict(body=d, connection_version=conn["version"]),
        )
        return control.finish(
            c,
            actor,
            "grant.draft",
            d,
            dict(draft_id=op, id=gid, base_version=ver, effective_ids=[x["id"] for x in valid]),
        )


def publish(manager, actor, d):
    fields(d, "op_id draft_id expected_version")
    actor.require("actions", "grant.publish")
    with db() as c:
        row = control.read(c, control.ref("draft", instance_id(), actor.name, ident(d["draft_id"])))
        check(row, "NOT_FOUND")
        body = row["body"]
        actor.require("subjects", body["subject_id"])
        con = resources.connection(actor, c, body["connection_id"])
        check(con["version"] == row["connection_version"], "VERSION_CONFLICT")
        check(control.version(d) >= body["expected_version"], "VERSION_CONFLICT")
        if d["expected_version"] != body["expected_version"]:
            actor.require("actions", "grant.restore")

    def guard(c, command):
        resources.guard(actor, c, command)
        check(
            resources.connection(actor, c, body["connection_id"])["version"]
            == row["connection_version"],
            "VERSION_CONFLICT",
        )

    manager.runtime("read")
    return manager.commands.apply(
        {
            **body,
            "action": "grant.publish",
            "op_id": ident(d["op_id"]),
            "expected_version": d["expected_version"],
        },
        actor.name,
        guard=guard,
    )


def impact(c, actor, con):
    grants = c.execute(
        "SELECT id,subject_id FROM grants WHERE connection_id=%s AND enabled ORDER BY id",
        (con["id"],),
    ).fetchall()
    for row in grants:
        actor.require("subjects", row["subject_id"])
    keys = c.execute(
        """SELECT k.id,k.app FROM business_keys k JOIN grants g ON k.grant_id=g.id
        WHERE g.connection_id=%s AND g.enabled AND k.state IN ('active','pending') ORDER BY k.id""",
        (con["id"],),
    ).fetchall()
    for row in keys:
        actor.require("apps", row["app"])
    return dict(grant_ids=[r["id"] for r in grants], business_key_ids=[r["id"] for r in keys])


def inspect(manager, actor, d):
    fields(d, "connection_id")
    manager.runtime("read")
    with db() as c:
        item = resources.connection(actor, c, d["connection_id"])
        check(item["enabled"], "ACCESS_DENIED")
        links = impact(c, actor, item)
    bases = manager.commands.probe({**item, "subject_id": None})
    return dict(
        connection_id=item["id"],
        version=item["version"],
        instance_id=item["instance_id"],
        visible_count=len(bases),
        **links,
    )
