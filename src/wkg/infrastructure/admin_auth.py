"""Offline-issued management credentials. The file stores verifiers only."""

import hashlib
import hmac
import os
import secrets
from datetime import datetime
from pathlib import Path

from wkg.domain.common import Error, check, clean_json, ident, now
from wkg.domain.grants import Actor
from wkg.infrastructure.database import assert_private


def generate():
    token = "wkga_" + secrets.token_urlsafe(40)
    return dict(admin_key=token, sha256=hashlib.sha256(token.encode()).hexdigest())


def authenticate(value):
    check(value.startswith("wkga_") and 45 <= len(value) < 128, "UNAUTHORIZED")
    path = os.environ.get("WKG_ADMIN_POLICY_FILE")
    check(path, "ADMIN_DISABLED")
    file = Path(path)
    check(file.is_file() and not file.is_symlink(), "ADMIN_DISABLED")
    assert_private(file)
    try:
        rows = clean_json(file.read_bytes())["clients"]
        tag = hashlib.sha256(value.encode()).hexdigest()
        selected = [row for row in rows if hmac.compare_digest(row["sha256"], tag)]
        check(len(selected) == 1, "UNAUTHORIZED")
        row = selected[0]
        expiry = datetime.fromisoformat(row["expires_at"])
        check(expiry.tzinfo and expiry > now() and row.get("enabled") is True, "UNAUTHORIZED")
        actor = ident(row["actor"])
        check(sum(item["actor"] == actor for item in rows) == 1, "ADMIN_DISABLED")
        return Actor(actor, row)
    except (ValueError, TypeError, KeyError, UnicodeError):
        raise Error("ADMIN_DISABLED") from None
