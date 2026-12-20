from wkg.adapters.weknora.knowledge.client import Native
from wkg.application.knowledge.context import backend, principal  # noqa: F401
from wkg.application.knowledge.context import bind as _bind


def bind(p):
    return _bind(p, Native)
