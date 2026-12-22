"""Trusted HR import for one operator. Secrets and private file paths are not profile data."""

from wkg.domain.common import check, clean_json, compact, ident
from wkg.domain.employee import profile
from wkg.domain.grants import Actor, fields
from wkg.domain.workspace import instance_id, parse_email_input

from . import control
from .admin_auth import onboarding_target
from .database import crypt, db, one
from .enrollment import account_guard, email_tag
from .enrollment import control as metadata


def extend(actor, target, p):
    policy = dict(actor.policy)
    for key, row in (("onboarding_targets", target), ("employee_profiles", p)):
        existing = policy.get(key, [])
        check(
            not any(
                r.get("employee_ref") == row["employee_ref"]
                or (key == "onboarding_targets" and r.get("email") == target["email"])
                for r in existing
            ),
            "EMPLOYEE_PROFILE_CONFLICT",
        )
        policy[key] = [*existing, row]
    return Actor(actor.name, policy, target["email"])


def by_tag(actor, tag, *, facade=False):
    with db() as c:
        info = control.read(c, control.ref("directory", instance_id(), tag))
    if not info:
        return actor
    check(info["owner"] == actor.name, "SCOPE_DENIED")
    if not facade:
        actor.require("actions", "employee.sync")
    data = clean_json(crypt("directory").decrypt(info["payload"].encode()))
    email = data["target"]["email"]
    check(email_tag(email) == tag, "IDENTITY_CONFLICT")
    actor.require("emails", email)
    actor.require("recipients", data["profile"]["recipient_ref"])
    actor.require("sources", data["profile"]["source"])
    return extend(actor, data["target"], data["profile"])


def trusted(actor, email):
    return by_tag(actor, email_tag(email))


def refresh_secret(actor, email, subject_id):
    from pathlib import Path

    from .employee import provider_key

    scoped = trusted(actor, email)
    refs = [
        row.get("employee_ref")
        for row in scoped.policy.get("onboarding_targets") or []
        if isinstance(row, dict) and row.get("email") == email
    ]
    check(len(refs) == 1 and isinstance(refs[0], str), "MODEL_KEY_REQUIRED")
    profiles = [
        row
        for row in scoped.policy.get("employee_profiles") or []
        if isinstance(row, dict) and row.get("employee_ref") == refs[0]
    ]
    check(len(profiles) == 1, "MODEL_KEY_REQUIRED")
    check(profiles[0].get("subject_id") == subject_id, "BINDING_CONFLICT")
    path = profiles[0].get("model_key_file")
    check(isinstance(path, str) and Path(path).is_absolute(), "MODEL_KEY_REQUIRED")
    secret = provider_key({"model_key_file": path}, {})
    check(secret, "MODEL_KEY_REQUIRED")
    return secret


def sync(manager, actor, d):
    fields(d, "op_id expected_version target profile")
    n = control.version(d)
    op = ident(d["op_id"])
    target = d["target"]
    fields(target, "email employee_ref username target_ref create_if_missing")
    check(type(target["create_if_missing"]) is bool)
    email = parse_email_input({"email": target["email"]})
    actor.require("emails", email)
    actor.require("actions", "employee.onboard")
    p = d["profile"]
    check(isinstance(p, dict) and "model_key_file" not in p and "upgrade_key_id" not in p)
    check(p.get("employee_ref") == ident(target["employee_ref"]), "IDENTITY_CONFLICT")
    actor.require("sources", p.get("source"))
    actor.require("recipients", p.get("recipient_ref"))
    if target["create_if_missing"]:
        actor.require("actions", "user.create")
    cfg = manager.runtime("employee.onboard")
    permit = manager.workspace.policy.preflight(
        cfg.path, cfg.run, cfg.approval_path, action="employee.onboard"
    )
    candidate = extend(actor, target, p)
    check(
        onboarding_target(candidate, email, permit.record["target_ref"]) == target,
        "WAIT_TRUSTED_USERNAME",
    )
    profile(candidate, target, permit.record)
    meta = metadata(email, target, "employee.sync")
    key = control.ref("directory", instance_id(), meta["email"])
    emp = control.ref("person", instance_id(), meta["employee"])
    with account_guard(op, meta), db() as c:
        replay = control.begin(c, actor, "employee.sync", d)
        if replay:
            return replay
        check(
            not control.read(c, control.ref("employee-email", instance_id(), email.casefold()))
            and not control.read(
                c, control.ref("employee-number", instance_id(), target["username"].casefold())
            ),
            "IDENTITY_CONFLICT",
        )
        old = control.read(c, key)
        other = control.read(c, emp)
        check(not other or other["key"] == key, "IDENTITY_CONFLICT")
        check(n == (old["version"] if old else 0), "VERSION_CONFLICT")
        if old:
            check(old["owner"] == actor.name, "SCOPE_DENIED")
            prior = clean_json(crypt("directory").decrypt(old["payload"].encode()))
            check(
                prior["target"] == target
                and all(
                    prior["profile"][k] == p[k]
                    for k in (
                        "source",
                        "subject_id",
                        "employee_ref",
                        "recipient_ref",
                        "app_instance",
                    )
                ),
                "IDENTITY_CONFLICT",
            )
        check(
            not one(
                c,
                """SELECT 1 FROM resource_operations WHERE result->'_control'->>'email'=%s
            AND status NOT IN ('REJECTED','WAITING','DONE')""",
                meta["email"],
            ),
            "RECONCILE_REQUIRED",
        )
        permit.recheck()
        payload = (
            crypt("directory").encrypt(compact(dict(target=target, profile=p)).encode()).decode()
        )
        control.put(c, key, actor.name, dict(owner=actor.name, version=n + 1, payload=payload))
        control.put(c, emp, actor.name, dict(key=key))
        return control.finish(
            c,
            actor,
            "employee.sync",
            d,
            dict(op_id=op, version=n + 1, employee_ref=target["employee_ref"]),
        )


def check_refresh(manager, actor, rt, data, template):
    from .admin_auth import refresh
    from .instances import same_runtime

    current = refresh(actor)
    check(current.policy == actor.policy, "SCOPE_DENIED")
    check(
        same_runtime(rt)
        and manager.runtime("model.configure").parsed == rt.parsed
        and manager.models.store.template(rt.path) == template,
        "CONFIG_DRIFT",
    )
    check(
        refresh_secret(current, data["email"], data["subject_id"]) == data["api_key"],
        "MODEL_CREDENTIAL_CONFLICT",
    )
