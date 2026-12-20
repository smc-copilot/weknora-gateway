"""Compatibility import. Implementation in wkg.bootstrap.authorization."""

import sys

from wkg.bootstrap import authorization as implementation

sys.modules[__name__] = implementation
