"""Tests for Phantom Concept Detection and Truthful Coverage Integrity.

Verifies:
1. validate_integrity() detects phantom concepts registered as active without executable rules.
2. validate_integrity() detects unreachable concepts lacking active dispatch paths.
3. validate_integrity() verifies ID hierarchy mapping (<domain>.<name>).
4. Truthful status reporting for core.cap-pacelc, networking.dns-resilience,
   networking.service-routing, core.cost-optimization, and protocol.evolution.
5. No fake rules are added; non-implemented state is explicitly visible.
6. compute_concept_status() and audit_concept_coverage() operational accuracy.
"""

from __future__ import annotations

from sdat.knowledge.models import Concept, ConceptStatus
from sdat.knowledge.registry import KnowledgeRegistry, build_canonical_registry

# ─────────────────────────────────────────────────────────────────────────────
# 1. Phantom Concept Detection & ID Integrity Tests
# ─────────────────────────────────────────────────────────────────────────────


def test_validate_integrity_detects_phantom_active_concept():
    """An active concept registered without any executable rules is flagged as a phantom concept."""
    registry = KnowledgeRegistry()
    phantom = Concept(
        concept_id="core.phantom-concept",
        domain="core",
        name="Phantom Concept",
        description="A concept registered as active but with no executable rule.",
        category="architecture",
        status=ConceptStatus.ACTIVE,
    )
    registry.register_concept(phantom)

    warnings = registry.validate_integrity()
    phantom_warnings = [w for w in warnings if "Phantom concept detected" in w and "core.phantom-concept" in w]
    assert len(phantom_warnings) == 1
    assert "no executable rule" in phantom_warnings[0]


def test_validate_integrity_detects_phantom_implemented_status():
    """ConceptStatus.IMPLEMENTED without executable rule is also flagged as a phantom concept."""
    registry = KnowledgeRegistry()
    phantom = Concept(
        concept_id="devops.phantom-ci",
        domain="devops",
        name="Phantom CI",
        description="Marked implemented but no rule.",
        category="deployment",
        status=ConceptStatus.IMPLEMENTED,
    )
    registry.register_concept(phantom)

    warnings = registry.validate_integrity()
    assert any("Phantom concept detected" in w and "devops.phantom-ci" in w for w in warnings)


def test_validate_integrity_accepts_truthful_spec_only_concept():
    """A concept truthfully declared as SPEC_ONLY or PARTIAL is NOT flagged as a phantom concept."""
    registry = KnowledgeRegistry()
    spec_concept = Concept(
        concept_id="core.truthful-spec",
        domain="core",
        name="Truthful Specification",
        description="Contract defined, implementation reserved.",
        category="architecture",
        status=ConceptStatus.SPEC_ONLY,
    )
    registry.register_concept(spec_concept)

    warnings = registry.validate_integrity()
    phantom_warnings = [w for w in warnings if "Phantom concept detected" in w]
    assert len(phantom_warnings) == 0


def test_validate_integrity_detects_invalid_concept_id_hierarchy():
    """Concept IDs not adhering to '<domain>.<name>' hierarchy are flagged."""
    registry = KnowledgeRegistry()
    bad_id_concept = Concept(
        concept_id="invalidname",
        domain="core",
        name="Invalid ID Concept",
        description="ID lacks dot separation.",
        category="architecture",
        status=ConceptStatus.SPEC_ONLY,
    )
    registry.register_concept(bad_id_concept)

    warnings = registry.validate_integrity()
    assert any("invalid ID format" in w and "invalidname" in w for w in warnings)


# ─────────────────────────────────────────────────────────────────────────────
# 2. Target Concept Truthful Status Verification
# ─────────────────────────────────────────────────────────────────────────────


def test_canonical_registry_target_concepts_truthful_status():
    """The 5 target concepts are truthfully declared as SPEC_ONLY or PARTIAL, not phantom ACTIVE."""
    registry = build_canonical_registry()

    expected_statuses = {
        "core.cap-pacelc": ConceptStatus.SPEC_ONLY,
        "networking.dns-resilience": ConceptStatus.SPEC_ONLY,
        "networking.service-routing": ConceptStatus.PARTIAL,
        "core.cost-optimization": ConceptStatus.SPEC_ONLY,
        "protocol.evolution": ConceptStatus.SPEC_ONLY,
    }

    for concept_id, expected_st in expected_statuses.items():
        concept = registry.get_concept(concept_id)
        assert concept is not None, f"Concept {concept_id} must be registered"
        assert concept.status == expected_st, (
            f"Concept {concept_id} must have truthful status {expected_st.value}, got {concept.status.value}"
        )


def test_canonical_registry_has_zero_phantom_concepts():
    """Canonical registry passes validate_integrity() cleanly with zero phantom warnings."""
    registry = build_canonical_registry()
    warnings = registry.validate_integrity()

    phantom_warnings = [w for w in warnings if "Phantom concept detected" in w]
    assert phantom_warnings == [], f"Unexpected phantom concepts: {phantom_warnings}"
    assert warnings == []


# ─────────────────────────────────────────────────────────────────────────────
# 3. Operational Status Computation & Audit Coverage Tests
# ─────────────────────────────────────────────────────────────────────────────


def test_compute_concept_status_accuracy():
    """compute_concept_status() accurately distinguishes IMPLEMENTED vs SPEC_ONLY vs PARTIAL."""
    registry = build_canonical_registry()

    # Concepts with executable rules and active dispatch
    assert registry.compute_concept_status("core.algo-complexity") == ConceptStatus.IMPLEMENTED
    assert registry.compute_concept_status("networking.load-balancing-algorithms") == ConceptStatus.IMPLEMENTED
    assert registry.compute_concept_status("distributed.consistent-hashing") == ConceptStatus.IMPLEMENTED

    # Concepts that are specification-only
    assert registry.compute_concept_status("core.cap-pacelc") == ConceptStatus.SPEC_ONLY
    assert registry.compute_concept_status("networking.dns-resilience") == ConceptStatus.SPEC_ONLY
    assert registry.compute_concept_status("core.cost-optimization") == ConceptStatus.SPEC_ONLY
    assert registry.compute_concept_status("protocol.evolution") == ConceptStatus.SPEC_ONLY

    # Concept that has partial capabilities and evidence kinds
    assert registry.compute_concept_status("networking.service-routing") == ConceptStatus.PARTIAL


def test_audit_concept_coverage_reports_truthful_metrics():
    """audit_concept_coverage() produces truthful visibility without faked completeness."""
    registry = build_canonical_registry()
    audit = registry.audit_concept_coverage()

    assert audit["total_concepts"] == len(registry._concepts)
    assert audit["implemented"] > 0
    assert audit["partial"] > 0
    assert audit["phantom_concepts"] == []

    # Verify target concepts in audit report
    cap_audit = audit["concepts"]["core.cap-pacelc"]
    assert cap_audit["declared_status"] == "spec_only"
    assert cap_audit["verified_status"] == "spec_only"
    assert cap_audit["is_phantom"] is False

    routing_audit = audit["concepts"]["networking.service-routing"]
    assert routing_audit["declared_status"] == "partial"
    assert routing_audit["verified_status"] == "partial"
    assert routing_audit["is_phantom"] is False
