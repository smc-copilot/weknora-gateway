"""Single target administration operations. Explicit transports for offline tests."""

from wkg.domain.workspace import _match_user

from .credentials.identity import _admin_session, _client, _platform_check
from .credentials.keys import _identity_mode, _list_keys, _probe_key, issue  # noqa:F401
from .tenants.members import _verify_space
from .users.directory import _list_users


def resolve(parsed, transport, simulate, email):
    with _client(parsed, transport, simulate) as client:
        token, admin, cross = _admin_session(client, parsed)
        user, tenant = _match_user(_list_users(client, token, email), email)
        _verify_space(client, token, tenant, user, admin, cross)
        keys = _list_keys(client, token, tenant)
    _platform_check(parsed, tenant, transport, simulate)
    return user, tenant, cross, keys


def inspect_keys(parsed, transport, simulate, tenant):
    with _client(parsed, transport, simulate) as client:
        token, _, cross = _admin_session(client, parsed)
        return _list_keys(client, token, tenant), _identity_mode(client, token, tenant), cross
