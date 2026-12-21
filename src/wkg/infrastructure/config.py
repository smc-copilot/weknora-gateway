"""Read-only WeKnora instance configuration. Never logs secret values."""

import io
import os
import re
import stat
from pathlib import Path
from urllib.parse import urlsplit

from dotenv.parser import parse_stream

FIELDS = (
    "WEKNORA_BASE_URL",
    "WEKNORA_ADMIN_USERNAME",
    "WEKNORA_ADMIN_PASSWORD",
    "WEKNORA_PLATFORM_API_KEY",
)
OPTIONAL_FIELDS = ("WEKNORA_API_KEY_NAME",)
DEFAULT_API_KEY_NAME = "gateway"
PLACEHOLDERS = {
    "",
    "USER",
    "PASSWORD",
    "CHANGEME",
    "EXAMPLE",
    "YOUR_PASSWORD",
    "YOUR_API_KEY",
    "<password>",
    "<api-key>",
}
EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")


class ConfigError(Exception):
    def __init__(self, code, missing=None, rule=None):
        self.code = code
        self.missing = sorted(set(missing or []))
        self.rule = rule
        super().__init__(code)


def normalize_base_url(value):
    raw = value.strip().rstrip("/")
    try:
        parts = urlsplit(raw)
        port = parts.port
    except ValueError:
        raise ConfigError("CONFIG_INVALID", rule="url") from None
    if (
        parts.scheme != "https"
        or not parts.hostname
        or port == 0
        or any(ord(c) < 33 or c in "\\?#@" for c in raw)
        or parts.netloc.endswith(":")
        or parts.username
        or parts.password
        or parts.query
        or parts.fragment
        or ".." in parts.path
    ):
        raise ConfigError("CONFIG_INVALID", rule="url")
    path = parts.path.rstrip("/")
    if path.endswith("/api/v1/api/v1") or path.count("/api/v1") > 1:
        raise ConfigError("CONFIG_INVALID", rule="url")
    if not path.endswith("/api/v1"):
        path = path + "/api/v1"
    host = parts.hostname
    if ":" in host:
        host = f"[{host}]"
    if port:
        host = f"{host}:{port}"
    return f"https://{host}{path}"


def _check_file(path):
    target = Path(path)
    if not target.is_file() or target.is_symlink():
        raise ConfigError("CONFIG_INVALID", ["WEKNORA_BASE_URL"], "file")
    if os.name == "posix":
        mode = target.stat().st_mode
        if mode & 0o077 or not stat.S_ISREG(mode):
            raise ConfigError("CONFIG_INVALID", rule="permission")
        if target.stat().st_uid != os.getuid():
            raise ConfigError("CONFIG_INVALID", rule="owner")
    raw = target.read_bytes()
    if b"\x00" in raw:
        raise ConfigError("CONFIG_INVALID", rule="nul")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ConfigError("CONFIG_INVALID", rule="encoding") from exc
    if "$(" in text or "`" in text:
        raise ConfigError("CONFIG_INVALID", rule="shell")
    return text


def _reject_duplicate_and_ambiguous(text):
    seen = set()
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        if key in seen:
            raise ConfigError("CONFIG_INVALID", rule="duplicate")
        seen.add(key)
        raw = value.lstrip()
        if raw[:1] not in ("'", '"') and " #" in raw:
            raise ConfigError("CONFIG_INVALID", [key] if key in FIELDS else None, "ambiguous_comment")
        if raw[:1] in ("'", '"') and raw.count(raw[0]) < 2:
            raise ConfigError("CONFIG_INVALID", [key] if key in FIELDS else None, "unclosed_quote")


def parse_env_file(path):
    text = _check_file(path)
    _reject_duplicate_and_ambiguous(text)
    found = {}
    with io.StringIO(text) as handle:
        for item in parse_stream(handle):
            if item.error:
                raise ConfigError("CONFIG_INVALID", rule="syntax")
            if not item.key:
                continue
            if item.key.startswith("WEKNORA_"):
                if item.key not in FIELDS and item.key not in OPTIONAL_FIELDS:
                    raise ConfigError("CONFIG_INVALID", rule="unknown")
                found[item.key] = "" if item.value is None else item.value
    missing = [key for key in FIELDS if key not in found or found[key] == ""]
    if missing:
        raise ConfigError("CONFIG_INVALID", missing, "missing")
    for key in FIELDS:
        env = os.environ.get(key)
        if env is not None and env != found[key]:
            raise ConfigError("CONFIG_INVALID", [key], "conflict")
        marker = found[key].strip().upper()
        if marker in PLACEHOLDERS or found[key].upper() in PLACEHOLDERS:
            raise ConfigError("CONFIG_INVALID", [key], "placeholder")
    key_name = (found.get("WEKNORA_API_KEY_NAME") or DEFAULT_API_KEY_NAME).strip()
    env_name = os.environ.get("WEKNORA_API_KEY_NAME")
    if env_name is not None and env_name != found.get("WEKNORA_API_KEY_NAME", env_name):
        raise ConfigError("CONFIG_INVALID", ["WEKNORA_API_KEY_NAME"], "conflict")
    if (
        not key_name
        or key_name != key_name.strip()
        or not key_name.isprintable()
        or any(ch.isspace() for ch in key_name)
        or len(key_name) > 64
        or key_name.upper() in PLACEHOLDERS
    ):
        raise ConfigError("CONFIG_INVALID", ["WEKNORA_API_KEY_NAME"], "name")
    found["WEKNORA_API_KEY_NAME"] = key_name
    if not EMAIL.fullmatch(found["WEKNORA_ADMIN_USERNAME"]):
        raise ConfigError("CONFIG_INVALID", ["WEKNORA_ADMIN_USERNAME"], "email")
    found["normalized_base_url"] = normalize_base_url(found["WEKNORA_BASE_URL"])
    return found


def public_projection(parsed):
    return {
        "base_url_normalized": True,
        "api_prefix_count": parsed["normalized_base_url"].count("/api/v1"),
        "admin_username_is_email": True,
        "secrets_present": True,
    }


def check_config(path):
    parsed = parse_env_file(path)
    return dict(code="CONFIG_VALID", projection=public_projection(parsed), missing_fields=[])
