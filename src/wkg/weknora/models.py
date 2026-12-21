"""Admin JWT for a verified tenant, with no model debug or inference endpoint."""

import httpx

from wkg.domain.common import Error, check, ident
from wkg.domain.workspace import WorkspaceError


class Models:
    def __init__(self, client, token, tenant):
        self.client = client
        self.before_write = None
        self.headers = {"Authorization": "Bearer " + token, "X-Tenant-ID": tenant}

    def _call(self, method, path, payload=None):
        try:
            if method != "GET" and self.before_write:
                try:
                    self.before_write()
                except (Error, WorkspaceError) as exc:
                    raise Error(exc.code, not_sent=True) from None
            response = self.client.request(method, path, headers=self.headers, json=payload)
            if response.status_code in (401, 403):
                raise Error("UPSTREAM_DENIED")
            if response.status_code == 409:
                raise Error("MODEL_CONFLICT")
            check(response.status_code == (201 if method == "POST" else 200), "UPSTREAM_MODEL_ERROR")
            result = response.json()
            check(
                isinstance(result, dict) and result.get("success") is True and "data" in result,
                "UPSTREAM_INVALID",
            )
            return result["data"]
        except (httpx.HTTPError, ValueError, UnicodeError):
            raise Error("UPSTREAM_UNKNOWN" if method != "GET" else "UPSTREAM_ERROR") from None

    def libraries(self):
        return self._call("GET", "knowledge-bases")

    def create_library(self, name, marker, ids):
        return self._call(
            "POST",
            "knowledge-bases",
            {
                "name": name,
                "description": marker,
                "type": "document",
                "embedding_model_id": ids["embedding"],
                "summary_model_id": ids["chat"],
            },
        )

    def models(self):
        rows = self._call("GET", "models")
        check(isinstance(rows, list) and all(isinstance(r, dict) for r in rows), "UPSTREAM_INVALID")
        return rows

    def get(self, model_id):
        return self._call("GET", "models/" + ident(model_id))

    def defaults(self):
        data = self._call("GET", "tenants/kv/default-settings")
        check(isinstance(data, dict), "UPSTREAM_INVALID")
        return data

    def create(self, spec, secret):
        params = {**spec["parameters"], "api_key": secret}
        return self._call("POST", "models", {**spec, "parameters": params})

    def update(self, model_id, spec):
        self._call("PUT", "models/" + ident(model_id), spec)

    def credentials(self, model_id, secret):
        meta = self._call("PUT", "models/" + ident(model_id) + "/credentials", {"api_key": secret})
        check(isinstance(meta, dict), "UPSTREAM_INVALID")
        fields = meta.get("fields", meta)
        check(
            isinstance(fields, dict) and (fields.get("api_key") or {}).get("configured") is True,
            "UPSTREAM_INVALID",
        )

    def save_defaults(self, data):
        self._call("PUT", "tenants/kv/default-settings", data)
