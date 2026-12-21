"""Rotate the upstream credential without changing downstream keys or grants.

A durable pre-dispatch marker forbids a second issuance after an unknown outcome.
New secrets go only to a distinct private registry slot. The connection row is the
authority for which slot is live. Retirement requires a separate authorization.
"""

from datetime import datetime

from wkg.domain.common import check, ident
from wkg.domain.grants import fields
from wkg.domain.workspace import (
    _capabilities,
    _issue_scope,
    _remote_matches,
    api_key_name,
    instance_id,
    parse_email_input,
)

from . import admin_auth, control, governance, instances, models, resources, workspace
from .database import db, live, lock, mac, one
from .registry import bound

CONFLICT = "KEY_RECONCILIATION_REQUIRED"


def validate(rt, manager, email, item, permit):
    remote = manager.workspace.remote
    user, tenant, cross, _ = remote.resolve(rt.parsed, rt.transport, False, email)
    check(cross and (user, tenant) == (item["user_id"], item["space_ref"]), "IDENTITY_CONFLICT")
    rows, mode, cross = remote.inspect_keys(rt.parsed, rt.transport, False, tenant)
    check(mode == item["identity_mode"] == "tenant" and cross, CONFLICT)
    name = item.get("managed_name", api_key_name(rt.parsed))
    hit = [x for x in rows if x["name"] == name]
    check(len(hit) == 1 and _remote_matches(item, hit[0], permit.record), CONFLICT)
    row = hit[0]
    check(row.get("api_key") == item["api_key"], CONFLICT)
    check(
        remote._probe_key(
            rt.parsed, item["api_key"], rt.transport, False, tenant, _issue_scope(permit.record)
        ),
        CONFLICT,
    )
    return row


def own(c, actor, d):
    con = resources.connection(actor, c, ident(d["connection_id"]))
    check(con["enabled"], "ACCESS_DENIED")
    item = bound({**con, "subject_id": None})
    check(
        item.get("purpose") == "gateway"
        and item.get("identity_mode") == "tenant"
        and item.get("user_id")
        and item.get("key_id"),
        CONFLICT,
    )
    child = one(
        c,
        "SELECT * FROM workspace_ops WHERE instance_id=%s AND space_ref=%s AND purpose='gateway' AND user_id=%s",
        instance_id(),
        con["space_ref"],
        item["user_id"],
    )
    check(
        child
        and child["stage"] == "CONFIRMED"
        and child["candidate_ref"] == con["proof_ref"]
        and child["connection_id"] == con["id"]
        and workspace.paired(item, child),
        CONFLICT,
    )
    return con, item, governance.impact(c, actor, con)


def cleanup(path, state, con, item):
    if state.get("stage") not in {"SWITCHED", "RETIRING"}:
        return
    with workspace._FileLock(str(path) + ".lock"):
        entries = workspace._load_registry(path)
        check(state["new"] == item["key_id"] and entries.get(con["proof_ref"]) == item, CONFLICT)
        stale = state["previous"]
        candidate = state["candidate"]
        if stale not in entries and candidate not in entries:
            return
        check(
            stale not in entries or mac("resource", entries[stale]) == state["old_binding"], CONFLICT
        )
        check(candidate not in entries or entries[candidate] == dict(item, candidate=True), CONFLICT)
        entries.pop(stale, None)
        entries.pop(candidate, None)
        try:
            workspace._write_private(path, entries)
        except OSError:
            check(False, "RECONCILE_REQUIRED")


