"""Compatibility import. Implementation in wkg.adapters.weknora.instance."""

import sys

from wkg.adapters.weknora import instance as implementation

sys.modules[__name__] = implementation
