"""
tests/e2e_runner.py — Standalone CLI Test Runner for SDAT / NIRĪKṢĀ Phase 0 E2E Suite.

Usage:
    python tests/e2e_runner.py [--tier 1|2|3|4|all] [--verbose] [--fast] [--strict] [--baseline-dir PATH]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Ensure repo root is on sys.path
REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

# Import framework and test modules to register all tests
import tests.e2e.tier1_coverage  # noqa: E402, F401
import tests.e2e.tier2_boundary  # noqa: E402, F401
import tests.e2e.tier3_link_integrity  # noqa: E402, F401
import tests.e2e.tier4_acceptance  # noqa: E402, F401
from tests.e2e.framework import TestSuiteRunner  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(
        description="SDAT / NIRĪKṢĀ v1.2 — Standalone E2E Test Suite Runner",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    python tests/e2e_runner.py --tier 2
    python tests/e2e_runner.py --tier 4 --fast
    python tests/e2e_runner.py --all --fast
    python tests/e2e_runner.py --tier 1 --verbose
        """,
    )
    parser.add_argument(
        "--tier",
        choices=["1", "2", "3", "4", "all"],
        default="all",
        help="Run tests for a specific tier or all tiers (default: all)",
    )
    parser.add_argument(
        "--all",
        dest="run_all",
        action="store_true",
        help="Run tests across all tiers (equivalent to --tier all)",
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Show detailed per-test execution timing and status messages",
    )
    parser.add_argument(
        "--fast", "--skip-slow-pytest",
        dest="fast",
        action="store_true",
        help="Skip the full pytest execution in Tier 4 (runs fast collection check instead)",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Strict mode: fail on any pending milestone files rather than skipping",
    )
    parser.add_argument(
        "--baseline-dir",
        type=str,
        default=None,
        help="Path to baseline manifest directory containing baseline_manifest.json",
    )
    parser.add_argument(
        "--milestone",
        type=int,
        choices=[2, 3, 4, 5, 6],
        default=None,
        help="Filter tests by milestone number (e.g. --milestone 2)",
    )

    args = parser.parse_args()

    baseline_dir_path = Path(args.baseline_dir) if args.baseline_dir else None

    try:
        runner = TestSuiteRunner(
            verbose=args.verbose,
            skip_slow_pytest=args.fast,
            strict=args.strict,
            baseline_dir=baseline_dir_path,
            milestone=args.milestone,
        )
    except (FileNotFoundError, ValueError) as exc:
        print(f"FATAL: {exc}", file=sys.stderr)
        return 1

    if args.run_all:
        args.tier = "all"

    tiers_to_run = [1, 2, 3, 4] if args.tier == "all" else [int(args.tier)]

    for t in tiers_to_run:
        if args.verbose or len(tiers_to_run) > 1:
            print(f"\n>>> Running Tier {t} E2E Tests >>>")
        runner.run_tier(t)

    exit_code = runner.print_summary()
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
