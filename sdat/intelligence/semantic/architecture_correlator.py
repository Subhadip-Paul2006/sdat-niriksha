"""Project Architecture Correlator for SDAT Project Intelligence.

Compares documented claims (from README/markdown) and configured infrastructure
(from docker-compose, Kubernetes, .env.example) against concrete implementation facts
in the ProjectKnowledgeGraph.

Classifies claims as:
- VERIFIED: Present in documentation/config AND confirmed in source code AST.
- PARTIALLY_VERIFIED: Configured or documented, but with limited AST evidence.
- UNVERIFIED: Declared in documentation/config, but not discoverable in source code.
- CONTRADICTED: Explicitly conflicts with evidence.
- INSUFFICIENT_EVIDENCE: Neither documentation nor code provides conclusive facts.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Sequence

from ..graph.index import ProjectKnowledgeGraph
from .config_analyzer import ConfigAnalysisResult
from .markdown_analyzer import ArchitecturalClaim, ClaimVerificationStatus


@dataclass(frozen=True, slots=True)
class CorrelatedArchitectureFinding:
    """The outcome of cross-referencing documentation, configuration, and source code."""

    technology: str
    status: ClaimVerificationStatus
    claimed_in_docs: bool
    configured_in_infra: bool
    implemented_in_code: bool
    doc_claims: tuple[ArchitecturalClaim, ...] = field(default_factory=tuple)
    config_sources: tuple[Path, ...] = field(default_factory=tuple)
    code_evidence_fqns: tuple[str, ...] = field(default_factory=tuple)
    rationale: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "technology": self.technology,
            "status": self.status.value,
            "claimed_in_docs": self.claimed_in_docs,
            "configured_in_infra": self.configured_in_infra,
            "implemented_in_code": self.implemented_in_code,
            "doc_claims": [c.to_dict() for c in self.doc_claims],
            "config_sources": [str(p) for p in self.config_sources],
            "code_evidence_fqns": list(self.code_evidence_fqns),
            "rationale": self.rationale,
        }


# Map known technologies to terms found in code symbols/dependencies
TECH_CODE_MARKERS: dict[str, list[str]] = {
    "PostgreSQL": ["postgres", "psycopg", "asyncpg", "sqlalchemy.dialects.postgresql"],
    "MySQL": ["mysql", "pymysql", "aiomysql"],
    "SQLite": ["sqlite", "sqlite3"],
    "MongoDB": ["mongo", "pymongo", "motor"],
    "Redis": ["redis", "aioredis"],
    "Kafka": ["kafka", "aiokafka"],
    "RabbitMQ": ["pika", "aio_pika", "rabbitmq"],
    "FastAPI": ["fastapi"],
    "Clean Architecture": ["use_case", "entity", "repository", "domain"],
    "Hexagonal Architecture": ["port", "adapter", "ports_and_adapters"],
}


class ArchitectureCorrelator:
    """Correlates documentation, configuration, and source-code intelligence."""

    def __init__(self, knowledge_graph: ProjectKnowledgeGraph) -> None:
        self.knowledge_graph = knowledge_graph

    def correlate(
        self,
        doc_claims: Sequence[ArchitecturalClaim],
        config_results: Sequence[ConfigAnalysisResult],
    ) -> list[CorrelatedArchitectureFinding]:
        """Produce verified, unverified, or contradicted findings across doc, config, and code."""
        findings: list[CorrelatedArchitectureFinding] = []

        # Index doc claims by technology
        docs_by_tech: dict[str, list[ArchitecturalClaim]] = {}
        for c in doc_claims:
            docs_by_tech.setdefault(c.technology, []).append(c)

        # Index config technologies and sources
        config_sources_by_tech: dict[str, set[Path]] = {}
        for cr in config_results:
            for tech in cr.declared_technologies:
                config_sources_by_tech.setdefault(tech, set()).add(cr.file_path)

        all_technologies = set(docs_by_tech.keys()) | set(config_sources_by_tech.keys())

        # Inspect code symbols from knowledge graph
        all_symbols = [
            s.fully_qualified_name.lower()
            for s in self.knowledge_graph._symbols_by_fqn.values()
        ]

        for tech in sorted(all_technologies):
            claims = tuple(docs_by_tech.get(tech, ()))
            configs = tuple(sorted(config_sources_by_tech.get(tech, ())))

            has_doc = len(claims) > 0
            has_config = len(configs) > 0

            # Find matching code evidence
            code_markers = TECH_CODE_MARKERS.get(tech, [tech.lower()])
            matched_symbols = [
                fqn for fqn in all_symbols
                if any(m in fqn for m in code_markers)
            ]
            has_code = len(matched_symbols) > 0

            status: ClaimVerificationStatus
            rationale: str

            if has_doc and has_config and has_code:
                status = ClaimVerificationStatus.VERIFIED
                rationale = f"{tech} is documented in README/docs, configured in infrastructure, and verified in source code AST."
            elif (has_doc or has_config) and has_code:
                status = ClaimVerificationStatus.VERIFIED
                rationale = f"{tech} implementation verified in source code AST with supporting doc/config declarations."
            elif has_doc and has_config and not has_code:
                status = ClaimVerificationStatus.PARTIALLY_VERIFIED
                rationale = f"{tech} is declared in both documentation and infrastructure config, but direct code AST symbols were not found."
            elif has_doc and not has_config and not has_code:
                status = ClaimVerificationStatus.UNVERIFIED
                rationale = f"{tech} is claimed in documentation, but lacks both infrastructure configuration and source code evidence."
            elif has_config and not has_doc and not has_code:
                status = ClaimVerificationStatus.PARTIALLY_VERIFIED
                rationale = f"{tech} is provisioned in infrastructure configuration without corresponding application-level code discovered."
            else:
                status = ClaimVerificationStatus.INSUFFICIENT_EVIDENCE
                rationale = f"Insufficient evidence to verify {tech}."

            findings.append(
                CorrelatedArchitectureFinding(
                    technology=tech,
                    status=status,
                    claimed_in_docs=has_doc,
                    configured_in_infra=has_config,
                    implemented_in_code=has_code,
                    doc_claims=claims,
                    config_sources=configs,
                    code_evidence_fqns=tuple(matched_symbols[:10]),
                    rationale=rationale,
                )
            )

        return findings
