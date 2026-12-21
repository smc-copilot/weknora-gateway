import json
import os
from contextlib import contextmanager
from pathlib import Path

import psycopg

from wkg.domain.common import Error, check, uid
from wkg.domain.workspace import PURPOSE, WorkspaceError, _issue_scope, instance_id
from wkg.infrastructure.config import parse_env_file  # noqa:F401
from wkg.infrastructure.database import db, mac, one
from wkg.infrastructure.mapping import load_mapping  # noqa:F401
from wkg.infrastructure.registry_source import resolve_registry_source


class _FileLock:
    def __init__(self, path):
        self.path = Path(path)
        self.fd = None

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.fd = os.open(self.path, os.O_CREAT | os.O_RDWR)
        if os.fstat(self.fd).st_size == 0:
            os.write(self.fd, b"0")
        os.lseek(self.fd, 0, os.SEEK_SET)
        if os.name == "nt":
            import msvcrt

            msvcrt.locking(self.fd, msvcrt.LK_LOCK, 1)
        else:
            import fcntl

            fcntl.flock(self.fd, fcntl.LOCK_EX)
        return self

    def __exit__(self, exc_type, exc, tb):
        if self.fd is None:
            return
        if os.name == "nt":
            import msvcrt

            try:
                msvcrt.locking(self.fd, msvcrt.LK_UNLCK, 1)
            except OSError:
                pass
        else:
            import fcntl

            fcntl.flock(self.fd, fcntl.LOCK_UN)
        os.close(self.fd)
        self.fd = None


def _load_registry(path):
    source = resolve_registry_source(str(path) if path else None)
    if source.state in {"LOADED", "EMPTY"}:
        return dict(source.data)
    if source.state in {"UNSET", "NOT_FOUND"}:
        return {}
    raise Error("REGISTRY_UNREADABLE")


def _write_private(path, payload):
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name(target.name + "." + uid() + ".tmp")
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY
    fd = os.open(tmp, flags, 0o600)
    try:
        with os.fdopen(fd, "wb", closefd=False) as f:
            f.write(json.dumps(payload).encode("utf-8"))
            f.flush()
        os.fsync(fd)
    finally:
        os.close(fd)
    tmp.replace(target)
    from wkg.infrastructure.database import restrict_private

    restrict_private(target)


def _merge_registry(path, updates, deletes=(), *, previous_entry=None):
    with _FileLock(str(path) + ".lock"):
        current = _load_registry(path)
        if previous_entry is not None and current.get(previous_entry[0]) != previous_entry[1]:
            raise WorkspaceError("BINDING_CONFLICT")
        for key in deletes:
            current.pop(key, None)
        for ref, item in updates.items():
            previous = current.get(ref)
            if previous and previous != item:
                raise WorkspaceError("BINDING_CONFLICT")
        current.update(updates)
        _write_private(path, current)
        return current


def issuance_tag(item):
    return mac(
        "workspace-issuance-v1",
        [
            item.get(k)
            for k in (
                "instance_id",
                "base_url",
                "user_id",
                "space_ref",
                "purpose",
                "identity_mode",
                "key_id",
                "secret_version",
                "api_key",
            )
        ],
    )


def paired(item, op):
    if not op or op["key_id"] != item.get("key_id"):
        return False
    return op.get("remote_ref") == issuance_tag(item) if _db_available() else True


def verified_connection(ref, item, op):
    if not _db_available() or not op or op["stage"] != "CONFIRMED" or not paired(item, op):
        return False
    with db() as c:
        c.execute("SET TRANSACTION READ ONLY")
        rows = c.execute(
            "SELECT * FROM connections WHERE instance_id=%s AND space_ref=%s",
            (instance_id(), item["space_ref"]),
        ).fetchall()
        return (
            len(rows) == 1
            and rows[0]["id"] == op["connection_id"]
            and rows[0]["enabled"]
            and rows[0]["proof_ref"] == ref
            and rows[0]["binding"] == mac("resource", item)
        )


def target_exists(tenant_id):
    if has_connection(tenant_id):
        return True
    if not _db_available():
        return False
    with db() as c:
        return bool(
            one(
                c,
                "SELECT 1 FROM workspace_ops WHERE instance_id=%s AND space_ref=%s",
                instance_id(),
                tenant_id,
            )
        )


def has_connection(tenant_id):
    if not _db_available():
        return False
    with db() as c:
        return bool(
            one(
                c,
                "SELECT 1 FROM connections WHERE instance_id=%s AND space_ref=%s",
                instance_id(),
                tenant_id,
            )
        )


def _op_sidecar(registry_file, tenant_id, user_id):
    return Path(str(registry_file) + f".{tenant_id}.{user_id}.op")


