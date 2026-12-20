"""Compatibility import. Implementation in wkg.bootstrap.workspace."""

import sys

from wkg.bootstrap import workspace as implementation

sys.modules[__name__] = implementation
