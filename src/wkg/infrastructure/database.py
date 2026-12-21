import base64
import hashlib
import hmac
import json
import os
from contextlib import contextmanager
from pathlib import Path

import psycopg
from cryptography.fernet import Fernet, InvalidToken
from psycopg.rows import dict_row

from wkg.domain.common import Error, check, compact


def sha(data):
    return hashlib.sha256(data).hexdigest()


def file_mode(path):
    return os.stat(path).st_mode


def _windows_world_readable(path):
    import ctypes
    from ctypes import wintypes

    advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    se_file_object = 1
    dacl_security_information = 0x00000004
    owner_security_information = 0x00000001
    security_descriptor = ctypes.c_void_p()
    dacl = ctypes.c_void_p()
    status = advapi32.GetNamedSecurityInfoW(
        str(path),
        se_file_object,
        dacl_security_information | owner_security_information,
        None,
        None,
        ctypes.byref(dacl),
        None,
        ctypes.byref(security_descriptor),
    )
    if status != 0 or not dacl:
        if security_descriptor:
            kernel32.LocalFree(security_descriptor)
        return True
    class ACL_SIZE_INFORMATION(ctypes.Structure):
        _fields_ = [
            ("AceCount", wintypes.DWORD),
            ("AclBytesInUse", wintypes.DWORD),
            ("AclBytesFree", wintypes.DWORD),
        ]

    info = ACL_SIZE_INFORMATION()
    if not advapi32.GetAclInformation(dacl, ctypes.byref(info), ctypes.sizeof(info), 2):
        kernel32.LocalFree(security_descriptor)
        return True
    world = {
        "S-1-1-0",
        "S-1-5-11",
        "S-1-5-32-545",
    }
    readable = False
    for index in range(info.AceCount):
        ace = ctypes.c_void_p()
        if not advapi32.GetAce(dacl, index, ctypes.byref(ace)):
            readable = True
            break
        header = ctypes.cast(ace, ctypes.POINTER(wintypes.BYTE))
        ace_type = header[0]
        mask = ctypes.cast(ace.value + 4, ctypes.POINTER(wintypes.DWORD)).contents.value
        sid = ctypes.c_void_p(ace.value + 8)
        sid_text = ctypes.c_wchar_p()
        if not advapi32.ConvertSidToStringSidW(sid, ctypes.byref(sid_text)):
            continue
        try:
            identity = sid_text.value
        finally:
            kernel32.LocalFree(sid_text)
        if ace_type == 0 and identity in world and mask & 0x00000001:
            readable = True
            break
    kernel32.LocalFree(security_descriptor)
    return readable


def restrict_private(path):
    target = Path(path)
    if os.name == "posix":
        target.chmod(0o600)
        return
    import subprocess

    user = os.environ.get("USERNAME") or os.environ.get("USER") or "Administrator"
    subprocess.run(
        [
            "icacls",
            str(target),
            "/inheritance:r",
            "/grant:r",
            f"{user}:(F)",
            "SYSTEM:(F)",
            "Administrators:(F)",
        ],
        check=True,
        capture_output=True,
        text=True,
    )


def assert_private(path):
    if os.name == "posix":
        check(file_mode(path) & 0o077 == 0, "PRIVATE_FILE")
        return
    check(not _windows_world_readable(path), "PRIVATE_FILE")


def database_url(value):
    if not value:
        return value
    return value.replace("postgresql+asyncpg://", "postgresql://", 1)


def setting(key, default=None):
    if path := os.environ.get(key + "_FILE"):
        if key in {"WKG_DATABASE_URL", "WKG_MASTER_KEY"}:
            assert_private(path)
        value = Path(path).read_text().strip()
        return database_url(value) if key == "WKG_DATABASE_URL" else value
    if key == "WKG_DATABASE_URL":
        return database_url(os.getenv("WKG_DATABASE_URL") or default)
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
    paths = sorted((Path(__file__).parent.parent / "migrations").glob("[0-9][0-9][0-9].sql"))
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


def live(c):
    check(
        one(c, "SELECT 1 FROM wkg_schema WHERE ready AND master_check=%s", mac("schema", 1)),
        "GATE_CLOSED",
    )
