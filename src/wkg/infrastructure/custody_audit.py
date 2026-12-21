"""Read-only local custody audit. No WeKnora calls, writes, or secret output."""

from __future__ import annotations

import os
from pathlib import Path

import psycopg
from psycopg.rows import dict_row

from wkg.domain.common import Error, ident
from wkg.domain.workspace import PURPOSE, _managed_entry
from wkg.infrastructure.billing import latest, matching
from wkg.infrastructure.database import mac, setting
from wkg.infrastructure.registry import bound, confirmed_base_url
from wkg.infrastructure.registry_source import resolve_registry_source
from wkg.infrastructure.workspace import issuance_tag


def _blank():
    return dict(
        db_target_match=None,
        registry_source="UNSET",
        same_store=None,
        business_chain_match=None,
        bound_ok=None,
        managed_match_count=None,
        same_entry=None,
        binding_match=None,
        pending_state=None,
        history_coverage=None,
        model_state=None,
        billing_route_match=None,
        remote_checked=False,
        consistency="UNKNOWN",
        reason_codes=[],
        code="UNKNOWN",
    )


def _connect():
    dsn = setting("WKG_DATABASE_URL")
    if not dsn:
        raise Error("DATABASE_REQUIRED")
    conn = psycopg.connect(
        dsn,
        row_factory=dict_row,
        connect_timeout=4,
        options="-c statement_timeout=10000 -c lock_timeout=4000 -c timezone=UTC -c search_path=public",
    )
    conn.execute("BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY")
    return conn


def _snapshot(conn, key_id):
    target = conn.execute("""SELECT current_database() AS name, current_setting('cluster_name') AS cluster,
           host(inet_server_addr()) AS server,inet_server_port() AS port,version,ready,master_check
           FROM wkg_schema""").fetchone()
    if not target:
        raise Error("DATABASE_REQUIRED")
    target["expected"] = (
        target["name"] == os.getenv("WKG_AUDIT_DATABASE", conn.info.dbname)
        and target["cluster"] == os.getenv("WKG_AUDIT_CLUSTER", target["cluster"])
        and target["server"] == os.getenv("WKG_AUDIT_SERVER", target["server"])
        and (
            not target["server"]
            or (target["server"] == conn.info.hostaddr and target["port"] == conn.info.port)
        )
        and target["master_check"] == mac("schema", 1)
        and target["version"] == 5
        and target["ready"]
    )
    row = conn.execute(
        """SELECT k.id,k.version,k.state,k.app,k.expires>now() AS key_live,
        g.id AS grant_id,g.enabled AS grant_enabled,g.version AS grant_version,
        (g.expires IS NULL OR g.expires>now()) AS grant_live,s.id AS subject_id,
        s.version AS subject_version,s.enabled AS subject_enabled,c.id AS connection_id,
        c.enabled AS connection_enabled,c.version AS connection_version,c.instance_id,
        c.space_ref,c.proof_ref,c.binding
        FROM business_keys k JOIN grants g ON g.id=k.grant_id
        JOIN subjects s ON s.id=g.subject_id JOIN connections c ON c.id=g.connection_id
        WHERE k.id=%s""",
        (key_id,),
    ).fetchone()
    if not row:
        raise Error("NOT_FOUND")
    pair = (row["instance_id"], row["space_ref"])
    conns = conn.execute(
        """SELECT id,version,enabled FROM connections WHERE
         instance_id=%s AND space_ref=%s ORDER BY id""",
        pair,
    ).fetchall()
    ops = conn.execute(
        """SELECT operation_id,stage,version,user_id,key_id,candidate_ref,connection_id,remote_ref
         FROM workspace_ops WHERE instance_id=%s AND space_ref=%s AND purpose=%s
         ORDER BY operation_id""",
        (*pair, PURPOSE),
    ).fetchall()
    parents = conn.execute(
        """SELECT op,status,updated FROM resource_operations
        WHERE result->>'connection_ref'=%s OR (result->'_control'->>'instance'=%s
        AND result->>'tenant_id'=%s) ORDER BY op""",
        (row["connection_id"], *pair),
    ).fetchall()
    model = latest(conn, *pair)
    routes = conn.execute(
        """SELECT * FROM usage_routes WHERE connection_id=%s AND subject_id=%s
        ORDER BY connection_version,revision""",
        (row["connection_id"], row["subject_id"]),
    ).fetchall()
    return target, row, conns, ops, parents, model, routes


