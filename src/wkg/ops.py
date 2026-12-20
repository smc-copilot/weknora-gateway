"""Compatibility import. Implementation in wkg.infrastructure.ops."""

import sys

from wkg.infrastructure import ops as implementation

sys.modules[__name__] = implementation
