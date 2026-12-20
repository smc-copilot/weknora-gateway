"""Compatibility import. Implementation in wkg.interfaces.mcp.tools."""

import sys

from wkg.interfaces.mcp import tools as implementation

sys.modules[__name__] = implementation
