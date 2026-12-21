"""Local readiness and bounded, scoped operations views. No upstream probes."""

from datetime import datetime

from wkg.domain.common import Error as ControlError
from wkg.domain.common import check, ident
from wkg.domain.grants import fields
from wkg.domain.workspace import instance_id

from . import instances, resources
from .config import ConfigError
from .database import db, mac, one
from .registry import confirmed_base_url, validate_entry
from .registry_source import resolve_registry_source


def coverage(c, actor=None, cid=None):
    rows = c.execute(
        "SELECT id,instance_id,space_ref,proof_ref,binding FROM connections WHERE enabled"
        + (" AND instance_id=%s" if actor else ""),
        (instance_id(),) if actor else (),
    ).fetchall()
    source = resolve_registry_source()
    total = bad = 0
    checked = set()
    for row in rows:
        if cid and row["id"] != cid:
            continue
        if (
            actor
            and "*" not in actor.policy.get("connections", [])
            and row["id"] not in actor.policy.get("connections", [])
        ):
            continue
        total += 1
        try:
            item = validate_entry(source.data.get(row["proof_ref"]))
            check(
                row["binding"] == mac("resource", item)
                and item["instance_id"] == row["instance_id"]
                and item["space_ref"] == row["space_ref"]
            )
            pair = (row["instance_id"], confirmed_base_url(item))
            if pair not in checked:
                instances.available(c, *pair)
                checked.add(pair)
        except (
            ValueError,
            KeyError,
            TypeError,
            AttributeError,
            RuntimeError,
            OSError,
            ConfigError,
            ControlError,
        ):
            bad += 1
    return total, bad


def metrics(actor, d):
    fields(d, "", "minutes connection_id")
    minutes = d.get("minutes", 5)
    check(type(minutes) is int and 1 <= minutes <= 1440)
    actor.require("instances", instance_id())
    with db() as c:
        cid = ident(d["connection_id"]) if "connection_id" in d else None
        if cid:
            resources.connection(actor, c, cid)
        total, bad = coverage(c, actor, cid)
        ids = [cid] if cid else actor.policy.get("connections", [])
        check(isinstance(ids, list), "SCOPE_DENIED")
        counts = one(
            c,
            """SELECT count(*) requests,
          count(*) FILTER (WHERE data->>'code'='SCOPE_INCOMPLETE') incomplete,
          count(*) FILTER (WHERE data->>'code' LIKE 'UPSTREAM_%%') upstream_errors,
          count(*) FILTER (WHERE data->>'code'='SUBMISSION_UNKNOWN') unknown_submissions,
          coalesce(max((data->>'duration_ms')::int),0) max_ms
          FROM events WHERE stamp>=clock_timestamp()-(%s*interval '1 minute')
          AND data->>'stage'='end' AND data->>'channel'='business'
          AND data ? 'duration_ms' AND data->>'instance_id'=%s
          AND (data->>'connection_id'=ANY(%s::text[]) OR %s)""",
            minutes,
            instance_id(),
            ids,
            "*" in ids,
        )
        unknown = 0
        if one(c, "SELECT 1 FROM receipts WHERE state IN ('SENDING','UNKNOWN') LIMIT 1"):
            domains = c.execute(
                """SELECT DISTINCT g.subject_id,k.app,g.id,g.connection_id
                FROM business_keys k JOIN grants g ON k.grant_id=g.id JOIN connections t
                ON t.id=g.connection_id WHERE t.instance_id=%s AND (t.id=ANY(%s::text[]) OR %s)""",
                (instance_id(), ids, "*" in ids),
            ).fetchall()
            refs = [
                mac("domain", [r["subject_id"], r["app"], r["id"], r["connection_id"]])
                for r in domains
            ]
            unknown = one(
                c,
                "SELECT count(*) n FROM receipts WHERE state IN ('SENDING','UNKNOWN') AND domain=ANY(%s::text[])",
                refs,
            )["n"]
    return dict(
        instance_id=instance_id(),
        minutes=minutes,
        connections=total,
        unavailable=bad,
        open_unknown_now=unknown,
        degraded=bool(
            bad
            or unknown
            or counts["incomplete"]
            or counts["upstream_errors"]
            or counts["unknown_submissions"]
        ),
        **counts,
    )


def events(actor, d):
    fields(d, "", "connection_id subject_id app code request_id operation_id after limit since until")
    n = d.get("limit", 50)
    after = d.get("after", 0)
    check(type(n) is int and 1 <= n <= 200 and type(after) is int and 0 <= after < 2**63)
    where = ["seq>%s", "data->>'instance_id'=%s"]
    values = [after, instance_id()]
    for k in ("subject_id", "app", "code", "request_id", "operation_id"):
        if k in d:
            where.append(f"data->>'{k}'=%s")
            values.append(ident(d[k]))
    for k, op in (("since", ">="), ("until", "<")):
        if k in d:
            t = datetime.fromisoformat(d[k])
            check(t.tzinfo)
            where.append(f"stamp{op}%s")
            values.append(t)
    with db() as c:
        if "connection_id" in d:
            resources.connection(actor, c, d["connection_id"])
            where.append("data->>'connection_id'=%s")
            values.append(d["connection_id"])
            for key, scope in (
                ("app", "apps"),
                ("subject_id", "subjects"),
            ):
                allowed = actor.policy.get(scope, [])
                if "*" not in allowed:
                    where.append(f"(data->>'{key}' IS NULL OR data->>'{key}'=ANY(%s::text[]))")
                    values.append(allowed)
        else:
            where.append("data->>'actor'=%s")
            values.append(actor.name)
        rows = c.execute(
            "SELECT seq,data FROM events WHERE " + " AND ".join(where) + " ORDER BY seq LIMIT %s",
            [*values, n],
        ).fetchall()
    keys = "ts request_id operation_id action protocol code stage duration_ms app subject_id connection_id grant_version connection_version from_version to_version"
    items = [dict(seq=r["seq"], **{k: r["data"].get(k) for k in keys.split()}) for r in rows]
    return dict(items=items, after=items[-1]["seq"] if items else after)
