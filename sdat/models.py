"""Data models for SDAT signals, decisions, and audit artifacts."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any


class SignalKind(str, Enum):
    PRESENCE = "presence"
    ABSENCE = "absence"
    WEAKNESS = "weakness"
    CONFIG = "config"


class DecisionStatus(str, Enum):
    IMPLEMENTED = "implemented"
    MISSING = "missing"
    MISCONFIGURED = "misconfigured"
    UNKNOWN = "unknown"


class Priority(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"
    N_A = "n/a"


@dataclass(frozen=True)
class Signal:
    """A detected pattern in source code linking to a concept."""
    concept_id: str
    kind: SignalKind
    file_path: Path
    line_range: tuple[int, int] | None
    evidence: str
    confidence: float = 0.0
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Evidence:
    """Citation for a decision: file, line, snippet, and note."""
    file: str
    line: int
    snippet: str
    note: str = ""


@dataclass(frozen=True)
class Decision:
    """An evaluated verdict on a concept."""
    concept_id: str
    concept_name: str
    status: DecisionStatus
    confidence: float
    priority: Priority = Priority.INFO
    evidence: list["Evidence"] = field(default_factory=list)
    misconfiguration: str | None = None
    gaps: list[str] = field(default_factory=list)
    recommendation: str | None = None


@dataclass(frozen=True)
class FileSignals:
    """All signals produced from a single file during a scan run."""
    file: str
    signals: list[Signal] = field(default_factory=list)


@dataclass(frozen=True)
class AuditManifest:
    """Metadata for a single audit run."""
    run_id: str
    sdat_version: str
    kb_version: str
    auditor_provider: str
    scanners_invoked: list[str]
    target_root: str
    git_head: str | None = None
    duration_seconds: float = 0.0
    signals_count: int = 0
    decisions_count: int = 0
