"""Compatibility import. Implementation in wkg.bootstrap.http."""

import sys

from wkg.bootstrap import http as implementation

sys.modules[__name__] = implementation
