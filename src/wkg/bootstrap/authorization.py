"""The CLI and management service share this command handler."""

from functools import partial

from wkg.adapters.weknora.knowledge.client import Native
from wkg.application.authorization import commands as usecases
from wkg.core import Error, audit, db
from wkg.domain.grants import FIELDS, TABLES  # noqa:F401
from wkg.infrastructure import commands
from wkg.infrastructure.admin_auth import generate  # noqa: F401

probe = partial(usecases.probe, Native)
apply = partial(usecases.apply, commands, probe)


def apply_operator(request, actor):
    try:
        return apply(request, actor)
    except Exception as exc:
        with db() as c:
            audit(
                c, "management.denied", exc.code if isinstance(exc, Error) else "FAILED", actor=actor
            )
        raise
