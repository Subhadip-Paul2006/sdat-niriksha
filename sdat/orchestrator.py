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
import ntpath
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import TYPE_CHECKING, Any, Callable, List, Optional, Set

from sdat.ai.config import AIConfig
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
from sdat.renderer.renderer import (
    render_gaps,
    render_inventory,
    render_misconfigurations,
)
from sdat.scanners.registry import REGISTRY
from sdat.swarm.orchestrator import SwarmOrchestrator
from sdat.telemetry.tracker import AuditTelemetry

if TYPE_CHECKING:
    from sdat.intelligence.resolution.go_mod import GoModInfo


def _is_dangerous_root(target: str | Path) -> bool:
    """Return True if target represents a filesystem root on POSIX or Windows."""
    raw = str(target).strip()
    if not raw or raw in ("/", "\\", "//", r"\\"):
        return True

    # Check POSIX root representations
    if raw in ("/", "//") or PurePosixPath(raw).parts == ("/",):
        return True

    # Check Windows drive root or UNC share root (evaluated cross-platform)
    drive, rest = ntpath.splitdrive(raw)
    if drive and rest in ("", "\\", "/", "\\\\", "//"):
        return True
    wp = PureWindowsPath(raw)
    if wp.drive and (len(wp.parts) == 1 or wp.parts == (wp.drive,) or wp.parts == (f"{wp.drive}\\",)):
        return True

    # Check resolved native platform path
    try:
        p = Path(target).resolve()
        if p.parent == p or str(p) in (r"\\", "/"):
            return True
    except Exception:
        pass

    return False


def _resolve_target(target: str | Path) -> Path:
    """Resolve a target path to an absolute Path, rejecting dangerous roots."""
    if _is_dangerous_root(target):
        raise PermissionError(f"Target path too broad or unsafe: {target}")
    return Path(target).resolve()


def _resolve_go_module_prefix(
    file_path: Path,
    target_root: Path,
    go_mod_cache: dict[Path, GoModInfo | None],
    parse_go_mod_fn: Callable[..., GoModInfo | None],
) -> str | None:
    """Compute Go package import path prefix from enclosing go.mod / replace / relative dir."""
    try:
        resolved_root = target_root.resolve()
        file_dir = file_path.resolve().parent
    except OSError:
        return None

    if not file_dir.is_relative_to(resolved_root):
        return None

    enclosing_mod: GoModInfo | None = None
    curr = file_dir
    while True:
        if curr not in go_mod_cache:
            mod_candidate = curr / "go.mod"
            go_mod_cache[curr] = (
                parse_go_mod_fn(mod_candidate, target_root=resolved_root)
                if mod_candidate.is_file()
                else None
            )
        cached = go_mod_cache[curr]
        if cached is not None:
            enclosing_mod = cached
            break
        if curr == resolved_root or curr.parent == curr:
            break
        curr = curr.parent

    if enclosing_mod is not None:
        local_replaces = [
            rep
            for rep in enclosing_mod.replaces
            if rep.local_dir is not None and file_dir.is_relative_to(rep.local_dir)
        ]
        if local_replaces:
            best_rep = max(
                local_replaces,
                key=lambda r: (len(r.local_dir.parts) if r.local_dir else 0, len(r.old_path)),
            )
            if best_rep.local_dir is not None:
                rel = file_dir.relative_to(best_rep.local_dir).as_posix()
                old_base = best_rep.old_path.rstrip("/")
                return old_base if rel == "." else f"{old_base}/{rel}"

        mod_base = (
            enclosing_mod.mod_file.parent.resolve()
            if enclosing_mod.mod_file is not None
            else resolved_root
        )
        if file_dir.is_relative_to(mod_base):
            rel = file_dir.relative_to(mod_base).as_posix()
            mod_root_path = enclosing_mod.module_path.rstrip("/")
            return mod_root_path if rel == "." else f"{mod_root_path}/{rel}"

    rel = file_dir.relative_to(resolved_root).as_posix()
    return None if rel == "." else rel


