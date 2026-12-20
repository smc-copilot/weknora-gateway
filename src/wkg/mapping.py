"""Compatibility import. Implementation in wkg.infrastructure.mapping."""

import sys

from wkg.infrastructure import mapping as implementation

sys.modules[__name__] = implementation
