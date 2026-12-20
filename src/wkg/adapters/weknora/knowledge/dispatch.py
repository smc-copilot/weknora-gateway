"""Ported from weknora-mcp-dispatch a898bcbd55. See third_party/Dispatch-LICENSE.
Only called after authorization. These methods construct HTTP requests, not policies.
"""


class DispatchRequests:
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
