"""Read-only local custody audit. No WeKnora calls, writes, or secret output."""

from __future__ import annotations

import psycopg
from psycopg.rows import dict_row

from wkg.domain.common import Error, ident
from wkg.domain.workspace import PURPOSE, _managed_entry
from wkg.infrastructure.database import mac, setting
from wkg.infrastructure.registry import bound
from wkg.infrastructure.registry_source import resolve_registry_source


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


def audit_workspace(payload, registry_file=None):
    report = _blank()
    try:
        key_id = ident(payload.get("business_key_id"))
    except (Error, TypeError, AttributeError):
        report.update(code="INPUT_INVALID", consistency="UNKNOWN")
        return report, 1
    expected = payload.get("expected_space_ref")
    try:
        source = resolve_registry_source(registry_file)
    except Error as exc:
        report.update(code=exc.code, reason_codes=[exc.code], registry_source="CLI")
        return report, 3
    report["registry_source"] = source.origin
    if source.state not in {"LOADED", "EMPTY"}:
        code = {
            "UNSET": "REGISTRY_REQUIRED",
            "NOT_FOUND": "REGISTRY_NOT_FOUND",
            "UNREADABLE": "REGISTRY_UNREADABLE",
        }.get(source.state, "REGISTRY_REQUIRED")
        report.update(code=code, reason_codes=[code], consistency="UNKNOWN")
        return report, 3
    try:
        with _connect() as conn:
            dbname = conn.execute("SELECT current_database() AS n").fetchone()["n"]
            schema = conn.execute("SELECT version, ready FROM wkg_schema").fetchone()
            report["db_target_match"] = bool(dbname and schema and schema["version"] == 5)
            key = conn.execute(
                """SELECT k.id, k.state, k.expires, g.id grant_id, g.enabled grant_enabled,
                          g.subject_id, g.connection_id, s.enabled subject_enabled, s.id subject_id,
                          c.id connection_id, c.enabled connection_enabled, c.version connection_version,
                          c.instance_id, c.space_ref, c.proof_ref, c.binding
                   FROM business_keys k
                   JOIN grants g ON g.id=k.grant_id
                   JOIN subjects s ON s.id=g.subject_id
                   JOIN connections c ON c.id=g.connection_id
                   WHERE k.id=%s""",
                (key_id,),
            ).fetchone()
            if not key:
                report.update(code="NOT_FOUND", business_chain_match=False, consistency="INCONSISTENT")
                return report, 3
            chain_ok = (
                key["state"] == "active"
                and key["grant_enabled"]
                and key["subject_enabled"]
                and key["connection_enabled"]
            )
            report["business_chain_match"] = chain_ok
            if expected and str(key["space_ref"]) != str(expected):
                report["reason_codes"].append("BINDING_CONFLICT")
            dup = conn.execute(
                """SELECT count(*) AS n FROM connections
                   WHERE instance_id=%s AND space_ref=%s AND enabled""",
                (key["instance_id"], key["space_ref"]),
            ).fetchone()["n"]
            pending = conn.execute(
                """SELECT count(*) AS n FROM workspace_ops
                   WHERE space_ref=%s AND stage NOT IN ('CONNECTION_BOUND','CONFIRMED')""",
                (key["space_ref"],),
            ).fetchone()["n"]
            ops = conn.execute("SELECT count(*) AS n FROM resource_operations").fetchone()["n"]
            models = conn.execute("SELECT count(*) AS n FROM model_rollouts").fetchone()["n"]
            routes = conn.execute(
                """SELECT count(*) AS n FROM usage_routes
                   WHERE connection_id=%s AND subject_id=%s""",
                (key["connection_id"], key["subject_id"]),
            ).fetchone()["n"]
            report["pending_state"] = pending > 0
            report["history_coverage"] = ops > 0 or pending > 0
            report["model_state"] = "CONFIGURED" if models else "UNCONFIGURED"
            report["billing_route_match"] = True if routes else None
            item = source.data.get(key["proof_ref"])
            bound_ok = False
            try:
                bound(
                    dict(
                        proof_ref=key["proof_ref"],
                        binding=key["binding"],
                        instance_id=key["instance_id"],
                        space_ref=key["space_ref"],
                        subject_id=key["subject_id"],
                        registry_file=source.path,
                    )
                )
                bound_ok = True
            except Error:
                bound_ok = False
            report["bound_ok"] = bound_ok
            user_id = (item or {}).get("user_id")
            managed_ref, managed = (None, None)
            if user_id:
                managed_ref, managed = _managed_entry(source.data, str(key["space_ref"]), user_id)
            matches = [
                ref
                for ref, row in source.data.items()
                if isinstance(row, dict)
                and str(row.get("space_ref")) == str(key["space_ref"])
                and row.get("purpose") == PURPOSE
                and not row.get("candidate")
            ]
            report["managed_match_count"] = len(matches) if user_id else (1 if item else 0)
            report["same_entry"] = bool(item) and (
                managed_ref == key["proof_ref"] if user_id else True
            )
            report["binding_match"] = bool(
                item and key["binding"] == mac("resource", item) and bound_ok
            )
            if dup > 1:
                report["reason_codes"].append("BINDING_CONFLICT")
            if not bound_ok:
                report["reason_codes"].append("BINDING_CONFLICT")
            if item and item.get("candidate"):
                report["reason_codes"].append("CANDIDATE_ONLY")
            conn.execute(
                "SELECT version FROM connections WHERE id=%s", (key["connection_id"],)
            )
    except Error as exc:
        report.update(code=exc.code, reason_codes=[exc.code])
        return report, 1
    except Exception:
        report.update(code="INPUT_OR_STORAGE_ERROR")
        return report, 1
    ok = (
        report["db_target_match"]
        and report["business_chain_match"]
        and report["bound_ok"]
        and report["same_entry"]
        and report["binding_match"]
        and not report["reason_codes"]
        and (expected is None or True)
    )
    if expected and "BINDING_CONFLICT" in report["reason_codes"]:
        ok = False
    report["consistency"] = "LOCAL_MATCH" if ok else "INCONSISTENT"
    report["code"] = "LOCAL_MATCH" if ok else (report["reason_codes"][0] if report["reason_codes"] else "INCONSISTENT")
    report["same_store"] = True
    return report, 0 if ok else 3
