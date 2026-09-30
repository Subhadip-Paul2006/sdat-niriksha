"""Tests for the Phase 0 Python scanner stub."""

from __future__ import annotations

from pathlib import Path

import pytest

from sdat.scanners.python_scanner import PythonScanner


class TestPythonScanner:
    """Phase 0 scanner returns empty signals list."""

    def setup_method(self):
        self.scanner = PythonScanner()

    def test_language_id(self):
        assert self.scanner.language_id == "python"

    def test_extensions(self):
        assert ".py" in self.scanner.file_extensions

    def test_discover_files_empty_dir(self, tmp_path: Path):
        assert self.scanner.discover_files(tmp_path) == []

    def test_discover_files_finds_py(self, tmp_path: Path):
        (tmp_path / "main.py").write_text("x = 1")
        (tmp_path / "utils.py").write_text("y = 2")
        found = self.scanner.discover_files(tmp_path)
        assert len(found) == 2

    def test_extract_signals_stub(self, tmp_path: Path):
        (tmp_path / "main.py").write_text("x = 1")
        files = self.scanner.discover_files(tmp_path)
        signals = self.scanner.extract_signals(files)
        assert signals == []  # Phase 0 stub
