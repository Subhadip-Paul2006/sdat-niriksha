"""SDAT CLI entry point."""

from __future__ import annotations

import argparse
import sys

from sdat.orchestrator import run_audit_pipeline


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="sdat",
        description="System Design Audit Tool — run an architecture audit on any codebase.",
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    audit_parser = subparsers.add_parser("audit", help="Run a full audit")
    audit_parser.add_argument(
        "target",
        nargs="?",
        default="..",
        help="Target repository path (default: parent directory)",
    )
    audit_parser.add_argument(
        "--config",
        default="config/sdat.config.yaml",
        help="Path to SDAT config file",
    )
    audit_parser.add_argument(
        "--output-dir",
        default="docs/audit",
        help="Directory for audit reports",
    )

    args = parser.parse_args(argv)

    if args.command == "audit":
        try:
            run_audit_pipeline(
                target=args.target,
                config_path=args.config,
                output_dir=args.output_dir,
            )
            return 0
        except FileNotFoundError as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 1
        except PermissionError as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 1

    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
