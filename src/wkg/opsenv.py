"""Compatibility import. Implementation in wkg.infrastructure.opsenv."""

import sys

from wkg.infrastructure import opsenv as implementation

sys.modules[__name__] = implementation
