import base64
import hashlib
import hmac
import json
import os
import re
import secrets
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

import psycopg
from cryptography.fernet import Fernet, InvalidToken
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb


class Error(Exception):
    def __init__(self, code, **details):
        self.code = code
        self.details = details
        super().__init__(code)


def check(ok, code="INVALID_INPUT"):
    if not ok:
        raise Error(code)


def uid():
    return secrets.token_hex(16)


def now():
    return datetime.now(UTC)


def ident(value):
    check(isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9._-]{0,127}", value))
    return value


def clean_json(raw):
    def unique(pairs):
        check(len(dict(pairs)) == len(pairs))
        return dict(pairs)

    def invalid(x):
        raise ValueError()

    return json.loads(raw, object_pairs_hook=unique, parse_constant=invalid)


def compact(value):
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    )


def sha(data):
    return hashlib.sha256(data).hexdigest()


def file_mode(path):
    return os.stat(path).st_mode


def assert_private(path):
    if os.name != "posix":
        return
    check(file_mode(path) & 0o077 == 0, "PRIVATE_FILE")


def database_url(value):
    if not value:
        return value
    return value.replace("postgresql+asyncpg://", "postgresql://", 1)


def setting(key, default=None):
    if path := os.environ.get(key + "_FILE"):
        if key == "WKG_DATABASE_URL":
            assert_private(path)
        value = Path(path).read_text().strip()
        return database_url(value) if key == "WKG_DATABASE_URL" else value
    if key == "WKG_DATABASE_URL":
        return database_url(os.getenv("WKG_DATABASE_URL") or os.getenv("DATABASE_URL") or default)
    return os.getenv(key, default)


def key(label):
    seed = setting("WKG_MASTER_KEY", "")
    check(len(seed) >= 43, "MASTER_KEY_REQUIRED")
    return hmac.digest(seed.encode(), ("wkg-v1/" + label).encode(), "sha256")


def mac(label, value):
    return hmac.digest(key(label), compact(value).encode(), "sha256").hex()


def crypt(label):
    return Fernet(base64.urlsafe_b64encode(key(label)))


def seal(value):
    return crypt("cursor").encrypt(compact(value).encode()).decode()


def unseal(value):
    try:
        return json.loads(crypt("cursor").decrypt(value.encode(), ttl=900))
    except (InvalidToken, ValueError, TypeError, UnicodeError):
        raise Error("CURSOR_INVALID") from None


@contextmanager
def db():
    dsn = setting("WKG_DATABASE_URL")
    check(dsn, "DATABASE_REQUIRED")
    with psycopg.connect(
        dsn,
        row_factory=dict_row,
        connect_timeout=4,
        options="-c statement_timeout=10000 -c lock_timeout=4000 -c timezone=UTC -c search_path=public",
    ) as c:
        yield c


def one(c, sql, *args):
    return c.execute(sql, args).fetchone()


def lock(c, scope):
    c.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", (scope,))


def shape(c):
    rows = c.execute(
        """SELECT table_name,column_name,data_type,is_nullable,column_default FROM information_schema.columns WHERE table_schema='public' ORDER BY 1,2"""
    ).fetchall()
    indexes = c.execute(
        "SELECT indexdef FROM pg_indexes WHERE schemaname='public' ORDER BY indexname"
    ).fetchall()
    constraints = c.execute(
        "SELECT conname,pg_get_constraintdef(oid) AS def FROM pg_constraint WHERE connamespace='public'::regnamespace ORDER BY conname"
    ).fetchall()
    return sha(compact([rows, indexes, constraints]).encode())


def script_paths():
    paths = sorted(Path(__file__).parent.glob("[0-9][0-9][0-9].sql"))
    nums = [int(path.stem) for path in paths]
    check(nums and nums == list(range(1, len(nums) + 1)), "SCHEMA_DRIFT")
    return paths


def schema(migrate=False):
    paths = script_paths()
    with db() as c:
        lock(c, "migration")
        if not one(c, "select to_regclass('public.wkg_schema') AS t")["t"]:
            check(
                migrate and not one(c, "select 1 from pg_tables where schemaname='public'"),
                "SCHEMA_DRIFT",
            )
            for path in paths:
                c.execute(path.read_bytes().decode())
            c.execute(
                "INSERT INTO wkg_schema VALUES(%s,%s,%s,false,%s)",
                (len(paths), sha(paths[-1].read_bytes()), shape(c), mac("schema", 1)),
            )
        elif migrate:
            rows = c.execute("SELECT * FROM wkg_schema").fetchall()
            check(len(rows) == 1, "SCHEMA_DRIFT")
            current = rows[0]
            version = current["version"]
            check(1 <= version <= len(paths), "SCHEMA_DRIFT")
            check(current["digest"] == sha(paths[version - 1].read_bytes()), "SCHEMA_DRIFT")
            check(current["structure"] == shape(c), "SCHEMA_DRIFT")
            check(current["master_check"] == mac("schema", 1), "SCHEMA_DRIFT")
            if version < len(paths):
                for path in paths[version:]:
                    c.execute(path.read_bytes().decode())
                c.execute(
                    "UPDATE wkg_schema SET version=%s, digest=%s, structure=%s",
                    (len(paths), sha(paths[-1].read_bytes()), shape(c)),
                )
        rows = c.execute("select * from wkg_schema").fetchall()
        check(len(rows) == 1, "SCHEMA_DRIFT")
        row = rows[0]
        version = row["version"]
        check(1 <= version <= len(paths), "SCHEMA_DRIFT")
        src = paths[version - 1].read_bytes()
        check(
            row["digest"] == sha(src)
            and row["structure"] == shape(c)
            and row["master_check"] == mac("schema", 1),
            "SCHEMA_DRIFT",
        )
        return {"version": version, "digest": sha(src), "ready": row["ready"]}


def head(c):
    return one(c, "SELECT seq,checksum FROM events ORDER BY seq DESC LIMIT 1") or {
        "seq": 0,
        "checksum": "0" * 64,
    }


def audit(c, action, code, p=None, stage="end", **fields):
    p = p or {}
    event = {
        k: p.get(k)
        for k in (
            "request_id",
            "subject_id",
            "app",
            "grant_id",
            "connection_id",
            "key_id",
            "grant_version",
            "credential_version",
            "instance_id",
        )
    }
    event.update(
        action=action,
        code=code,
        stage=stage,
        channel="business" if p else "management",
        ts=now().isoformat(),
    )
    event.update(fields)
    if not event["request_id"]:
        event["request_id"] = uid()
    event.setdefault("operation_id", event["request_id"])
    lock(c, "audit")
    prev = head(c)
    seq = prev["seq"] + 1
    c.execute(
        "INSERT INTO events(seq,data,checksum) VALUES(%s,%s,%s)",
        (seq, Jsonb(event), mac("event", [prev["checksum"], seq, event])),
    )


def verify_chain(c, checkpoint=None):
    last = "0" * 64
    seq = 0
    for row in c.execute("select * from events order by seq"):
        seq += 1
        last = mac("event", [last, seq, row["data"]])
        check(row["seq"] == seq and row["checksum"] == last, "AUDIT_GAP")
        if checkpoint and checkpoint["seq"] == seq:
            check(last == checkpoint["checksum"], "CHECKPOINT_MISMATCH")
    check(not checkpoint or seq >= checkpoint["seq"], "STALE_BACKUP")
    return {"seq": seq, "checksum": last}


def live(c):
    check(
        one(c, "SELECT 1 FROM wkg_schema WHERE ready AND master_check=%s", mac("schema", 1)),
        "GATE_CLOSED",
    )
