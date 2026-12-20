"""Legacy imports for existing operators and tests."""

from wkg.adapters.weknora.knowledge.client import Native
from wkg.application.knowledge.catalog import catalog
from wkg.infrastructure.registry import bound, confirmed_base_url, registry

__all__ = ["Native", "bound", "confirmed_base_url", "registry", "catalog"]
