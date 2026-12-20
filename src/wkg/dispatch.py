"""Compatibility import. Implementation in wkg.adapters.weknora.knowledge.dispatch."""

import sys

from wkg.adapters.weknora.knowledge import dispatch as implementation

sys.modules[__name__] = implementation
