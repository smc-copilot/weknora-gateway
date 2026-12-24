"""Employee service. Verify an existing document library and one app-specific grant."""

from wkg.domain.common import check, ident
from wkg.domain.employee import library
from wkg.domain.workspace import instance_id


def configure(flow, client, target):
    service = flow.manager.models
    p = flow.p
    desired = {k: p[k] for k in ("subject_id", "revision")}
    row = service.store.current(*target[:2])
    if row and row["state"] == "CONFIGURED":
        check(
            all(row[k] == v for k, v in desired.items())
            and row["credential_tag"] == flow.meta["provider"]
            and row["progress"]["specs"] == flow.specs,
            "MODEL_CONFLICT",
        )
        return service.status(flow.actor.name, target, client)
    check(flow.secret, "MODEL_KEY_REQUIRED")
    return service.configure(
        flow.actor.name,
        target,
        {
            **desired,
            "email": flow.email,
            "op_id": flow.child("models"),
            "api_key": flow.secret,
        },
        flow.template,
        client,
    )


def ensure_library(flow, client, ids):
    p, meta = flow.p, flow.meta
    kb = library(client.libraries(), p, flow.tenant, ids, flow.user)
    check(kb, "TARGET_INVALID")
    check(kb == meta.get("kb", kb), "KB_CONFLICT")
    meta["kb"] = kb
    flow.checkpoint("IN_PROGRESS")
    return kb


def deliver(flow):
    p, meta = flow.p, flow.meta
    cid, version = meta["connection"], meta["version"]
    flow.step = "SUBJECT"
    flow.subject()
    flow.step = "MODELS"
    with flow.manager.remote.models(flow.rt, flow.email) as (target, client):
        check(target == (instance_id(), flow.tenant, flow.user), "IDENTITY_CONFLICT")
        client.before_write = flow.guard
        models = configure(flow, client, target)
        check(models["complete"] and models["confirmed_defaults"] == 4, "MODEL_DRIFT")
        flow.step = "LIBRARY"
        kb = ensure_library(flow, client, models["model_ids"])
    flow.guard()
    flow.step = "GRANT"
    flow.command(
        "grant.publish",
        p["grant_id"],
        0,
        subject_id=p["subject_id"],
        connection_id=cid,
        allow_read=True,
        allow_write=True,
        allow_shared_read=False,
        kb_scope_mode="selected",
        allowed_kb_ids=[kb],
        default_write_kb_id=kb,
        expires_at=p["expires_at"],
    )
    flow.step = "DELIVERY"
    flow.validate_access(kb)
    issued = flow.command(
        "key.issue",
        p["key_id"],
        0,
        app_instance=p["app_instance"],
        grant_id=p["grant_id"],
        recipient_ref=p["recipient_ref"],
        read_only=False,
        limit_ids=[kb],
        expires_at=p["expires_at"],
    )
    ready, key_version = flow.validate_access(kb, issued=True)
    return dict(
        operation_id=flow.op,
        code="BUSINESS_READY" if ready else "DELIVERY_PENDING",
        complete=ready,
        connection_ref=cid,
        connection_version=version,
        subject_id=p["subject_id"],
        grant_id=p["grant_id"],
        key_id=ident(issued["id"]),
        app_instance=p["app_instance"],
        recipient_ref=p["recipient_ref"],
        key_version=key_version,
        default_write_kb_id=kb,
        model_revision=p["revision"],
        knowledge_write_authorized=ready,
    ), issued.get("business_key")


def configure_personal(flow):
    """Model rollout never selects, creates or changes a knowledge base."""
    flow.step = "MODELS"
    service = flow.manager.models
    with flow.manager.remote.models(flow.rt, flow.email) as (target, client):
        check(target == (instance_id(), flow.tenant, flow.user), "IDENTITY_CONFLICT")
        client.before_write = flow.guard
        with service.store.exclusive(*target[:2]):
            row = service.store.current(*target[:2])
            n = 1 if not row else row["revision"] + int(row["state"] == "CONFIGURED")
            body = dict(
                subject_id=flow.p["subject_id"],
                email=flow.email,
                api_key=flow.secret,
                op_id=flow.child("models-" + str(n)),
            )
            result = service.converge_locked(flow.actor.name, target, body, flow.template, client)
            check(result["complete"] and result["confirmed_defaults"] == 4, "MODEL_DRIFT")
            flow.check_binding()
            service.verify_locked(flow.actor.name, target, result, client)
            return result["revision"]
