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

<<<<<<< HEAD
from sdat.ai.enrichment import enrich_findings, render_remediation_markdown
from sdat.ai.gateway import AIEnrichmentResult
from sdat.ai.research import ResearchAgent
from sdat.cache.store import ContentCache
from sdat.config import SDATConfig, load_config
from sdat.events import (
    AIEnrichmentCompleteEvent,
    AIEnrichmentStartEvent,
    AuditCompleteEvent,
    AuditEventCallback,
    DiscoveryProgressEvent,
    EvidenceAggregationEvent,
    ReportRenderEvent,
    ScannerCompleteEvent,
    ScannerStartEvent,
    TargetValidatedEvent,
)
from sdat.evidence.aggregator import EvidenceAggregator
from sdat.knowledge import build_canonical_registry
from sdat.models import Decision, DecisionStatus, EvidenceFact, SignalBridge
=======
from sdat.cache.store import ContentCache
from sdat.evidence.aggregator import EvidenceAggregator
from sdat.frontend.agent import FrontendAgent
from sdat.models import Decision, DecisionStatus, EvidenceFact, Signal, SignalBridge
>>>>>>> origin/main
from sdat.renderer.renderer import (
    render_gaps,
    render_inventory,
    render_misconfigurations,
)
from sdat.scanners.registry import REGISTRY
<<<<<<< HEAD
=======
from sdat.swarm.agents.foundation import FoundationAgent
>>>>>>> origin/main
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
<<<<<<< HEAD
    remediation_path: Optional[str] = None
    telemetry_path: Optional[str] = None
    telemetry: Optional[AuditTelemetry] = None
    ai_enrichment: Optional[AIEnrichmentResult] = None
    warnings: List[str] = field(default_factory=list)
    agent_summary: Optional[Any] = None
=======
    telemetry_path: Optional[str] = None
    telemetry: Optional[AuditTelemetry] = None
    warnings: List[str] = field(default_factory=list)
>>>>>>> origin/main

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

<<<<<<< HEAD
    @property
    def requires_external_evidence_count(self) -> int:
        return sum(
            1 for d in self.decisions
            if d.status in (DecisionStatus.REQUIRES_EXTERNAL_EVIDENCE, DecisionStatus.INSUFFICIENT_EVIDENCE)
        )

    @property
    def insufficient_evidence_count(self) -> int:
        return self.requires_external_evidence_count

=======
>>>>>>> origin/main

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
<<<<<<< HEAD
    output_dir: str | Path = "docs/audit",
    project_type: str | None = None,
=======
    output_dir: str | Path,
    project_type: str = "backend",
>>>>>>> origin/main
    max_workers: int = 4,
    enable_cache: bool = True,
    cache_dir: Optional[str | Path] = None,
    agent_timeout_seconds: float = 30.0,
<<<<<<< HEAD
    enable_ai: bool = True,
    ai_model: Optional[str] = None,
    gemma_model: Optional[str] = None,
    config: SDATConfig | None = None,
    event_callback: Optional[AuditEventCallback] = None,
    isolate_runs: bool = False,
=======
>>>>>>> origin/main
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
<<<<<<< HEAD
        enable_ai: Whether to run AI reasoning and remediation enrichment.
        ai_model: Optional model identifier override (e.g. qwen/qwen3-coder:free).
        gemma_model: Backward-compatible alias for ai_model.
        config: Optional loaded SDATConfig.
        event_callback: Optional callback for real-time progress events.
        isolate_runs: If True, writes reports into output_dir/<run_id>.
