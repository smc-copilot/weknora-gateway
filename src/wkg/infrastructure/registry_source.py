"""Resolve the controlled registry path without scanning or silent fallback."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from wkg.domain.common import Error, check, clean_json
from wkg.infrastructure.database import assert_private


@dataclass(frozen=True)
class RegistrySource:
    path: str | None
    origin: str
    state: str
    data: dict
    error: str | None = None


def _same_file(left, right):
    try:
        return Path(left).resolve() == Path(right).resolve() or os.path.samefile(left, right)
    except OSError:
        return Path(left).resolve() == Path(right).resolve()


def resolve_registry_source(cli_path=None):
    env_path = os.environ.get("WKG_REGISTRY") or None
    cli = str(cli_path) if cli_path else None
    if (
        cli
        and env_path
        and Path(cli).exists()
        and Path(env_path).exists()
        and not _same_file(cli, env_path)
    ):
        raise Error("REGISTRY_SOURCE_CONFLICT")
    if cli:
        path, origin = cli, "CLI"
    elif env_path:
        path, origin = env_path, "ENV"
    else:
        return RegistrySource(None, "UNSET", "UNSET", {})
    target = Path(path)
    if not target.exists():
        return RegistrySource(path, origin, "NOT_FOUND", {})
    try:
        check(target.is_file() and not target.is_symlink(), "PRIVATE_FILE")
        assert_private(target)
        payload = clean_json(target.read_bytes())
        check(isinstance(payload, dict), "REGISTRY_INVALID")
    except Error as exc:
        if exc.code == "REGISTRY_SOURCE_CONFLICT":
            raise
        return RegistrySource(path, origin, "UNREADABLE", {}, exc.code)
    except (OSError, ValueError, TypeError, UnicodeError):
        return RegistrySource(path, origin, "UNREADABLE", {})
    state = "EMPTY" if payload == {} else "LOADED"
    return RegistrySource(path, origin, state, payload)


def load_registry_data(cli_path=None, *, missing_ok=False):
    source = resolve_registry_source(cli_path)
    if source.state in {"LOADED", "EMPTY"}:
        return source.data
    if missing_ok and source.state in {"UNSET", "NOT_FOUND"}:
        return {}
    if source.error == "PRIVATE_FILE":
        raise Error("PRIVATE_FILE")
    if source.state == "UNSET":
        raise Error("REGISTRY_REQUIRED")
    if source.state == "NOT_FOUND":
        raise Error("REGISTRY_NOT_FOUND")
    raise Error("REGISTRY_UNREADABLE")
