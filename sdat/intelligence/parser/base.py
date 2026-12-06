"""Base protocol and parsing result models for language symbol extractors.

This protocol provides the contract for all deep language extractors
(Python, TypeScript, Go, Rust, Java, PHP, C/C++) in the Project Intelligence Engine.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol, runtime_checkable

from ..models import CallEdge, DependencyEdge, SymbolDefinition


@dataclass(frozen=True, slots=True)
class ExtractionError:
    """Represents a syntax, decoding, or parsing error encountered during extraction."""

    file_path: Path
    message: str
    line_number: int | None = None
    column_number: int | None = None
    severity: str = "error"  # 'error', 'warning'


@dataclass(frozen=True, slots=True)
class ParsedFileResult:
    """The complete result of parsing a single source file."""

    file_path: Path
    language_id: str
    symbols: tuple[SymbolDefinition, ...] = field(default_factory=tuple)
    calls: tuple[CallEdge, ...] = field(default_factory=tuple)
    dependencies: tuple[DependencyEdge, ...] = field(default_factory=tuple)
    errors: tuple[ExtractionError, ...] = field(default_factory=tuple)

    @property
    def has_errors(self) -> bool:
        return any(e.severity == "error" for e in self.errors)


@runtime_checkable
class SymbolExtractor(Protocol):
    """Protocol implemented by all language-specific symbol extractors."""

    language_id: str
    file_extensions: tuple[str, ...]

    def extract_file(
        self,
        file_path: Path | str,
        content: str | None = None,
        module_prefix: str | None = None,
    ) -> ParsedFileResult:
        """Parse a single source file and extract its symbols, calls, and dependencies.

        Args:
            file_path: Path to the target source file.
            content: Optional pre-loaded source code string. If None, reads from disk.
            module_prefix: Optional prefix for fully qualified symbol names.

        Returns:
            ParsedFileResult containing symbols, calls, dependencies, and errors.
        """
        ...
