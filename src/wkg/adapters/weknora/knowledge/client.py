"""Only this adapter holds an upstream credential, scoped to one request."""

import os
import ssl
import time

import httpx
import jwt

from wkg.core import Error, check, clean_json
from wkg.infrastructure.registry import bound, confirmed_base_url

from .dispatch import DispatchRequests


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
