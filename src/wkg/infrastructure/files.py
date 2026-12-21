import ipaddress
import re
import socket
import zipfile
from io import BytesIO
from urllib.parse import urlsplit, urlunsplit

from defusedxml.ElementTree import fromstring

from wkg.domain.common import Error, check, ident, uid
from wkg.infrastructure.audit import audit
from wkg.infrastructure.database import crypt, db, lock, mac, one, sha
from wkg.infrastructure.identity import recheck, resolve

LIMIT = 20 * 1024**2


def inspect_file(name, data):
    check(0 < len(data) <= LIMIT, "ATTACHMENT_SIZE")
    check(
        re.fullmatch(r"[\w .-]{1,110}\.(pdf|docx)", name, re.IGNORECASE) and not name.startswith("."),
        "FILE_TYPE",
    )
    if name.lower().endswith(".pdf"):
        check(data.startswith(b"%PDF-") and b"%%EOF" in data[-1024:], "FILE_TYPE")
        from pypdf import PdfReader

        try:
            pdf = PdfReader(BytesIO(data), strict=True)
            check(not pdf.is_encrypted and len(pdf.pages) > 0, "FILE_TYPE")
        except Exception:
            raise Error("FILE_TYPE") from None
        return "application/pdf"
    try:
        with zipfile.ZipFile(BytesIO(data)) as z:
            names = z.namelist()
            check(
                len(names) < 2048
                and len(names) == len(set(names))
                and sum(x.file_size for x in z.infolist()) <= 64 * 1024**2,
                "FILE_TYPE",
            )
            check(not any("vbaproject" in n.lower() or ".." in n for n in names), "FILE_TYPE")
            check(b"wordprocessingml.document.main+xml" in z.read("[Content_Types].xml"), "FILE_TYPE")
            check(fromstring(z.read("word/document.xml")).tag.endswith("}document"), "FILE_TYPE")
    except Exception:
        raise Error("FILE_TYPE") from None
    return "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


def stage(kid, name, data, actor):
    inspect_file(name, data)
    ref = uid()
    with db() as c:
        p = resolve(c, kid=ident(kid), locked=True)
        check(p["allow_write"], "ACCESS_DENIED")
        c.execute(
            "INSERT INTO attachments VALUES(%s,%s,%s,%s,%s,now()+interval '10 minutes',%s)",
            (ref, p["domain"], name, sha(data), len(data), crypt("file").encrypt(data)),
        )
        audit(c, "stage", "OK", p, actor=actor, target=ref)
    return dict(attachment_ref=ref, ttl_seconds=600)


def stage_upload(p, name, data, op, stage_only):
    """One immutable per-intent handle. Replays never recreate a consumed payload."""
    inspect_file(name, data)
    digest = sha(data)
    ref = mac("upload-reference", [p["domain"], op])
    with db() as c:
        lock(c, "receipt/" + p["domain"])
        recheck(c, p, True)
        row = one(
            c,
            """SELECT name,sha,payload IS NOT NULL AS available,
             ceil(extract(epoch from expires-clock_timestamp()))::int AS ttl
             FROM attachments WHERE ref=%s AND domain=%s FOR UPDATE""",
            ref,
            p["domain"],
        )
        if row:
            check(row["name"] == name and row["sha"] == digest, "IDEMPOTENCY_CONFLICT")
            if stage_only or not one(
                c, "SELECT 1 FROM receipts WHERE domain=%s AND op=%s", p["domain"], op
            ):
                check(row["available"] and row["ttl"] > 0, "ATTACHMENT_INVALID")
            return dict(attachment_ref=ref, ttl_seconds=max(0, row["ttl"]))
        check(
            not one(c, "SELECT 1 FROM receipts WHERE domain=%s AND op=%s", p["domain"], op),
            "IDEMPOTENCY_CONFLICT",
        )
        c.execute(
            "INSERT INTO attachments VALUES(%s,%s,%s,%s,%s,now()+interval '10 minutes',%s)",
            (ref, p["domain"], name, digest, len(data), crypt("file").encrypt(data)),
        )
        audit(c, "stage", "OK", p, stage="staged", operation_id=op)
    return dict(attachment_ref=ref, ttl_seconds=600)


def consume(c, p, ref):
    r = one(
        c,
        "UPDATE attachments SET expires=expires WHERE ref=%s AND domain=%s AND expires>now() AND payload IS NOT NULL RETURNING *",
        ref,
        p["domain"],
    )
    check(r, "ATTACHMENT_INVALID")
    raw = crypt("file").decrypt(bytes(r["payload"]))
    check(sha(raw) == r["sha"] and len(raw) == r["size"], "ATTACHMENT_INVALID")
    mime = inspect_file(r["name"], raw)
    c.execute("UPDATE attachments SET payload=NULL WHERE ref=%s", (ref,))
    return r["name"], raw, mime


def checked_url(url, item):
    # WeKnora does the fetch. Require independent egress enforcement there.
    check(item.get("fetch_policy_verified") is True, "URL_DISABLED")
    check(all(32 < ord(k) < 127 and k not in "\\?#" for k in url), "URL_DENIED")
    try:
        u = urlsplit(url)
        check(
            u.scheme == "https"
            and u.hostname
            and u.hostname in item.get("url_hosts", [])
            and u.port in (None, 443)
            and not u.username
            and not u.password
            and "@" not in u.netloc,
            "URL_DENIED",
        )
        addrs = socket.getaddrinfo(u.hostname, 443, type=socket.SOCK_STREAM)
        check(addrs, "URL_DENIED")
        for a in addrs:
            ip = ipaddress.ip_address(a[4][0])
            check(ip.is_global and not ip.is_multicast and not ip.is_reserved, "URL_DENIED")
        return urlunsplit(("https", u.hostname, u.path, "", ""))
    except (ValueError, OSError):
        raise Error("URL_DENIED") from None
