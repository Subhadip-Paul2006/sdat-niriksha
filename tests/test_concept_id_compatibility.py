"""Tests for Concept ID Compatibility and Legacy Alias Resolution.

Verifies:
1. Canonical concept IDs and legacy alias mapping.
2. Bidirectional resolution between legacy foundation.* IDs and active registry IDs.
3. build_decisions() matching without silent bypassing of findings.
4. FoundationAgent owned_concepts expansion across aliases.
5. KnowledgeRegistry fallback resolution.
6. concepts/INDEX.yaml canonical_id mappings for legacy foundation.* concepts.
"""

from __future__ import annotations

import pathlib

import yaml

from sdat.concepts import (
    CONCEPTS_BY_ID,
    get_concept,
    get_concept_aliases,
    resolve_concept_id,
)
from sdat.knowledge.registry import build_canonical_registry
from sdat.models import DecisionStatus, FileSignals, Signal, SignalKind
from sdat.rules.engine import build_decisions
from sdat.swarm.agents.foundation import FoundationAgent

# ─────────────────────────────────────────────────────────────────────────────
# 1. Concept ID Resolution & Alias Tests
# ─────────────────────────────────────────────────────────────────────────────


def test_legacy_to_canonical_resolution_complete():
    """All 18 legacy INDEX.yaml foundation concepts resolve to active canonical IDs."""
    legacy_index_ids = {
        "foundation.caching": "foundation.caching",
        "foundation.cap-consistency": "core.cap-pacelc",
        "foundation.client-server": "backend.api-architecture",
        "foundation.connection-pooling": "performance.connection-pool",
        "foundation.consistent-hashing": "distributed.consistent-hashing",
        "foundation.db-scaling": "backend.scalability",
        "foundation.fault-tolerance": "resilience.circuit-breaker",
        "foundation.hld": "backend.service-boundaries",
        "foundation.idempotency": "foundation.idempotency",
        "foundation.latency-bandwidth": "frontend.perceived-latency",
        "foundation.lld": "core.algo-complexity",
        "foundation.load-balancers": "networking.load-balancing-algorithms",
        "foundation.message-queues": "streaming.message-broker",
        "foundation.observability": "observability.metrics",
        "foundation.protocols": "networking.transport-protocols",
        "foundation.proxies": "networking.proxy",
        "foundation.rate-limiting": "foundation.rate-limiting",
        "foundation.security-fundamentals": "security.secrets-management",
    }
    for legacy_id, expected_canonical in legacy_index_ids.items():
        assert resolve_concept_id(legacy_id) == expected_canonical, (
            f"Expected {legacy_id} to resolve to {expected_canonical}, got {resolve_concept_id(legacy_id)}"
        )


def test_scanner_patterns_resolution():
    """Scanner emitted foundation.* IDs resolve to their canonical active counterparts."""
    scanner_patterns = {
        "foundation.circuit-breaker": "resilience.circuit-breaker",
        "foundation.retries": "resilience.retries",
        "foundation.timeout": "resilience.timeouts",
        "foundation.timeouts": "resilience.timeouts",
        "foundation.concurrency": "concurrency.synchronization",
        "foundation.health-checks": "deployment.healthchecks",
        "foundation.memory": "infrastructure.resource-quotas",
        "foundation.scheduling": "backend.background-jobs",
    }
    for scanner_id, expected_canonical in scanner_patterns.items():
        assert resolve_concept_id(scanner_id) == expected_canonical


def test_canonical_idempotency_and_unknown_passthrough():
    """Canonical IDs resolve to themselves and unknown IDs pass through safely."""
    assert resolve_concept_id("resilience.circuit-breaker") == "resilience.circuit-breaker"
    assert resolve_concept_id("backend.api-architecture") == "backend.api-architecture"
    assert resolve_concept_id("custom.unknown-concept") == "custom.unknown-concept"
    assert resolve_concept_id("") == ""


def test_get_concept_aliases_bidirectional():
    """get_concept_aliases returns corresponding aliases for canonical IDs."""
    cb_aliases = get_concept_aliases("resilience.circuit-breaker")
    assert "foundation.circuit-breaker" in cb_aliases
    assert "foundation.fault-tolerance" in cb_aliases

    pool_aliases = get_concept_aliases("performance.connection-pool")
    assert "foundation.connection-pooling" in pool_aliases

    # querying with legacy ID also finds the aliases of the concept
    cb_legacy_aliases = get_concept_aliases("foundation.circuit-breaker")
    assert "resilience.circuit-breaker" in cb_legacy_aliases or "foundation.circuit-breaker" in cb_legacy_aliases


