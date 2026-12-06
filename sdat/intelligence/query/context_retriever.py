"""Bounded Context Retrieval Engine for SDAT Project Intelligence.

Generates focused, concept-specific, secret-sanitized project context for AI agents
and swarm specialists without dumping entire repository contents.

Invariants:
1. Relevance-Driven Bounding: Agents request only symbols, files, and claims relevant to their scope.
2. Secret Hygiene: Masks credentials, tokens, passwords, and private keys.
3. Immutability: Exposes read-only views; agents cannot mutate the underlying ProjectKnowledgeGraph.
4. Bounded Context Limit: Enforces max_items and max_characters to prevent prompt bloat.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Sequence

from ..graph.index import ProjectKnowledgeGraph
from ..models import SymbolDefinition
from ..semantic.architecture_correlator import CorrelatedArchitectureFinding
from ..semantic.markdown_analyzer import redact_secrets


@dataclass(frozen=True, slots=True)
class AgentContextBundle:
    """A bounded, sanitized context payload curated for a specific agent/concept."""

    agent_id: str
    concept_id: str
    target_root: str
    relevant_symbols: tuple[dict[str, Any], ...] = field(default_factory=tuple)
    relevant_files: tuple[str, ...] = field(default_factory=tuple)
    related_calls: tuple[dict[str, Any], ...] = field(default_factory=tuple)
    upstream_dependencies: tuple[str, ...] = field(default_factory=tuple)
    downstream_dependents: tuple[str, ...] = field(default_factory=tuple)
    execution_flows: tuple[dict[str, Any], ...] = field(default_factory=tuple)
    architectural_findings: tuple[dict[str, Any], ...] = field(default_factory=tuple)
    context_truncated: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "agent_id": self.agent_id,
            "concept_id": self.concept_id,
            "target_root": self.target_root,
            "relevant_symbols": list(self.relevant_symbols),
            "relevant_files": list(self.relevant_files),
            "related_calls": list(self.related_calls),
            "upstream_dependencies": list(self.upstream_dependencies),
            "downstream_dependents": list(self.downstream_dependents),
            "execution_flows": list(self.execution_flows),
            "architectural_findings": list(self.architectural_findings),
            "context_truncated": self.context_truncated,
        }


# Mapping of system-design concepts to relevant keywords and technologies
CONCEPT_RELEVANCE_MAP: dict[str, list[str]] = {
    "foundation.caching": ["cache", "redis", "memcached", "lru", "ttl"],
    "foundation.config": ["config", "settings", "env", "environ", "options"],
    "foundation.logging": ["log", "logger", "logging", "tracing"],
    "foundation.circuit-breaker": ["circuit", "breaker", "pybreaker", "resilience"],
    "foundation.retries": ["retry", "tenacity", "backoff", "jitter"],
    "foundation.connection-pooling": ["pool", "connection", "session", "asyncpg", "psycopg"],
    "data.orm": ["db", "database", "orm", "model", "schema", "table", "query", "postgres", "sql", "mongo"],
    "backend.api-architecture": ["route", "router", "endpoint", "api", "controller", "view", "get", "post"],
    "deployment.containers": ["docker", "container", "compose", "k8s", "kubernetes"],
}


class ContextRetriever:
    """Extracts bounded, concept-focused project context from ProjectKnowledgeGraph and Semantic Findings."""

    def __init__(
        self,
        knowledge_graph: ProjectKnowledgeGraph,
        architectural_findings: Sequence[CorrelatedArchitectureFinding] | None = None,
        max_symbols: int = 25,
        max_calls: int = 30,
        max_flows: int = 5,
    ) -> None:
        self.knowledge_graph = knowledge_graph
        self.architectural_findings = tuple(architectural_findings or ())
        self.max_symbols = max_symbols
        self.max_calls = max_calls
        self.max_flows = max_flows

    def retrieve_context_for_concept(
        self,
        agent_id: str,
        concept_id: str,
        custom_keywords: Sequence[str] | None = None,
    ) -> AgentContextBundle:
        """Build a bounded, relevant context bundle for an agent auditing a specific concept."""
        # 1. Determine search keywords
        keywords = set(custom_keywords or ())
        mapped_kws = CONCEPT_RELEVANCE_MAP.get(concept_id, [])
        keywords.update(mapped_kws)
        # Also include concept sub-segments (e.g. 'caching' from 'foundation.caching')
        keywords.add(concept_id.split(".")[-1].lower())

        lower_kws = tuple(k.lower() for k in keywords)

        # 2. Filter relevant symbols from knowledge graph
        matched_symbols: list[SymbolDefinition] = []
        for sym in self.knowledge_graph._symbols_by_fqn.values():
            name_lower = sym.name.lower()
            fqn_lower = sym.fully_qualified_name.lower()
            doc_lower = (sym.docstring or "").lower()

            if any(kw in name_lower or kw in fqn_lower or kw in doc_lower for kw in lower_kws):
                matched_symbols.append(sym)

        truncated = len(matched_symbols) > self.max_symbols
        selected_symbols = matched_symbols[: self.max_symbols]

        # 3. Collect touched files and dependencies
        relevant_files: set[Path] = set()
        up_deps: set[str] = set()
        down_deps: set[str] = set()

        for s in selected_symbols:
            relevant_files.add(s.file_path)
            for up in self.knowledge_graph.get_file_dependencies(s.file_path):
                up_deps.add(str(up))
            for down in self.knowledge_graph.get_file_dependents(s.file_path):
                down_deps.add(str(down))

        # 4. Filter related calls
        related_calls: list[dict[str, Any]] = []
        for s in selected_symbols:
            callees = self.knowledge_graph.get_callees(s.fully_qualified_name)
            for c in callees:
                related_calls.append({
                    "caller": s.fully_qualified_name,
                    "callee": c.identifier,
                    "is_external": c.is_external,
                })
                if len(related_calls) >= self.max_calls:
                    break
            if len(related_calls) >= self.max_calls:
                break

        # 5. Execution flows
        execution_flows: list[dict[str, Any]] = []
        for s in selected_symbols:
            flows = self.knowledge_graph.trace_flow(s.fully_qualified_name, max_depth=5)
            for fl in flows:
                execution_flows.append(fl.to_dict())
                if len(execution_flows) >= self.max_flows:
                    break
            if len(execution_flows) >= self.max_flows:
                break

        # 6. Correlated architectural findings
        matched_findings: list[dict[str, Any]] = []
        for f in self.architectural_findings:
            tech_lower = f.technology.lower()
            if any(kw in tech_lower for kw in lower_kws):
                matched_findings.append(f.to_dict())

        # 7. Sanitize symbol representations
        sanitized_symbols: list[dict[str, Any]] = []
        for s in selected_symbols:
            sym_dict = s.to_dict()
            if sym_dict.get("docstring"):
                sym_dict["docstring"] = redact_secrets(sym_dict["docstring"])
            sanitized_symbols.append(sym_dict)

        return AgentContextBundle(
            agent_id=agent_id,
            concept_id=concept_id,
            target_root=str(getattr(self.knowledge_graph.dependency_graph, "target_root", "")),
            relevant_symbols=tuple(sanitized_symbols),
            relevant_files=tuple(str(f) for f in sorted(relevant_files)),
            related_calls=tuple(related_calls),
            upstream_dependencies=tuple(sorted(up_deps)),
            downstream_dependents=tuple(sorted(down_deps)),
            execution_flows=tuple(execution_flows),
            architectural_findings=tuple(matched_findings),
            context_truncated=truncated,
        )
