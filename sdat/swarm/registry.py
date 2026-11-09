"""SDAT Swarm Agent Runtime Registry.

Tracks the exact runtime implementation and execution status of every configured agent.
Ensures that no agent configured in config/agents, agent maps, or sdat.config.yaml is silently skipped.

Agent Implementation Status Lifecycle:
- CONFIGURED: Declared in configuration, catalog, or scope files.
- AVAILABLE: Has runtime evaluation code, registered and ready for dispatch.
- PENDING_IMPLEMENTATION: Configured in catalog/map, but evaluation engine is not yet implemented.
- UNSUPPORTED: Has runtime evaluation code, but ineligible for current target workload.
- DISPATCHED: Selected, instantiated, and scheduled into swarm worker pool.
- EXECUTED: Has executed in swarm and returned findings successfully.
- FAILED: Encountered an isolated runtime failure during swarm execution.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Optional

import yaml

from sdat.classifier.loader import get_category_agents
from sdat.classifier.models import ProjectProfile, WorkloadCategory
from sdat.models import EvidenceFact

logger = logging.getLogger(__name__)


class AgentImplementationStatus(str, Enum):
    """Runtime implementation and lifecycle status for an agent."""
    CONFIGURED = "configured"
    AVAILABLE = "available"
    PENDING_IMPLEMENTATION = "pending_implementation"
    UNSUPPORTED = "unsupported"
    DISPATCHED = "dispatched"
    EXECUTED = "executed"
    FAILED = "failed"


# Ergonomic alias
AgentStatus = AgentImplementationStatus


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
    has_filesystem_definition: bool = False
    definition_source: str = "unknown"  # "agents_dir", "agent_map", "built_in", "config"

    @property
    def is_executable(self) -> bool:
        """True if an executable runtime factory is registered for this agent."""
        return self.factory is not None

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
            "is_executable": self.is_executable,
            "has_filesystem_definition": self.has_filesystem_definition,
            "definition_source": self.definition_source,
        }


@dataclass
class AgentRegistrySummary:
    """Summary of agent statuses across an audit run."""
    total_configured: int = 0
    executed_count: int = 0
    unsupported_count: int = 0
    pending_implementation_count: int = 0
    dispatched_count: int = 0
    failed_count: int = 0
    executed_agents: list[AgentDescriptor] = field(default_factory=list)
    unsupported_agents: list[AgentDescriptor] = field(default_factory=list)
    pending_agents: list[AgentDescriptor] = field(default_factory=list)
    dispatched_agents: list[AgentDescriptor] = field(default_factory=list)
    failed_agents: list[AgentDescriptor] = field(default_factory=list)
    all_agents: list[AgentDescriptor] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "total_configured": self.total_configured,
            "executed_count": self.executed_count,
            "unsupported_count": self.unsupported_count,
            "pending_implementation_count": self.pending_implementation_count,
            "dispatched_count": self.dispatched_count,
            "failed_count": self.failed_count,
            "executed": [a.to_dict() for a in self.executed_agents],
            "unsupported": [a.to_dict() for a in self.unsupported_agents],
            "pending_implementation": [a.to_dict() for a in self.pending_agents],
            "dispatched": [a.to_dict() for a in self.dispatched_agents],
            "failed": [a.to_dict() for a in self.failed_agents],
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
        ]
        if self.failed_count > 0:
            lines.append(f"- **Failed Agents:** {self.failed_count}")

        lines.extend([
            "",
            "| Agent ID | Agent Name | Category | Status | Status Details |",
            "|:---:|---|---|:---:|---|",
        ])

        # 1. Executed
        for a in self.executed_agents:
            lines.append(f"| **{a.agent_id}** | {a.name} | `{a.category}` | `EXECUTED` | {a.reason or 'Active evaluation'} |")

        # 2. Failed
        for a in self.failed_agents:
            lines.append(f"| **{a.agent_id}** | {a.name} | `{a.category}` | `FAILED` | {a.reason or 'Execution failed'} |")

        # 3. Unsupported
        for a in self.unsupported_agents:
            lines.append(f"| **{a.agent_id}** | {a.name} | `{a.category}` | `UNSUPPORTED` | {a.reason or 'Workload mismatch'} |")

        # 4. Pending Implementation
        for a in self.pending_agents:
            lines.append(f"| **{a.agent_id}** | {a.name} | `{a.category}` | `PENDING_IMPLEMENTATION` | {a.reason or 'Evaluation engine not yet implemented'} |")

        return "\n".join(lines)


class AgentRegistry:
    """Explicit runtime registry tracking implementation status for all configured agents."""

    _FACTORY_METADATA: dict[str, tuple[str, str, tuple[str, ...]]] = {
        "F-01": (
            "Foundation Specialist",
            "foundation",
            (
                "foundation.caching",
                "foundation.hld",
                "foundation.lld",
                "foundation.client-server",
                "foundation.protocols",
                "foundation.proxies",
                "foundation.load-balancers",
                "foundation.message-queues",
                "foundation.db-scaling",
                "foundation.connection-pooling",
                "foundation.consistent-hashing",
                "foundation.cap-consistency",
                "foundation.latency-bandwidth",
                "foundation.idempotency",
                "foundation.fault-tolerance",
            ),
        ),
        "F-10": (
            "General System Design Specialist",
            "core",
            ("core.algo-complexity", "networking.load-balancing-algorithms"),
        ),
        "D-01": (
            "Backend Architect",
            "backend",
            (
                "backend.api-architecture",
                "backend.request-lifecycle",
                "backend.service-boundaries",
                "backend.authentication",
                "backend.authorization",
                "backend.input-validation",
                "backend.error-handling",
                "backend.timeout-management",
                "backend.retry-architecture",
                "backend.idempotency",
                "backend.rate-limiting",
                "backend.caching",
                "backend.async-processing",
                "backend.background-jobs",
                "backend.database-interaction",
                "backend.connection-pooling",
                "backend.external-service-integration",
                "backend.transaction-boundaries",
                "backend.concurrency",
                "backend.resource-lifecycle",
                "backend.observability",
                "backend.security",
                "backend.performance",
                "backend.scalability",
                "backend.resilience",
            ),
        ),
        "D-10": ("Data Architect", "database", ("data.orm",)),
        "D-11": ("Migration Specialist", "database", ("data.migrations",)),
        "D-12": ("Query Performance Specialist", "database", ("data.indexing",)),
        "D-13": ("Backup & Recovery Specialist", "database", ("data.backup",)),
        "D-21": (
            "Frontend Architect",
            "frontend",
            (
                "frontend.rendering",
                "frontend.routing",
                "frontend.loading",
                "frontend.runtime-performance",
                "frontend.component-architecture",
                "frontend.responsive-design",
                "frontend.assets",
                "frontend.state-management",
                "frontend.data-fetching",
                "frontend.caching",
                "frontend.error-handling",
                "frontend.accessibility",
                "frontend.security",
                "frontend.network-api",
                "frontend.perceived-latency",
                "frontend.web3",
            ),
        ),
        "D-22": (
            "Orchestration Specialist",
            "devops",
            ("deployment.containers", "deployment.orchestration"),
        ),
        "D-23": ("CI/CD Specialist", "devops", ("deployment.ci-cd",)),
        "D-24": ("Infrastructure as Code Specialist", "devops", ("deployment.iaac",)),
        "D-25": ("Health Check Specialist", "devops", ("deployment.healthchecks",)),
        "D-41": (
            "Web3 Specialist",
            "web3",
            ("web3.key-management", "web3.rpc-retry", "web3.transaction-lifecycle"),
        ),
        "M-35": ("NLP Specialist", "nlp", ("nlp.tensor-contracts", "nlp.attention-masking")),
        "M-36": ("MLOps Specialist", "ml", ("ml.mathematical-correctness", "ml.optimization-hygiene")),
    }

    def __init__(self, agents_dir: Optional[Path | str] = None) -> None:
        self._descriptors: dict[str, AgentDescriptor] = {}
        self._factories: dict[str, Callable[..., Any]] = {}
        if agents_dir is not None:
            p = Path(agents_dir)
            if not p.is_dir():
                raise FileNotFoundError(f"Agent directory not found: {agents_dir}")
            self.agents_dir: Optional[Path] = p
        else:
            self.agents_dir = self._find_agents_dir()
        self._load_registered_factories()
        self._discover_configured_agents()

    def _find_agents_dir(self) -> Optional[Path]:
        """Locate config/agents directory in repository or package resources."""
        try:
            from sdat.resources.resolver import get_agents_dir
            return get_agents_dir()
        except FileNotFoundError:
            logger.warning("No agent configuration directory located in source checkout or package resources.")
            return None
        except Exception as exc:
            logger.warning("Error resolving agent configuration directory: %s", exc)
            return None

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
        """Scan config/agents directory, package resources, agent map, and factories to populate descriptors."""
        # 1. Filesystem / packaged resource discovery (if agents_dir exists and is a directory)
        if self.agents_dir is not None and self.agents_dir.is_dir():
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
                            concepts_owned = [c.strip() for c in owned.split(",") if c.strip()]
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
                    status=AgentImplementationStatus.PENDING_IMPLEMENTATION if not has_impl else AgentImplementationStatus.AVAILABLE,
                    concepts_owned=tuple(concepts_owned),
                    description=description,
                    reason=f"Configured in agent configuration ({agent_id}), but runtime evaluation engine is pending implementation; not silently skipped." if not has_impl else "Registered; available for workload dispatch.",
                    factory=factory,
                    has_filesystem_definition=True,
                    definition_source="agents_dir",
                )

        # 2. Built-in factory registration (INDEPENDENT of filesystem discovery)
        for aid, fac in self._factories.items():
            if aid not in self._descriptors:
                meta = self._FACTORY_METADATA.get(aid, (f"Agent {aid}", "domain", ()))
                tier = "foundation" if aid.startswith("F-") else "domain"
                self._descriptors[aid] = AgentDescriptor(
                    agent_id=aid,
                    name=meta[0],
                    category=meta[1],
                    tier=tier,
                    status=AgentImplementationStatus.AVAILABLE,
                    concepts_owned=meta[2],
                    description=f"{meta[0]} evaluator",
                    reason="Registered; available for workload dispatch.",
                    factory=fac,
                    has_filesystem_definition=False,
                    definition_source="built_in",
                )
            else:
                desc = self._descriptors[aid]
                if desc.factory is None:
                    desc.factory = fac
                    desc.status = AgentImplementationStatus.AVAILABLE
                    desc.reason = "Registered; available for workload dispatch."

        # 3. Discover declared agents from swarm_agent_map.yaml (e.g. F-11..F-20)
        try:
            from sdat.resources.resolver import get_agent_map_path
            map_path = get_agent_map_path()
            if map_path.is_file():
                map_data = yaml.safe_load(map_path.read_text(encoding="utf-8")) or {}
                for section in ("foundation", "domain"):
                    agents_list = map_data.get(section, {}).get("agents", [])
                    if isinstance(agents_list, list):
                        for entry in agents_list:
                            if not isinstance(entry, dict):
                                continue
                            aid = str(entry.get("id", "")).strip()
                            if not aid:
                                continue
                            name = str(entry.get("name", f"Agent {aid}"))
                            category = str(entry.get("category", section))
                            tier = "foundation" if aid.startswith("F-") else "domain"
                            owned = entry.get("concept_ids", [])
                            map_concepts = tuple(str(c) for c in owned) if isinstance(owned, list) else ()
                            factory = self._factories.get(aid)
                            has_impl = factory is not None

                            if aid in self._descriptors:
                                # Reconcile metadata without duplicate registration
                                desc = self._descriptors[aid]
                                if not desc.concepts_owned and map_concepts:
                                    desc.concepts_owned = map_concepts
                                if desc.name == f"Agent {aid}" and name != f"Agent {aid}":
                                    desc.name = name
                            else:
                                self._descriptors[aid] = AgentDescriptor(
                                    agent_id=aid,
                                    name=name,
                                    category=category,
                                    tier=tier,
                                    status=AgentImplementationStatus.PENDING_IMPLEMENTATION if not has_impl else AgentImplementationStatus.AVAILABLE,
                                    concepts_owned=map_concepts,
                                    description=f"Agent {aid} declared in swarm agent map",
                                    reason="Declared in swarm agent map, but runtime evaluation engine is pending implementation; not silently skipped." if not has_impl else "Registered; available for workload dispatch.",
                                    factory=factory,
                                    has_filesystem_definition=False,
                                    definition_source="agent_map",
                                )
        except Exception as exc:
            logger.debug("Swarm agent map discovery skipped: %s", exc)

        # 4. Mandatory diagnostic on completely empty registry
        if not self._descriptors:
            raise RuntimeError(
                "Agent registry initialization failed: no agents could be discovered or registered "
                "from filesystem, package resources, or built-in factories."
            )

    @property
    def descriptors(self) -> dict[str, AgentDescriptor]:
        """Direct read access to discovered agent descriptors."""
        return self._descriptors

    def get_status_summary(self) -> dict[str, int]:
        """Return counts of configured agents in each lifecycle state."""
        counts = {
            "total_configured": len(self._descriptors),
            "available": 0,
            "pending_implementation": 0,
            "unsupported": 0,
            "dispatched": 0,
            "executed": 0,
            "failed": 0,
        }
        for desc in self._descriptors.values():
            st = desc.status.value
            if st in counts:
                counts[st] += 1
        return counts

    def get_descriptor(self, agent_id: str) -> Optional[AgentDescriptor]:
        return self._descriptors.get(agent_id)

    def list_descriptors(self) -> list[AgentDescriptor]:
        return sorted(self._descriptors.values(), key=lambda a: a.agent_id)

    def resolve_dispatch_plan(
        self,
        config: Any,
        project_context: dict[str, Any],
        correlated_facts: list[EvidenceFact],
        project_profile: Any = None,
    ) -> tuple[list[Any], AgentRegistrySummary]:
        """Resolve which configured agents should execute, be skipped as unsupported, or marked pending.

        Guarantees:
        1. No configured agent is silently skipped.
        2. Foundation agents configured in config are dispatched or tracked.
        3. Database, DevOps, and Web3 agents are progressively activated with real logic.
        4. Workload classification (ProjectProfile) strictly drives domain agent applicability.
        """
        swarm_agents: list[Any] = []
        target_root = Path(project_context.get("target_root", "."))

        # Resolve ProjectProfile from param or context
        resolved_profile: ProjectProfile | None = None
        if isinstance(project_profile, ProjectProfile):
            resolved_profile = project_profile
        elif isinstance(project_context.get("project_profile"), ProjectProfile):
            resolved_profile = project_context["project_profile"]
        elif isinstance(project_context.get("project_profile"), dict):
            prof_dict = project_context["project_profile"]
            resolved_profile = ProjectProfile(
                primary_type=str(prof_dict.get("primary", prof_dict.get("project_types", ["backend"])[0])),
                secondary_types=list(prof_dict.get("secondary", [])),
                confidence=float(prof_dict.get("confidence", 0.8)),
                applicable_agents=list(prof_dict.get("applicable_agents", [])),
            )
        else:
            raw_pt = str(project_context.get("project_type", "backend")).lower().replace("_", "-")
            resolved_profile = ProjectProfile(
                primary_type=WorkloadCategory.normalize(raw_pt),
                secondary_types=[],
                confidence=0.8,
                applicable_agents=get_category_agents(WorkloadCategory.normalize(raw_pt)),
            )

        primary_type = resolved_profile.primary_type
        is_frontend_workload = resolved_profile.is_frontend
        is_backend_workload = resolved_profile.is_backend
        is_unknown_workload = resolved_profile.is_unknown

        # Check configured agents
        conf_foundation = set(getattr(config, "foundation_agents", ()) or ())
        conf_domain = set(getattr(config, "domain_agents", ()) or ())
        agent_map = getattr(config, "agent_map", {}) or {}

        map_foundation_agents = agent_map.get("foundation", {}).get("agents", []) if isinstance(agent_map, dict) else []
        map_foundation_ids = {e.get("id") for e in map_foundation_agents if isinstance(e, dict)}

        map_domain_agents = agent_map.get("domain", {}).get("agents", []) if isinstance(agent_map, dict) else []
        map_domain_ids = {e.get("id") for e in map_domain_agents if isinstance(e, dict)}

        # Evidence clues
        frontend_markers = ("react", "next", "vue", "angular", "svelte")
        has_frontend_evidence = any(
            any(marker in (f.library or "").lower() or marker in (f.framework or "").lower() for marker in frontend_markers)
            for f in correlated_facts
        ) or (target_root / "package.json").is_file() and any(
            (target_root / p).exists() for p in ("src/App.tsx", "src/App.jsx", "app/page.tsx", "pages", "src/pages")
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
        ) or (primary_type in {"blockchain", "web3", "blockchain-web3"})

        has_ml_evidence = any(
            any(k in (f.library or "").lower() or k in (f.framework or "").lower() for k in ("torch", "tensorflow", "transformers", "sklearn", "keras"))
            for f in correlated_facts
        ) or primary_type in ("ml-pipeline", "ml-serving", "nlp")

        # Ensure any agent explicitly declared in config is cataloged in _descriptors
        for aid in sorted(conf_foundation | conf_domain):
            if aid not in self._descriptors:
                tier = "foundation" if aid in conf_foundation or aid.startswith("F-") else "domain"
                factory = self._factories.get(aid)
                has_impl = factory is not None
                self._descriptors[aid] = AgentDescriptor(
                    agent_id=aid,
                    name=f"Agent {aid}",
                    category="foundation" if tier == "foundation" else "domain",
                    tier=tier,
                    status=AgentImplementationStatus.PENDING_IMPLEMENTATION if not has_impl else AgentImplementationStatus.AVAILABLE,
                    concepts_owned=(),
                    description=f"Configured agent {aid}",
                    reason=f"Configured in agent configuration ({aid}), but runtime evaluation engine is pending implementation; not silently skipped." if not has_impl else "Registered; available for workload dispatch.",
                    factory=factory,
                    has_filesystem_definition=False,
                    definition_source="config",
                )

        # Reset mutable runtime lifecycle states to baseline before dispatch planning
        for desc in self._descriptors.values():
            if desc.factory is not None:
                desc.status = AgentImplementationStatus.AVAILABLE
                desc.reason = "Registered; available for workload dispatch."
            else:
                desc.status = AgentImplementationStatus.PENDING_IMPLEMENTATION
                desc.reason = f"Configured in agent configuration ({desc.agent_id}), but runtime evaluation engine is pending implementation; not silently skipped."

        executed_descriptors: list[AgentDescriptor] = []
        dispatched_descriptors: list[AgentDescriptor] = []
        unsupported_descriptors: list[AgentDescriptor] = []
        pending_descriptors: list[AgentDescriptor] = []

        # Iterate over all known descriptors
        for agent_id, desc in sorted(self._descriptors.items()):
            factory = desc.factory

            # If no implementation exists -> PENDING_IMPLEMENTATION
            if factory is None:
                updated = AgentDescriptor(
                    agent_id=desc.agent_id,
                    name=desc.name,
                    category=desc.category,
                    tier=desc.tier,
                    status=AgentImplementationStatus.PENDING_IMPLEMENTATION,
                    concepts_owned=desc.concepts_owned,
                    description=desc.description,
                    reason=f"Configured in agent configuration ({desc.agent_id}), but runtime evaluation engine is pending implementation; not silently skipped.",
                    has_filesystem_definition=desc.has_filesystem_definition,
                    definition_source=desc.definition_source,
                )
                pending_descriptors.append(updated)
                self._descriptors[agent_id].status = AgentImplementationStatus.PENDING_IMPLEMENTATION
                self._descriptors[agent_id].reason = updated.reason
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
                        has_filesystem_definition=desc.has_filesystem_definition,
                        definition_source=desc.definition_source,
                    )
                    unsupported_descriptors.append(unsupp_desc)
                    self._descriptors[agent_id].status = AgentImplementationStatus.UNSUPPORTED
                    self._descriptors[agent_id].reason = unsupp_desc.reason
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
                        has_filesystem_definition=desc.has_filesystem_definition,
                        definition_source=desc.definition_source,
                    )
                    unsupported_descriptors.append(unsupp_desc)
                    self._descriptors[agent_id].status = AgentImplementationStatus.UNSUPPORTED
                    self._descriptors[agent_id].reason = unsupp_desc.reason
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
                        has_filesystem_definition=desc.has_filesystem_definition,
                        definition_source=desc.definition_source,
                    )
                    unsupported_descriptors.append(unsupp_desc)
                    self._descriptors[agent_id].status = AgentImplementationStatus.UNSUPPORTED
                    self._descriptors[agent_id].reason = unsupp_desc.reason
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
                        has_filesystem_definition=desc.has_filesystem_definition,
                        definition_source=desc.definition_source,
                    )
                    unsupported_descriptors.append(unsupp_desc)
                    self._descriptors[agent_id].status = AgentImplementationStatus.UNSUPPORTED
                    self._descriptors[agent_id].reason = unsupp_desc.reason
                    continue

            # Execution qualification logic
            should_run = False
            unsupported_reason = ""

            if is_foundation:
                # Foundation agents (F-01..F-20) are always-on when implemented and selected
                should_run = True
            elif is_unknown_workload and not (
                (agent_id == "D-21" and has_frontend_evidence)
                or (agent_id in ("D-10", "D-11", "D-12", "D-13") and has_database_evidence)
                or (agent_id in ("D-22", "D-23", "D-24", "D-25") and has_devops_evidence)
                or (agent_id == "D-41" and has_web3_evidence)
            ):
                # Unknown project workload safely skips domain agents unless direct evidence exists
                should_run = False
                unsupported_reason = "Project workload classification is 'unknown'; domain agents are disabled for unclassified projects."
            elif agent_id == "D-01":
                # Backend Architect requires backend/fullstack workload
                if is_backend_workload:
                    should_run = True
                else:
                    should_run = False
                    unsupported_reason = f"Workload mismatch: project classification is '{primary_type}', BackendAgent requires backend/api workload."
            elif agent_id == "D-21":
                # Frontend Architect requires frontend/fullstack workload or frontend AST markers
                if is_frontend_workload or has_frontend_evidence:
                    should_run = True
                else:
                    should_run = False
                    unsupported_reason = f"Workload mismatch: project classification is '{primary_type}' with no frontend AST markers detected."
            elif agent_id in ("D-10", "D-11", "D-12", "D-13"):
                # Database domain agents
                if has_database_evidence or (is_backend_workload and primary_type != WorkloadCategory.FRONTEND.value):
                    should_run = True
                else:
                    should_run = False
                    unsupported_reason = "No database or ORM patterns discovered in target codebase."
            elif agent_id in ("D-22", "D-23", "D-24", "D-25"):
                # DevOps domain agents
                if has_devops_evidence or is_backend_workload or (agent_id in ("D-22", "D-23") and primary_type in ("ml-pipeline", "ml-serving")):
                    should_run = True
                else:
                    should_run = False
                    unsupported_reason = "No CI/CD, Docker, Kubernetes, or IaC configurations detected in target codebase."
            elif agent_id == "D-41":
                # Web3 domain agent
                if has_web3_evidence or (primary_type in {"blockchain", "web3", "blockchain-web3"}):
                    should_run = True
                else:
                    should_run = False
                    unsupported_reason = "No Web3, Ethereum, Solana, or blockchain signatures detected in target codebase."
            elif agent_id in ("M-35", "M-36"):
                # ML / NLP domain agents
                if has_ml_evidence or primary_type in ("ml-pipeline", "ml-serving", "nlp"):
                    should_run = True
                else:
                    should_run = False
                    unsupported_reason = f"Workload mismatch: project classification is '{primary_type}', ML/NLP agent requires ML workload."
            else:
                # Check catalog applicability
                if agent_id in resolved_profile.applicable_agents:
                    should_run = True
                else:
                    should_run = False
                    unsupported_reason = f"Ineligible for '{primary_type}' project workload."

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
                        has_filesystem_definition=desc.has_filesystem_definition,
                        definition_source=desc.definition_source,
                    )
                    dispatched_desc = AgentDescriptor(
                        agent_id=desc.agent_id,
                        name=desc.name,
                        category=desc.category,
                        tier=desc.tier,
                        status=AgentImplementationStatus.DISPATCHED,
                        concepts_owned=desc.concepts_owned,
                        description=desc.description,
                        reason="Dispatched into swarm worker pool.",
                        factory=factory,
                        has_filesystem_definition=desc.has_filesystem_definition,
                        definition_source=desc.definition_source,
                    )
                    executed_descriptors.append(exec_desc)
                    dispatched_descriptors.append(dispatched_desc)
                    self._descriptors[desc.agent_id].status = AgentImplementationStatus.DISPATCHED
                    self._descriptors[desc.agent_id].reason = dispatched_desc.reason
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
                        has_filesystem_definition=desc.has_filesystem_definition,
                        definition_source=desc.definition_source,
                    )
                    unsupported_descriptors.append(unsupp_desc)
                    self._descriptors[desc.agent_id].status = AgentImplementationStatus.UNSUPPORTED
                    self._descriptors[desc.agent_id].reason = unsupp_desc.reason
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
                    has_filesystem_definition=desc.has_filesystem_definition,
                    definition_source=desc.definition_source,
                )
                unsupported_descriptors.append(unsupp_desc)
                self._descriptors[desc.agent_id].status = AgentImplementationStatus.UNSUPPORTED
                self._descriptors[desc.agent_id].reason = unsupp_desc.reason

        all_summarized = executed_descriptors + unsupported_descriptors + pending_descriptors
        summary = AgentRegistrySummary(
            total_configured=len(all_summarized),
            executed_count=len(executed_descriptors),
            unsupported_count=len(unsupported_descriptors),
            pending_implementation_count=len(pending_descriptors),
            dispatched_count=len(dispatched_descriptors),
            failed_count=0,
            executed_agents=executed_descriptors,
            unsupported_agents=unsupported_descriptors,
            pending_agents=pending_descriptors,
            dispatched_agents=dispatched_descriptors,
            failed_agents=[],
            all_agents=all_summarized,
        )
        return swarm_agents, summary

    def finalize_execution(
        self,
        summary: AgentRegistrySummary,
        successful_agent_ids: set[str],
        failed_agent_errors: dict[str, str],
    ) -> AgentRegistrySummary:
        """Update summary with actual swarm execution outcomes.

        Guarantees that a dispatched agent that failed execution is never
        falsely reported as EXECUTED, but is classified as FAILED.
        """
        truly_executed: list[AgentDescriptor] = []
        failed_descriptors: list[AgentDescriptor] = []

        dispatched_candidates = summary.dispatched_agents or summary.executed_agents

        for desc in dispatched_candidates:
            aid = desc.agent_id
            if aid in failed_agent_errors:
                failed_desc = AgentDescriptor(
                    agent_id=desc.agent_id,
                    name=desc.name,
                    category=desc.category,
                    tier=desc.tier,
                    status=AgentImplementationStatus.FAILED,
                    concepts_owned=desc.concepts_owned,
                    description=desc.description,
                    reason=f"Execution failed: {failed_agent_errors[aid]}",
                    factory=desc.factory,
                    has_filesystem_definition=desc.has_filesystem_definition,
                    definition_source=desc.definition_source,
                )
                failed_descriptors.append(failed_desc)
            elif aid in successful_agent_ids:
                exec_desc = AgentDescriptor(
                    agent_id=desc.agent_id,
                    name=desc.name,
                    category=desc.category,
                    tier=desc.tier,
                    status=AgentImplementationStatus.EXECUTED,
                    concepts_owned=desc.concepts_owned,
                    description=desc.description,
                    reason="Successfully executed in active swarm worker pool.",
                    factory=desc.factory,
                    has_filesystem_definition=desc.has_filesystem_definition,
                    definition_source=desc.definition_source,
                )
                truly_executed.append(exec_desc)
            else:
                # Dispatched into worker pool but did not succeed and has no recorded error
                failed_desc = AgentDescriptor(
                    agent_id=desc.agent_id,
                    name=desc.name,
                    category=desc.category,
                    tier=desc.tier,
                    status=AgentImplementationStatus.FAILED,
                    concepts_owned=desc.concepts_owned,
                    description=desc.description,
                    reason="Dispatched into swarm worker pool but execution did not complete successfully or return findings.",
                    factory=desc.factory,
                    has_filesystem_definition=desc.has_filesystem_definition,
                    definition_source=desc.definition_source,
                )
                failed_descriptors.append(failed_desc)

        summary.executed_agents = truly_executed
        summary.executed_count = len(truly_executed)
        summary.failed_agents = failed_descriptors
        summary.failed_count = len(failed_descriptors)
        summary.all_agents = truly_executed + failed_descriptors + summary.unsupported_agents + summary.pending_agents
        summary.total_configured = len(summary.all_agents)

        # Reflect execution outcomes back onto the registry descriptors
        for desc in truly_executed:
            if desc.agent_id in self._descriptors:
                self._descriptors[desc.agent_id].status = AgentImplementationStatus.EXECUTED
                self._descriptors[desc.agent_id].reason = desc.reason
        for desc in failed_descriptors:
            if desc.agent_id in self._descriptors:
                self._descriptors[desc.agent_id].status = AgentImplementationStatus.FAILED
                self._descriptors[desc.agent_id].reason = desc.reason
        for desc in summary.unsupported_agents:
            if desc.agent_id in self._descriptors:
                self._descriptors[desc.agent_id].status = AgentImplementationStatus.UNSUPPORTED
                self._descriptors[desc.agent_id].reason = desc.reason

        return summary


_DEFAULT_REGISTRY: Optional[AgentRegistry] = None


def get_default_agent_registry() -> AgentRegistry:
    """Return singleton instance of the explicit AgentRegistry."""
    global _DEFAULT_REGISTRY
    if _DEFAULT_REGISTRY is None:
        _DEFAULT_REGISTRY = AgentRegistry()
    return _DEFAULT_REGISTRY
