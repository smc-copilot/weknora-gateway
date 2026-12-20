"""Compatibility import. Implementation in wkg.adapters.weknora.tenants.handoff."""

import sys

from wkg.adapters.weknora.tenants import handoff as implementation

sys.modules[__name__] = implementation
