"""Unit and Integration Tests for Evidence Source Separation (Static vs Runtime).

Validates:
1. Classification of concepts by EvidenceSourceType (static_code, configuration, declared_architecture, runtime_telemetry).
2. Elimination of false PASS: P99 latency, connection pool exhaustion, and hot-partition balance
   strictly yield REQUIRES_EXTERNAL_EVIDENCE (or INSUFFICIENT_EVIDENCE) when runtime telemetry is absent.
3. Verification of IMPLEMENTED status when valid runtime telemetry facts are provided.
4. Truthful rendering in audit reports (inventory excludes false passes; gaps surfaces telemetry needs).
"""

from __future__ import annotations

from pathlib import Path

from sdat.concepts import (
    get_required_evidence_sources,
)
from sdat.models import (
    Decision,
    DecisionStatus,
    EvidenceSourceType,
    FileSignals,
    Priority,
    Signal,
    SignalKind,
)
from sdat.renderer.renderer import render_gaps, render_inventory
from sdat.rules.engine import build_decisions


def test_concept_evidence_source_classification():
    """Verify system-design concepts are classified by required evidence type."""
    # 1. Runtime Telemetry required concepts
    latency_sources = get_required_evidence_sources("foundation.latency-bandwidth")
    assert EvidenceSourceType.RUNTIME_TELEMETRY in latency_sources
    assert EvidenceSourceType.STATIC_CODE in latency_sources

    pool_sources = get_required_evidence_sources("foundation.connection-pooling")
    assert EvidenceSourceType.RUNTIME_TELEMETRY in pool_sources

    hashing_sources = get_required_evidence_sources("distributed.consistent-hashing")
    assert EvidenceSourceType.RUNTIME_TELEMETRY in hashing_sources

    db_scaling_sources = get_required_evidence_sources("core.db-scaling")
    assert EvidenceSourceType.RUNTIME_TELEMETRY in db_scaling_sources

    # 2. Declared Architecture concepts
    orch_sources = get_required_evidence_sources("deployment.orchestration")
    assert EvidenceSourceType.DECLARED_ARCHITECTURE in orch_sources

    iac_sources = get_required_evidence_sources("deployment.iaac")
    assert EvidenceSourceType.DECLARED_ARCHITECTURE in iac_sources

    # 3. Configuration concepts
    config_sources = get_required_evidence_sources("foundation.config")
    assert EvidenceSourceType.CONFIGURATION in config_sources

    # 4. Pure Static Code concepts
    validation_sources = get_required_evidence_sources("foundation.validation")
    assert validation_sources == (EvidenceSourceType.STATIC_CODE,)


def test_latency_concept_yields_requires_external_evidence_without_telemetry(tmp_path: Path):
    """P99 latency cannot be verified by static code scan alone; must not emit false PASS."""
    # Simulate static presence of CDN / latency optimization in code
    static_signal = Signal(
        concept_id="performance.cdn",
        kind=SignalKind.PRESENCE,
        file_path=tmp_path / "server.py",
        line_range=(10, 10),
        evidence="app.add_middleware(GZipMiddleware, minimum_size=1000)",
        confidence=0.85,
        metadata={"evidence_kind": "call"},
    )
    file_signals = [FileSignals(file=str(tmp_path / "server.py"), signals=[static_signal])]

    decisions = build_decisions(file_signals, project_type="backend")
    cdn_decision = next((d for d in decisions if d.concept_id == "performance.cdn"), None)

    assert cdn_decision is not None
    # Static code presence for standard CDN optimization is fine, but for latency concepts:
    latency_sig = Signal(
        concept_id="foundation.latency-bandwidth",
        kind=SignalKind.PRESENCE,
        file_path=tmp_path / "client.py",
        line_range=(5, 5),
        evidence="client = HttpClient(timeout=2.0)",
        confidence=0.8,
        metadata={"evidence_kind": "call"},
    )
    file_signals_lat = [FileSignals(file=str(tmp_path / "client.py"), signals=[latency_sig])]
    decisions_lat = build_decisions(file_signals_lat, project_type="backend")

    lat_decision = next((d for d in decisions_lat if d.concept_id in ("performance.latency-budget", "foundation.latency-bandwidth", "frontend.perceived-latency")), None)
    assert lat_decision is not None, "Expected latency decision from rule matching"
    assert lat_decision.status in (DecisionStatus.REQUIRES_EXTERNAL_EVIDENCE, DecisionStatus.INSUFFICIENT_EVIDENCE)
    assert lat_decision.status != DecisionStatus.IMPLEMENTED, "P99 latency must not be granted a false PASS without telemetry"
    assert any("p99" in g.lower() or "latency" in g.lower() for g in lat_decision.gaps)