def operate(manager, actor, action, d):
    preview = action == "space_key.preview"
    fields(d, "email connection_id" + ("" if preview else " op_id expected_version key_id"))
    email = parse_email_input({"email": d["email"]})
    actor.require("emails", email)
    rt = manager.runtime("read" if preview else action)
    check(rt.registry, "REGISTRY_REQUIRED")
    permit = manager.workspace.policy.preflight(
        rt.path, rt.run, rt.approval_path, action="read" if preview else action
    )
    check(permit.parsed == rt.parsed, "CONFIG_DRIFT")
    with db() as c:
        con, item, links = own(c, actor, d)
    tenant = con["space_ref"]
    check(tenant.isdecimal() and int(tenant) > 0 and str(int(tenant)) == tenant, CONFLICT)
    check(item["base_url"].rstrip("/") == rt.parsed["normalized_base_url"], "CONFIG_DRIFT")
    cid = con["id"]
    journal = control.ref("rotation", instance_id(), cid)
    with workspace.target_lock(rt.registry, tenant, item["user_id"]):
        with db() as c:
            con, item, links = own(c, actor, d)
            state = control.read(c, journal) or {}
            if not preview:
                check(
                    permit.record.get("credential_target")
                    == dict(connection_id=cid, key_id=d["key_id"]),
                    "SCOPE_DENIED",
                )
                replay = control.begin(c, actor, action, d)
                if replay:
                    cleanup(rt.registry, state, con, item)
                    return replay
        ver = con["version"]

        def guard():
            permit.recheck()
            check(instances.same_runtime(rt), "CONFIG_DRIFT")
            check(admin_auth.refresh(actor).policy == actor.policy, "SCOPE_DENIED")
            with db() as c:
                live(c)
                check(own(c, actor, d) == (con, item, links), "VERSION_CONFLICT")

        guard()
        if not preview:
            check(control.version(d) == ver, "VERSION_CONFLICT")
            kid = ident(d["key_id"])
            check(kid.isdecimal() and str(int(kid)) == kid and int(kid) > 0, CONFLICT)

        if not preview:
            cleanup(rt.registry, state, con, item)
        row = validate(rt, manager, email, item, permit)
        if preview:
            return dict(
                connection_id=cid,
                version=ver,
                key_id=item["key_id"],
                secret_version=item["secret_version"],
                state=state.get("stage", "ACTIVE"),
                retired_key_id=state.get("old", {}).get("id"),
                **links,
            )
        op = d["op_id"]
        tag = mac(
            "rotation-intent",
            [
                action,
                actor.name,
                instance_id(),
                d,
                permit.record["issue_scope"],
                _capabilities(permit.record),
            ],
        )
        if action == "space_key.revoke":
            old = state.get("old")
            check(
                state.get("stage") in ("SWITCHED", "RETIRING")
                and old
                and old["id"] == kid
                and kid != item["key_id"]
                and state["new"] == item["key_id"],
                CONFLICT,
            )
            if state["stage"] == "RETIRING":
                check(tag == state["retire_intent"], "RECONCILE_REQUIRED")

            def before_delete(before):
                check(state["stage"] == "SWITCHED", "KEY_REVOKE_UNKNOWN")
                check(
                    before["name"] == old["name"]
                    and before.get("api_key")
                    and mac("retired", before["api_key"]) == old["verifier"],
                    CONFLICT,
                )
                guard()
                with db() as c:
                    check(
                        not control.begin(c, actor, action, d, reserve=True), "IDEMPOTENCY_CONFLICT"
                    )
                    check(own(c, actor, d) == (con, item, links), "VERSION_CONFLICT")
                    control.put(
                        c, journal, actor.name, dict(state, stage="RETIRING", retire_intent=tag)
                    )

            manager.workspace.remote.retire(rt, email, item, old, before_delete)
            guard()
            with db() as c:
                control.begin(c, actor, action, d)
                check(own(c, actor, d) == (con, item, links), "VERSION_CONFLICT")
                control.put(c, journal, actor.name, dict(stage="ACTIVE"))
                return control.finish(
                    c,
                    actor,
                    action,
                    d,
                    dict(op_id=op, version=ver, retired_key_id=kid, code="SPACE_KEY_REVOKED"),
                )
        check(kid == item["key_id"], CONFLICT)
        check({"provision", "bind"} <= set(permit.record["actions"]), "SCOPE_DENIED")
        if state.get("stage") == "ISSUING":
            check(state["intent"] == tag, "RECONCILE_REQUIRED")
        else:
            check(state.get("stage", "ACTIVE") == "ACTIVE", "RECONCILE_REQUIRED")
        # Never adopt another application's key. Provision a new version with an unguessable suffix.
        name = api_key_name(rt.parsed)[:39] + "-r-" + tag[:20]
        ref = "rot-" + tag[:36]
        candidate = "candidate-" + tag[:36]
        expiration = row["expires_at"]
        until = None
        if expiration:
            dt = datetime.fromisoformat(str(expiration).replace("Z", "+00:00"))
            check(dt.tzinfo and not dt.microsecond, CONFLICT)
            until = int(dt.timestamp())
        if state.get("stage") == "ISSUING":
            saved = workspace._load_registry(rt.registry).get(candidate)
            check(saved and state.get("proof") == workspace.issuance_tag(saved), "PROVISION_UNKNOWN")
            new = dict(saved)
            del new["candidate"]
        else:

            def reserve():
                guard()
                with db() as c:
                    check(
                        not control.begin(c, actor, action, d, reserve=True), "IDEMPOTENCY_CONFLICT"
                    )
                    check(own(c, actor, d) == (con, item, links), "VERSION_CONFLICT")
                    control.put(c, journal, actor.name, dict(stage="ISSUING", intent=tag))

            code, response = manager.workspace.remote.issue(
                {**rt.parsed, "WEKNORA_API_KEY_NAME": name},
                rt.transport,
                False,
                tenant,
                item["user_id"],
                _capabilities(permit.record),
                _issue_scope(permit.record),
                before_post=reserve,
                email=email,
                expires=until,
            )
            check(code == "ISSUED", code)
            new = dict(
                item,
                api_key=response["token"],
                key_id=str(response["id"]),
                secret_version=item["secret_version"] + 1,
                managed_name=name,
            )
            check(
                new["key_id"] != kid
                and new["api_key"] != item["api_key"]
                and new["key_id"].isdecimal(),
                CONFLICT,
            )
            saved = dict(new, candidate=True)
            workspace._merge_registry(rt.registry, {candidate: saved})
            with db() as c:
                control.put(
                    c,
                    journal,
                    actor.name,
                    dict(stage="ISSUING", intent=tag, proof=workspace.issuance_tag(saved)),
                )
        guard()
        checked = validate(rt, manager, email, new, permit)
        check(checked["expires_at"] == expiration, CONFLICT)
        guard()
        workspace._merge_registry(rt.registry, {ref: new}, previous_entry=(candidate, saved))
        # Locked readback and version checks immediately precede the atomic cutover.
        with db() as c:
            control.begin(c, actor, action, d)
            lock(c, models.scope(instance_id(), tenant))
            check(own(c, actor, d) == (con, item, links), "VERSION_CONFLICT")
            check(workspace._load_registry(rt.registry).get(ref) == new, CONFLICT)
            guard()
            check(
                c.execute(
                    """UPDATE connections SET proof_ref=%s,binding=%s,version=version+1
                WHERE id=%s AND version=%s AND enabled""",
                    (ref, mac("resource", new), cid, ver),
                ).rowcount
                == 1,
                "VERSION_CONFLICT",
            )
            check(
                c.execute(
                    """UPDATE workspace_ops SET key_id=%s,remote_ref=%s,candidate_ref=%s,version=version+1,
                updated=now() WHERE connection_id=%s AND key_id=%s AND stage='CONFIRMED'""",
                    (new["key_id"], workspace.issuance_tag(new), ref, cid, kid),
                ).rowcount
                == 1,
                CONFLICT,
            )
            old = dict(id=kid, name=row["name"], verifier=mac("retired", item["api_key"]))
            state = dict(
                stage="SWITCHED",
                old=old,
                new=new["key_id"],
                previous=con["proof_ref"],
                candidate=candidate,
                old_binding=con["binding"],
            )
            control.put(c, journal, actor.name, state)
            prior = control.read(c, control.ref("rollover", instance_id(), cid, ver))
            control.put(
                c,
                control.ref("rollover", instance_id(), cid, ver + 1),
                actor.name,
                {"start": prior["start"] if prior else ver},
            )
            result = control.finish(
                c,
                actor,
                action,
                d,
                dict(
                    op_id=op,
                    code="SPACE_KEY_SWITCHED",
                    version=ver + 1,
                    key_id=new["key_id"],
                    retired_key_id=kid,
                ),
            )
        cleanup(rt.registry, state, dict(con, proof_ref=ref), new)
        return result
