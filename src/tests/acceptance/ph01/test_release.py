"""PH-01 local checks and later evidence replay entry."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from test_mcp_protocol import test_standard_mcp_protocol_suite as test_a_rel_015  # noqa: E402,F401
from test_ph01 import (  # noqa: E402,F401
    test_a_rel_001,
    test_a_rel_002,
    test_a_rel_007_dbname_guard,
    test_cancel_before_consume_clears,
    test_gate_checks_frozen_snapshots,
    test_h1_blocks_without_approval,
    test_housekeeping_retries_within_sixty_seconds,
    test_rejected_file_is_cleared,
    test_resource_handoff_simulate_and_wait,
    test_simulated_identity_and_failures,
    test_space_ensure_reuse_and_wait,
    test_verify_install_reads_only_explicit_dsn,
)
