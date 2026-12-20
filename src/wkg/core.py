"""Compatibility import. Implementation in wkg.infrastructure.core."""

import sys

from wkg.infrastructure import core as implementation

sys.modules[__name__] = implementation