@dataclass(frozen=True)
class AuditResult:
    """Final output of an SDAT audit run."""
    target_root: str
    timestamp: str
    decisions: List[Decision] = field(default_factory=list)
    inventory_path: Optional[str] = None
    gaps_path: Optional[str] = None
    misconfigurations_path: Optional[str] = None
    remediation_path: Optional[str] = None
    telemetry_path: Optional[str] = None
    telemetry: Optional[AuditTelemetry] = None
    ai_enrichment: Optional[AIEnrichmentResult] = None
    warnings: List[str] = field(default_factory=list)
    agent_summary: Optional[Any] = None
    project_profile: Optional[Any] = None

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

    @property
    def requires_external_evidence_count(self) -> int:
        return sum(
            1 for d in self.decisions
            if d.status in (DecisionStatus.REQUIRES_EXTERNAL_EVIDENCE, DecisionStatus.INSUFFICIENT_EVIDENCE)
        )

    @property
    def insufficient_evidence_count(self) -> int:
        return self.requires_external_evidence_count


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
    from sdat.fs import safe_find_files
    files = safe_find_files(target_root, extensions=extensions, exclude_dirs=exclude_dirs)
    return [f for f in files if not is_secret_file(f)]


def run_audit_pipeline(
    target_root: str | Path,
    output_dir: str | Path = "docs/audit",
    project_type: str | None = None,
    max_workers: int = 4,
    enable_cache: bool = True,
    cache_dir: Optional[str | Path] = None,
    agent_timeout_seconds: float = 30.0,
    enable_ai: bool = True,
    ai_model: Optional[str] = None,
    gemma_model: Optional[str] = None,
    config: SDATConfig | None = None,
    event_callback: Optional[AuditEventCallback] = None,
    isolate_runs: bool = False,
    ai_config: Optional[AIConfig] = None,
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
        enable_ai: Whether to run AI reasoning and remediation enrichment.
        ai_model: Optional model identifier override (e.g. qwen/qwen3-coder:free).
        gemma_model: Backward-compatible alias for ai_model.
        config: Optional loaded SDATConfig.
        event_callback: Optional callback for real-time progress events.
        isolate_runs: If True, writes reports into output_dir/<run_id>.
        ai_config: Optional pre-configured or mocked AIConfig for dependency injection.

    Returns:
        AuditResult with decisions, paths, and structured telemetry.
    """
    config = config or load_config()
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

    # ─────────────────────────────────────────────────────────────────────────
    # Phase 1: Multi-Language Scanning with Registry & Caching
    # ─────────────────────────────────────────────────────────────────────────
    all_facts: list[EvidenceFact] = []
    all_scanned_files: list[Path] = []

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
            ".gemini", ".kilo", "vendor", *config.exclude_paths,
        }
        try:
            discovered = scanner.discover_files(target_root, exclude_dirs=default_excludes)
        except TypeError:
            discovered = scanner.discover_files(target_root)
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
        all_scanned_files.extend(discovered)

        if event_callback:
            try:
                event_callback(ScannerStartEvent(language=scanner.language_id, files_to_scan=len(discovered)))
            except Exception:
                pass

        facts_before = len(all_facts)
        scan_start = time.perf_counter()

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
                    except Exception:
                        pass
                continue

            # Uncached: run scanner with telemetry timer
            with telemetry.time_scanner(scanner.language_id):
                try:
                    facts = scanner.scan_file_evidence(file_path)
                    all_facts.extend(facts)

                    if cache and file_hash:
                        cache.put(cache_key, [f.to_dict() for f in facts])
                except Exception as exc:
                    telemetry.record_agent_failure(f"scanner_{scanner.language_id}", str(exc))
                    continue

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

    # ─────────────────────────────────────────────────────────────────────────
    # Phase 2.5: Intelligent Workload Classification (ProjectProfile)
    # ─────────────────────────────────────────────────────────────────────────
    from sdat.classifier import ProjectWorkloadClassifier

    classifier = ProjectWorkloadClassifier(target_root=target_root)
    active_override = project_type if (project_type and project_type.lower() != "auto") else (
        config.project_type if (config.project_type and config.project_type.lower() != "auto") else None
    )
    resolved_profile = classifier.classify(
        correlated_facts=correlated_facts,
        user_project_type=active_override,
    )

    # ─────────────────────────────────────────────────────────────────────────
    # Phase 2.7: Project Intelligence Engine (KnowledgeGraph & Semantics)
    # ─────────────────────────────────────────────────────────────────────────
    project_knowledge_graph = None
    architectural_findings = []
    context_retriever = None
    try:
        from sdat.intelligence.graph.index import ProjectKnowledgeGraph
        from sdat.intelligence.models import SymbolDefinition, SymbolKind
        from sdat.intelligence.parser.go_extractor import GoSymbolExtractor
        from sdat.intelligence.parser.python_extractor import PythonSymbolExtractor
        from sdat.intelligence.parser.ts_extractor import TypeScriptSymbolExtractor
        from sdat.intelligence.query.context_retriever import ContextRetriever
        from sdat.intelligence.resolution.go_mod import parse_go_mod
        from sdat.intelligence.semantic.architecture_correlator import ArchitectureCorrelator
        from sdat.intelligence.semantic.config_analyzer import ConfigAnalyzer
        from sdat.intelligence.semantic.markdown_analyzer import MarkdownAnalyzer

        # 1. Extract symbols, calls, and dependencies from Python, TS/JS, and Go files
        py_extractor = PythonSymbolExtractor()
        ts_extractor = TypeScriptSymbolExtractor()
        go_extractor = GoSymbolExtractor(max_file_bytes=config.file_size_limit_mb * 1024 * 1024)
        go_mod_cache: dict[Path, GoModInfo | None] = {}
        symbols_map: dict[str, SymbolDefinition] = {}
        deps_map = {}
        calls_map = {}

        ordered_files = sorted(
            all_scanned_files,
            key=lambda p: (p.suffix.lower() == ".go" and p.name.endswith("_test.go"), p.as_posix()),
        )

        for p in ordered_files:
            parsed = None
            if p.suffix in (".py", ".pyi"):
                parsed = py_extractor.extract_file(p, module_prefix=p.stem)
            elif p.suffix in (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs") and ts_extractor.available:
                parsed = ts_extractor.extract_file(p, module_prefix=p.stem)
            elif p.suffix.lower() == ".go" and go_extractor.available:
                go_prefix = _resolve_go_module_prefix(p, target_root, go_mod_cache, parse_go_mod)
                parsed = go_extractor.extract_file(p, module_prefix=go_prefix)
                if p.name.endswith("_test.go") and go_prefix is not None:
                    mod_sym = next(
                        (s for s in parsed.symbols if s.kind == SymbolKind.MODULE),
                        None,
                    )
                    if mod_sym is not None and mod_sym.name.endswith("_test"):
                        existing_mod = symbols_map.get(go_prefix)
                        leaf_pkg = go_prefix.rsplit("/", 1)[-1]
                        if (
                            (
                                existing_mod is not None
                                and existing_mod.kind == SymbolKind.MODULE
                                and existing_mod.name != mod_sym.name
                            )
                            or leaf_pkg != mod_sym.name
                        ):
                            parsed = go_extractor.extract_file(
                                p,
                                module_prefix=f"{go_prefix}_test",
                            )

            if parsed:
                for s in parsed.symbols:
                    if (
                        p.suffix.lower() == ".go"
                        and s.kind == SymbolKind.MODULE
                        and s.fully_qualified_name in symbols_map
                    ):
                        continue
                    symbols_map[s.fully_qualified_name] = s
                if parsed.dependencies:
                    deps_map[p] = parsed.dependencies
                if parsed.calls:
                    calls_map[p] = parsed.calls

        # 2. Build unified knowledge graph
        project_knowledge_graph = ProjectKnowledgeGraph.build(
            target_root=target_root,
            symbols_by_fqn=symbols_map,
            dependencies_by_file=deps_map,
            calls_by_file=calls_map,
        )

        # 3. Analyze docs and configs
        md_analyzer = MarkdownAnalyzer()
        doc_claims = []
        for doc_name in ("README.md", "ARCHITECTURE.md", "docs/architecture.md", "docs/ARCHITECTURE.md"):
            doc_file = target_root / doc_name
            if doc_file.is_file():
                doc_claims.extend(md_analyzer.analyze_file(doc_file))

        cfg_analyzer = ConfigAnalyzer()
        cfg_results = []
        for cfg_name in ("docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml", ".env.example", "pyproject.toml", "package.json"):
            cfg_file = target_root / cfg_name
            if cfg_file.is_file():
                cfg_results.append(cfg_analyzer.analyze_file(cfg_file))

        # 4. Correlate claims
        correlator = ArchitectureCorrelator(knowledge_graph=project_knowledge_graph)
        architectural_findings = correlator.correlate(doc_claims=doc_claims, config_results=cfg_results)

        # 5. Instantiate context retriever
        context_retriever = ContextRetriever(
            knowledge_graph=project_knowledge_graph,
            architectural_findings=architectural_findings,
        )
    except Exception as exc:
        if telemetry:
            telemetry.record_agent_failure("intelligence_engine", f"Project intelligence skipped: {exc}")

    # ─────────────────────────────────────────────────────────────────────────
    # Phase 3: Agent Swarm Dispatch
    # ─────────────────────────────────────────────────────────────────────────
    knowledge_registry = build_canonical_registry()
    registry_warnings = knowledge_registry.validate_integrity()
    project_context: dict[str, Any] = {
        "target_root": str(target_root),
        "run_id": run_id,
        "project_type": resolved_profile.primary_type,
        "project_profile": resolved_profile.to_dict(),
        "classification": resolved_profile.to_classification_dict(),
        "evidence_facts": correlated_facts,
        "signals": [SignalBridge.to_legacy_signal(fact) for fact in correlated_facts],
        "bundles": bundles,
        "knowledge_graph": project_knowledge_graph,
        "architectural_findings": [f.to_dict() for f in architectural_findings],
        "context_retriever": context_retriever,
        "intelligence_metadata": {
            "total_symbols": project_knowledge_graph.total_symbols if project_knowledge_graph else 0,
            "total_files": project_knowledge_graph.total_files if project_knowledge_graph else 0,
            "has_graph": project_knowledge_graph is not None,
        },
    }

    from sdat.swarm.registry import get_default_agent_registry
    agent_registry = get_default_agent_registry()
    swarm_agents, registry_summary = agent_registry.resolve_dispatch_plan(
        config=config,
        project_context=project_context,
        correlated_facts=correlated_facts,
        project_profile=resolved_profile,
    )

    orchestrator = SwarmOrchestrator(
        max_workers=max_workers,
        agent_timeout_seconds=agent_timeout_seconds,
        max_retries=2,
        backoff_base_seconds=0.25,
        cache=cache,
        telemetry=telemetry,
        event_callback=event_callback,
    )

    merged_output = orchestrator.run_swarm(swarm_agents, project_context)
    decisions = merged_output.decisions
    warnings = merged_output.warnings
    warnings.extend(f"Knowledge registry validation: {warning}" for warning in registry_warnings)

    # Finalize execution outcomes in AgentRegistrySummary
    failed_agent_errors = {
        entry["agent_id"]: entry.get("error", "Execution failed")
        for entry in (telemetry.failed_agents if telemetry else [])
        if "agent_id" in entry
    }
    dispatched_ids = {getattr(a, "agent_id", "") for a in swarm_agents}
    successful_ids = dispatched_ids - set(failed_agent_errors.keys())

    registry_summary = agent_registry.finalize_execution(
        summary=registry_summary,
        successful_agent_ids=successful_ids,
        failed_agent_errors=failed_agent_errors,
    )
    if telemetry:
        telemetry.agent_statuses = registry_summary.to_dict()

    for pending_agent in registry_summary.pending_agents:
        warnings.append(
            f"Configured agent {pending_agent.agent_id} ({pending_agent.name}) has no runtime implementation and is tracked as pending_implementation."
        )
    for unsupported_agent in registry_summary.unsupported_agents:
        warnings.append(
            f"Configured agent {unsupported_agent.agent_id} ({unsupported_agent.name}) is unsupported for current workload: {unsupported_agent.reason}"
        )
    for failed_agent in registry_summary.failed_agents:
        warnings.append(
            f"Dispatched agent {failed_agent.agent_id} ({failed_agent.name}) failed execution: {failed_agent.reason}"
        )

    # ─────────────────────────────────────────────────────────────────────────
    # Phase 4: AI Reasoning & Solution Remediation (Qwen3-Coder / Open-Weight Models)
    # ─────────────────────────────────────────────────────────────────────────
    ai_enrichment: Optional[AIEnrichmentResult] = None
    with telemetry.time_operation("ai_enrichment"):
        try:
            model_choice = ai_model or gemma_model
            resolved_ai_config = ai_config or config.to_ai_config(model_choice)
            if event_callback:
                try:
                    event_callback(
                        AIEnrichmentStartEvent(
                            provider=resolved_ai_config.provider,
                            model=resolved_ai_config.model or "default",
                            is_enabled=enable_ai and resolved_ai_config.is_available,
                        )
                    )
                except Exception:
                    pass

            research_report: dict[str, Any] | None = None
            if config.research_enabled and enable_ai and resolved_ai_config.is_available:
                with telemetry.time_operation("research_context"):
                    research_report = ResearchAgent(resolved_ai_config, telemetry).research(
                        decisions, target_root=str(target_root), max_concepts=3
                    )
            ai_enrichment = enrich_findings(
                decisions=decisions,
                target_root=target_root,
                enable_ai=enable_ai,
                model_override=model_choice,
                output_dir=actual_output_dir,
                ai_config=resolved_ai_config,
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
                exec_mode = ai_enrichment.execution_mode
                if exec_mode == "Live Inference":
                    ai_banner = f"> **AI Architectural Summary** ({ai_enrichment.model} - Live Inference): {ai_enrichment.executive_summary}\n\n"
                elif exec_mode == "Offline Cached":
                    ai_banner = f"> **AI Architectural Summary** ({ai_enrichment.model} - Offline Cached): {ai_enrichment.executive_summary}\n\n"
                elif exec_mode == "Deterministic Fallback":
                    ai_banner = f"> **Architectural Summary** (Deterministic Fallback): {ai_enrichment.executive_summary}\n\n"
                else:  # Deterministic Mode (AI Disabled)
                    ai_banner = f"> **Architectural Summary** (Deterministic Mode - AI Disabled): {ai_enrichment.executive_summary}\n\n"
                inventory_md = f"{ai_banner}{inventory_md}"

        try:
            telemetry.finalize()
            telemetry_md = telemetry.render_markdown_summary()
        except Exception as exc:
            telemetry_md = f"*(Telemetry generation error: {exc})*"
            warnings.append(f"Telemetry finalization warning: {exc}")

        inventory_with_telemetry = f"{inventory_md}\n\n---\n\n{telemetry_md}\n"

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

        # Telemetry write is resilient and non-blocking
        saved_telemetry_path: str | None = None
        try:
            telemetry_json_path.write_text(
                json.dumps(telemetry.to_dict(), indent=2),
                encoding="utf-8",
            )
            saved_telemetry_path = str(telemetry_json_path)
            if event_callback:
                try:
                    event_callback(ReportRenderEvent(report_name="telemetry.json", file_path=saved_telemetry_path))
                except Exception:
                    pass
        except Exception as exc:
            warnings.append(f"Telemetry file persistence error: {exc}")

    audit_res = AuditResult(
        target_root=str(target_root),
        timestamp=timestamp,
        decisions=decisions,
        inventory_path=str(inv_path),
        gaps_path=str(gaps_path),
        misconfigurations_path=str(misconfig_path),
        remediation_path=remediation_path_str,
        telemetry_path=saved_telemetry_path,
        telemetry=telemetry,
        ai_enrichment=ai_enrichment,
        warnings=warnings,
        agent_summary=registry_summary,
        project_profile=resolved_profile,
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