def _db_available():
    return bool(os.environ.get("WKG_DATABASE_URL") or os.environ.get("WKG_DATABASE_URL_FILE"))


def _file_ops_allowed(simulate):
    return bool(simulate) and not _db_available()


def _load_op(registry_file, tenant_id, user_id, simulate=False):
    if _db_available():
        with db() as c:
            return one(
                c,
                """SELECT * FROM workspace_ops
                   WHERE instance_id=%s AND user_id=%s AND space_ref=%s AND purpose=%s""",
                instance_id(),
                user_id,
                tenant_id,
                PURPOSE,
            )
    if not _file_ops_allowed(simulate):
        raise WorkspaceError("DATABASE_REQUIRED", status="FAIL", http=1)
    path = _op_sidecar(registry_file, tenant_id, user_id)
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    return None


def _save_op(registry_file, tenant_id, user_id, record, simulate=False):
    record = dict(record)
    record.update(
        instance_id=instance_id(),
        user_id=user_id,
        space_ref=tenant_id,
        purpose=PURPOSE,
    )
    if _db_available():
        with db() as c:
            from wkg.infrastructure.database import lock

            lock(c, f"workspace:{instance_id()}:{user_id}:{tenant_id}:{PURPOSE}")
            current = one(
                c,
                """SELECT * FROM workspace_ops
                   WHERE instance_id=%s AND user_id=%s AND space_ref=%s AND purpose=%s
                   FOR UPDATE""",
                instance_id(),
                user_id,
                tenant_id,
                PURPOSE,
            )
            if not current:
                c.execute(
                    """INSERT INTO workspace_ops(
                           operation_id,instance_id,user_id,space_ref,purpose,stage,key_id,candidate_ref,connection_id,remote_ref,version
                       ) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,1)""",
                    (
                        record["operation_id"],
                        instance_id(),
                        user_id,
                        tenant_id,
                        PURPOSE,
                        record.get("stage"),
                        record.get("key_id"),
                        record.get("candidate_ref"),
                        record.get("connection_id"),
                        record.get("remote_ref"),
                    ),
                )
                return
            if current["operation_id"] != record["operation_id"] and current["stage"] in (
                "ISSUING",
                "PROVISION_UNKNOWN",
            ):
                raise WorkspaceError("PROVISION_UNKNOWN", status="FAIL", http=1)
            if current["operation_id"] != record["operation_id"] and record.get("stage") == "ISSUING":
                raise WorkspaceError("PROVISION_UNKNOWN", status="FAIL", http=1)
            updated = c.execute(
                """UPDATE workspace_ops SET
                       operation_id=%s, stage=%s, key_id=%s, candidate_ref=%s, connection_id=%s, remote_ref=%s,
                       version=version+1, updated=now()
                   WHERE operation_id=%s AND version=%s""",
                (
                    record["operation_id"]
                    if current["stage"] not in ("ISSUING", "PROVISION_UNKNOWN")
                    else current["operation_id"],
                    record.get("stage"),
                    record.get("key_id"),
                    record.get("candidate_ref"),
                    record.get("connection_id"),
                    record.get("remote_ref"),
                    current["operation_id"],
                    current["version"],
                ),
            )
            if updated.rowcount != 1:
                raise WorkspaceError("PROVISION_UNKNOWN", status="FAIL", http=1)
        return
    if not simulate:
        raise WorkspaceError("DATABASE_REQUIRED", status="FAIL", http=1)
    _write_private(_op_sidecar(registry_file, tenant_id, user_id), record)


def _clear_op(registry_file, tenant_id, user_id, simulate=False):
    if _db_available():
        with db() as c:
            c.execute(
                """DELETE FROM workspace_ops
                   WHERE instance_id=%s AND user_id=%s AND space_ref=%s AND purpose=%s""",
                instance_id(),
                user_id,
                tenant_id,
                PURPOSE,
            )
        return
    if not simulate:
        raise WorkspaceError("DATABASE_REQUIRED", status="FAIL", http=1)
    path = _op_sidecar(registry_file, tenant_id, user_id)
    if path.is_file():
        path.unlink()


def _runtime(registry_file, transport, simulate):
    return {"registry_file": str(registry_file), "transport": transport, "simulate": simulate}