def test_connection_pool_yields_requires_external_evidence_without_load_telemetry(tmp_path: Path):
    """Connection pool exhaustion resilience requires runtime metrics; must not emit false PASS."""
    # Static pool configuration present in code
    pool_sig = Signal(
        concept_id="performance.connection-pool",
        kind=SignalKind.PRESENCE,
        file_path=tmp_path / "db.py",
        line_range=(12, 12),
        evidence="engine = create_engine('postgresql://...', pool_size=20, max_overflow=10)",
        confidence=0.85,
        metadata={"evidence_kind": "instantiation"},
    )
    file_signals = [FileSignals(file=str(tmp_path / "db.py"), signals=[pool_sig])]

    decisions = build_decisions(file_signals, project_type="backend")
    pool_decision = next(
        (d for d in decisions if d.concept_id in ("performance.connection-pool", "foundation.connection-pooling", "concurrency.connection-pooling")),
        None,
    )

    assert pool_decision is not None
    # Must NOT be false PASS (IMPLEMENTED)
    assert pool_decision.status == DecisionStatus.REQUIRES_EXTERNAL_EVIDENCE
    assert pool_decision.status != DecisionStatus.IMPLEMENTED
    assert any("exhaustion" in g.lower() or "pool" in g.lower() for g in pool_decision.gaps)
    assert "runtime" in pool_decision.recommendation.lower() or "telemetry" in pool_decision.recommendation.lower()


def test_connection_pool_passes_when_runtime_telemetry_provided(tmp_path: Path):
    """When valid runtime telemetry is provided (e.g., APM pool metrics), concept can be IMPLEMENTED."""
    static_pool_sig = Signal(
        concept_id="performance.connection-pool",
        kind=SignalKind.PRESENCE,
        file_path=tmp_path / "db.py",
        line_range=(12, 12),
        evidence="engine = create_engine('postgresql://...', pool_size=20)",
        confidence=0.85,
        metadata={"evidence_kind": "instantiation"},
    )
    runtime_telemetry_sig = Signal(
        concept_id="performance.connection-pool",
        kind=SignalKind.PRESENCE,
        file_path=tmp_path / "telemetry" / "metrics.json",
        line_range=(1, 1),
        evidence="pool_utilization_p99: 0.42, connection_wait_ms: 1.2, pool_exhaustion_errors: 0",
        confidence=0.95,
        metadata={"evidence_kind": "runtime_telemetry"},
    )
    file_signals = [
        FileSignals(file=str(tmp_path / "db.py"), signals=[static_pool_sig]),
        FileSignals(file=str(tmp_path / "telemetry" / "metrics.json"), signals=[runtime_telemetry_sig]),
    ]

    decisions = build_decisions(file_signals, project_type="backend")
    pool_decision = next(
        (d for d in decisions if d.concept_id in ("performance.connection-pool", "foundation.connection-pooling", "concurrency.connection-pooling")),
        None,
    )

    assert pool_decision is not None
    assert pool_decision.status == DecisionStatus.IMPLEMENTED
    assert EvidenceSourceType.RUNTIME_TELEMETRY in pool_decision.observed_evidence_sources


def test_hot_partition_yields_requires_external_evidence_without_telemetry(tmp_path: Path):
    """Consistent hashing / DB scaling hot-partition avoidance requires live key distribution telemetry."""
    hashing_sig = Signal(
        concept_id="distributed.consistent-hashing",
        kind=SignalKind.PRESENCE,
        file_path=tmp_path / "ring.py",
        line_range=(15, 15),
        evidence="ring = ConsistentHashRing(nodes=['node1', 'node2', 'node3'], replicas=100)",
        confidence=0.85,
        metadata={"evidence_kind": "call"},
    )
    file_signals = [FileSignals(file=str(tmp_path / "ring.py"), signals=[hashing_sig])]

    decisions = build_decisions(file_signals, project_type="backend")
    hashing_decision = next(
        (d for d in decisions if d.concept_id in ("distributed.consistent-hashing", "core.consistent-hashing")),
        None,
    )

    assert hashing_decision is not None
    assert hashing_decision.status == DecisionStatus.REQUIRES_EXTERNAL_EVIDENCE
    assert any("partition" in g.lower() or "distribution" in g.lower() for g in hashing_decision.gaps)


