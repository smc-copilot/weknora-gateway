"""LLM gateway attribution. No cost calculation or charge endpoint."""

from contextlib import contextmanager

from wkg.domain.common import check
from wkg.domain.contract import WRITES
from wkg.infrastructure.audit import audit
from wkg.infrastructure.database import db, live, lock, one


def scope(instance, space):
    return f"model-space:{instance}:{space}"


def latest(c, instance, space):
    return one(
        c,
        """SELECT * FROM model_rollouts WHERE instance_id=%s AND space_ref=%s
                   ORDER BY revision DESC LIMIT 1""",
        instance,
        space,
    )


@contextmanager
def admission(p, name):
    if name not in WRITES and name != "search_knowledge":
        yield
        return
    # Block template or account switching through WKG during dispatch.
    with db() as c:
        live(c)
        i, t = p["instance_id"], p["space_ref"]
        c.execute("SELECT pg_advisory_xact_lock_shared(hashtextextended(%s,0))", (scope(i, t),))
        row = latest(c, i, t)
        if row:
            check(
                row["state"] == "CONFIGURED" and row["subject_id"] == p["subject_id"],
                "BILLING_NOT_READY",
            )
        revision = row["revision"] if row else 0
        route = one(
            c,
            """SELECT * FROM usage_routes WHERE connection_id=%s AND subject_id=%s
              AND connection_version=%s AND revision=%s""",
            p["connection_id"],
            p["subject_id"],
            p["connection_version"],
            revision,
        )
        check(route and (not row or matching(route, row)), "BILLING_NOT_READY")
        p.update(
            billing_ref=route["billing_ref"],
            allocation_ref=route["allocation_ref"],
            billing_revision=revision,
        )
        yield


def matching(a, b):
    return all(a[k] == b[k] for k in ("billing_ref", "allocation_ref", "subject_id", "revision"))


def check_assignment(c, instance, space, params):
    # Called under model-enrolment for both legacy and managed assignments.
    for query in (
        """SELECT 1 FROM usage_routes r JOIN connections t ON t.id=r.connection_id
           WHERE (r.billing_ref=%s OR r.allocation_ref=%s)
           AND (t.instance_id,t.space_ref,r.subject_id)<>(%s,%s,%s)""",
        """SELECT 1 FROM model_rollouts WHERE (billing_ref=%s OR allocation_ref=%s)
           AND (instance_id,space_ref,subject_id)<>(%s,%s,%s)""",
    ):
        check(
            not one(
                c,
                query,
                params["billing_ref"],
                params["allocation_ref"],
                instance,
                space,
                params["subject_id"],
            ),
            "CREDENTIAL_REUSED",
        )


def confirm(actor, params, *, instance=None):
    """An authorized operator's reference, not proof of a successful charge."""
    from .registry import bound

    s, cid = params["subject_id"], params["connection_id"]
    with db() as c:
        live(c)
        lock(c, "management")
        item = one(c, "SELECT * FROM connections WHERE id=%s AND enabled FOR SHARE", cid)
        check(item and one(c, "SELECT id FROM subjects WHERE id=%s AND enabled", s), "ACCESS_DENIED")
        check(instance is None or item["instance_id"] == instance, "SCOPE_DENIED")
        resource = bound({**item, "subject_id": s})
        i, t = item["instance_id"], item["space_ref"]
        lock(c, scope(i, t))
        row = latest(c, i, t)
        if row:
            check(
                row["state"] == "CONFIGURED"
                and matching(row, params)
                and row["user_id"] == resource.get("user_id"),
                "BILLING_MISMATCH",
            )
        else:
            check(params["revision"] == 0, "VERSION_CONFLICT")
        lock(c, "model-enrolment")
        check_assignment(c, i, t, params)
        check(item["version"] == params["connection_version"], "VERSION_CONFLICT")
        keys = (
            "connection_id",
            "connection_version",
            "subject_id",
            "revision",
            "billing_ref",
            "allocation_ref",
            "evidence_ref",
        )
        args = tuple(params[k] for k in keys)
        old = one(
            c,
            """SELECT * FROM usage_routes WHERE connection_id=%s AND connection_version=%s
                 AND subject_id=%s AND revision=%s""",
            *args[:4],
        )
        if old:
            check(all(old[k] == params[k] for k in keys), "CONFLICT")
        else:
            c.execute(
                """INSERT INTO usage_routes(connection_id,connection_version,subject_id,revision,billing_ref,allocation_ref,evidence_ref,confirmed_by)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
                (*args, actor),
            )
            audit(c, "billing.confirm", "ATTRIBUTION_RECORDED", actor=actor, target=cid, **params)
        return dict(code="ATTRIBUTION_RECORDED", replayed=bool(old), **params)
