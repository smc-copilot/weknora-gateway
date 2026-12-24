"""Only this adapter holds an upstream credential, scoped to one request."""

import os
import ssl
import time

import httpx
import jwt

from wkg.domain.common import Error, check, clean_json
from wkg.infrastructure.registry import bound, confirmed_base_url


class Native:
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

    def verify_owner(self):
        from .membership import verify

        self._owner_session = verify(self.p, self.item, getattr(self, "_owner_session", None))
        return True

    def close(self):
        self._owner_session = None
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

    # Adapted from weknora-mcp-dispatch a898bcbd55. See third_party/Dispatch-LICENSE.
    def directory(self, source):
        path = {"own": "/knowledge-bases", "shared": "/shared-knowledge-bases"}[source]
        rows = []
        total = None
        for page in range(1, 1001):
            response = self._request("GET", path, params={"page": page, "page_size": 100})
            batch = response["data"]
            meta = response.get("meta") or {}
            check(
                isinstance(batch, list)
                and isinstance(meta, dict)
                and not meta.get("partial")
                and not response.get("partial"),
                "SCOPE_INCOMPLETE",
            )
            info = {**response, **meta}
            n = info.get("total")
            more = info.get("has_more")
            check(
                info.get("page", page) == page
                and (more is None or type(more) is bool)
                and (n is None or type(n) is int and n >= 0)
                and (page == 1 or n == total),
                "SCOPE_INCOMPLETE",
            )
            total = n
            rows.extend(batch)
            check(len(rows) <= 100000 and (n is None or len(rows) <= n), "SCOPE_INCOMPLETE")
            if more is not None and n is not None:
                check(more == (len(rows) < n), "SCOPE_INCOMPLETE")
            if not more and (n is None or n == len(rows)):
                return {"data": rows}
            check(batch, "SCOPE_INCOMPLETE")
        raise Error("SCOPE_LIMIT")

    def list_knowledge_bases(self) -> dict:
        """List all knowledge bases"""
        return self._request("GET", "/knowledge-bases")

    def list_shared_knowledge_bases(self) -> dict:
        """List knowledge bases shared from other workspaces"""
        return self._request("GET", "/shared-knowledge-bases")

    def create_knowledge_from_url(self, kb_id: str, url: str, enable_multimodel: bool = True) -> dict:
        """Create knowledge from a web URL with optional multimodal processing"""
        data = {
            "url": url,  # Web URL to fetch and process
            "enable_multimodel": enable_multimodel,  # Enable image/multimodal extraction
        }
        return self._request("POST", f"/knowledge-bases/{kb_id}/knowledge/url", json=data)

    def create_knowledge_from_text(
        self,
        kb_id: str,
        title: str,
        content: str,
        tag_ids: list[str] | None = None,
        status: str = "publish",
    ) -> dict:
        """Publish only initiates processing. Always inspect status and verify retrieval."""
        data = {
            "title": title,
            "content": content,
            "status": status,
        }
        if tag_ids:
            data["tag_ids"] = tag_ids
        return self._request("POST", f"/knowledge-bases/{kb_id}/knowledge/manual", json=data)

    def list_knowledge(self, kb_id: str, page: int = 1, page_size: int = 20) -> dict:
        """List knowledge in a knowledge base"""
        params = {"page": page, "page_size": page_size}
        return self._request("GET", f"/knowledge-bases/{kb_id}/knowledge", params=params)

    def get_knowledge(self, knowledge_id: str) -> dict:
        """Get knowledge details"""
        return self._request("GET", f"/knowledge/{knowledge_id}")

    def list_chunks(self, knowledge_id: str, page: int = 1, page_size: int = 20) -> dict:
        """List text chunks of a knowledge entry with pagination"""
        params = {"page": page, "page_size": page_size}
        return self._request("GET", f"/chunks/{knowledge_id}", params=params)
