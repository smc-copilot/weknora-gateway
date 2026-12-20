"""Compatibility import. Implementation in wkg.infrastructure.files."""

import sys

from wkg.infrastructure import files as implementation

sys.modules[__name__] = implementation