def test_reports_truthfully_render_requires_external_evidence():
    """Verify inventory excludes false passes and gaps report displays required runtime telemetry."""
    decision_pool = Decision(
        concept_id="performance.connection-pool",
        concept_name="Connection Pool Resilience",
        status=DecisionStatus.REQUIRES_EXTERNAL_EVIDENCE,
        confidence=0.6,
        priority=Priority.HIGH,
        gaps=["Connection pool exhaustion limits under peak concurrent load cannot be verified via static code scan alone."],
        recommendation="Attach live APM pool saturation metrics or load-testing telemetry.",
        required_evidence_sources=(EvidenceSourceType.STATIC_CODE, EvidenceSourceType.RUNTIME_TELEMETRY),
        observed_evidence_sources=(EvidenceSourceType.STATIC_CODE,),
    )
    decision_valid = Decision(
        concept_id="foundation.validation",
        concept_name="Input Validation",
        status=DecisionStatus.IMPLEMENTED,
        confidence=0.9,
        priority=Priority.CRITICAL,
    )

    all_decisions = [decision_pool, decision_valid]

    # 1. Inventory Report must ONLY contain genuinely IMPLEMENTED concepts
    inv_md = render_inventory(all_decisions, target_root="/repo")
    assert "Input Validation" in inv_md
    assert "Connection Pool Resilience" not in inv_md, "REQUIRES_EXTERNAL_EVIDENCE must never appear in 01-inventory.md as implemented"

    # 2. Gaps Report must contain the dedicated telemetry requirement section
    gaps_md = render_gaps(all_decisions, target_root="/repo")
    assert "## Concepts Requiring External Runtime Telemetry" in gaps_md
    assert "Connection Pool Resilience (`performance.connection-pool`)" in gaps_md
    assert "Connection pool exhaustion limits under peak concurrent load" in gaps_md
    assert "Attach live APM pool saturation metrics" in gaps_md


def test_latency_concept_passes_when_runtime_telemetry_provided(tmp_path: Path):
    """When valid runtime telemetry is provided (e.g. APM P99 latency metric), latency concept can be IMPLEMENTED."""
    static_lat_sig = Signal(
        concept_id="foundation.latency-bandwidth",
        kind=SignalKind.PRESENCE,
        file_path=tmp_path / "client.py",
        line_range=(5, 5),
        evidence="client = HttpClient(timeout=2.0)",
        confidence=0.8,
        metadata={"evidence_kind": "call"},
    )
    runtime_lat_sig = Signal(
        concept_id="foundation.latency-bandwidth",
        kind=SignalKind.PRESENCE,
        file_path=tmp_path / "telemetry" / "p99.json",
        line_range=(1, 1),
        evidence="p99_latency_ms: 45.2, tail_budget_exceeded: false",
        confidence=0.95,
        metadata={"evidence_kind": "runtime_telemetry"},
    )
    file_signals = [
        FileSignals(file=str(tmp_path / "client.py"), signals=[static_lat_sig]),
        FileSignals(file=str(tmp_path / "telemetry" / "p99.json"), signals=[runtime_lat_sig]),
    ]

    decisions = build_decisions(file_signals, project_type="backend")
    lat_decision = next(
        (d for d in decisions if d.concept_id in ("performance.latency-budget", "foundation.latency-bandwidth", "frontend.perceived-latency")),
        None,
    )
    assert lat_decision is not None
    assert lat_decision.status == DecisionStatus.IMPLEMENTED
    assert EvidenceSourceType.RUNTIME_TELEMETRY in lat_decision.observed_evidence_sources


def test_missing_or_unsupported_concept_never_silently_passes(tmp_path: Path):
    """Missing or unsupported evaluators must never silently produce successful audit results (IMPLEMENTED)."""
    # Empty signals
    decisions = build_decisions([], project_type="backend")
    implemented_decisions = [d for d in decisions if d.status == DecisionStatus.IMPLEMENTED]
    assert len(implemented_decisions) == 0, "No concept should be IMPLEMENTED with empty evidence"

    # Phantom or completely unknown concept ID signal
    unknown_sig = Signal(
        concept_id="completely.unsupported.fake_concept",
        kind=SignalKind.PRESENCE,
        file_path=tmp_path / "app.py",
        line_range=(1, 1),
        evidence="def foo(): pass",
        confidence=0.9,
    )
    decisions_unknown = build_decisions(
        [FileSignals(file=str(tmp_path / "app.py"), signals=[unknown_sig])],
        project_type="backend",
    )
    assert not any(d.concept_id == "completely.unsupported.fake_concept" and d.status == DecisionStatus.IMPLEMENTED for d in decisions_unknown)

