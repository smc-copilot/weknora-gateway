"""Local, single-employee scope conversion. Never calls WeKnora or exports credentials."""

import argparse
import json

from wkg.domain.common import Error, check, ident

from . import control
from .audit import audit
from .database import db, live, lock, mac, one, schema
from .registry import bound


def change_scope(employee_no, instance="primary", action="preview", expected=None):
    """Only a template-issued, independently owned personal Key is eligible."""
    check(action in ("preview", "apply", "rollback"), "INVALID_INPUT")
    ident(employee_no)
    ident(instance)
    check(schema()["version"] == 7, "MIGRATION_REQUIRED")
    tag = mac("employee", [instance, employee_no])
    ref = control.ref("personal-key", instance, tag)
    suffix = mac("personal-id", [instance, employee_no])[:32]
    with db() as c:
        if action == "preview":
            c.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        else:
            lock(c, "management")
        live(c)
        state = control.read(c, ref)
        check(state and state.get("employee") == tag and state.get("cipher"), "RECONCILE_REQUIRED")
        user, space, cid, sid, gid, app, recipient = state["binding"]
        kid = state["key_id"]
        check(
            (sid, gid, kid, app)
            == ("person-" + suffix, "grant-" + suffix, "key-" + suffix, "personal"),
            "BINDING_CONFLICT",
        )

        def row(table, obj):
            result = one(
                c,
                f"SELECT * FROM {table} WHERE id=%s" + ("" if action == "preview" else " FOR UPDATE"),
                obj,
            )
            check(result, "BINDING_CONFLICT")
            return result

        subject = row("subjects", sid)
        conn = row("connections", cid)
        grant = row("grants", gid)
        key = row("business_keys", kid)
        item = bound({**conn, "subject_id": sid})
        pair = control.read(c, control.ref("employee-number", instance, employee_no.casefold()))
        check(
            pair
            and pair.get("number") == mac("number", employee_no)
            and pair.get("owner") == state["owner"]
            and pair.get("email") == state.get("email"),
            "BINDING_CONFLICT",
        )
        pending = grant["scope_kind"] == "legacy" and state["kb"] is None
        check(
            subject["enabled"]
            and subject["kind"] == "person"
            and subject["external_id"] == employee_no
            and conn["enabled"]
            and (conn["instance_id"], conn["space_ref"]) == (instance, space)
            and item.get("user_id") == user
            and item.get("purpose") == "gateway"
            and grant["subject_id"] == sid
            and grant["connection_id"] == cid
            and grant["enabled"] == (not pending)
            and grant["allow_write"] == (not pending)
            and key["state"] == "active"
            and key["grant_id"] == gid
            and key["app"] == app
            and key["recipient"] == recipient
            and key["read_only"] == pending
            and key["digest"] == state["digest"]
            and grant["expires"] == key["expires"]
            and one(c, "SELECT 1 FROM business_keys WHERE id=%s AND expires>now()", kid)
            and not one(c, "SELECT 1 FROM business_keys WHERE grant_id=%s AND id<>%s", gid, kid)
            and one(
                c,
                "SELECT 1 FROM workspace_ops WHERE connection_id=%s AND instance_id=%s AND user_id=%s AND space_ref=%s AND stage='CONFIRMED' AND purpose='gateway' AND key_id=%s",
                cid,
                instance,
                user,
                space,
                str(item["key_id"]),
            ),
            "BINDING_CONFLICT",
        )
        binding = one(c, "SELECT * FROM employee_grant_binding WHERE grant_id=%s", gid)
        dynamic = grant["scope_kind"] == "employee_dynamic"
        versions = [grant["version"], key["version"], conn["version"], subject["version"]]
        previous = state.get("conversion")
        if dynamic:
            check(
                binding
                and (binding["upstream_user_id"], binding["space_ref"], binding["instance_id"])
                == (user, space, instance)
                and state.get("policy") == "employee_dynamic"
                and state["kb"] is None
                and grant["allow_shared_read"]
                and grant["default_kb"] is None
                and grant["allowed"] is None
                and key["limits"] is None,
                "GRANT_CONFLICT",
            )
        else:
            kb = state["kb"]
            check(
                not binding
                and (pending or kb)
                and not state.get("policy")
                and grant["default_kb"] == kb
                and grant["allowed"] == key["limits"] == (None if pending else [kb])
                and not grant["allow_shared_read"]
                and (
                    versions[:2] == ([1, 1] if pending else [2, 2])
                    or state.get("rollback_versions") == versions
                ),
                "GRANT_CONFLICT",
            )
        result = dict(
            mode=grant["scope_kind"],
            space=space,
            versions=versions,
            access_ready=not pending,
            previous_default=state.get("kb") or (previous or {}).get("kb"),
            changed=False,
            remote_checked=False,
        )
        if action == "preview":
            return result
        check(expected is not None, "VERSION_CONFLICT")
        if (action == "apply") == dynamic:
            check(
                (previous or {}).get("source") == expected and previous.get("post") == versions
                if dynamic
                else state.get("rollback_versions") == versions
                and state.get("rollback_source") == expected,
                "VERSION_CONFLICT",
            )
            return result
        check(versions == expected, "VERSION_CONFLICT")
        new = [versions[0] + 1, versions[1] + 1, *versions[2:]]
        if action == "apply":
            state.update(
                policy="employee_dynamic", kb=None, conversion=dict(kb=kb, source=versions, post=new)
            )
            c.execute(
                "INSERT INTO employee_grant_binding VALUES (%s,%s,%s,%s,1)",
                (gid, instance, space, user),
            )
            default = None
            scope = None
            mode = "employee_dynamic"
        else:
            check(previous and previous["post"] == versions, "VERSION_CONFLICT")
            default = previous["kb"]
            scope = [default] if default else None
            state.pop("conversion")
            state.pop("policy")
            state.update(kb=default, rollback_versions=new, rollback_source=versions)
            c.execute("DELETE FROM employee_grant_binding WHERE grant_id=%s", (gid,))
            mode = "legacy"
        active = action == "apply" or default is not None
        c.execute(
            """UPDATE grants SET enabled=%s,allow_write=%s,scope_kind=%s,allow_shared_read=%s,allowed=%s,default_kb=%s,
                     version=version+1 WHERE id=%s""",
            (active, active, mode, action == "apply", scope, default, gid),
        )
        c.execute(
            "UPDATE business_keys SET read_only=%s,limits=%s,version=version+1 WHERE id=%s",
            (not active, scope, kid),
        )
        control.put(c, ref, state["owner"], state)
        audit(
            c,
            "employee.scope." + action,
            "OK",
            target=gid,
            instance_id=instance,
            space_ref=space,
            grant_version=new[0],
        )
        return dict(result, mode=mode, versions=new, changed=True, access_ready=active)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("preview", "apply", "rollback"))
    p.add_argument("employee_no")
    p.add_argument("--instance", default="primary")
    p.add_argument("--expected", nargs=4, type=int)
    args = p.parse_args()
    try:
        print(json.dumps(change_scope(**vars(args))))
    except Error as exc:
        raise SystemExit(exc.code) from None
    except Exception:
        raise SystemExit("SCOPE_OPERATION_FAILED") from None


if __name__ == "__main__":
    main()
