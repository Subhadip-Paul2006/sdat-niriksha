"""Python scanner — Phase 0 stub.

Phase 0 produces zero signals. Phase 2 implements real AST-based detection.
"""

from __future__ import annotations

from pathlib import Path

from ..models import Signal


class PythonScanner:
    """Phase 0 stub. Real implementation lands in Phase 2."""

    language_id = "python"
    file_extensions = (".py",)

    def discover_files(self, root: Path) -> list[Path]:
        """Walk root, return Python source files."""
        if not root.exists() or not root.is_dir():
            return []
        return sorted(list(root.rglob("*.py")))

    def extract_signals(self, files: list[Path]) -> list[Signal]:
        """Phase 0: return empty signal list. Phase 2: emit real signals."""
        return []