def test_concepts_by_id_and_get_concept():
    """CONCEPTS_BY_ID and get_concept resolve both canonical and legacy IDs."""
    concept_cb = get_concept("resilience.circuit-breaker")
    assert concept_cb is not None
    assert concept_cb.id == "resilience.circuit-breaker"

    # Lookup by legacy alias
    concept_cb_legacy = get_concept("foundation.circuit-breaker")
    assert concept_cb_legacy is not None
    assert concept_cb_legacy.id == "resilience.circuit-breaker"

    # Direct dictionary lookup
    assert "foundation.connection-pooling" in CONCEPTS_BY_ID
    assert CONCEPTS_BY_ID["foundation.connection-pooling"].id == "performance.connection-pool"

    # Backend concepts are defined in ALL_CONCEPTS
    backend_concept = get_concept("backend.api-architecture")
    assert backend_concept is not None
    assert backend_concept.id == "backend.api-architecture"
    assert "API Architecture" in backend_concept.name


# ─────────────────────────────────────────────────────────────────────────────
# 2. build_decisions() Compatibility & Finding Retention
# ─────────────────────────────────────────────────────────────────────────────


def test_build_decisions_legacy_signal_canonical_rule():
    """Signals with legacy IDs are NOT silently bypassed when rules use canonical IDs."""
    # Signal emitted by scanner using legacy concept ID
    legacy_sig = Signal(
        concept_id="foundation.circuit-breaker",
        kind=SignalKind.ABSENCE,
        file_path=pathlib.Path("app/services/payment.py"),
        line_range=(42, 45),
        evidence="requests.post(url, json=data) without circuit breaker",
        confidence=0.85,
    )

    file_sigs = [
        FileSignals(file="app/services/payment.py", signals=[legacy_sig])
    ]

    decisions = build_decisions(file_signals=file_sigs, project_type="backend")

    # Locate the circuit breaker decision
    cb_decisions = [d for d in decisions if d.concept_id == "resilience.circuit-breaker"]
    assert len(cb_decisions) == 1, "Decision for resilience.circuit-breaker should have been built"
    d = cb_decisions[0]
    assert d.status == DecisionStatus.MISSING
    # Verify legacy signal was matched as evidence, NOT dropped
    assert len(d.evidence) >= 1
    assert any("payment.py" in str(e.file) for e in d.evidence)


def test_build_decisions_legacy_connection_pooling_signal():
    """Signals with legacy foundation.connection-pooling match performance.connection-pool rule."""
    legacy_sig = Signal(
        concept_id="foundation.connection-pooling",
        kind=SignalKind.PRESENCE,
        file_path=pathlib.Path("app/db.py"),
        line_range=(10, 15),
        evidence="from psycopg2 import pool; db_pool = pool.SimpleConnectionPool(...)",
        confidence=0.9,
    )

    file_sigs = [
        FileSignals(file="app/db.py", signals=[legacy_sig])
    ]

    decisions = build_decisions(file_signals=file_sigs, project_type="backend")

    pool_decisions = [d for d in decisions if d.concept_id == "performance.connection-pool"]
    assert len(pool_decisions) == 1
    # Under evidence source separation, connection pooling requires runtime telemetry to prevent false PASS
    d = pool_decisions[0]
    assert d.status == DecisionStatus.REQUIRES_EXTERNAL_EVIDENCE
    assert any("db.py" in str(e.file) for e in d.evidence)


def test_build_decisions_misconfiguration_preservation():
    """Weakness/misconfiguration signals under legacy IDs are properly recognized."""
    weakness_sig = Signal(
        concept_id="foundation.caching",
        kind=SignalKind.WEAKNESS,
        file_path=pathlib.Path("app/cache.py"),
        line_range=(20, 22),
        evidence="redis.set('user:1', val) without TTL parameter",
        confidence=0.8,
    )
    presence_sig = Signal(
        concept_id="foundation.caching",
        kind=SignalKind.PRESENCE,
        file_path=pathlib.Path("app/cache.py"),
        line_range=(5, 6),
        evidence="import redis",
        confidence=0.9,
    )

    file_sigs = [
        FileSignals(file="app/cache.py", signals=[presence_sig, weakness_sig])
    ]

    decisions = build_decisions(file_signals=file_sigs, project_type="backend")
    cache_decisions = [d for d in decisions if d.concept_id == "foundation.caching"]
    assert len(cache_decisions) == 1
    d = cache_decisions[0]
    assert d.status == DecisionStatus.MISCONFIGURED
    assert d.misconfiguration is not None
    assert "without TTL" in d.misconfiguration


