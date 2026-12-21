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
    return _load(hashlib.sha256(value.encode()).hexdigest())


def refresh(actor):
    current = _load(actor.policy["sha256"])
    check(current.name == actor.name, "SCOPE_DENIED")
    check(
        current.policy.get("instance_id", "primary") == actor.policy.get("instance_id", "primary"),
        "SCOPE_DENIED",
    )
    if actor.synced_email:
        from .directory import trusted

        return trusted(current, actor.synced_email)
    return current


def _load(tag):
    path = os.environ.get("WKG_ADMIN_POLICY_FILE")
    check(path, "ADMIN_DISABLED")
    file = Path(path)
    check(file.is_file() and not file.is_symlink(), "ADMIN_DISABLED")
    assert_private(file)
    try:
        rows = clean_json(file.read_bytes())["clients"]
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


def onboarding_target(actor, email, approval_target):
    if actor is None:
        return None
    rows = actor.policy.get("onboarding_targets") or []
    if not isinstance(rows, list):
        return None
    matched = []
    allowed = {"target_ref", "employee_ref", "email", "username", "create_if_missing"}
    for row in rows:
        if not isinstance(row, dict) or set(row) != allowed:
            continue
        if row.get("email") != email:
            continue
        if approval_target and row.get("target_ref") != approval_target:
            continue
        if not isinstance(row.get("username"), str):
            return None
        username = row["username"].strip()
        if not (2 <= len(username) <= 50):
            continue
        if (
            not all(
                isinstance(row[k], str) and row[k].strip() and row[k].isprintable()
                for k in ("target_ref", "employee_ref")
            )
            or not username.isprintable()
        ):
            return None
        matched.append({**row, "username": username})
    if len(matched) != 1:
        return None
    return matched[0]
