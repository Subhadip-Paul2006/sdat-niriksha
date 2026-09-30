"""Go scanner — Phase 0 stub. Real implementation: Phase 4."""

from __future__ import annotations

from pathlib import Path

from ..models import Signal


class GoScanner:
    language_id = "go"
    file_extensions = (".go",)

    def discover_files(self, root: Path) -> list[Path]:
        if not root.exists() or not root.is_dir():
            return []
        return sorted(list(root.rglob("*.go")))

    def extract_signals(self, files: list[Path]) -> list[Signal]:
        return []
