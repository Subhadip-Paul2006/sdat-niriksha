"""TypeScript scanner — Phase 0 stub. Real implementation: Phase 3."""

from __future__ import annotations

from pathlib import Path

from ..models import Signal


class TypeScriptScanner:
    language_id = "typescript"
    file_extensions = (".ts", ".tsx", ".js", ".jsx")

    def discover_files(self, root: Path) -> list[Path]:
        if not root.exists() or not root.is_dir():
            return []
        result: list[Path] = []
        for ext in self.file_extensions:
            result.extend(list(root.rglob(f"*{ext}")))
        return sorted(result)

    def extract_signals(self, files: list[Path]) -> list[Signal]:
        return []
