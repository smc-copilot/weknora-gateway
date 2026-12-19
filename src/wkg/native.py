"""Only this adapter holds an upstream credential, scoped to one request."""

import os
import ssl
import time
from pathlib import Path
from urllib.parse import urlsplit

import httpx
import jwt

from .core import Error, assert_private, check, clean_json, ident, mac
from .dispatch import DispatchRequests


def registry(ref, path=None):
    path = path or os.environ["WKG_REGISTRY"]
    assert_private(path)
    manifest = clean_json(Path(path).read_bytes())
    item = manifest.get(ident(ref))
    check(isinstance(item, dict), "PROOF_MISSING")
    u = urlsplit(item["base_url"])
    check(
        u.scheme == "https"
        and u.hostname
        and not u.username
        and not u.password
        and not u.query
        and not u.fragment
        and u.path.rstrip("/").endswith("/api/v1"),
        "INVALID_ENDPOINT",
    )
    check(
        item.get("identity_mode") in ("tenant", "direct", "signed")
        and item.get("secret_version", 0) > 0
        and item.get("space_ref")
        and item.get("instance_id"),
        "PROOF_MISSING",
    )
    check(
        item.get("api_key") and item["api_key"].isascii() and item["api_key"].isprintable(),
        "PROOF_MISSING",
    )
    if item["identity_mode"] != "tenant":
        ident(item["subject_id"])
        ident(item["external_user_id"])
    if item["identity_mode"] == "signed":
        check(
            len(item.get("signing_key", "")) >= 32 and str(item["space_ref"]).isdigit(),
            "SIGNER_REQUIRED",
        )
    return item


def confirmed_base_url(item):
    confirmed = os.environ.get("WKG_CONFIRMED_BASE_URL")
    current = item["base_url"].rstrip("/")
    if not confirmed:
        return current
    from .opsenv import ConfigError, normalize_base_url

    try:
        left = normalize_base_url(confirmed)
        right = normalize_base_url(current)
    except ConfigError:
        raise Error("CONFIG_DRIFT") from None
    check(left == right, "CONFIG_DRIFT")
    return left


def bound(p):
    item = registry(p["proof_ref"], p.get("registry_file"))
    check(
        p["binding"] == mac("resource", item)
        and p["space_ref"] == item["space_ref"]
        and p["instance_id"] == item["instance_id"],
        "CONNECTION_CHANGED",
    )
    if item["identity_mode"] != "tenant":
        check(p["subject_id"] == item["subject_id"], "ACCESS_DENIED")
    return item


class Native(DispatchRequests):
    def __init__(self, p):
        self.item = item = bound(p)
        self.p = p
        transport = p.get("transport")
        if p.get("simulate") and transport is None:
            raise Error("SIMULATION_TRANSPORT_REQUIRED")
        self.client = httpx.Client(
            base_url=confirmed_base_url(item) + "/",
            trust_env=False,
            follow_redirects=False,
            transport=transport,
            verify=ssl.create_default_context(cafile=os.environ["WKG_CA_FILE"])
            if os.getenv("WKG_CA_FILE")
            else True,
        )
        self.deadline = time.monotonic() + 30

    def close(self):
        self.client.close()

    def _request(self, method, path, **kw):
        if self.p.get("cancel"):
            check(not self.p["cancel"].is_set(), "CANCELLED")
        item = self.item
        headers = {"X-API-Key": item["api_key"]}
        if item["identity_mode"] == "direct":
            headers["X-External-User-ID"] = item["external_user_id"]
        if item["identity_mode"] == "signed":
            now = int(time.time())
            headers["X-External-User-Token"] = jwt.encode(
                dict(
                    aud="weknora",
                    sub=item["external_user_id"],
                    iat=now,
                    exp=now + 300,
                    tenant_id=item["space_ref"],
                ),
                item["signing_key"],
                algorithm="HS256",
            )
        write = method == "POST" and path != "/knowledge-search"
        until = time.monotonic() + (120 if "files" in kw else 30) if write else self.deadline
        timeout = min(120 if write else 8, until - time.monotonic())
        check(timeout > 0, "UPSTREAM_TIMEOUT")
        self.p["calls"] = self.p.get("calls", 0) + 1
        try:
            with self.client.stream(
                method, path.lstrip("/"), headers=headers, timeout=timeout, **kw
            ) as resp:
                check(resp.status_code not in (401, 403, 404), "UPSTREAM_DENIED")
                check(
                    resp.status_code == 200 or (write and 200 <= resp.status_code < 300),
                    "UPSTREAM_ERROR",
                )
                raw = bytearray()
                for block in resp.iter_bytes():
                    check(time.monotonic() < until, "UPSTREAM_TIMEOUT")
                    check(len(raw) + len(block) <= 16777216, "UPSTREAM_LIMIT")
                    raw.extend(block)
                data = clean_json(raw)
                check(
                    isinstance(data, dict) and data.get("success") is True and "data" in data,
                    "UPSTREAM_INVALID",
                )
                return data
        except httpx.TimeoutException:
            raise Error("UPSTREAM_TIMEOUT") from None
        except (httpx.HTTPError, ValueError, UnicodeError):
            raise Error("UPSTREAM_ERROR") from None

    def search(self, q, ids, count):
        return self._request(
            "POST",
            "/knowledge-search",
            json={"query": q, "knowledge_base_ids": ids, "match_count": count},
        )

    def upload(self, target, file):
        return self._request(
            "POST", f"/knowledge-bases/{target}/knowledge/file", files={"file": file}
        )


def catalog(p, api, scope="all", partial=False):
    check(scope != "shared" or p["allow_shared_read"], "ACCESS_DENIED")
    found = {}
    conflicts = set()
    complete = True
    for source, query in (
        ("own", api.list_knowledge_bases),
        ("shared", api.list_shared_knowledge_bases),
    ):
        if scope not in (source, "all") or (source == "shared" and not p["allow_shared_read"]):
            continue
        try:
            rows = query()["data"]
            check(isinstance(rows, list), "UPSTREAM_INVALID")
            new = {}
            for row in rows:
                kb = row if source == "own" else row.get("knowledge_base")
                check(isinstance(kb, dict), "UPSTREAM_INVALID")
                i = ident(kb.get("id"))
                if source == "own" and kb.get("tenant_id") is not None:
                    check(str(kb["tenant_id"]) == p["space_ref"], "SPACE_MISMATCH")
                if any(
                    limit is not None and i not in limit
                    for limit in (p.get("allowed"), p.get("limits"))
                ):
                    continue
                if i in found:
                    conflicts.add(i)
                writable = (
                    source == "own"
                    and p["allow_write"]
                    and kb.get("type") == "document"
                    and (
                        str(kb.get("tenant_id")) == p["space_ref"]
                        or i in api.item.get("verified_write_ids", [])
                    )
                    and kb.get("writable") is not False
                )
                new[i] = {
                    "id": i,
                    "name": str(kb.get("name", "")),
                    "type": kb.get("type", "document"),
                    "source": source,
                    "writable": writable,
                }
            found.update(new)
        except Error as e:
            if e.code in ("SPACE_MISMATCH", "CANCELLED"):
                raise
            if scope != "all" and e.code == "UPSTREAM_DENIED":
                raise
            if not partial:
                raise Error("SCOPE_INCOMPLETE") from None
            complete = False
    for i in conflicts:
        found.pop(i, None)
    if conflicts and not partial:
        raise Error("SCOPE_INCOMPLETE")
    return found, complete and not conflicts
