"""Managed instance selection derives exclusively from the authenticated administrator."""

import os
from pathlib import Path

from wkg.domain.common import check, clean_json, ident
from wkg.domain.grants import fields
from wkg.domain.workspace import instance_id

from . import control
from .config import normalize_base_url
from .database import assert_private, db, mac


def descriptor(key):
    if key == "primary":
        return dict(
            env_file=os.getenv("WKG_ADMIN_ENV_FILE"),
            approval_file=os.getenv("WKG_APPROVAL_FILE"),
            base_url=os.getenv("WKG_CONFIRMED_BASE_URL"),
        )
    source = os.getenv("WKG_INSTANCE_CATALOG_FILE")
    check(source, "WAIT_MANUAL_CONFIG")
    path = Path(source)
    check(path.is_file() and not path.is_symlink(), "CONFIG_DRIFT")
    assert_private(path)
    entry = clean_json(path.read_bytes())["instances"].get(ident(key))
    check(isinstance(entry, dict), "SCOPE_DENIED")
    fields(entry, "base_url env_file approval_file")
    for k in ("env_file", "approval_file"):
        check(Path(entry[k]).is_absolute(), "CONFIG_DRIFT")
    check(normalize_base_url(entry["base_url"]), "CONFIG_DRIFT")
    return entry


def same_runtime(rt):
    ensure()
    cfg = descriptor(instance_id())
    return (
        cfg["env_file"] == rt.path
        and (not rt.approval_path or cfg["approval_file"] == rt.approval_path)
        and os.getenv("WKG_REGISTRY") == rt.registry
        and (
            not cfg["base_url"]
            or normalize_base_url(cfg["base_url"]) == rt.parsed["normalized_base_url"]
        )
    )


def current(c, key):
    return control.read(c, control.ref("instance", key))


def available(c, key, base=None, *, management=False):
    row = current(c, key)
    if row is None:
        # Existing CLI-created legacy connections already pin their own endpoint by binding.
        check(
            key == "primary" or (not management and not os.getenv("WKG_INSTANCE_CATALOG_FILE")),
            "INSTANCE_DISABLED",
        )
        return 0
    check(row["enabled"], "INSTANCE_DISABLED")
    if base:
        check(row["pin"] == mac("endpoint", normalize_base_url(base)), "CONFIG_DRIFT")
    return row["version"]


def verify_pin(parsed, *, registered=False):
    with db() as c:
        row = current(c, instance_id())
    if registered:
        # The primary fallback in available() is for existing connections, not enrolment.
        check(row is not None, "CONFIG_DRIFT")
        check(row["enabled"], "INSTANCE_DISABLED")
    if row:
        check(row["pin"] == mac("endpoint", parsed["normalized_base_url"]), "CONFIG_DRIFT")
    return row


def ensure():
    with db() as c:
        available(c, instance_id(), management=True)


def operate(manager, actor, action, d):
    key = instance_id()
    actor.require("instances", key)
    if action == "instance.status":
        fields(d, "")
        with db() as c:
            row = current(c, key)
        return dict(
            instance_id=key,
            registered=bool(row),
            enabled=row["enabled"] if row else key == "primary",
            version=row["version"] if row else 0,
        )
    if action == "instance.probe":
        fields(d, "")
        ensure()
        rt = manager.runtime("read")
        manager.workspace.remote.probe_admin(rt)
        return dict(instance_id=key, verified=True)
    fields(d, "op_id expected_version" + (" enabled" if action == "instance.set" else ""))
    ver = control.version(d)
    if action == "instance.register":
        rt = manager.runtime("read")
        pin = mac("endpoint", rt.parsed["normalized_base_url"])
    with db() as c:
        existing = control.begin(c, actor, action, d)
        if existing:
            return existing
        old = current(c, key)
        check(ver == (old["version"] if old else 0), "VERSION_CONFLICT")
        if action == "instance.register":
            check(not old, "INSTANCE_CONFLICT")
            # URL binding is immutable. A second label cannot claim the registered endpoint.
            from .registry_source import resolve_registry_source

            source = resolve_registry_source()
            for bound in c.execute(
                "SELECT instance_id,proof_ref,binding FROM connections WHERE enabled"
            ).fetchall():
                item = source.data.get(bound["proof_ref"])
                if not item or bound["binding"] != mac("resource", item):
                    check(bound["instance_id"] != key, "KEY_RECONCILIATION_REQUIRED")
                    continue
                same = pin == mac("endpoint", normalize_base_url(item["base_url"]))
                check(same == (bound["instance_id"] == key), "INSTANCE_CONFLICT")
            other = control.read(c, control.ref("origin", pin))
            check(not other or other["id"] == key, "INSTANCE_CONFLICT")
            # Keep the same target when an operator renews H1 or re-enables the instance.
            rt.permit.recheck()
            control.put(c, control.ref("origin", pin), actor.name, {"id": key})
            row = dict(pin=pin, enabled=True, version=1, target_ref=rt.permit.record["target_ref"])
        else:
            check(old and type(d["enabled"]) is bool, "INSTANCE_CONFLICT")
            if d["enabled"]:
                rt = manager.runtime("read")
                check(old["pin"] == mac("endpoint", rt.parsed["normalized_base_url"]), "CONFIG_DRIFT")
            row = {**old, "enabled": d["enabled"], "version": ver + 1}
            if not row["enabled"]:
                c.execute(
                    """DELETE FROM sessions s USING business_keys k, grants g, connections t
                    WHERE s.key_id=k.id AND k.grant_id=g.id AND g.connection_id=t.id AND t.instance_id=%s""",
                    (key,),
                )
        control.put(c, control.ref("instance", key), actor.name, row)
        return control.finish(
            c,
            actor,
            action,
            d,
            dict(instance_id=key, enabled=row["enabled"], version=ver + 1, op_id=d["op_id"]),
        )
