"""Audit event model for real-time, truthful pipeline progress reporting.

This module defines typed events emitted during audit execution, ensuring:
1. Progress corresponds to real work performed by scanners, agents, and renderers.
2. No artificial delays (time.sleep) or cosmetic stages.
3. Clean separation between audit orchestration and terminal rendering.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Optional


@dataclass(frozen=True)
class TargetValidatedEvent:
    target_root: str
    target_name: str
    is_submodule_detected: bool = False


@dataclass(frozen=True)
class DiscoveryProgressEvent:
    scanners_enabled: tuple[str, ...]
    eligible_files: int
    excluded_files: int


@dataclass(frozen=True)
class ScannerStartEvent:
    language: str
    files_to_scan: int


@dataclass(frozen=True)
class ScannerCompleteEvent:
    language: str
    files_scanned: int
    facts_extracted: int
    duration_ms: float


@dataclass(frozen=True)
class EvidenceAggregationEvent:
    total_raw_facts: int
    correlated_facts: int
    bundles_created: int


@dataclass(frozen=True)
class SwarmDispatchEvent:
    active_agents: tuple[str, ...]
    max_workers: int


@dataclass(frozen=True)
class AgentStartEvent:
    agent_id: str
    agent_name: str


@dataclass(frozen=True)
class AgentCompleteEvent:
    agent_id: str
    agent_name: str
    decisions_count: int
    duration_ms: float


@dataclass(frozen=True)
class AgentRetryEvent:
    agent_id: str
    attempt: int
    max_retries: int
    error: str


@dataclass(frozen=True)
class AgentFailureEvent:
    agent_id: str
    error: str


@dataclass(frozen=True)
class AIEnrichmentStartEvent:
    provider: str
    model: str
    is_enabled: bool


@dataclass(frozen=True)
class AIEnrichmentCompleteEvent:
    provider: str
    model: str
    success: bool
    is_cached: bool
    remediations_count: int
    duration_seconds: float
    error: Optional[str] = None


@dataclass(frozen=True)
class ReportRenderEvent:
    report_name: str
    file_path: str


@dataclass(frozen=True)
class AuditCompleteEvent:
    total_decisions: int
    implemented_count: int
    missing_count: int
    misconfigured_count: int
    duration_seconds: float
    reports_dir: str


# Type alias for event callbacks
AuditEventCallback = Callable[[Any], None]
