"""Compatibility import. Implementation in wkg.infrastructure.receipts."""

import sys

from wkg.infrastructure import receipts as implementation

sys.modules[__name__] = implementation
