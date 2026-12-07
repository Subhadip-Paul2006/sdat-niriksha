"""
scripts/e2e_runner.py — Forwarding CLI wrapper to tests/e2e_runner.py.

Usage:
    python scripts/e2e_runner.py [--tier 1|2|3|4|all] [--verbose] [--fast] [--strict]
"""

from __future__ import annotations

import sys
from pathlib import Path

# Add repo root to sys.path
REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tests.e2e_runner import main

if __name__ == "__main__":
    sys.exit(main())
