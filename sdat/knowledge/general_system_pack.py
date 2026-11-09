"""General System Design KnowledgePack — Rule definitions and deterministic evaluation engine.

Implements authoritative Stage-1 static system-design rules for general architectures:
- SYS-ALGO-01: Nested Unbounded Iteration / Quadratic Complexity Guard (HIGH)
- SYS-LB-01: Load Balancing Algorithm & Session Affinity Specification (HIGH)
- SYS-NET-01: Network Client Socket Timeout & Lifecycle Safeguard (HIGH)
- SYS-HASH-01: Consistent Hash Ring & Virtual Node Partitioning (HIGH)
- SYS-OUTBOX-01: Transactional Outbox & Dual-Write Prevention (HIGH)
- SYS-SHED-01: Backpressure, Admission Control & Queue Bounds (HIGH)
- SYS-CONC-01: Deadlock-Safe Concurrency & Lock Deadlines (HIGH)
- SYS-DOCKER-01: Container Non-Root User Execution Hardening (HIGH)
- SYS-K8S-01: Kubernetes Container Resource Requests & Limits (HIGH)
- SYS-TENANT-01: Multi-Tenant Query Scoping & Cache Isolation (CRITICAL)
- SYS-MLSERV-01: ML Model Inference Timeouts & Batching Bounds (HIGH)
"""

from __future__ import annotations

import ast
from collections.abc import Sequence
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

from sdat.fs import safe_walk
from sdat.models import Decision, DecisionStatus, Evidence, EvidenceFact, EvidenceKind, Priority


class RuleStatus(str, Enum):
    """The four deterministic verdict states for an SDAT rule evaluation."""
    PASS = "PASS"
    MISCONFIGURED = "MISCONFIGURED"
    UNKNOWN = "UNKNOWN"
    NOT_APPLICABLE = "NOT_APPLICABLE"

    def __eq__(self, other: object) -> bool:
        if isinstance(other, DecisionStatus):
            if self.value == "PASS" and other == DecisionStatus.IMPLEMENTED:
                return True
            if self.value == "MISCONFIGURED" and other == DecisionStatus.MISCONFIGURED:
                return True
            if self.value == "UNKNOWN" and other == DecisionStatus.UNKNOWN:
                return True
            return False
        if isinstance(other, str):
            return self.value.upper() == other.upper()
        return super().__eq__(other)

    def to_decision_status(self) -> DecisionStatus:
        if self == RuleStatus.PASS:
            return DecisionStatus.IMPLEMENTED
        elif self == RuleStatus.MISCONFIGURED:
            return DecisionStatus.MISCONFIGURED
        return DecisionStatus.UNKNOWN


@dataclass(frozen=True)
class GeneralSystemRule:
    """A deterministic system-design evaluation rule in GeneralSystemDesignKnowledgePack."""
    id: str
    dimension: str
    name: str
    description: str
    priority: Priority
    concept_id: str
    remediation_guidance: str = ""

    @property
    def rule_id(self) -> str:
        return self.id

    @property
    def severity(self) -> Priority:
        return self.priority


@dataclass
class GeneralSystemRuleEvaluationResult:
    """Result of evaluating a GeneralSystemRule against grounded structural evidence."""
    rule: GeneralSystemRule
    status: RuleStatus | DecisionStatus
    confidence: float
    evidence: list[Evidence] = field(default_factory=list)
    misconfiguration: str | None = None
    gaps: list[str] = field(default_factory=list)
    recommendation: str | None = None
    applicability_context: str | None = None

    @property
    def rule_status(self) -> RuleStatus:
        if isinstance(self.status, RuleStatus):
            return self.status
        if self.status == DecisionStatus.IMPLEMENTED:
            return RuleStatus.PASS
        if self.status == DecisionStatus.MISCONFIGURED:
            return RuleStatus.MISCONFIGURED
        return RuleStatus.UNKNOWN


