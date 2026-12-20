"""Compatibility import. Implementation in wkg.infrastructure.identity."""

import sys

from wkg.infrastructure import identity as implementation

sys.modules[__name__] = implementation