def _bind_connection(
    body,
    approval,
    registry_file,
    proof_ref,
    tenant_id,
    transport,
    simulate,
    *,
    apply,
    probe,
    paired_item,
    recheck,
    operation_id,
    finalize=None,
):
    body["connection_ref"] = None
    runtime = _runtime(registry_file, transport, simulate)
    try:
        original = _load_registry(registry_file).get(proof_ref)
        check(original == paired_item and not original.get("candidate"), "BINDING_CONFLICT")
        binding = mac("resource", original)
        visible = probe(
            dict(
                proof_ref=proof_ref,
                binding=binding,
                instance_id=instance_id(),
                space_ref=tenant_id,
                subject_id=original.get("subject_id"),
            ),
            runtime=runtime,
        )
        allowed = _issue_scope(approval)
        check(not allowed or set(visible) <= set(allowed), "SCOPE_INCOMPLETE")
        recheck()
        with db() as c:
            rows = c.execute(
                """SELECT * FROM connections WHERE proof_ref=%s OR
                        (instance_id=%s AND space_ref=%s)""",
                (proof_ref, instance_id(), tenant_id),
            ).fetchall()
            child = one(c, "SELECT * FROM workspace_ops WHERE operation_id=%s", operation_id)
        check(len(rows) <= 1 and child and paired(original, child), "BINDING_CONFLICT")
        old = rows[0] if rows else None
        if old:
            check(
                old["enabled"]
                and old["binding"] == binding
                and old["proof_ref"] == proof_ref
                and child["connection_id"] == old["id"],
                "BINDING_CONFLICT",
            )
            connection_id = old["id"]
            version = old["version"]
        else:
            check(not child["connection_id"] and child["stage"] == "KEY_STORED", "BINDING_CONFLICT")
            connection_id = (
                os.environ.get("WKG_CONNECTION_ID") if instance_id() == "primary" else None
            ) or uid()
            version = 1
            recheck(connection_id)
            runtime.update(
                probed=True, workspace_op=operation_id, expected_binding=binding, recheck=recheck
            )
            apply(
                dict(
                    op_id=operation_id,
                    action="connection.bind",
                    id=connection_id,
                    expected_version=0,
                    proof_ref=proof_ref,
                ),
                approval.get("actor_ref") or "workspace",
                runtime=runtime,
            )
        # The command transaction records COMMITTED. Only a fresh read can confirm this version.
        recheck(connection_id)
        with db() as c:
            row = one(c, "SELECT * FROM connections WHERE id=%s FOR SHARE", connection_id)
            verified = _load_registry(registry_file).get(proof_ref)
            check(
                row
                and row["enabled"]
                and row["version"] == version
                and row["instance_id"] == instance_id()
                and row["space_ref"] == tenant_id
                and row["proof_ref"] == proof_ref
                and row["binding"] == binding
                and verified == original,
                "BINDING_CONFLICT",
            )
            confirmed = c.execute(
                """UPDATE workspace_ops SET stage='CONFIRMED',updated=now(),version=version+1
                 WHERE operation_id=%s AND connection_id=%s AND candidate_ref=%s AND remote_ref=%s
                 AND stage='COMMITTED'""",
                (operation_id, connection_id, proof_ref, issuance_tag(original)),
            )
            if not confirmed.rowcount:
                check(
                    one(
                        c,
                        """SELECT 1 FROM workspace_ops WHERE operation_id=%s AND connection_id=%s
                      AND candidate_ref=%s AND remote_ref=%s AND stage='CONFIRMED'""",
                        operation_id,
                        connection_id,
                        proof_ref,
                        issuance_tag(original),
                    ),
                    "BINDING_CONFLICT",
                )
            if finalize:
                finalize(c, operation_id, connection_id, version, body["key_status"])
        body.update(
            code="CONNECTION_BOUND",
            status="PASS",
            connection_ref=connection_id,
            connection_version=version,
            stage="CONNECTION_BOUND",
        )
        return body, 0
    except (psycopg.Error, OSError):
        body.update(code="CONFIRM_PENDING", status="BLOCKED", stage="CONFIRM", connection_ref=None)
        return body, 3
    except Error as exc:
        if exc.code in ("BINDING_CONFLICT", "VERSION_CONFLICT", "UNAUTHORIZED", "SCOPE_DENIED"):
            body.update(code=exc.code, status="BLOCKED", connection_ref=None)
            return body, 3
        if exc.code == "SIMULATION_TRANSPORT_REQUIRED":
            body.update(code=exc.code, status="BLOCKED")
            return body, 3
        body.update(code="WAIT_SECRET_BINDING", status="FAIL", connection_ref=None)
        return body, 1


@contextmanager
def target_lock(registry_file, tenant_id, user_id):
    # Lock the space, not only the user. Different owners of a space must not race.
    if _db_available():
        from wkg.infrastructure.database import lock

        with db() as c:
            lock(c, f"key-issuance:{instance_id()}:{tenant_id}")
            yield
    else:
        with _FileLock(str(registry_file) + f".{tenant_id}.lock"):
            yield
