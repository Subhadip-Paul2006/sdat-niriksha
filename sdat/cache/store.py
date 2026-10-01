"""SDAT Cache & Deduplication Subsystem.

Provides deterministic, thread-safe in-memory and persistent caching for:
- File-level scanner results (keyed by file content SHA-256 hash)
- Agent concept evaluation results (keyed by EvidenceBundle hash)
- Deduplication of redundant tasks
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import threading
from typing import Any, Optional

from sdat.telemetry.tracker import AuditTelemetry


class ContentCache:
    """Thread-safe content-hashed cache with optional disk persistence."""

    def __init__(self, cache_dir: Optional[Path | str] = None, telemetry: Optional[AuditTelemetry] = None) -> None:
        self.cache_dir = Path(cache_dir) if cache_dir else None
        self.telemetry = telemetry
        self._lock = threading.Lock()
        self._memory_cache: dict[str, Any] = {}

        if self.cache_dir:
            try:
                self.cache_dir.mkdir(parents=True, exist_ok=True)
            except OSError:
                self.cache_dir = None

    @staticmethod
    def hash_content(content: str | bytes) -> str:
        """Compute SHA-256 hash of text or binary content."""
        if isinstance(content, str):
            content = content.encode("utf-8", errors="replace")
        return hashlib.sha256(content).hexdigest()

    @staticmethod
    def hash_file(file_path: Path | str) -> str:
        """Compute SHA-256 hash of a file's contents."""
        path = Path(file_path)
        try:
            return hashlib.sha256(path.read_bytes()).hexdigest()
        except OSError:
            return ""

    def get(self, key: str) -> Any | None:
        """Retrieve cached value by key. Updates telemetry if configured."""
        with self._lock:
            # 1. Check in-memory cache
            if key in self._memory_cache:
                if self.telemetry:
                    self.telemetry.record_cache_hit()
                return self._memory_cache[key]

            # 2. Check persistent disk cache
            if self.cache_dir:
                file_path = self.cache_dir / f"{key}.json"
                if file_path.exists():
                    try:
                        data = json.loads(file_path.read_text(encoding="utf-8"))
                        self._memory_cache[key] = data
                        if self.telemetry:
                            self.telemetry.record_cache_hit()
                        return data
                    except (OSError, json.JSONDecodeError):
                        pass

            if self.telemetry:
                self.telemetry.record_cache_miss()
            return None

    def put(self, key: str, value: Any) -> None:
        """Store value in memory and optionally on disk."""
        with self._lock:
            self._memory_cache[key] = value

            if self.cache_dir:
                file_path = self.cache_dir / f"{key}.json"
                try:
                    file_path.write_text(json.dumps(value), encoding="utf-8")
                except OSError:
                    pass

    def has(self, key: str) -> bool:
        """Check whether a key exists in memory or disk cache without telemetry mutation."""
        with self._lock:
            if key in self._memory_cache:
                return True
            if self.cache_dir:
                return (self.cache_dir / f"{key}.json").exists()
            return False

    def clear(self) -> None:
        """Clear memory cache and remove persistent files."""
        with self._lock:
            self._memory_cache.clear()
            if self.cache_dir and self.cache_dir.exists():
                for f in self.cache_dir.glob("*.json"):
                    try:
                        f.unlink()
                    except OSError:
                        pass
