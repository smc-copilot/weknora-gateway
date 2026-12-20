import os
from pathlib import Path
from urllib.parse import urlsplit

from wkg.domain.common import Error, check, clean_json, ident
from wkg.infrastructure.database import assert_private, mac


def registry(ref, path=None):
    path = path or os.environ["WKG_REGISTRY"]
    check(not Path(path).is_symlink(), "PRIVATE_FILE")
    assert_private(path)
    manifest = clean_json(Path(path).read_bytes())
    item = manifest.get(ident(ref))
    check(isinstance(item, dict), "PROOF_MISSING")
    check(not item.get("candidate"), "PROOF_MISSING")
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
    from wkg.infrastructure.config import ConfigError, normalize_base_url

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
