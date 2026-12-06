"""Tests for Project Architecture Correlation."""

from pathlib import Path

from sdat.intelligence.graph.call_graph import CallGraph
from sdat.intelligence.graph.dependency_graph import DependencyGraph
from sdat.intelligence.graph.index import ProjectKnowledgeGraph
from sdat.intelligence.models import SymbolDefinition, SymbolKind
from sdat.intelligence.semantic.architecture_correlator import ArchitectureCorrelator
from sdat.intelligence.semantic.config_analyzer import ConfigAnalysisResult, ConfigFormat
from sdat.intelligence.semantic.markdown_analyzer import (
    ArchitecturalClaim,
    ArchitecturalClaimCategory,
    ClaimVerificationStatus,
)


def test_architecture_correlation_verification(tmp_path: Path):
    f_readme = tmp_path / "README.md"
    f_compose = tmp_path / "docker-compose.yml"
    f_code = tmp_path / "db.py"

    # Setup knowledge graph with PostgreSQL symbol
    sym_pg = SymbolDefinition(
        name="init_postgres_pool",
        fully_qualified_name="app.db.init_postgres_pool",
        kind=SymbolKind.FUNCTION,
        file_path=f_code,
        line_range=(1, 10),
    )
    pkg = ProjectKnowledgeGraph(
        dependency_graph=DependencyGraph(),
        call_graph=CallGraph(),
        symbols=[sym_pg],
    )

    # 1. Claim: PostgreSQL (present in doc, config, and code)
    claim_pg = ArchitecturalClaim(
        category=ArchitecturalClaimCategory.DATABASE,
        technology="PostgreSQL",
        description="Documented PostgreSQL",
        source_file=f_readme,
        line_range=(10, 10),
        confidence=0.85,
        raw_snippet="Database: PostgreSQL",
    )

    # 2. Claim: Redis (claimed in doc, but absent from code & config)
    claim_redis = ArchitecturalClaim(
        category=ArchitecturalClaimCategory.CACHE,
        technology="Redis",
        description="Documented Redis",
        source_file=f_readme,
        line_range=(12, 12),
        confidence=0.75,
        raw_snippet="Cache: Redis",
    )

    # Config declares PostgreSQL and Kafka
    config_res = ConfigAnalysisResult(
        file_path=f_compose,
        format=ConfigFormat.DOCKER_COMPOSE,
        declared_technologies=("PostgreSQL", "Kafka"),
    )

    correlator = ArchitectureCorrelator(knowledge_graph=pkg)
    findings = correlator.correlate(
        doc_claims=[claim_pg, claim_redis],
        config_results=[config_res],
    )

    findings_by_tech = {f.technology: f for f in findings}

    # PostgreSQL: Verified in docs, config, and AST code
    assert findings_by_tech["PostgreSQL"].status == ClaimVerificationStatus.VERIFIED
    assert findings_by_tech["PostgreSQL"].implemented_in_code is True
    assert findings_by_tech["PostgreSQL"].claimed_in_docs is True
    assert findings_by_tech["PostgreSQL"].configured_in_infra is True

    # Redis: Unverified (claimed in README, but absent from code and config)
    assert findings_by_tech["Redis"].status == ClaimVerificationStatus.UNVERIFIED
    assert findings_by_tech["Redis"].implemented_in_code is False
    assert findings_by_tech["Redis"].claimed_in_docs is True

    # Kafka: Partially Verified (provisioned in docker-compose, but not in code)
    assert findings_by_tech["Kafka"].status == ClaimVerificationStatus.PARTIALLY_VERIFIED
    assert findings_by_tech["Kafka"].configured_in_infra is True
    assert findings_by_tech["Kafka"].implemented_in_code is False
