"""Compatibility import. Implementation in wkg.infrastructure.provision."""

import sys

from wkg.infrastructure import provision as implementation

sys.modules[__name__] = implementation
