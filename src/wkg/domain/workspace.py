import json
import re
from contextlib import contextmanager
from contextvars import ContextVar

PURPOSE = "gateway"
INSTANCE = "primary"
_current = ContextVar("wkg_instance", default=INSTANCE)


def instance_id():
    return _current.get()


@contextmanager
def selected(actor):
    from .common import ident

    value = ident(actor.policy.get("instance_id", INSTANCE))
    if value != INSTANCE:
        actor.require("instances", value)
    token = _current.set(value)
    try:
        yield value
    finally:
        _current.reset(token)


def api_key_name(parsed):
    name = (parsed or {}).get("WEKNORA_API_KEY_NAME") or PURPOSE
    return name.strip() if isinstance(name, str) and name.strip() else PURPOSE


def named_keys(keys, name):
    return [row for row in keys if isinstance(row, dict) and row.get("name") == name]


def import_secret(row):
    for field in ("api_key", "token"):
        value = row.get(field) if isinstance(row, dict) else None
        if isinstance(value, str) and value and value.isascii() and value.isprintable():
            return value
    return None


class WorkspaceError(Exception):
    def __init__(self, code, status="BLOCKED", http=3, **fields):
        self.code = code
        self.status = status
        self.http = http
        self.fields = fields
        super().__init__(code)


def parse_email_input(raw):
    if isinstance(raw, (bytes, bytearray)):
        raw = raw.decode("utf-8")
    if isinstance(raw, str):

        def no_dupes(pairs):
            keys = [key for key, _ in pairs]
            if len(keys) != len(set(keys)):
                raise ValueError("INPUT_INVALID")
            return dict(pairs)

        data = json.loads(raw, object_pairs_hook=no_dupes)
    else:
        data = raw
    if not isinstance(data, dict):
        raise ValueError("INPUT_INVALID")
    if set(data) - {"email"}:
        raise ValueError("INPUT_INVALID")
    email = data.get("email")
    if not isinstance(email, str) or not email.strip() or "," in email or " " in email.strip():
        raise ValueError("WAIT_USER_EMAIL")
    if any(ord(ch) < 32 for ch in email):
        raise ValueError("INPUT_INVALID")
    if not re.fullmatch(r"[^@\s,]+@[^@\s,]+", email.strip()) or len(email.strip()) > 254:
        raise ValueError("INPUT_INVALID")
    return email.strip()


def _positive_id(value):
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return value if value > 0 else 0 if value == 0 else None
    text = str(value)
    if text.isdigit():
        number = int(text)
        return number if number > 0 else 0 if number == 0 else None
    return None


def _match_user(rows, email):
    exact = [row for row in rows if row.get("email") == email]
    if not exact:
        if any(str(row.get("email") or "").lower() == email.lower() for row in rows):
            raise WorkspaceError("EMAIL_CASE_MISMATCH")
        raise WorkspaceError("USER_NOT_FOUND")
    ids = {str(row["id"]) for row in exact}
    if len(ids) != 1:
        raise WorkspaceError("USER_AMBIGUOUS")
    user = exact[0]
    if user.get("is_active") is not True:
        raise WorkspaceError("USER_DISABLED")
    tenant = _positive_id(user.get("tenant_id"))
    if tenant is None:
        raise WorkspaceError("UPSTREAM_CONTRACT_MISMATCH", status="FAIL", http=1)
    if tenant == 0:
        raise WorkspaceError("USER_HOME_SPACE_MISSING")
    return str(user["id"]), str(tenant)


def _issue_scope(approval):
    scope = approval.get("issue_scope")
    if not isinstance(scope, dict) or not scope.get("mode"):
        raise WorkspaceError("ISSUE_SCOPE_MISSING")
    mode = scope.get("mode")
    if set(scope) - ({"mode", "kb_ids"} if mode == "selected" else {"mode"}):
        raise WorkspaceError("ISSUE_SCOPE_INVALID")
    if type(approval.get("allow_ingest", False)) is not bool:
        raise WorkspaceError("ISSUE_SCOPE_INVALID")
    if mode == "deny":
        raise WorkspaceError("ISSUE_SCOPE_DENIED")
    if mode == "selected":
        ids = scope.get("kb_ids")
        if not isinstance(ids, list) or not ids:
            raise WorkspaceError("ISSUE_SCOPE_EMPTY")
        from .common import Error, ident

        try:
            return sorted(set(ident(item) for item in ids))
        except Error as exc:
            raise WorkspaceError("ISSUE_SCOPE_INVALID") from exc
    if mode == "all":
        return []
    raise WorkspaceError("ISSUE_SCOPE_INVALID")


def _capabilities(approval):
    caps = ["retrieve"]
    if approval.get("allow_ingest") is True:
        caps.append("ingest")
    return caps


def _managed_entry(registry, tenant_id, user_id, include_candidate=False, *, instance=None):
    found = []
    candidates = []
    for ref, item in registry.items():
        if not isinstance(item, dict):
            continue
        if (
            item.get("instance_id") == (instance or instance_id())
            and not item.get("retired")
            and str(item.get("space_ref")) == tenant_id
            and item.get("user_id") == user_id
            and item.get("purpose") == PURPOSE
            and item.get("api_key")
        ):
            if item.get("candidate"):
                candidates.append((ref, item))
            else:
                found.append((ref, item))
    if len(found) > 1:
        return None, None
    if found:
        return found[0]
    if include_candidate and len(candidates) == 1:
        return candidates[0]
    return None, None


def _expired(value):
    if value in (None, ""):
        return False
    from datetime import UTC, datetime

    try:
        stamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return True
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=UTC)
    return stamp <= datetime.now(UTC)


def _remote_matches(item, remote_row, approval):
    if not remote_row or remote_row.get("revoked"):
        return False
    if _expired(remote_row.get("expires_at")):
        return False
    if remote_row.get("scope_type") != "tenant":
        return False
    expected_caps = set(_capabilities(approval))
    caps = remote_row.get("capabilities")
    if (
        not isinstance(caps, list)
        or not all(isinstance(v, str) for v in caps)
        or set(caps) != expected_caps
        or len(caps) != len(expected_caps)
    ):
        return False
    try:
        wanted = _issue_scope(approval)
    except WorkspaceError:
        return False
    remote_ids = remote_row.get("knowledge_base_ids")
    if (
        not isinstance(remote_ids, list)
        or not all(isinstance(v, str) for v in remote_ids)
        or sorted(remote_ids) != sorted(wanted)
    ):
        return False
    if remote_row.get("full_access") is not False:
        return False
    return str(item.get("key_id")) == remote_row["id"]
