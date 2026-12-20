import json
import os
from pathlib import Path

from wkg.domain.common import Error, uid
from wkg.domain.workspace import INSTANCE, PURPOSE, WorkspaceError
from wkg.infrastructure.config import parse_env_file  # noqa:F401
from wkg.infrastructure.database import db, mac, one
from wkg.infrastructure.mapping import load_mapping  # noqa:F401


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
    if not path or not Path(path).is_file():
        return {}
    from wkg.domain.common import check, clean_json
    from wkg.infrastructure.database import assert_private

    check(not Path(path).is_symlink(), "PRIVATE_FILE")
    assert_private(path)
    vault = clean_json(Path(path).read_bytes())
    check(isinstance(vault, dict), "PROOF_MISSING")
    return vault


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
    if os.name == "posix":
        target.chmod(0o600)


def _merge_registry(path, updates, deletes=()):
    with _FileLock(str(path) + ".lock"):
        current = _load_registry(path)
        for key in deletes:
            current.pop(key, None)
        for ref, item in updates.items():
            previous = current.get(ref)
            if previous and previous != item:
                raise WorkspaceError("BINDING_CONFLICT")
        current.update(updates)
        _write_private(path, current)
        return current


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
                INSTANCE,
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
        instance_id=INSTANCE,
        user_id=user_id,
        space_ref=tenant_id,
        purpose=PURPOSE,
    )
    if _db_available():
        with db() as c:
            from wkg.infrastructure.database import lock

            lock(c, f"workspace:{INSTANCE}:{user_id}:{tenant_id}:{PURPOSE}")
            current = one(
                c,
                """SELECT * FROM workspace_ops
                   WHERE instance_id=%s AND user_id=%s AND space_ref=%s AND purpose=%s
                   FOR UPDATE""",
                INSTANCE,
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
                        INSTANCE,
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
                INSTANCE,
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
    body, approval, registry_file, proof_ref, tenant_id, transport, simulate, *, apply, probe
):
    actions = approval.get("actions") or []
    body["connection_ref"] = None
    if "bind" not in actions:
        return body, 0
    actor = approval.get("actor_ref") or "workspace"
    runtime = _runtime(registry_file, transport, simulate)
    try:
        registry = _load_registry(registry_file)
        item = registry.get(proof_ref)
        if not item or item.get("candidate"):
            body.update(code="WAIT_SECRET_BINDING", status="FAIL", connection_ref=None)
            return body, 1
        binding = mac("resource", item)

        probe(
            dict(
                proof_ref=proof_ref,
                binding=binding,
                instance_id=INSTANCE,
                space_ref=tenant_id,
                subject_id=item.get("subject_id"),
            ),
            runtime=runtime,
        )
        runtime["probed"] = True
        with db() as c:
            old = one(
                c,
                "SELECT * FROM connections WHERE proof_ref=%s OR (instance_id=%s AND space_ref=%s)",
                proof_ref,
                INSTANCE,
                tenant_id,
            )
        if old and not old["enabled"]:
            body.update(code="BINDING_CONFLICT", status="BLOCKED", connection_ref=None)
            return body, 3
        if old:
            connection_id = old["id"]
        else:
            connection_id = os.environ.get("WKG_CONNECTION_ID") or uid()
            apply(
                {
                    "op_id": body.get("operation_id") or uid(),
                    "action": "connection.bind",
                    "id": connection_id,
                    "expected_version": 0,
                    "proof_ref": proof_ref,
                },
                actor,
                runtime=runtime,
            )
        try:
            with db() as c:
                row = one(c, "SELECT * FROM connections WHERE id=%s", connection_id)
                registry = _load_registry(registry_file)
                item = registry.get(proof_ref)
                expected = mac("resource", item) if item else None
        except Error:
            body.update(code="CONFIRM_PENDING", status="BLOCKED", connection_ref=None)
            return body, 3
        if (
            not row
            or not item
            or not expected
            or row["enabled"] is not True
            or row["proof_ref"] != proof_ref
            or row["space_ref"] != tenant_id
            or row["instance_id"] != INSTANCE
            or row["binding"] != expected
        ):
            body.update(code="WAIT_SECRET_BINDING", status="FAIL", connection_ref=None)
            return body, 1
        body.update(
            code="CONNECTION_BOUND",
            status="PASS",
            connection_ref=row["id"],
            stage="CONNECTION_BOUND",
        )
        return body, 0
    except Error as exc:
        if str(exc) == "SIMULATION_TRANSPORT_REQUIRED":
            body.update(code="SIMULATION_TRANSPORT_REQUIRED", status="BLOCKED", connection_ref=None)
            return body, 3
        body.update(code="WAIT_SECRET_BINDING", status="FAIL", connection_ref=None)
        return body, 1


def target_lock(registry_file, tenant_id, user_id):
    return _FileLock(str(registry_file) + f".{tenant_id}.{user_id}.lock")
