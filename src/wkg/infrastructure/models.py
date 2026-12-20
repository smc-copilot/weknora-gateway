"""Checkpoints survive crashes and do not contain vendor credentials."""

import os
from contextlib import contextmanager

from dotenv import dotenv_values
from psycopg.types.json import Jsonb

from wkg.domain.common import check, uid
from wkg.infrastructure.audit import audit
from wkg.infrastructure.database import db, live, lock, mac, one

from .billing import check_assignment, latest, scope
from .config import _check_file, _reject_duplicate_and_ambiguous


def template(path):
    text = _check_file(path)
    _reject_duplicate_and_ambiguous(text)
    values = dotenv_values(path, interpolate=False)
    out = {}
    for name in (
        "MODEL_BASE_URL",
        "MODEL_CHAT",
        "MODEL_VISION",
        "MODEL_EMBEDDING",
        "MODEL_RERANK",
        "MODEL_PROVIDER",
        "MODEL_EMBEDDING_DIMENSION",
    ):
        value = values.get(name)
        if not value and name in ("MODEL_PROVIDER", "MODEL_EMBEDDING_DIMENSION"):
            continue
        check(value and os.getenv(name, value) == value, "MODEL_CONFIG_INVALID")
        out[name] = value
    return out


@contextmanager
def exclusive(instance, space):
    with db() as c:
        live(c)
        lock(c, scope(instance, space))
        yield


def current(instance, space):
    with db() as c:
        return latest(c, instance, space)


def begin(actor, target, body, desired):
    i, t, user = target
    op = body["op_id"]
    revision = body["revision"]
    tag = mac("provider", body["api_key"])
    fp = mac("model-operation", [actor, target, body, desired])
    subject = body["subject_id"]
    account, allocation = body["billing_ref"], body["allocation_ref"]
    with db() as c:
        live(c)
        lock(c, "model-enrolment")
        check_assignment(c, i, t, body)
        check(
            not one(
                c,
                """SELECT 1 FROM model_rollouts WHERE
                (credential_tag=%s OR allocation_ref=%s OR billing_ref=%s OR (instance_id=%s AND user_id=%s))
                AND (instance_id,space_ref)<>(%s,%s)""",
                tag,
                allocation,
                account,
                i,
                user,
                i,
                t,
            ),
            "CREDENTIAL_REUSED",
        )
        check(
            not one(
                c,
                """SELECT 1 FROM model_rollouts WHERE allocation_ref=%s AND
                     (credential_tag<>%s OR billing_ref<>%s)""",
                allocation,
                tag,
                account,
            ),
            "CONFLICT",
        )
        row = latest(c, i, t)
        if row:
            check(row["user_id"] == user and row["subject_id"] == subject, "BINDING_CONFLICT")
            if row["revision"] == revision:
                check(row["fingerprint"] == fp and row["operation_id"] == op, "IDEMPOTENCY_CONFLICT")
                return row
            check(row["state"] != "CONFIGURING", "RECONCILE_REQUIRED")
        check(revision == (row["revision"] + 1 if row else 1), "VERSION_CONFLICT")
        check(
            not one(c, "SELECT 1 FROM model_rollouts WHERE operation_id=%s", op),
            "IDEMPOTENCY_CONFLICT",
        )
        progress = {"ids": {}, "markers": {}, "done": [], "snapshots": {}}
        if row:
            prev = row["progress"]
            progress.update(
                ids=prev["ids"], markers=prev["markers"], snapshots=prev.get("snapshots", {})
            )
            check(set(prev["ids"]) == set(desired), "MODEL_TOPOLOGY_CONFLICT")
        for role in desired:
            progress["markers"].setdefault(role, "wkg-" + uid())
        result = one(
            c,
            """INSERT INTO model_rollouts(instance_id,space_ref,revision,user_id,subject_id,
                    billing_ref,allocation_ref,operation_id,fingerprint,credential_tag,state,progress)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,'CONFIGURING',%s) RETURNING *""",
            i,
            t,
            revision,
            user,
            subject,
            account,
            allocation,
            op,
            fp,
            tag,
            Jsonb(progress),
        )
        audit(
            c,
            "model.begin",
            "CONFIGURING",
            actor=actor,
            operation_id=op,
            space_ref=t,
            subject_id=subject,
            billing_revision=revision,
        )
        return result


def save(actor, row, state):
    with db() as c:
        check(
            c.execute(
                """UPDATE model_rollouts SET progress=%s,state=%s,updated=now()
                       WHERE operation_id=%s AND fingerprint=%s AND state=%s""",
                (
                    Jsonb(row["progress"]),
                    state,
                    row["operation_id"],
                    row["fingerprint"],
                    row["state"],
                ),
            ).rowcount
            == 1,
            "VERSION_CONFLICT",
        )
        audit(
            c,
            "model.checkpoint",
            state,
            actor=actor,
            operation_id=row["operation_id"],
            billing_revision=row["revision"],
            space_ref=row["space_ref"],
            subject_id=row["subject_id"],
        )
    row["state"] = state