=======
>>>>>>> origin/main

    Returns:
        AuditResult with decisions, paths, and structured telemetry.
    """
<<<<<<< HEAD
    config = config or load_config()
    project_type = project_type or config.project_type
    target_root = _resolve_target(target_root)
    run_id = f"audit_{int(time.time())}"

    base_output_dir = Path(output_dir)
    actual_output_dir = base_output_dir / run_id if isolate_runs else base_output_dir
    actual_output_dir.mkdir(parents=True, exist_ok=True)

    if event_callback:
        try:
            event_callback(TargetValidatedEvent(target_root=str(target_root), target_name=target_root.name))
        except Exception:
            pass

    telemetry = AuditTelemetry(run_id=run_id)
    cache = ContentCache(cache_dir=cache_dir or (actual_output_dir / ".sdat_cache"), telemetry=telemetry) if enable_cache else None
=======
    target_root = _resolve_target(target_root)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    run_id = f"audit_{int(time.time())}"
    telemetry = AuditTelemetry(run_id=run_id)
    cache = ContentCache(cache_dir=cache_dir or (output_dir / ".sdat_cache"), telemetry=telemetry) if enable_cache else None
>>>>>>> origin/main

    # ─────────────────────────────────────────────────────────────────────────
    # Phase 1: Multi-Language Scanning with Registry & Caching
    # ─────────────────────────────────────────────────────────────────────────
    all_facts: list[EvidenceFact] = []
<<<<<<< HEAD

    active_scanner_langs = [
        lang_name for lang_name, conf in REGISTRY.items()
        if lang_name in config.scanners and conf.get("enabled", False) and conf.get("scanner_class")
    ]
    if event_callback:
        try:
            event_callback(
                DiscoveryProgressEvent(
                    scanners_enabled=tuple(active_scanner_langs),
                    eligible_files=0,
                    excluded_files=0,
                )
            )
        except Exception:
            pass

    for lang_name, conf in REGISTRY.items():
        if lang_name not in config.scanners or not conf.get("enabled", False):
=======
    all_signals: list[Signal] = []

    for lang_name, conf in REGISTRY.items():
        if not conf.get("enabled", False):
>>>>>>> origin/main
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
<<<<<<< HEAD
            ".gemini", ".kilo", *config.exclude_paths,
=======
            ".gemini", ".kilo",
>>>>>>> origin/main
        }
        try:
            discovered = scanner.discover_files(target_root, exclude_dirs=default_excludes)
        except TypeError:
            discovered = scanner.discover_files(target_root)
<<<<<<< HEAD
        discovered = discovered[:config.max_files_per_scan]
        size_limit = config.file_size_limit_mb * 1024 * 1024
        accepted_files: list[Path] = []
        for path in discovered:
            try:
                if path.stat().st_size <= size_limit:
                    accepted_files.append(path)
            except OSError:
                continue
        discovered = accepted_files
        if not discovered:
            continue

        if event_callback:
            try:
                event_callback(ScannerStartEvent(language=scanner.language_id, files_to_scan=len(discovered)))
            except Exception:
                pass

        facts_before = len(all_facts)
        scan_start = time.perf_counter()

=======
        if not discovered:
            continue

>>>>>>> origin/main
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
<<<<<<< HEAD
=======
                        all_signals.append(SignalBridge.to_legacy_signal(fact))
>>>>>>> origin/main
                    except Exception:
                        pass
                continue

            # Uncached: run scanner with telemetry timer
            with telemetry.time_scanner(scanner.language_id):
                try:
                    facts = scanner.scan_file_evidence(file_path)
                    all_facts.extend(facts)
<<<<<<< HEAD
=======
                    for f in facts:
                        all_signals.append(SignalBridge.to_legacy_signal(f))
>>>>>>> origin/main

                    if cache and file_hash:
                        cache.put(cache_key, [f.to_dict() for f in facts])
                except Exception as exc:
                    telemetry.record_agent_failure(f"scanner_{scanner.language_id}", str(exc))
                    continue

<<<<<<< HEAD
        if event_callback:
            try:
                scanner_facts = len(all_facts) - facts_before
                event_callback(
                    ScannerCompleteEvent(
                        language=scanner.language_id,
                        files_scanned=len(discovered),
                        facts_extracted=scanner_facts,
                        duration_ms=round((time.perf_counter() - scan_start) * 1000.0, 2),
                    )
                )
            except Exception:
                pass

=======
>>>>>>> origin/main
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
<<<<<<< HEAD
        if event_callback:
            try:
                event_callback(
                    EvidenceAggregationEvent(
                        total_raw_facts=len(all_facts),
                        correlated_facts=len(correlated_facts),
                        bundles_created=len(bundles),
                    )
                )
            except Exception:
                pass
=======
>>>>>>> origin/main

    # ─────────────────────────────────────────────────────────────────────────
    # Phase 3: Agent Swarm Dispatch
    # ─────────────────────────────────────────────────────────────────────────
<<<<<<< HEAD
    knowledge_registry = build_canonical_registry()
    registry_warnings = knowledge_registry.validate_integrity()
=======
>>>>>>> origin/main
    project_context: dict[str, Any] = {
        "target_root": str(target_root),
        "run_id": run_id,
        "project_type": project_type,
<<<<<<< HEAD
        "evidence_facts": correlated_facts,
        "signals": [SignalBridge.to_legacy_signal(fact) for fact in correlated_facts],
        "bundles": bundles,
    }

    from sdat.swarm.registry import get_default_agent_registry
    agent_registry = get_default_agent_registry()
    swarm_agents, registry_summary = agent_registry.resolve_dispatch_plan(
        config=config,
        project_context=project_context,
        correlated_facts=correlated_facts,
    )
    if telemetry:
        telemetry.agent_statuses = registry_summary.to_dict()
=======
        "evidence_facts": all_facts,
        "signals": all_signals,
        "bundles": bundles,
    }

    swarm_agents = [
        FoundationAgent(agent_id="F-01", agent_name="foundation_agent"),
        FrontendAgent(agent_id="D-21"),
    ]
>>>>>>> origin/main

    orchestrator = SwarmOrchestrator(
        max_workers=max_workers,
        agent_timeout_seconds=agent_timeout_seconds,
        max_retries=2,
        backoff_base_seconds=0.25,
        cache=cache,
        telemetry=telemetry,
<<<<<<< HEAD
        event_callback=event_callback,
=======
>>>>>>> origin/main
    )

    merged_output = orchestrator.run_swarm(swarm_agents, project_context)
    decisions = merged_output.decisions
    warnings = merged_output.warnings
<<<<<<< HEAD
    warnings.extend(f"Knowledge registry validation: {warning}" for warning in registry_warnings)
    for pending_agent in registry_summary.pending_agents:
        warnings.append(
            f"Configured agent {pending_agent.agent_id} ({pending_agent.name}) has no runtime implementation and is tracked as pending_implementation."
        )
    for unsupported_agent in registry_summary.unsupported_agents:
        warnings.append(
            f"Configured agent {unsupported_agent.agent_id} ({unsupported_agent.name}) is unsupported for current workload: {unsupported_agent.reason}"
        )

    # ─────────────────────────────────────────────────────────────────────────
    # Phase 4: AI Reasoning & Solution Remediation (Qwen3-Coder / Open-Weight Models)
    # ─────────────────────────────────────────────────────────────────────────
    ai_enrichment: Optional[AIEnrichmentResult] = None
    with telemetry.time_operation("ai_enrichment"):
        try:
            model_choice = ai_model or gemma_model
            ai_config = config.to_ai_config(model_choice)
            if event_callback:
                try:
                    event_callback(
                        AIEnrichmentStartEvent(
                            provider=ai_config.provider,
                            model=ai_config.model or "default",
                            is_enabled=enable_ai and ai_config.is_available,
                        )
                    )
                except Exception:
                    pass

            research_report: dict[str, Any] | None = None
            if config.research_enabled and enable_ai and ai_config.is_available:
                with telemetry.time_operation("research_context"):
                    research_report = ResearchAgent(ai_config, telemetry).research(
                        decisions, target_root=str(target_root), max_concepts=3
                    )
            ai_enrichment = enrich_findings(
                decisions=decisions,
                target_root=target_root,
                enable_ai=enable_ai,
                model_override=model_choice,
                output_dir=actual_output_dir,
                ai_config=ai_config,
                research_report=research_report,
            )

            if event_callback:
                try:
                    event_callback(
                        AIEnrichmentCompleteEvent(
                            provider=ai_enrichment.provider if ai_enrichment else "none",
                            model=ai_enrichment.model if ai_enrichment else "none",
                            success=bool(ai_enrichment and ai_enrichment.available),
                            is_cached=bool(ai_enrichment and ai_enrichment.is_cached),
                            remediations_count=len(ai_enrichment.remediations) if ai_enrichment else 0,
                            duration_seconds=ai_enrichment.duration_seconds if ai_enrichment else 0.0,
                            error=ai_enrichment.error if ai_enrichment else None,
                        )
                    )
                except Exception:
                    pass
        except Exception as exc:
            warnings.append(f"AI enrichment warning: {exc}")
            if event_callback:
                try:
                    event_callback(
                        AIEnrichmentCompleteEvent(
                            provider="error",
                            model="none",
                            success=False,
                            is_cached=False,
                            remediations_count=0,
                            duration_seconds=0.0,
                            error=str(exc),
                        )
                    )
                except Exception:
                    pass

    # ─────────────────────────────────────────────────────────────────────────
    # Phase 5: Render Reports & Telemetry
    # ─────────────────────────────────────────────────────────────────────────
    with telemetry.time_operation("report_generation"):
        timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
        inventory_md = render_inventory(decisions, str(target_root), agent_summary=registry_summary)
        gaps_md = render_gaps(decisions, str(target_root))
        misconfig_md = render_misconfigurations(decisions, str(target_root))

        remediation_path_str: Optional[str] = None
        if ai_enrichment:
            remediation_md = render_remediation_markdown(ai_enrichment, decisions, str(target_root))
            rem_path = actual_output_dir / "04-remediation.md"
            rem_path.write_text(remediation_md, encoding="utf-8")
            remediation_path_str = str(rem_path)
            if event_callback:
                try:
                    event_callback(ReportRenderEvent(report_name="04-remediation.md", file_path=remediation_path_str))
                except Exception:
                    pass

            if ai_enrichment.executive_summary:
                mode_str = "Live Inference" if not ai_enrichment.is_cached else "Offline Cached"
                model_label = ai_enrichment.model if ai_enrichment.model != "none" else "AI"
                ai_banner = f"> **AI Architectural Summary** ({model_label} - {mode_str}): {ai_enrichment.executive_summary}\n\n"
                inventory_md = f"{ai_banner}{inventory_md}"

=======

    # ─────────────────────────────────────────────────────────────────────────
    # Phase 4: Render Reports & Telemetry
    # ─────────────────────────────────────────────────────────────────────────
    with telemetry.time_operation("report_generation"):
        timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
        inventory_md = render_inventory(decisions, str(target_root))
        gaps_md = render_gaps(decisions, str(target_root))
        misconfig_md = render_misconfigurations(decisions, str(target_root))

>>>>>>> origin/main
        try:
            telemetry.finalize()
            telemetry_md = telemetry.render_markdown_summary()
        except Exception as exc:
            telemetry_md = f"*(Telemetry generation error: {exc})*"
            warnings.append(f"Telemetry finalization warning: {exc}")

        inventory_with_telemetry = f"{inventory_md}\n\n---\n\n{telemetry_md}\n"

<<<<<<< HEAD
        inv_path = actual_output_dir / "01-inventory.md"
        gaps_path = actual_output_dir / "02-gaps.md"
        misconfig_path = actual_output_dir / "03-misconfigurations.md"
        telemetry_json_path = actual_output_dir / "telemetry.json"

        inv_path.write_text(inventory_with_telemetry, encoding="utf-8")
        if event_callback:
            try:
                event_callback(ReportRenderEvent(report_name="01-inventory.md", file_path=str(inv_path)))
            except Exception:
                pass

        gaps_path.write_text(gaps_md, encoding="utf-8")
        if event_callback:
            try:
                event_callback(ReportRenderEvent(report_name="02-gaps.md", file_path=str(gaps_path)))
            except Exception:
                pass

        misconfig_path.write_text(misconfig_md, encoding="utf-8")
        if event_callback:
            try:
                event_callback(ReportRenderEvent(report_name="03-misconfigurations.md", file_path=str(misconfig_path)))
            except Exception:
                pass
=======
        inv_path = output_dir / "01-inventory.md"
        gaps_path = output_dir / "02-gaps.md"
        misconfig_path = output_dir / "03-misconfigurations.md"
        telemetry_json_path = output_dir / "telemetry.json"

        inv_path.write_text(inventory_with_telemetry, encoding="utf-8")
        gaps_path.write_text(gaps_md, encoding="utf-8")
        misconfig_path.write_text(misconfig_md, encoding="utf-8")
>>>>>>> origin/main

        # Telemetry write is resilient and non-blocking
        saved_telemetry_path: str | None = None
        try:
            telemetry_json_path.write_text(
                json.dumps(telemetry.to_dict(), indent=2),
                encoding="utf-8",
            )
            saved_telemetry_path = str(telemetry_json_path)
<<<<<<< HEAD
            if event_callback:
                try:
                    event_callback(ReportRenderEvent(report_name="telemetry.json", file_path=saved_telemetry_path))
                except Exception:
                    pass
        except Exception as exc:
            warnings.append(f"Telemetry file persistence error: {exc}")

    audit_res = AuditResult(
=======
        except Exception as exc:
            warnings.append(f"Telemetry file persistence error: {exc}")

    return AuditResult(
>>>>>>> origin/main
        target_root=str(target_root),
        timestamp=timestamp,
        decisions=decisions,
        inventory_path=str(inv_path),
        gaps_path=str(gaps_path),
        misconfigurations_path=str(misconfig_path),
<<<<<<< HEAD
        remediation_path=remediation_path_str,
        telemetry_path=saved_telemetry_path,
        telemetry=telemetry,
        ai_enrichment=ai_enrichment,
        warnings=warnings,
        agent_summary=registry_summary,
    )

    if event_callback:
        try:
            dur_s = round(time.perf_counter() - telemetry.start_time, 2)
            event_callback(
                AuditCompleteEvent(
                    total_decisions=audit_res.total_decisions,
                    implemented_count=audit_res.implemented_count,
                    missing_count=audit_res.missing_count,
                    misconfigured_count=audit_res.misconfigured_count,
                    duration_seconds=dur_s,
                    reports_dir=str(actual_output_dir),
                )
            )
        except Exception:
            pass

    return audit_res
=======
        telemetry_path=saved_telemetry_path,
        telemetry=telemetry,
        warnings=warnings,
    )
>>>>>>> origin/main