def _check(report, source, snap, expected):
    target, key, conns, ops, parents, model, routes = snap
    reasons = report["reason_codes"]
    report["db_target_match"] = target["expected"]
    if not target["expected"]:
        reasons.append("DB_TARGET_MISMATCH")
    report["business_chain_match"] = bool(
        key["state"] == "active"
        and key["app"]
        and all(
            key[k]
            for k in (
                "key_live",
                "grant_live",
                "grant_enabled",
                "subject_enabled",
                "connection_enabled",
            )
        )
    )
    if not report["business_chain_match"]:
        reasons.append("BUSINESS_CHAIN_INVALID")
    if len(conns) != 1 or (expected is not None and str(expected) != key["space_ref"]):
        reasons.append("BINDING_CONFLICT")
    report["pending_state"] = any(
        r["stage"] not in ("CONFIRMED", "CONNECTION_BOUND") for r in ops
    ) or any(r["status"] not in ("DONE", "REJECTED") for r in parents)
    if report["pending_state"]:
        reasons.append("PENDING_OPERATION")
    report["history_coverage"] = bool(ops or parents)
    report["model_state"] = model["state"] if model else "UNCONFIGURED"
    report["billing_route_match"] = (
        any(
            r["connection_version"] == key["connection_version"]
            and (
                matching(r, model) and model["state"] == "CONFIGURED" if model else r["revision"] == 0
            )
            for r in routes
        )
        if routes
        else None
    )
    ref = key["proof_ref"]
    item = source.data.get(ref)
    if not isinstance(item, dict):
        item = {}
    missing = [
        f
        for f in (
            "user_id",
            "purpose",
            "key_id",
            "secret_version",
            "identity_mode",
            "instance_id",
            "space_ref",
            "api_key",
        )
        if not item.get(f)
    ]
    if missing:
        report["missing_fields"] = missing
        reasons.append("LEGACY_METADATA_INCOMPLETE" if item else "PROOF_MISSING")
    if (
        item
        and not missing
        and any(
            not isinstance(item[k], str) or not item[k].strip() or not item[k].isprintable()
            for k in (
                "user_id",
                "key_id",
                "purpose",
                "identity_mode",
                "instance_id",
                "space_ref",
                "api_key",
            )
        )
    ):
        reasons.append("MANAGED_ENTRY_MISMATCH")
    if type(item.get("candidate", False)) is not bool or item.get("candidate"):
        reasons.append("CANDIDATE_ONLY")
    if type(item.get("secret_version")) is not int or item.get("secret_version", 0) < 1:
        reasons.append("SECRET_VERSION_INVALID")
    relevant = {
        k: v
        for k, v in source.data.items()
        if isinstance(v, dict)
        and str(v.get("space_ref")) == key["space_ref"]
        and v.get("instance_id") == key["instance_id"]
        and v.get("purpose") == PURPOSE
    }
    report["managed_match_count"] = sum(not v.get("candidate") for v in relevant.values())
    if len(relevant) > 1:
        reasons.append("MANAGED_ENTRY_CONFLICT")
    owner = ops[0]["user_id"] if len(ops) == 1 else item.get("user_id")
    selected, managed = (
        _managed_entry(relevant, key["space_ref"], owner) if owner and not missing else (None, None)
    )
    report["same_entry"] = bool(
        managed and selected == ref and managed == item and len(relevant) == 1
    )
    if not report["same_entry"]:
        reasons.append("MANAGED_ENTRY_MISMATCH")
    if len(ops) > 1 or any(
        r["user_id"] != item.get("user_id")
        or r["key_id"] != item.get("key_id")
        or r["connection_id"] != key["connection_id"]
        or r["candidate_ref"] != ref
        or (r["remote_ref"] and r["remote_ref"] != issuance_tag(item))
        for r in ops
    ):
        reasons.append("BINDING_CONFLICT")
    try:
        actual = bound(dict(key, registry_file=source.path))
        confirmed_base_url(actual)
        report["bound_ok"] = actual == item
    except (Error, ValueError, TypeError, KeyError, AttributeError):
        report["bound_ok"] = False
    report["binding_match"] = bool(report["bound_ok"] and key["binding"] == mac("resource", item))
    if not report["binding_match"]:
        reasons.append("BINDING_CONFLICT")


def _file_state(source):
    st = Path(source.path).stat()
    return (source.path, st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, source.data)


def audit_workspace(payload, registry_file=None):
    report = _blank()
    try:
        key_id = ident(payload.get("business_key_id"))
        expected = payload.get("expected_space_ref")
        if set(payload) - {"business_key_id", "expected_space_ref"}:
            raise Error("INPUT_INVALID")
        if expected is not None:
            ident(str(expected))
    except (Error, TypeError, AttributeError):
        report.update(code="INPUT_INVALID", consistency="UNKNOWN")
        return report, 1
    try:
        source = resolve_registry_source(registry_file)
        report["registry_source"] = source.origin
        if source.state not in {"LOADED", "EMPTY"}:
            raise Error(
                {"NOT_FOUND": "REGISTRY_NOT_FOUND", "UNREADABLE": "REGISTRY_UNREADABLE"}.get(
                    source.state, "REGISTRY_REQUIRED"
                )
            )
        before = _file_state(source)
        # Compare only explicitly provided deployment paths. A single observer cannot prove two mounts.
        paths = [os.getenv(k) for k in ("WKG_AUDIT_BUSINESS_REGISTRY", "WKG_AUDIT_ADMIN_REGISTRY")]
        if all(paths):
            report["same_store"] = all(os.path.samefile(source.path, p) for p in paths)
            if not report["same_store"]:
                report["reason_codes"].append("REGISTRY_SOURCE_CONFLICT")
        with _connect() as conn:
            snap = _snapshot(conn, key_id)
            _check(report, source, snap, expected)
        # A repeatable read inside the first transaction cannot observe a racing commit.
        try:
            with _connect() as conn:
                second = _snapshot(conn, key_id)
            unchanged = (
                second == snap and _file_state(resolve_registry_source(registry_file)) == before
            )
        except (OSError, Error, TypeError, psycopg.Error):
            unchanged = False
        if not unchanged:
            # No positive conclusion survives a concurrent change.
            report = _blank()
            report.update(
                code="SNAPSHOT_CHANGED", consistency="UNKNOWN", reason_codes=["SNAPSHOT_CHANGED"]
            )
            return report, 3
    except Error as exc:
        report.update(code=exc.code, reason_codes=[exc.code], consistency="UNKNOWN")
        return report, 3 if exc.code != "DATABASE_REQUIRED" else 1
    except (psycopg.Error, OSError, KeyError, ValueError, TypeError):
        report.update(code="INPUT_OR_STORAGE_ERROR", consistency="UNKNOWN")
        return report, 1
    reasons = list(dict.fromkeys(report["reason_codes"]))
    report.update(
        reason_codes=reasons,
        code=reasons[0] if reasons else "LOCAL_MATCH",
        consistency="INCONSISTENT" if reasons else "LOCAL_MATCH",
    )
    return report, 3 if reasons else 0
