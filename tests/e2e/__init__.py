"""
tests/e2e/ — Standalone E2E Test Suite for SDAT / NIRĪKṢĀ Phase 0.

This package contains the 4-tier standalone E2E test suite:
- tier1_coverage.py: Tier 1 Feature Coverage (>=60 tests across 13 feature areas)
- tier2_boundary.py: Tier 2 Boundary & Negative Tests (>=60 tests across 5 categories)
- tier3_link_integrity.py: Tier 3 Cross-Feature Combinations & Link Integrity (>=15 tests)
- tier4_acceptance.py: Tier 4 Real-World Acceptance Scenarios (>=5 tests)

Pytest Isolation Invariant:
Filenames in this package do NOT start with `test_` to prevent default pytest
collection interference. Standard `python -m pytest` or `pytest -q` will
continue to collect and execute exactly the original 679 tests in `tests/`.
"""