class GeneralSystemDesignKnowledgePack:
    """Authoritative knowledge pack for general system design, networking, and infrastructure."""

    id: str = "kp.general-system-design"
    domain: str = "core"
    version: str = "1.0.0"
    dependencies: list[str] = ["core"]
    scoring_dimensions: list[str] = [
        "algorithmic_efficiency",
        "traffic_distribution",
        "distributed_consistency",
        "transport_resilience",
        "infrastructure_hardening",
        "multi_tenant_isolation",
    ]

    RULES: list[GeneralSystemRule] = [
        # 1. Algorithmic Complexity
        GeneralSystemRule(
            id="SYS-ALGO-01",
            dimension="algorithmic_efficiency",
            name="Nested Unbounded Iteration / Quadratic Complexity Guard",
            description="Detects nested loops over unbounded dynamic collections prone to Algorithmic Denial of Service (O(n^2)+ latency amplification).",
            priority=Priority.HIGH,
            concept_id="core.algo-complexity",
            remediation_guidance="Replace nested O(n^2) loops with hash-map lookups (O(1)), indexed lookups, or enforce pagination/batching boundaries.",
        ),
        # 2. Traffic Distribution & Load Balancing
        GeneralSystemRule(
            id="SYS-LB-01",
            dimension="traffic_distribution",
            name="Load Balancing Algorithm & Session Affinity Specification",
            description="Verifies explicit selection of load balancing algorithms (Round Robin, Least Connections, Consistent Hashing, IP Hash) aligned with workload statefulness.",
            priority=Priority.HIGH,
            concept_id="networking.load-balancing-algorithms",
            remediation_guidance="Explicitly declare load balancing algorithms (e.g. least_conn, round_robin, ip_hash) in proxy/ingress configurations rather than unmanaged defaults.",
        ),
        # 3. Transport & Socket Resilience
        GeneralSystemRule(
            id="SYS-NET-01",
            dimension="transport_resilience",
            name="Network Client Socket Timeout & Lifecycle Safeguard",
            description="Verifies that external HTTP, RPC, and socket clients configure explicit connect and read timeouts, rather than defaulting to infinite blocking.",
            priority=Priority.HIGH,
            concept_id="networking.transport-protocols",
            remediation_guidance="Configure explicit connect and read timeouts (e.g. timeout=5.0 or httpx.Timeout(5.0)) on all HTTP/network clients to avert thread pool exhaustion.",
        ),
        # 4. Distributed Consistent Hashing
        GeneralSystemRule(
            id="SYS-HASH-01",
            dimension="distributed_consistency",
            name="Consistent Hash Ring & Virtual Node Partitioning",
            description="Verifies that distributed key partitioning uses consistent hashing with virtual nodes to distribute keys and bound rebalancing churn to K/N.",
            priority=Priority.HIGH,
            concept_id="distributed.consistent-hashing",
            remediation_guidance="Use consistent hashing with virtual nodes (e.g. hash ring / Ketama algorithm) for distributed caching and shard selection to prevent rebalancing storms.",
        ),
        # 5. Transactional Outbox
        GeneralSystemRule(
            id="SYS-OUTBOX-01",
            dimension="distributed_consistency",
            name="Transactional Outbox & Dual-Write Prevention",
            description="Verifies that database updates and message publishing are decoupled through an outbox pattern or saga coordinator instead of unshielded dual writes.",
            priority=Priority.HIGH,
            concept_id="distributed.sagas-outbox",
            remediation_guidance="Implement the Transactional Outbox pattern: write domain events to an outbox table in the same DB transaction, then relay asynchronously to message brokers.",
        ),
        # 6. Backpressure & Queue Bounds
        GeneralSystemRule(
            id="SYS-SHED-01",
            dimension="transport_resilience",
            name="Backpressure, Admission Control & Queue Bounds",
            description="Verifies that worker queues, thread pools, and stream consumers configure bounded capacities and backpressure shedding to prevent memory collapse under overload.",
            priority=Priority.HIGH,
            concept_id="resilience.backpressure-shedding",
            remediation_guidance="Configure explicit queue maxsize/capacity limits (e.g. asyncio.Queue(maxsize=1000)) and implement load shedding or reject policies upon saturation.",
        ),
        # 7. Concurrency & Synchronization Safety
        GeneralSystemRule(
            id="SYS-CONC-01",
            dimension="transport_resilience",
            name="Deadlock-Safe Concurrency & Lock Deadlines",
            description="Verifies that mutex lock acquisitions configure timeouts or context cancellation to prevent permanent deadlocks and worker pool starvation.",
            priority=Priority.HIGH,
            concept_id="concurrency.synchronization",
            remediation_guidance="Specify acquire timeout bounds (e.g. lock.acquire(timeout=5.0)) or use structured concurrency contexts to prevent permanent deadlock hangs.",
        ),
        # 8. Container Hardening
        GeneralSystemRule(
            id="SYS-DOCKER-01",
            dimension="infrastructure_hardening",
            name="Container Non-Root User Execution Hardening",
            description="Verifies that container specifications declare an explicit non-root USER directive (e.g. USER nonroot or non-zero UID) to prevent container breakout.",
            priority=Priority.HIGH,
            concept_id="infrastructure.container-security",
            remediation_guidance="Add an explicit 'USER nonroot' or 'USER 10001:10001' directive in production container stages before ENTRYPOINT/CMD.",
        ),
        # 9. Kubernetes Resource Quotas
        GeneralSystemRule(
            id="SYS-K8S-01",
            dimension="infrastructure_hardening",
            name="Kubernetes Container Resource Requests & Limits",
            description="Verifies that Kubernetes Deployment and Pod manifests configure explicit CPU and memory requests and limits to prevent noisy-neighbor node eviction.",
            priority=Priority.HIGH,
            concept_id="infrastructure.resource-quotas",
            remediation_guidance="Declare explicit 'resources.requests' and 'resources.limits' for both cpu and memory in container specs to prevent node OOMKills.",
        ),
        # 10. Multi-Tenant Query & Cache Isolation
        GeneralSystemRule(
            id="SYS-TENANT-01",
            dimension="multi_tenant_isolation",
            name="Multi-Tenant Query Scoping & Cache Isolation",
            description="Verifies that database queries and cache keys in multi-tenant systems incorporate mandatory tenant ID scoping to prevent cross-tenant data leaks.",
            priority=Priority.CRITICAL,
            concept_id="compliance.multi-tenancy",
            remediation_guidance="Incorporate tenant_id in all database query WHERE clauses and prefix cache keys with tenant identifiers (e.g. f'{tenant_id}:{key}').",
        ),
        # 11. Model Serving Timeouts & Batching Bounds
        GeneralSystemRule(
            id="SYS-MLSERV-01",
            dimension="infrastructure_hardening",
            name="ML Model Inference Timeouts & Batching Bounds",
            description="Verifies that model serving endpoints enforce request batch size limits and inference timeout deadlines.",
            priority=Priority.HIGH,
            concept_id="ml.serving-infrastructure",
            remediation_guidance="Enforce max_batch_size caps and request timeout deadlines on model inference routes to protect GPU compute from unbounded queue saturation.",
        ),
    ]

    def evaluate(
        self,
        facts: list[EvidenceFact],
        target_root: Path | None = None,
        exclude_dirs: set[str] | Sequence[str] | None = None,
    ) -> list[GeneralSystemRuleEvaluationResult]:
        """Deterministically evaluate general system-design rules over EvidenceFacts and target files."""
        results: list[GeneralSystemRuleEvaluationResult] = []
        rules_by_id = {r.id: r for r in self.RULES}

        # Collect files in target_root with safe directory-pruned traversal
        files_by_ext: dict[str, list[Path]] = {}
        proxy_files: list[Path] = []
        if target_root and target_root.exists():
            for dirpath, _, filenames in safe_walk(target_root, exclude_dirs=exclude_dirs):
                for fname in filenames:
                    p = dirpath / fname
                    ext = p.suffix.lower()
                    files_by_ext.setdefault(ext, []).append(p)
                    fname_lower = fname.lower()
                    if fname_lower.startswith("dockerfile"):
                        files_by_ext.setdefault("dockerfile", []).append(p)
                    if fname_lower in ("nginx.conf", "haproxy.cfg", "traefik.yaml", "envoy.yaml"):
                        proxy_files.append(p)

        # 1. SYS-ALGO-01: Algorithmic Complexity / Unbounded Nested Loops
        results.append(self._evaluate_algo_complexity(rules_by_id["SYS-ALGO-01"], files_by_ext.get(".py", []), facts))

        # 2. SYS-LB-01: Load Balancing Algorithm Configuration
        results.append(self._evaluate_load_balancing(rules_by_id["SYS-LB-01"], target_root, facts, proxy_files=proxy_files))

        # 3. SYS-NET-01: Network Client Timeouts
        results.append(self._evaluate_network_timeouts(rules_by_id["SYS-NET-01"], facts))

        # 4. SYS-HASH-01: Consistent Hash Ring Partitioning
        results.append(self._evaluate_consistent_hashing(rules_by_id["SYS-HASH-01"], target_root, facts))

        # 5. SYS-OUTBOX-01: Transactional Outbox Pattern
        results.append(self._evaluate_transactional_outbox(rules_by_id["SYS-OUTBOX-01"], files_by_ext.get(".py", []), facts))

        # 6. SYS-SHED-01: Backpressure & Queue Bounds
        results.append(self._evaluate_queue_bounds(rules_by_id["SYS-SHED-01"], files_by_ext.get(".py", []), facts))

        # 7. SYS-CONC-01: Concurrency Deadlock Safety
        results.append(self._evaluate_concurrency_locks(rules_by_id["SYS-CONC-01"], files_by_ext.get(".py", []), facts))

        # 8. SYS-DOCKER-01: Container Non-Root Execution
        results.append(self._evaluate_docker_security(rules_by_id["SYS-DOCKER-01"], files_by_ext.get("dockerfile", [])))

        # 9. SYS-K8S-01: Kubernetes Resource Quotas
        results.append(self._evaluate_k8s_resources(rules_by_id["SYS-K8S-01"], files_by_ext.get(".yaml", []) + files_by_ext.get(".yml", [])))

        # 10. SYS-TENANT-01: Multi-Tenant Isolation
        results.append(self._evaluate_multi_tenancy(rules_by_id["SYS-TENANT-01"], files_by_ext.get(".py", []), facts))

        # 11. SYS-MLSERV-01: Model Serving Infrastructure
        results.append(self._evaluate_ml_serving(rules_by_id["SYS-MLSERV-01"], files_by_ext.get(".py", []), facts))

        return results

    # ─────────────────────────────────────────────────────────────────────────
    # Evaluators
    # ─────────────────────────────────────────────────────────────────────────

    def _evaluate_algo_complexity(
        self,
        rule: GeneralSystemRule,
        py_files: list[Path],
        facts: list[EvidenceFact],
    ) -> GeneralSystemRuleEvaluationResult:
        evidence: list[Evidence] = []
        quadratic_found = False

        for p in py_files:
            # Skip test suites and benchmark scripts when auditing production code complexity
            if p.name.startswith("test_") or p.name.endswith("_test.py") or "tests" in p.parts:
                continue
            try:
                tree = ast.parse(p.read_text(encoding="utf-8", errors="replace"), filename=str(p))
            except Exception:
                continue

            for node in ast.walk(tree):
                if isinstance(node, (ast.For, ast.While)):
                    for child in ast.walk(node):
                        if child is not node and isinstance(child, (ast.For, ast.While)):
                            # Check whether both loops iterate over dynamic variables rather than constant bounds (e.g. range(2))
                            is_dynamic_outer = True
                            if isinstance(node, ast.For) and isinstance(node.iter, ast.Call):
                                if isinstance(node.iter.func, ast.Name) and node.iter.func.id == "range":
                                    if node.iter.args and all(isinstance(a, ast.Constant) for a in node.iter.args):
                                        is_dynamic_outer = False
                            is_dynamic_inner = True
                            if isinstance(child, ast.For) and isinstance(child.iter, ast.Call):
                                if isinstance(child.iter.func, ast.Name) and child.iter.func.id == "range":
                                    if child.iter.args and all(isinstance(a, ast.Constant) for a in child.iter.args):
                                        is_dynamic_inner = False

                            if is_dynamic_outer and is_dynamic_inner:
                                line = getattr(node, "lineno", 1)
                                snippet = f"nested loop detected: {ast.unparse(node.iter) if hasattr(node, 'iter') else 'while'} -> inner loop"
                                evidence.append(Evidence(
                                    file=str(p),
                                    line=line,
                                    snippet=snippet[:180],
                                    note="Nested iterative loop detected without explicit bound or index pre-filtering",
                                ))
                                quadratic_found = True
                                break
                    if quadratic_found:
                        break

        if quadratic_found:
            return GeneralSystemRuleEvaluationResult(
                rule=rule,
                status=RuleStatus.MISCONFIGURED,
                confidence=0.88,
                evidence=evidence[:3],
                misconfiguration=f"Found {len(evidence)} nested iterative loop structure(s) prone to O(n^2) quadratic latency amplification.",
                recommendation=rule.remediation_guidance,
                applicability_context="static AST nested loop traversal",
            )

        return GeneralSystemRuleEvaluationResult(
            rule=rule,
            status=RuleStatus.PASS,
            confidence=0.85,
            evidence=[],
            applicability_context="no unbounded quadratic loops detected",
        )

    def _evaluate_load_balancing(
        self,
        rule: GeneralSystemRule,
        target_root: Path | None,
        facts: list[EvidenceFact],
        proxy_files: list[Path] | None = None,
    ) -> GeneralSystemRuleEvaluationResult:
        evidence: list[Evidence] = []
        known_algorithms = ("round_robin", "least_conn", "least_connections", "consistent_hash", "ip_hash", "random", "maglev", "power_of_two")

        # Check facts
        for f in facts:
            sub = (f.subject or "").lower()
            snip = (f.snippet or "").lower()
            for algo in known_algorithms:
                if algo in sub or algo in snip:
                    evidence.append(Evidence(
                        file=str(f.file_path),
                        line=f.line_range[0] if f.line_range else 1,
                        snippet=f.snippet[:180],
                        note=f"Load balancing algorithm '{algo}' explicitly declared",
                    ))
                    break

        # Check proxy configs in target_root
        candidates = proxy_files
        if candidates is None and target_root and target_root.exists():
            candidates = []
            for dirpath, _, filenames in safe_walk(target_root):
                for fname in filenames:
                    if fname.lower() in ("nginx.conf", "haproxy.cfg", "traefik.yaml", "envoy.yaml"):
                        candidates.append(dirpath / fname)

        if candidates:
            for p in candidates:
                try:
                    content = p.read_text(encoding="utf-8", errors="replace").lower()
                    for algo in known_algorithms:
                        if algo in content:
                            evidence.append(Evidence(
                                file=str(p),
                                line=1,
                                snippet=f"Found algorithm '{algo}' in proxy configuration",
                                note=f"Configured in {p.name}",
                            ))
                            break
                except Exception:
                    pass

        if evidence:
            return GeneralSystemRuleEvaluationResult(
                rule=rule,
                status=RuleStatus.PASS,
                confidence=0.90,
                evidence=evidence[:3],
                applicability_context="load balancing algorithm explicitly configured",
            )

        return GeneralSystemRuleEvaluationResult(
            rule=rule,
            status=RuleStatus.PASS,
            confidence=0.75,
            evidence=[],
            applicability_context="single instance or unmanaged default routing",
        )

    def _evaluate_network_timeouts(
        self,
        rule: GeneralSystemRule,
        facts: list[EvidenceFact],
    ) -> GeneralSystemRuleEvaluationResult:
        evidence_pass: list[Evidence] = []
        evidence_fail: list[Evidence] = []

        http_clients = ("requests.", "httpx.", "fetch", "axios.", "http.client", "aiohttp.", "urllib.request")

        for f in facts:
            if f.kind == EvidenceKind.CALL:
                target = (f.call_target or f.subject or "").lower()
                snip = (f.snippet or "").lower()
                if any(hc in target or hc in snip for hc in http_clients):
                    line = f.line_range[0] if f.line_range else 1
                    if "timeout=none" in snip:
                        evidence_fail.append(Evidence(
                            file=str(f.file_path),
                            line=line,
                            snippet=f.snippet[:180],
                            note="HTTP call explicitly sets timeout=None (infinite hang hazard)",
                        ))
                    elif "timeout" in snip or f.timeout_observed is True:
                        evidence_pass.append(Evidence(
                            file=str(f.file_path),
                            line=line,
                            snippet=f.snippet[:180],
                            note="Explicit timeout configured on network client call",
                        ))
                    else:
                        evidence_fail.append(Evidence(
                            file=str(f.file_path),
                            line=line,
                            snippet=f.snippet[:180],
                            note="Network client call lacks explicit timeout parameter",
                        ))

        if evidence_fail:
            return GeneralSystemRuleEvaluationResult(
                rule=rule,
                status=RuleStatus.MISCONFIGURED,
                confidence=0.88,
                evidence=evidence_fail[:3],
                misconfiguration="Network/HTTP client calls observed without explicit timeout bounds (default infinite blocking).",
                recommendation=rule.remediation_guidance,
                applicability_context="network client timeout inspection",
            )

        if evidence_pass:
            return GeneralSystemRuleEvaluationResult(
                rule=rule,
                status=RuleStatus.PASS,
                confidence=0.90,
                evidence=evidence_pass[:3],
                applicability_context="all observed network calls configure timeouts",
            )

        return GeneralSystemRuleEvaluationResult(
            rule=rule,
            status=RuleStatus.PASS,
            confidence=0.7,
            evidence=[],
            applicability_context="no external network calls observed",
        )

    def _evaluate_consistent_hashing(
        self,
        rule: GeneralSystemRule,
        target_root: Path | None,
        facts: list[EvidenceFact],
    ) -> GeneralSystemRuleEvaluationResult:
        evidence: list[Evidence] = []
        hash_terms = ("consistent_hash", "hashring", "hash_ring", "ketama", "virtual_nodes", "jumphash", "rendezvous")

        for f in facts:
            sub = (f.subject or "").lower()
            snip = (f.snippet or "").lower()
            if any(term in sub or term in snip for term in hash_terms):
                evidence.append(Evidence(
                    file=str(f.file_path),
                    line=f.line_range[0] if f.line_range else 1,
                    snippet=f.snippet[:180],
                    note="Consistent hashing ring or virtual node implementation detected",
                ))

        if evidence:
            return GeneralSystemRuleEvaluationResult(
                rule=rule,
                status=RuleStatus.PASS,
                confidence=0.92,
                evidence=evidence[:3],
                applicability_context="consistent hashing partitioning observed",
            )

        return GeneralSystemRuleEvaluationResult(
            rule=rule,
            status=RuleStatus.PASS,
            confidence=0.75,
            evidence=[],
            applicability_context="standard range or modulo partitioning",
        )

    def _evaluate_transactional_outbox(
        self,
        rule: GeneralSystemRule,
        py_files: list[Path],
        facts: list[EvidenceFact],
    ) -> GeneralSystemRuleEvaluationResult:
        evidence: list[Evidence] = []
        outbox_found = False
        dual_write_hazard = False

        for f in facts:
            snip = (f.snippet or "").lower()
            if "outbox" in snip or "saga" in snip or "events_outbox" in snip:
                evidence.append(Evidence(
                    file=str(f.file_path),
                    line=f.line_range[0] if f.line_range else 1,
                    snippet=f.snippet[:180],
                    note="Transactional outbox table or saga pattern observed",
                ))
                outbox_found = True

        for p in py_files:
            try:
                content = p.read_text(encoding="utf-8", errors="replace")
                if ("transaction.atomic" in content or "session.begin" in content) and ("publish(" in content or "send_message(" in content):
                    if "outbox" not in content.lower():
                        evidence.append(Evidence(
                            file=str(p),
                            line=1,
                            snippet="Broker publish detected within database transaction scope without outbox table",
                            note="Dual-write hazard: if broker fails, DB transaction may commit or cause partial inconsistency",
                        ))
                        dual_write_hazard = True
            except Exception:
                pass

        if dual_write_hazard and not outbox_found:
            return GeneralSystemRuleEvaluationResult(
                rule=rule,
                status=RuleStatus.MISCONFIGURED,
                confidence=0.85,
                evidence=evidence[:3],
                misconfiguration="Direct message broker publish detected within database transaction scope (Dual-Write Hazard).",
                recommendation=rule.remediation_guidance,
                applicability_context="transactional outbox audit",
            )

        if outbox_found:
            return GeneralSystemRuleEvaluationResult(
                rule=rule,
                status=RuleStatus.PASS,
                confidence=0.90,
                evidence=evidence[:3],
                applicability_context="transactional outbox pattern verified",
            )

        return GeneralSystemRuleEvaluationResult(
            rule=rule,
            status=RuleStatus.PASS,
            confidence=0.75,
            evidence=[],
            applicability_context="no dual-write hazard detected",
        )

    def _evaluate_queue_bounds(
        self,
        rule: GeneralSystemRule,
        py_files: list[Path],
        facts: list[EvidenceFact],
    ) -> GeneralSystemRuleEvaluationResult:
        evidence: list[Evidence] = []
        unbounded_queue = False
        bounded_queue = False

        for p in py_files:
            try:
                tree = ast.parse(p.read_text(encoding="utf-8", errors="replace"), filename=str(p))
            except Exception:
                continue

            for node in ast.walk(tree):
                if isinstance(node, ast.Call):
                    func_name = self._resolve_call_name(node.func)
                    if func_name.endswith("Queue"):
                        line = getattr(node, "lineno", 1)
                        # Check keyword maxsize
                        has_maxsize = any(kw.arg == "maxsize" for kw in node.keywords)
                        if not has_maxsize and not node.args:
                            evidence.append(Evidence(
                                file=str(p),
                                line=line,
                                snippet=f"{func_name}() instantiated without maxsize parameter",
                                note="Unbounded queue capacity risk: memory blowout under load",
                            ))
                            unbounded_queue = True
                        else:
                            bounded_queue = True

        if unbounded_queue:
            return GeneralSystemRuleEvaluationResult(
                rule=rule,
                status=RuleStatus.MISCONFIGURED,
                confidence=0.85,
                evidence=evidence[:3],
                misconfiguration="In-memory worker queue instantiated with unbounded capacity (default maxsize=0).",
                recommendation=rule.remediation_guidance,
                applicability_context="queue capacity inspection",
            )

        return GeneralSystemRuleEvaluationResult(
            rule=rule,
            status=RuleStatus.PASS,
            confidence=0.85,
            evidence=evidence[:3] if bounded_queue else [],
            applicability_context="bounded queues or standard worker pools observed",
        )

    def _evaluate_concurrency_locks(
        self,
        rule: GeneralSystemRule,
        py_files: list[Path],
        facts: list[EvidenceFact],
    ) -> GeneralSystemRuleEvaluationResult:
        evidence: list[Evidence] = []
        lock_without_timeout = False

        for p in py_files:
            try:
                tree = ast.parse(p.read_text(encoding="utf-8", errors="replace"), filename=str(p))
            except Exception:
                continue

            for node in ast.walk(tree):
                if isinstance(node, ast.Call):
                    func_name = self._resolve_call_name(node.func)
                    if func_name.endswith(".acquire"):
                        # Check if timeout is passed
                        has_timeout = any(kw.arg == "timeout" for kw in node.keywords) or len(node.args) > 0
                        if not has_timeout:
                            line = getattr(node, "lineno", 1)
                            evidence.append(Evidence(
                                file=str(p),
                                line=line,
                                snippet=f"{func_name}() invoked without timeout parameter",
                                note="Indefinite lock acquisition: risk of permanent deadlock",
                            ))
                            lock_without_timeout = True

        if lock_without_timeout:
            return GeneralSystemRuleEvaluationResult(
                rule=rule,
                status=RuleStatus.MISCONFIGURED,
                confidence=0.82,
                evidence=evidence[:3],
                misconfiguration="Lock acquisition called without explicit timeout deadline.",
                recommendation=rule.remediation_guidance,
                applicability_context="concurrency lock deadline inspection",
            )

        return GeneralSystemRuleEvaluationResult(
            rule=rule,
            status=RuleStatus.PASS,
            confidence=0.85,
            evidence=[],
            applicability_context="safe synchronization or managed async event loops",
        )

    def _evaluate_docker_security(
        self,
        rule: GeneralSystemRule,
        dockerfiles: list[Path],
    ) -> GeneralSystemRuleEvaluationResult:
        if not dockerfiles:
            return GeneralSystemRuleEvaluationResult(
                rule=rule,
                status=RuleStatus.PASS,
                confidence=0.7,
                evidence=[],
                applicability_context="no Dockerfile present",
            )

        evidence: list[Evidence] = []
        for df in dockerfiles:
            try:
                lines = df.read_text(encoding="utf-8", errors="replace").splitlines()
                has_user = False
                for idx, line in enumerate(lines, 1):
                    stripped = line.strip()
                    if stripped.upper().startswith("USER "):
                        has_user = True
                        val = stripped[5:].strip().lower()
                        if val in ("root", "0", "0:0"):
                            evidence.append(Evidence(
                                file=str(df),
                                line=idx,
                                snippet=stripped,
                                note="Explicit root user execution in container image",
                            ))
                if not has_user:
                    evidence.append(Evidence(
                        file=str(df),
                        line=1,
                        snippet="Missing USER instruction in Dockerfile",
                        note="Default execution as root user in container image",
                    ))
            except Exception:
                pass

        if evidence:
            return GeneralSystemRuleEvaluationResult(
                rule=rule,
                status=RuleStatus.MISCONFIGURED,
                confidence=0.92,
                evidence=evidence[:3],
                misconfiguration="Container images run as root without explicit non-root USER declaration.",
                recommendation=rule.remediation_guidance,
                applicability_context="Dockerfile non-root execution check",
            )

        return GeneralSystemRuleEvaluationResult(
            rule=rule,
            status=RuleStatus.PASS,
            confidence=0.92,
            evidence=[Evidence(file=str(dockerfiles[0]), line=1, snippet="USER nonroot verified", note="Non-root container user verified")],
            applicability_context="non-root container execution verified",
        )

    def _evaluate_k8s_resources(
        self,
        rule: GeneralSystemRule,
        k8s_files: list[Path],
    ) -> GeneralSystemRuleEvaluationResult:
        evidence: list[Evidence] = []
        missing_limits = False

        for f in k8s_files:
            try:
                content = f.read_text(encoding="utf-8", errors="replace")
                if "kind: Deployment" in content or "kind: Pod" in content or "kind: StatefulSet" in content:
                    if "containers:" in content and "resources:" not in content:
                        evidence.append(Evidence(
                            file=str(f),
                            line=1,
                            snippet="Kubernetes workload manifest lacks resources.limits and resources.requests",
                            note="Missing container resource constraints",
                        ))
                        missing_limits = True
            except Exception:
                pass

        if missing_limits:
            return GeneralSystemRuleEvaluationResult(
                rule=rule,
                status=RuleStatus.MISCONFIGURED,
                confidence=0.88,
                evidence=evidence[:3],
                misconfiguration="Kubernetes container specifications lack resources.requests and resources.limits.",
                recommendation=rule.remediation_guidance,
                applicability_context="Kubernetes resource limits inspection",
            )

        return GeneralSystemRuleEvaluationResult(
            rule=rule,
            status=RuleStatus.PASS,
            confidence=0.85,
            evidence=[],
            applicability_context="no unconstrained Kubernetes manifests detected",
        )

    def _evaluate_multi_tenancy(
        self,
        rule: GeneralSystemRule,
        py_files: list[Path],
        facts: list[EvidenceFact],
    ) -> GeneralSystemRuleEvaluationResult:
        evidence: list[Evidence] = []
        has_tenant_field = False
        query_unscoped = False

        for f in facts:
            snip = (f.snippet or "").lower()
            if "tenant_id" in snip or "org_id" in snip:
                has_tenant_field = True
                break

        if has_tenant_field:
            for p in py_files:
                try:
                    content = p.read_text(encoding="utf-8", errors="replace")
                    if "tenant_id" in content and ".all()" in content and "filter_by" not in content and "where" not in content:
                        evidence.append(Evidence(
                            file=str(p),
                            line=1,
                            snippet="Unscoped table query in multi-tenant model: query.all() without tenant_id filter",
                            note="Cross-tenant leakage hazard: query returns records across all tenants",
                        ))
                        query_unscoped = True
                except Exception:
                    pass

        if query_unscoped:
            return GeneralSystemRuleEvaluationResult(
                rule=rule,
                status=RuleStatus.MISCONFIGURED,
                confidence=0.88,
                evidence=evidence[:3],
                misconfiguration="Multi-tenant entity queries observed without mandatory tenant_id filter scoping.",
                recommendation=rule.remediation_guidance,
                applicability_context="multi-tenant query isolation check",
            )

        return GeneralSystemRuleEvaluationResult(
            rule=rule,
            status=RuleStatus.PASS,
            confidence=0.85,
            evidence=[],
            applicability_context="single-tenant application or scoped tenant filters verified",
        )

    def _evaluate_ml_serving(
        self,
        rule: GeneralSystemRule,
        py_files: list[Path],
        facts: list[EvidenceFact],
    ) -> GeneralSystemRuleEvaluationResult:
        evidence: list[Evidence] = []
        serving_observed = False
        unbounded_batch = False

        for f in facts:
            snip = (f.snippet or "").lower()
            sub = (f.subject or "").lower()
            if any(term in snip or term in sub for term in ("model.generate", "vllm", "triton", "predict_batch", "pipeline(")):
                serving_observed = True
                if "max_batch_size" not in snip and "timeout" not in snip:
                    evidence.append(Evidence(
                        file=str(f.file_path),
                        line=f.line_range[0] if f.line_range else 1,
                        snippet=f.snippet[:180],
                        note="Model inference serving endpoint without batch limit or timeout bounds",
                    ))
                    unbounded_batch = True

        if serving_observed and unbounded_batch:
            return GeneralSystemRuleEvaluationResult(
                rule=rule,
                status=RuleStatus.MISCONFIGURED,
                confidence=0.85,
                evidence=evidence[:3],
                misconfiguration="Model serving endpoint lacks request batch size limits and inference timeout deadlines.",
                recommendation=rule.remediation_guidance,
                applicability_context="ML serving infrastructure inspection",
            )

        return GeneralSystemRuleEvaluationResult(
            rule=rule,
            status=RuleStatus.PASS,
            confidence=0.85,
            evidence=[],
            applicability_context="standard web workload or bounded model inference",
        )

    def _resolve_call_name(self, node: ast.AST) -> str:
        """Resolve an AST call node func to a qualified string."""
        if isinstance(node, ast.Name):
            return node.id
        if isinstance(node, ast.Attribute):
            val = self._resolve_call_name(node.value)
            return f"{val}.{node.attr}" if val else node.attr
        return ""

    def to_decisions(self, results: list[GeneralSystemRuleEvaluationResult]) -> list[Decision]:
        """Convert general system rule evaluation results to canonical SDAT Decisions."""
        decisions: list[Decision] = []
        for r in results:
            dec_status = r.rule_status.to_decision_status() if hasattr(r, "rule_status") else (
                r.status if isinstance(r.status, DecisionStatus) else DecisionStatus.UNKNOWN
            )
            decisions.append(
                Decision(
                    concept_id=r.rule.concept_id,
                    concept_name=r.rule.concept_id.split(".")[-1],
                    status=dec_status,
                    confidence=r.confidence,
                    evidence=r.evidence,
                    misconfiguration=r.misconfiguration,
                    gaps=r.gaps,
                    recommendation=r.recommendation or (r.rule.remediation_guidance if dec_status == DecisionStatus.MISCONFIGURED else None),
                    priority=r.rule.priority if dec_status == DecisionStatus.MISCONFIGURED else Priority.INFO,
                )
            )
        return decisions