# ─────────────────────────────────────────────────────────────────────────────
# 3. Swarm FoundationAgent Compatibility
# ─────────────────────────────────────────────────────────────────────────────


def test_foundation_agent_alias_expansion():
    """FoundationAgent filters owned concepts by expanding aliases."""
    # Agent instantiated with legacy owned_concept
    agent = FoundationAgent(
        agent_id="F-08",
        agent_name="fault_tolerance_agent",
        owned_concepts=["foundation.circuit-breaker"],
    )

    # Input contains signals under canonical concept ID
    sig = Signal(
        concept_id="resilience.circuit-breaker",
        kind=SignalKind.ABSENCE,
        file_path=pathlib.Path("app/client.py"),
        line_range=(10, 12),
        evidence="No circuit breaker found on HTTP client",
        confidence=0.8,
    )

    context = {
        "target_root": "/tmp/test",
        "signals": [sig],
        "project_type": "backend",
    }

    result = agent.run(context)
    decisions = result.get("decisions", [])
    # Because foundation.circuit-breaker resolves to resilience.circuit-breaker,
    # the decision MUST be evaluated and not filtered out.
    assert len(decisions) >= 1
    assert any(
        resolve_concept_id(d.get("concept_id")) == "resilience.circuit-breaker"
        for d in decisions
    )


# ─────────────────────────────────────────────────────────────────────────────
# 4. KnowledgeRegistry Fallback Resolution
# ─────────────────────────────────────────────────────────────────────────────


def test_knowledge_registry_legacy_concept_resolution():
    """KnowledgeRegistry resolves legacy concept IDs to canonical concepts."""
    registry = build_canonical_registry()

    # Query using legacy ID
    concept = registry.get_concept("foundation.cap-consistency")
    assert concept is not None
    assert concept.id == "core.cap-pacelc"

    # Query using canonical ID
    concept_direct = registry.get_concept("core.cap-pacelc")
    assert concept_direct is not None
    assert concept_direct.id == "core.cap-pacelc"


# ─────────────────────────────────────────────────────────────────────────────
# 5. concepts/INDEX.yaml Schema Verification
# ─────────────────────────────────────────────────────────────────────────────


def test_concepts_index_yaml_has_canonical_ids():
    """concepts/INDEX.yaml contains canonical_id mappings for all 18 legacy foundation concepts."""
    index_path = pathlib.Path(__file__).parent.parent / "concepts" / "INDEX.yaml"
    assert index_path.is_file()

    data = yaml.safe_load(index_path.read_text(encoding="utf-8"))
    concepts = {c["id"]: c for c in data.get("concepts", [])}

    legacy_foundation_ids = [
        "foundation.caching",
        "foundation.cap-consistency",
        "foundation.client-server",
        "foundation.connection-pooling",
        "foundation.consistent-hashing",
        "foundation.db-scaling",
        "foundation.fault-tolerance",
        "foundation.hld",
        "foundation.idempotency",
        "foundation.latency-bandwidth",
        "foundation.lld",
        "foundation.load-balancers",
        "foundation.message-queues",
        "foundation.observability",
        "foundation.protocols",
        "foundation.proxies",
        "foundation.rate-limiting",
        "foundation.security-fundamentals",
    ]

    for legacy_id in legacy_foundation_ids:
        assert legacy_id in concepts, f"Expected {legacy_id} to exist in concepts/INDEX.yaml"
        entry = concepts[legacy_id]
        assert "canonical_id" in entry, f"Missing canonical_id in INDEX.yaml entry {legacy_id}"
        expected_canonical = resolve_concept_id(legacy_id)
        assert entry["canonical_id"] == expected_canonical, (
            f"Expected {entry['canonical_id']} == {expected_canonical} for {legacy_id}"
        )
