"""SDAT Swarm Agent Runtime Registry.

Tracks the exact runtime implementation and execution status of every configured agent.
Ensures that no agent configured in config/agents or agent maps is silently skipped.

Agent Implementation Statuses:
- EXECUTED: Has runtime evaluation code, matched project workload, and executed in swarm.
- UNSUPPORTED: Has runtime evaluation code, but ineligible for current target (e.g. workload mismatch).
- PENDING_IMPLEMENTATION: Configured in config/agents, but evaluation engine is not yet implemented.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Optional

import yaml

from sdat.models import EvidenceFact

logger = logging.getLogger(__name__)


class AgentImplementationStatus(str, Enum):
    """Runtime implementation status for an agent."""
    EXECUTED = "executed"
    UNSUPPORTED = "unsupported"
    PENDING_IMPLEMENTATION = "pending_implementation"


@dataclass
class AgentDescriptor:
    """Metadata and runtime status descriptor for an SDAT agent."""
    agent_id: str
    name: str
    category: str
    tier: str = "domain"  # "foundation" or "domain"
    status: AgentImplementationStatus = AgentImplementationStatus.PENDING_IMPLEMENTATION
    concepts_owned: tuple[str, ...] = field(default_factory=tuple)
    description: str = ""
    reason: str = ""
    decisions_count: int = 0
    factory: Optional[Callable[..., Any]] = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "agent_id": self.agent_id,
            "name": self.name,
            "category": self.category,
            "tier": self.tier,
            "status": self.status.value,
            "concepts_owned": list(self.concepts_owned),
            "description": self.description,
            "reason": self.reason,
            "decisions_count": self.decisions_count,
            "has_implementation": self.factory is not None,
        }


@dataclass
class AgentRegistrySummary:
    """Summary of agent statuses across an audit run."""
    total_configured: int = 0
    executed_count: int = 0
    unsupported_count: int = 0
    pending_implementation_count: int = 0
    executed_agents: list[AgentDescriptor] = field(default_factory=list)
    unsupported_agents: list[AgentDescriptor] = field(default_factory=list)
    pending_agents: list[AgentDescriptor] = field(default_factory=list)
    all_agents: list[AgentDescriptor] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "total_configured": self.total_configured,
            "executed_count": self.executed_count,
            "unsupported_count": self.unsupported_count,
            "pending_implementation_count": self.pending_implementation_count,
            "executed": [a.to_dict() for a in self.executed_agents],
            "unsupported": [a.to_dict() for a in self.unsupported_agents],
            "pending_implementation": [a.to_dict() for a in self.pending_agents],
        }

    def render_markdown_section(self) -> str:
        """Render markdown summary of agent statuses for reports."""
        lines = [
            "## Swarm Agent Execution & Implementation Status",
            "",
            "SDAT explicitly tracks every configured agent's execution status to guarantee that no configured agent is silently skipped.",
            "",
            f"- **Total Configured Agents:** {self.total_configured}",
            f"- **Executed Agents:** {self.executed_count}",
            f"- **Unsupported Agents (Workload Ineligible):** {self.unsupported_count}",
            f"- **Pending Implementation (Unimplemented):** {self.pending_implementation_count}",
            "",
            "| Agent ID | Agent Name | Category | Status | Status Details |",
            "|:---:|---|---|:---:|---|",
        ]

        # 1. Executed
        for a in self.executed_agents:
            lines.append(f"| **{a.agent_id}** | {a.name} | `{a.category}` | `EXECUTED` | {a.reason or 'Active evaluation'} |")

        # 2. Unsupported
        for a in self.unsupported_agents:
            lines.append(f"| **{a.agent_id}** | {a.name} | `{a.category}` | `UNSUPPORTED` | {a.reason or 'Workload mismatch'} |")

        # 3. Pending Implementation
        for a in self.pending_agents:
            lines.append(f"| **{a.agent_id}** | {a.name} | `{a.category}` | `PENDING_IMPLEMENTATION` | {a.reason or 'Evaluation engine not yet implemented'} |")

        return "\n".join(lines)


class AgentRegistry:
    """Explicit runtime registry tracking implementation status for all configured agents."""

    def __init__(self, agents_dir: Optional[Path | str] = None) -> None:
        self._descriptors: dict[str, AgentDescriptor] = {}
        self._factories: dict[str, Callable[..., Any]] = {}
        self.agents_dir = Path(agents_dir) if agents_dir else self._find_agents_dir()
        self._load_registered_factories()
        self._discover_configured_agents()

    def _find_agents_dir(self) -> Path:
        """Locate config/agents directory in repository or package resources."""
        candidate = Path(__file__).resolve().parent.parent.parent / "config" / "agents"
        if candidate.is_dir():
            return candidate
        try:
            from sdat.resources.resolver import find_source_repo_root
            repo = find_source_repo_root()
            if repo and (repo / "config" / "agents").is_dir():
                return repo / "config" / "agents"
        except Exception:
            pass
        return candidate

    def _load_registered_factories(self) -> None:
        """Register factories for agents with real runtime evaluation code."""
        # 1. Foundation Agent (F-01)
        from sdat.swarm.agents.foundation import FoundationAgent
        self._factories["F-01"] = lambda: FoundationAgent(agent_id="F-01", agent_name="foundation_agent")

        # 2. General System Design (F-10)
        from sdat.knowledge.general_system_pack import GeneralSystemDesignKnowledgePack
        from sdat.swarm.agents.knowledge_pack import KnowledgePackAgent
        self._factories["F-10"] = lambda: KnowledgePackAgent(
            agent_id="F-10",
            agent_name="general_system_design_agent",
            knowledge_pack=GeneralSystemDesignKnowledgePack(),
        )

        # 3. Backend Agent (D-01)
        from sdat.backend.agent import BackendAgent
        self._factories["D-01"] = lambda: BackendAgent(agent_id="D-01", agent_name="backend_agent")

        # 4. Frontend Agent (D-21)
        from sdat.frontend.agent import FrontendAgent
        self._factories["D-21"] = lambda: FrontendAgent(agent_id="D-21", agent_name="frontend_agent")

        # 5. Database Domain Agents (D-10, D-11, D-12, D-13)
        from sdat.swarm.agents.database import (
            BackupRecoverySpecialistAgent,
            DataArchitectAgent,
            MigrationSpecialistAgent,
            QueryPerformanceSpecialistAgent,
        )
        self._factories["D-10"] = lambda: DataArchitectAgent(agent_id="D-10")
        self._factories["D-11"] = lambda: MigrationSpecialistAgent(agent_id="D-11")
        self._factories["D-12"] = lambda: QueryPerformanceSpecialistAgent(agent_id="D-12")
        self._factories["D-13"] = lambda: BackupRecoverySpecialistAgent(agent_id="D-13")

        # 6. DevOps Domain Agents (D-22, D-23, D-24, D-25)
        from sdat.swarm.agents.devops import (
            CICDSpecialistAgent,
            HealthCheckSpecialistAgent,
            IaCSpecialistAgent,
            OrchestrationSpecialistAgent,
        )
        self._factories["D-22"] = lambda: OrchestrationSpecialistAgent(agent_id="D-22")
        self._factories["D-23"] = lambda: CICDSpecialistAgent(agent_id="D-23")
        self._factories["D-24"] = lambda: IaCSpecialistAgent(agent_id="D-24")
        self._factories["D-25"] = lambda: HealthCheckSpecialistAgent(agent_id="D-25")

        # 7. Web3 Domain Agent (D-41 / Web3 Specialist)
        from sdat.swarm.agents.web3 import Web3SpecialistAgent
        self._factories["D-41"] = lambda: Web3SpecialistAgent(agent_id="D-41")

        # 8. ML / NLP Specialized Knowledge Packs (M-35, M-36)
        from sdat.ml.knowledge_pack import MLKnowledgePack
        from sdat.nlp.knowledge_pack import NLPKnowledgePack
        self._factories["M-35"] = lambda: KnowledgePackAgent("M-35", "nlp_specialist_agent", NLPKnowledgePack())
        self._factories["M-36"] = lambda: KnowledgePackAgent("M-36", "ml_specialist_agent", MLKnowledgePack())

    def _discover_configured_agents(self) -> None:
        """Scan config/agents directory to populate descriptors for all configured agents."""
        if not self.agents_dir.is_dir():
            return

        for child in sorted(self.agents_dir.iterdir()):
            if not child.is_dir():
                continue
            scope_file = child / "scope.yaml"
            agent_id = child.name
            name = f"Agent {agent_id}"
            category = "general"
            description = ""
            concepts_owned: list[str] = []

            if scope_file.is_file():
                try:
                    data = yaml.safe_load(scope_file.read_text(encoding="utf-8")) or {}
                    agent_id = str(data.get("agent_id", agent_id))
                    name = str(data.get("name", name))
                    category = str(data.get("category", category))
                    description = str(data.get("description", "")).strip()
                    owned = data.get("output", {}).get("concepts_owned")
                    if isinstance(owned, list):
                        concepts_owned = [str(c) for c in owned]
                    elif isinstance(owned, str):
                        concepts_owned = [owned]
                except Exception as exc:
                    logger.warning("Failed parsing %s: %s", scope_file, exc)

            tier = "foundation" if agent_id.startswith("F-") else "domain"
            factory = self._factories.get(agent_id)
            has_impl = factory is not None

            self._descriptors[agent_id] = AgentDescriptor(
                agent_id=agent_id,
                name=name,
                category=category,
                tier=tier,
                status=AgentImplementationStatus.PENDING_IMPLEMENTATION if not has_impl else AgentImplementationStatus.UNSUPPORTED,
                concepts_owned=tuple(concepts_owned),
                description=description,
                reason="Pending implementation: evaluation logic scheduled" if not has_impl else "Registered; awaiting dispatch",
                factory=factory,
            )

        # Ensure all factory-provided agents (like D-41, F-10, M-35, M-36) are in descriptors
        for aid, fac in self._factories.items():
            if aid not in self._descriptors:
                tier = "foundation" if aid.startswith("F-") else "domain"
                name_map = {
                    "D-41": ("Web3 Specialist", "web3", ("web3.key-management", "web3.rpc-retry", "web3.transaction-lifecycle")),
                    "F-10": ("General System Design Specialist", "core", ("core.algo-complexity", "networking.load-balancing-algorithms")),
                    "M-35": ("NLP Specialist", "nlp", ("nlp.tensor-contracts", "nlp.attention-masking")),
                    "M-36": ("MLOps Specialist", "ml", ("ml.mathematical-correctness", "ml.optimization-hygiene")),
                }
                meta = name_map.get(aid, (f"Agent {aid}", "domain", ()))
                self._descriptors[aid] = AgentDescriptor(
                    agent_id=aid,
                    name=meta[0],
                    category=meta[1],
                    tier=tier,
                    status=AgentImplementationStatus.UNSUPPORTED,
                    concepts_owned=meta[2],
                    description=f"{meta[0]} evaluator",
                    reason="Registered; awaiting dispatch",
                    factory=fac,
                )

    def get_descriptor(self, agent_id: str) -> Optional[AgentDescriptor]:
        return self._descriptors.get(agent_id)

    def list_descriptors(self) -> list[AgentDescriptor]:
        return sorted(self._descriptors.values(), key=lambda a: a.agent_id)

    def resolve_dispatch_plan(
        self,
        config: Any,
        project_context: dict[str, Any],
        correlated_facts: list[EvidenceFact],
    ) -> tuple[list[Any], AgentRegistrySummary]:
        """Resolve which configured agents should execute, be skipped as unsupported, or marked pending.

        Guarantees:
        1. No configured agent is silently skipped.
        2. Foundation agents configured in config are dispatched or tracked.
        3. Database, DevOps, and Web3 agents are progressively activated with real logic.
        """
        swarm_agents: list[Any] = []
        project_type = str(project_context.get("project_type", "backend")).lower().replace("_", "-")
        target_root = Path(project_context.get("target_root", "."))

        # Check configured agents
        conf_foundation = set(getattr(config, "foundation_agents", ()) or ())
        conf_domain = set(getattr(config, "domain_agents", ()) or ())
        agent_map = getattr(config, "agent_map", {}) or {}

        map_foundation_agents = agent_map.get("foundation", {}).get("agents", []) if isinstance(agent_map, dict) else []
        map_foundation_ids = {e.get("id") for e in map_foundation_agents if isinstance(e, dict)}

        map_domain_agents = agent_map.get("domain", {}).get("agents", []) if isinstance(agent_map, dict) else []
        map_domain_ids = {e.get("id") for e in map_domain_agents if isinstance(e, dict)}

        # Determine target project characteristics
        backend_workload = project_type in {"backend", "backend-web", "api", "mixed", "full-stack"}
        frontend_workload = project_type in {"frontend", "frontend-web", "full-stack", "mixed"}
        ml_workload = project_type in {"ml", "machine-learning", "nlp"}

        # Evidence clues
        frontend_markers = ("react", "next", "vue", "angular", "svelte")
        has_frontend_evidence = any(
            any(marker in (f.library or "").lower() or marker in (f.framework or "").lower() for marker in frontend_markers)
            for f in correlated_facts
        )

        has_database_evidence = any(
            any(k in (f.library or "").lower() or k in (f.subject or "").lower() for k in ("sql", "orm", "postgres", "mysql", "sqlite", "mongo", "prisma", "alembic"))
            for f in correlated_facts
        ) or any((target_root / p).exists() for p in ("alembic.ini", "prisma/schema.prisma", "db", "migrations"))

        has_devops_evidence = any(
            (target_root / p).exists()
            for p in ("Dockerfile", "docker-compose.yml", "compose.yaml", ".github/workflows", ".gitlab-ci.yml", "Jenkinsfile", "k8s", "helm")
        ) or any(str(f.file_path).endswith((".tf", ".yml", ".yaml")) for f in correlated_facts)

        has_web3_evidence = any(
            any(k in (f.library or "").lower() or k in (f.subject or "").lower() or "web3" in (f.identifier_hints or ()) for k in ("web3", "ethers", "viem", "solana", "alchemy", "infura", "wagmi"))
            for f in correlated_facts
        ) or any(
            re_term in str(f.file_path).lower() for f in correlated_facts for re_term in ("web3", "contract", "solidity")
        ) or (project_type in {"blockchain", "web3", "blockchain-web3"})

        executed_descriptors: list[AgentDescriptor] = []
        unsupported_descriptors: list[AgentDescriptor] = []
        pending_descriptors: list[AgentDescriptor] = []

        # Iterate over all known descriptors
        for agent_id, desc in sorted(self._descriptors.items()):
            factory = desc.factory

            # If no implementation exists
            if factory is None:
                updated = AgentDescriptor(
                    agent_id=desc.agent_id,
                    name=desc.name,
                    category=desc.category,
                    tier=desc.tier,
                    status=AgentImplementationStatus.PENDING_IMPLEMENTATION,
                    concepts_owned=desc.concepts_owned,
                    description=desc.description,
                    reason=f"Configured in config/agents/{desc.agent_id}, but runtime evaluation engine is pending implementation; not silently skipped.",
                )
                pending_descriptors.append(updated)
                continue

            # Configuration filtering: verify agent is selected and present in agent_map if map is specified
            is_foundation = desc.tier == "foundation" or agent_id.startswith("F-")
            if is_foundation:
                if conf_foundation and agent_id not in conf_foundation:
                    unsupp_desc = AgentDescriptor(
                        agent_id=desc.agent_id,
                        name=desc.name,
                        category=desc.category,
                        tier=desc.tier,
                        status=AgentImplementationStatus.UNSUPPORTED,
                        concepts_owned=desc.concepts_owned,
                        description=desc.description,
                        reason=f"Not selected in configured foundation agents ({', '.join(sorted(conf_foundation))}).",
                        factory=factory,
                    )
                    unsupported_descriptors.append(unsupp_desc)
                    continue
                if map_foundation_ids and agent_id not in map_foundation_ids:
                    unsupp_desc = AgentDescriptor(
                        agent_id=desc.agent_id,
                        name=desc.name,
                        category=desc.category,
                        tier=desc.tier,
                        status=AgentImplementationStatus.UNSUPPORTED,
                        concepts_owned=desc.concepts_owned,
                        description=desc.description,
                        reason=f"Agent {agent_id} is absent from the configured agent map.",
                        factory=factory,
                    )
                    unsupported_descriptors.append(unsupp_desc)
                    continue
            else:
                if conf_domain and agent_id not in conf_domain:
                    unsupp_desc = AgentDescriptor(
                        agent_id=desc.agent_id,
                        name=desc.name,
                        category=desc.category,
                        tier=desc.tier,
                        status=AgentImplementationStatus.UNSUPPORTED,
                        concepts_owned=desc.concepts_owned,
                        description=desc.description,
                        reason=f"Not selected in configured domain agents ({', '.join(sorted(conf_domain))}).",
                        factory=factory,
                    )
                    unsupported_descriptors.append(unsupp_desc)
                    continue
                if map_domain_ids and agent_id not in map_domain_ids:
                    unsupp_desc = AgentDescriptor(
                        agent_id=desc.agent_id,
                        name=desc.name,
                        category=desc.category,
                        tier=desc.tier,
                        status=AgentImplementationStatus.UNSUPPORTED,
                        concepts_owned=desc.concepts_owned,
                        description=desc.description,
                        reason=f"Agent {agent_id} is absent from the configured agent map.",
                        factory=factory,
                    )
                    unsupported_descriptors.append(unsupp_desc)
                    continue

            # Execution qualification logic
            should_run = False
            unsupported_reason = ""

            if is_foundation:
                should_run = True  # Always-on when selected in foundation
            elif agent_id == "D-01":
                if backend_workload:
                    should_run = True
                else:
                    unsupported_reason = f"Workload mismatch: project classification is '{project_type}', BackendAgent requires backend/api workload."
            elif agent_id == "D-21":
                if frontend_workload or has_frontend_evidence:
                    should_run = True
                else:
                    unsupported_reason = f"Workload mismatch: project classification is '{project_type}' with no frontend AST markers detected."
            elif agent_id in ("D-10", "D-11", "D-12", "D-13"):
                if has_database_evidence or backend_workload:
                    should_run = True
                else:
                    unsupported_reason = "No database or ORM patterns discovered in target codebase."
            elif agent_id in ("D-22", "D-23", "D-24", "D-25"):
                if has_devops_evidence or backend_workload or (agent_id in ("D-22", "D-23") and ml_workload):
                    should_run = True
                else:
                    unsupported_reason = "No CI/CD, Docker, Kubernetes, or IaC configurations detected in target codebase."
            elif agent_id == "D-41":
                if has_web3_evidence or (project_type in {"blockchain", "web3", "blockchain-web3"}):
                    should_run = True
                else:
                    unsupported_reason = "No Web3, Ethereum, Solana, or blockchain signatures detected in target codebase."
            elif agent_id in ("M-35", "M-36"):
                if ml_workload:
                    should_run = True
                else:
                    unsupported_reason = f"Workload mismatch: project classification is '{project_type}', ML/NLP agent requires ML workload."
            else:
                should_run = True

            if should_run:
                try:
                    agent_instance = factory()
                    swarm_agents.append(agent_instance)
                    exec_desc = AgentDescriptor(
                        agent_id=desc.agent_id,
                        name=desc.name,
                        category=desc.category,
                        tier=desc.tier,
                        status=AgentImplementationStatus.EXECUTED,
                        concepts_owned=desc.concepts_owned,
                        description=desc.description,
                        reason="Dispatched and executed in active swarm worker pool.",
                        factory=factory,
                    )
                    executed_descriptors.append(exec_desc)
                except Exception as exc:
                    logger.error("Failed instantiating agent %s: %s", agent_id, exc)
                    unsupp_desc = AgentDescriptor(
                        agent_id=desc.agent_id,
                        name=desc.name,
                        category=desc.category,
                        tier=desc.tier,
                        status=AgentImplementationStatus.UNSUPPORTED,
                        concepts_owned=desc.concepts_owned,
                        description=desc.description,
                        reason=f"Instantiation failed: {exc}",
                        factory=factory,
                    )
                    unsupported_descriptors.append(unsupp_desc)
            else:
                unsupp_desc = AgentDescriptor(
                    agent_id=desc.agent_id,
                    name=desc.name,
                    category=desc.category,
                    tier=desc.tier,
                    status=AgentImplementationStatus.UNSUPPORTED,
                    concepts_owned=desc.concepts_owned,
                    description=desc.description,
                    reason=unsupported_reason or "Ineligible for target repository workload.",
                    factory=factory,
                )
                unsupported_descriptors.append(unsupp_desc)

        all_summarized = executed_descriptors + unsupported_descriptors + pending_descriptors
        summary = AgentRegistrySummary(
            total_configured=len(all_summarized),
            executed_count=len(executed_descriptors),
            unsupported_count=len(unsupported_descriptors),
            pending_implementation_count=len(pending_descriptors),
            executed_agents=executed_descriptors,
            unsupported_agents=unsupported_descriptors,
            pending_agents=pending_descriptors,
            all_agents=all_summarized,
        )
        return swarm_agents, summary


_DEFAULT_REGISTRY: Optional[AgentRegistry] = None


def get_default_agent_registry() -> AgentRegistry:
    """Return singleton instance of the explicit AgentRegistry."""
    global _DEFAULT_REGISTRY
    if _DEFAULT_REGISTRY is None:
        _DEFAULT_REGISTRY = AgentRegistry()
    return _DEFAULT_REGISTRY
