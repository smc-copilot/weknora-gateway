import json
import re
import secrets
from datetime import UTC, datetime


class Error(Exception):
    def __init__(self, code, **details):
        self.code = code
        self.details = details
        super().__init__(code)


def check(ok, code="INVALID_INPUT"):
    if not ok:
        raise Error(code)


def uid():
    return secrets.token_hex(16)


def now():
    return datetime.now(UTC)


def ident(value):
    check(isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9._-]{0,127}", value))
    return value


def clean_json(raw):
    def unique(pairs):
        check(len(dict(pairs)) == len(pairs))
        return dict(pairs)

    def invalid(x):
        raise ValueError()

    return json.loads(raw, object_pairs_hook=unique, parse_constant=invalid)


def compact(value):
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    )
