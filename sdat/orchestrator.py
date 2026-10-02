"""SDAT Orchestrator — wires together discovery, multi-language scanning, evidence aggregation, swarm agents, and reporting.

Production-Grade System Design:
1. Multi-language scanning with registry discovery, caching, and per-scanner timers.
2. Content-hashed caching to avoid redundant file scans and guarantee idempotency.
3. Common Evidence Model (EvidenceFact $\\rightarrow$ EvidenceAggregator $\\rightarrow$ EvidenceBundle).
4. Resilient Swarm Orchestrator with bounded concurrency, per-agent timeouts, failure isolation, and retries.
5. Structured telemetry capturing duration, memory, evidence counts, active/failed agents, and cache performance.
6. Deterministic result merging and report generation.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, List, Optional, Set

from sdat.cache.store import ContentCache
from sdat.evidence.aggregator import EvidenceAggregator
from sdat.frontend.agent import FrontendAgent
from sdat.models import Decision, DecisionStatus, EvidenceFact, Signal, SignalBridge
from sdat.renderer.renderer import (
    render_gaps,
    render_inventory,
    render_misconfigurations,
)
from sdat.scanners.registry import REGISTRY
from sdat.swarm.agents.foundation import FoundationAgent
from sdat.swarm.orchestrator import SwarmOrchestrator
from sdat.telemetry.tracker import AuditTelemetry


def _resolve_target(target: str | Path) -> Path:
    """Resolve a target path to an absolute Path, rejecting dangerous roots."""
    p = Path(target).resolve()
    # Reject drive roots (e.g., C:\) as too broad / dangerous
    if p.parent == p or str(p) in (r"\\", "/"):
        raise PermissionError(f"Target path too broad or unsafe: {p}")
    return p


@dataclass(frozen=True)
class AuditResult:
    """Final output of an SDAT audit run."""
    target_root: str
    timestamp: str
    decisions: List[Decision] = field(default_factory=list)
    inventory_path: Optional[str] = None
    gaps_path: Optional[str] = None
    misconfigurations_path: Optional[str] = None
    telemetry_path: Optional[str] = None
    telemetry: Optional[AuditTelemetry] = None
    warnings: List[str] = field(default_factory=list)

    @property
    def total_decisions(self) -> int:
        return len(self.decisions)

    @property
    def implemented_count(self) -> int:
        return sum(1 for d in self.decisions if d.status == DecisionStatus.IMPLEMENTED)

    @property
    def missing_count(self) -> int:
        return sum(1 for d in self.decisions if d.status == DecisionStatus.MISSING)

    @property
    def misconfigured_count(self) -> int:
        return sum(1 for d in self.decisions if d.status == DecisionStatus.MISCONFIGURED)


FORBIDDEN_SECRET_NAMES = {
    ".env", ".env.local", ".env.production", ".env.staging", ".env.test",
    "id_rsa", "id_ed25519", "id_ecdsa", "id_dsa",
}
FORBIDDEN_SECRET_EXTENSIONS = {
    "key", "pem", "p12", "pfx", "pkcs12", "keystore", "jks",
}


def is_secret_file(p: Path) -> bool:
    """Return True if path points to a secret or credential file per SECURITY.md."""
    name_lower = p.name.lower()
    if name_lower in FORBIDDEN_SECRET_NAMES or name_lower.startswith(".env"):
        return True
    ext = p.suffix.lower().lstrip(".")
    if ext in FORBIDDEN_SECRET_EXTENSIONS:
        return True
    return False


def discover_files(
    target_root: str | Path,
    extensions: Set[str],
    exclude_dirs: Optional[Set[str]] = None,
) -> List[Path]:
    """Return all files under *target_root* matching one of *extensions*."""
    if exclude_dirs is None:
        exclude_dirs = {"venv", ".venv", "__pycache__", "node_modules", ".git", "dist", "build", ".sdat_cache"}
    root = Path(target_root)
    if not root.exists():
        return []
    return [
        f
        for f in root.rglob("*")
        if f.is_file()
        and f.suffix.lower().lstrip(".") in extensions
        and not any(part in exclude_dirs for part in f.parts)
        and not is_secret_file(f)
    ]


def run_audit_pipeline(
    target_root: str | Path,
    output_dir: str | Path,
    project_type: str = "backend",
    max_workers: int = 4,
    enable_cache: bool = True,
    cache_dir: Optional[str | Path] = None,
    agent_timeout_seconds: float = 30.0,
) -> AuditResult:
    """Run a complete production-grade SDAT audit and write reports to *output_dir*.

    Args:
        target_root: Root of the project to audit.
        output_dir: Directory to write report files into.
        project_type: Project category (backend, frontend, ml, etc.).
        max_workers: Bounded concurrency worker limit for scanners and swarm.
        enable_cache: Whether to use content-hashed caching for scans and tasks.
        cache_dir: Optional directory for persistent disk caching.
        agent_timeout_seconds: Timeout limit per agent before cancellation.

    Returns:
        AuditResult with decisions, paths, and structured telemetry.
    """
    target_root = _resolve_target(target_root)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    run_id = f"audit_{int(time.time())}"
    telemetry = AuditTelemetry(run_id=run_id)
    cache = ContentCache(cache_dir=cache_dir or (output_dir / ".sdat_cache"), telemetry=telemetry) if enable_cache else None

    # ─────────────────────────────────────────────────────────────────────────
    # Phase 1: Multi-Language Scanning with Registry & Caching
    # ─────────────────────────────────────────────────────────────────────────
    all_facts: list[EvidenceFact] = []
    all_signals: list[Signal] = []

    for lang_name, conf in REGISTRY.items():
        if not conf.get("enabled", False):
            continue
        scanner_cls = conf.get("scanner_class")
        if not scanner_cls:
            continue

        try:
            scanner = scanner_cls()
        except Exception:
            continue

        default_excludes = {
            "venv", ".venv", "__pycache__", "node_modules", ".git", "dist",
            "build", ".sdat_cache", ".sdat-cache", ".ruff_cache", ".pytest_cache",
            ".gemini", ".kilo",
        }
        try:
            discovered = scanner.discover_files(target_root, exclude_dirs=default_excludes)
        except TypeError:
            discovered = scanner.discover_files(target_root)
        if not discovered:
            continue

        for file_path in discovered:
            if is_secret_file(file_path):
                continue
            file_hash = ContentCache.hash_file(file_path)
            cache_key = f"scan_{scanner.language_id}_{file_hash}"

            cached_facts_data: list[dict[str, Any]] | None = cache.get(cache_key) if cache and file_hash else None
            if cached_facts_data is not None:
                # Reconstitute cached facts
                for fd in cached_facts_data:
                    try:
                        fact = EvidenceFact.from_dict(fd)
                        all_facts.append(fact)
                        all_signals.append(SignalBridge.to_legacy_signal(fact))
                    except Exception:
                        pass
                continue

            # Uncached: run scanner with telemetry timer
            with telemetry.time_scanner(scanner.language_id):
                try:
                    facts = scanner.scan_file_evidence(file_path)
                    all_facts.extend(facts)
                    for f in facts:
                        all_signals.append(SignalBridge.to_legacy_signal(f))

                    if cache and file_hash:
                        cache.put(cache_key, [f.to_dict() for f in facts])
                except Exception as exc:
                    telemetry.record_agent_failure(f"scanner_{scanner.language_id}", str(exc))
                    continue

    # ─────────────────────────────────────────────────────────────────────────
    # Phase 2: Evidence Aggregation
    # ─────────────────────────────────────────────────────────────────────────
    with telemetry.time_operation("aggregation"):
        aggregator = EvidenceAggregator()
        correlated_facts = aggregator.correlate(all_facts)
        bundles = aggregator.aggregate(all_facts)
        telemetry.set_evidence_counts(
            raw=len(all_facts),
            correlated=len(correlated_facts),
            bundles=len(bundles),
        )

    # ─────────────────────────────────────────────────────────────────────────
    # Phase 3: Agent Swarm Dispatch
    # ─────────────────────────────────────────────────────────────────────────
    project_context: dict[str, Any] = {
        "target_root": str(target_root),
        "run_id": run_id,
        "project_type": project_type,
        "evidence_facts": all_facts,
        "signals": all_signals,
        "bundles": bundles,
    }

    swarm_agents = [
        FoundationAgent(agent_id="F-01", agent_name="foundation_agent"),
        FrontendAgent(agent_id="D-21"),
    ]

    orchestrator = SwarmOrchestrator(
        max_workers=max_workers,
        agent_timeout_seconds=agent_timeout_seconds,
        max_retries=2,
        backoff_base_seconds=0.25,
        cache=cache,
        telemetry=telemetry,
    )

    merged_output = orchestrator.run_swarm(swarm_agents, project_context)
    decisions = merged_output.decisions
    warnings = merged_output.warnings

    # ─────────────────────────────────────────────────────────────────────────
    # Phase 4: Render Reports & Telemetry
    # ─────────────────────────────────────────────────────────────────────────
    with telemetry.time_operation("report_generation"):
        timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
        inventory_md = render_inventory(decisions, str(target_root))
        gaps_md = render_gaps(decisions, str(target_root))
        misconfig_md = render_misconfigurations(decisions, str(target_root))

        try:
            telemetry.finalize()
            telemetry_md = telemetry.render_markdown_summary()
        except Exception as exc:
            telemetry_md = f"*(Telemetry generation error: {exc})*"
            warnings.append(f"Telemetry finalization warning: {exc}")

        inventory_with_telemetry = f"{inventory_md}\n\n---\n\n{telemetry_md}\n"

        inv_path = output_dir / "01-inventory.md"
        gaps_path = output_dir / "02-gaps.md"
        misconfig_path = output_dir / "03-misconfigurations.md"
        telemetry_json_path = output_dir / "telemetry.json"

        inv_path.write_text(inventory_with_telemetry, encoding="utf-8")
        gaps_path.write_text(gaps_md, encoding="utf-8")
        misconfig_path.write_text(misconfig_md, encoding="utf-8")

        # Telemetry write is resilient and non-blocking
        saved_telemetry_path: str | None = None
        try:
            telemetry_json_path.write_text(
                json.dumps(telemetry.to_dict(), indent=2),
                encoding="utf-8",
            )
            saved_telemetry_path = str(telemetry_json_path)
        except Exception as exc:
            warnings.append(f"Telemetry file persistence error: {exc}")

    return AuditResult(
        target_root=str(target_root),
        timestamp=timestamp,
        decisions=decisions,
        inventory_path=str(inv_path),
        gaps_path=str(gaps_path),
        misconfigurations_path=str(misconfig_path),
        telemetry_path=saved_telemetry_path,
        telemetry=telemetry,
        warnings=warnings,
    )
