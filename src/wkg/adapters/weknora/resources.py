"""Fixed upstream routes. No client-provided base URL, JWT or identity header."""

from contextlib import contextmanager

import httpx

from wkg.domain.common import Error, check, ident
from wkg.domain.workspace import _match_user

from .credentials.identity import _admin_session, _client, _platform_check
from .models.client import Models
from .tenants.members import _verify_space
from .tenants.resources import change_member, create_space
from .users.create import create_user
from .users.directory import _list_users


@contextmanager
def models(rt, email):
    try:
        with _client(rt.parsed, rt.transport) as client:
            token, admin, cross = _admin_session(client, rt.parsed)
            check(cross, "UPSTREAM_DENIED")
            user, tenant = _match_user(_list_users(client, token, email), email)
            ident(user)
            _verify_space(client, token, tenant, user, admin, cross)
            _platform_check(rt.parsed, tenant, rt.transport)
            yield ("primary", tenant, user), Models(client, token, tenant)
    except httpx.HTTPError:
        raise Error("UPSTREAM_ERROR") from None


def change(rt, action, body):
    try:
        with _client(rt.parsed, rt.transport) as client:
            token, admin, cross = _admin_session(client, rt.parsed)
            check(cross, "UPSTREAM_DENIED")
            if action == "user.create":
                result = create_user(client, token, body)
                _verify_space(client, token, result["tenant_id"], result["user_id"], admin, cross)
                return result
            if action == "space.create":
                return create_space(client, token, admin, body)
            return change_member(client, token, action, body)
    except (httpx.HTTPError, KeyError, ValueError):
        raise Error("UPSTREAM_UNKNOWN") from None
