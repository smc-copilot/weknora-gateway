"""Checkpoints survive crashes and do not contain vendor credentials."""

import os
from contextlib import contextmanager

from dotenv import dotenv_values
from psycopg.types.json import Jsonb

from wkg.domain.common import check, uid
from wkg.infrastructure.audit import audit
from wkg.infrastructure.database import db, live, lock, mac, one

from .config import _check_file, _reject_duplicate_and_ambiguous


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
        "MODEL_EMBEDDING_CONFIG",
    ):
        value = values.get(name)
        if not value and name in (
            "MODEL_PROVIDER",
            "MODEL_EMBEDDING_DIMENSION",
            "MODEL_EMBEDDING_CONFIG",
        ):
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


def provider_tag(secret):
    return mac("provider", secret)


def begin(actor, target, body, desired):
    i, t, user = target
    op = body["op_id"]
    revision = body["revision"]
    tag = provider_tag(body["api_key"])
    fp = mac("model-operation", [actor, target, body, desired])
    subject = body["subject_id"]
    with db() as c:
        live(c)
        lock(c, "model-enrolment")
        check(
            not one(
                c,
                """SELECT 1 FROM model_rollouts WHERE
                (credential_tag=%s OR (instance_id=%s AND user_id=%s))
                AND (instance_id,space_ref)<>(%s,%s)""",
                tag,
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
                """SELECT 1 FROM grants g JOIN connections c ON c.id=g.connection_id
                    WHERE c.instance_id=%s AND c.space_ref=%s AND g.enabled AND g.subject_id<>%s""",
                i,
                t,
                subject,
            ),
            "BINDING_CONFLICT",
        )
        row = latest(c, i, t)
        if row:
            check(row["user_id"] == user and row["subject_id"] == subject, "BINDING_CONFLICT")
            if row["revision"] == revision:
                check(row["fingerprint"] == fp and row["operation_id"] == op, "IDEMPOTENCY_CONFLICT")
                # Resume an interrupted pre-upgrade refresh whose checkpoints had no prior spec.
                p = row["progress"]
                if revision > 1 and row["state"] == "CONFIGURING" and "previous_specs" not in p:
                    previous = one(
                        c,
                        """SELECT progress FROM model_rollouts WHERE
                       instance_id=%s AND space_ref=%s AND revision=%s AND subject_id=%s
                       AND user_id=%s AND state='CONFIGURED'""",
                        i,
                        t,
                        revision - 1,
                        subject,
                        user,
                    )
                    check(previous, "RECONCILE_REQUIRED")
                    p["previous_specs"] = previous["progress"]["specs"]
                return row
            check(row["state"] != "CONFIGURING", "RECONCILE_REQUIRED")
        check(revision == (row["revision"] + 1 if row else 1), "VERSION_CONFLICT")
        check(
            not one(c, "SELECT 1 FROM model_rollouts WHERE operation_id=%s", op),
            "IDEMPOTENCY_CONFLICT",
        )
        progress = {"ids": {}, "markers": {}, "done": [], "snapshots": {}, "specs": desired}
        if row:
            prev = row["progress"]
            progress.update(
                ids=prev["ids"], markers=prev["markers"], snapshots=prev.get("snapshots", {})
            )
            progress["previous_specs"] = prev.get("specs", {})
            progress["rotate_secret"] = row["credential_tag"] != tag
            check(set(prev["ids"]) <= set(desired), "MODEL_TOPOLOGY_CONFLICT")
        for role in desired:
            progress["markers"].setdefault(role, "wkg-" + uid())
        result = one(
            c,
            """INSERT INTO model_rollouts(instance_id,space_ref,revision,user_id,subject_id,
                    operation_id,fingerprint,credential_tag,state,progress)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,'CONFIGURING',%s) RETURNING *""",
            i,
            t,
            revision,
            user,
            subject,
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
            instance_id=i,
            model_revision=revision,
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
            instance_id=row["instance_id"],
            model_revision=row["revision"],
            space_ref=row["space_ref"],
            subject_id=row["subject_id"],
        )
    row["state"] = state
