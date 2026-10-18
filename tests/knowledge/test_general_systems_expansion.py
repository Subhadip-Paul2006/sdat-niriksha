"""Unit and Integration Tests for SDAT General System Design Knowledge Expansion.

Tests verify:
1. Canonical KnowledgeRegistry integrity and validation with general system pack.
2. Correct deterministic evaluation of the 11 GeneralSystemDesignKnowledgePack rules:
   - SYS-ALGO-01: Algorithmic Complexity / Unbounded Nested Loops
   - SYS-LB-01: Load Balancing Algorithm & Session Affinity Specification
   - SYS-NET-01: Network Client Socket Timeout & Lifecycle Safeguard
   - SYS-HASH-01: Consistent Hash Ring & Virtual Node Partitioning
   - SYS-OUTBOX-01: Transactional Outbox & Dual-Write Prevention
   - SYS-SHED-01: Backpressure, Admission Control & Queue Bounds
   - SYS-CONC-01: Deadlock-Safe Concurrency & Lock Deadlines
   - SYS-DOCKER-01: Container Non-Root User Execution Hardening
   - SYS-K8S-01: Kubernetes Container Resource Requests & Limits
   - SYS-TENANT-01: Multi-Tenant Query Scoping & Cache Isolation
   - SYS-MLSERV-01: ML Model Inference Timeouts & Batching Bounds
3. KnowledgePackAgent conforming strictly to AGENTS.md contract.
4. End-to-end integration through run_audit_pipeline.
"""

from __future__ import annotations

from pathlib import Path

from sdat.knowledge import build_canonical_registry
from sdat.knowledge.general_system_pack import (
    GeneralSystemDesignKnowledgePack,
    RuleStatus,
)
from sdat.models import EvidenceFact, EvidenceKind
from sdat.orchestrator import run_audit_pipeline
from sdat.swarm.agents.knowledge_pack import KnowledgePackAgent

# =============================================================================
# 1. Registry Integrity & Validation Tests
# =============================================================================


def test_canonical_registry_integrity_with_general_systems():
    """KnowledgeRegistry loads GeneralSystemDesignKnowledgePack with zero invariant violations."""
    registry = build_canonical_registry()
    warnings = registry.validate_integrity()

    # Integrity validation must be completely clean (no fatal errors, no broken references)
    assert warnings == []

    # Verify KnowledgePack registration
    kp = registry.get_knowledge_pack("kp.general-system-design")
    assert kp is not None
    assert kp.id == "kp.general-system-design"
    assert kp.domain == "core"
    assert len(kp.concepts) == 16
    assert len(kp.capabilities) >= 5
    assert len(kp.scoring_dimensions) == 6

    # Verify concepts
    for concept_id in [
        "core.algo-complexity",
        "networking.load-balancing-algorithms",
        "core.cap-pacelc",
        "networking.transport-protocols",
        "networking.dns-resilience",
        "distributed.consistent-hashing",
        "distributed.sagas-outbox",
        "resilience.backpressure-shedding",
        "concurrency.synchronization",
        "infrastructure.container-security",
        "infrastructure.resource-quotas",
        "compliance.multi-tenancy",
        "core.cost-optimization",
        "protocol.evolution",
        "ml.serving-infrastructure",
        "networking.service-routing",
    ]:
        concept = registry.get_concept(concept_id)
        assert concept is not None, f"Concept {concept_id} not registered"
        assert concept.concept_id == concept_id

    # Verify rules registration
    for rule in GeneralSystemDesignKnowledgePack.RULES:
        reg_rule = registry.get_rule(rule.id)
        assert reg_rule is not None, f"Rule {rule.id} not registered"
        assert reg_rule.concept_id == rule.concept_id
        assert reg_rule.severity == rule.priority


# =============================================================================
# 2. SYS-ALGO-01: Algorithmic Complexity Tests
# =============================================================================


def test_sys_algo_01_nested_loops_detected(tmp_path: Path):
    """Dynamic nested loop triggers SYS-ALGO-01 misconfiguration."""
    py_code = """
def process_matrix(users, transactions):
    for u in users:
        for t in transactions:
            if t.user_id == u.id:
                u.balance += t.amount
"""
    app_file = tmp_path / "app.py"
    app_file.write_text(py_code, encoding="utf-8")

    kp = GeneralSystemDesignKnowledgePack()
    results = kp.evaluate([], target_root=tmp_path)
    algo_res = next(r for r in results if r.rule.id == "SYS-ALGO-01")

    assert algo_res.rule_status == RuleStatus.MISCONFIGURED
    assert "nested iterative loop" in algo_res.misconfiguration.lower()
    assert len(algo_res.evidence) > 0
    assert algo_res.evidence[0].file == str(app_file)


def test_sys_algo_01_constant_loops_safe(tmp_path: Path):
    """Constant loops (e.g. range(2)) are not flagged as quadratic complexity risk."""
    py_code = """
def init_grid():
    matrix = []
    for i in range(2):
        for j in range(2):
            matrix.append((i, j))
    return matrix
"""
    app_file = tmp_path / "grid.py"
    app_file.write_text(py_code, encoding="utf-8")

    kp = GeneralSystemDesignKnowledgePack()
    results = kp.evaluate([], target_root=tmp_path)
    algo_res = next(r for r in results if r.rule.id == "SYS-ALGO-01")

    assert algo_res.rule_status == RuleStatus.PASS


# =============================================================================
# 3. SYS-LB-01: Load Balancing Algorithm Tests
# =============================================================================


def test_sys_lb_01_explicit_algorithm(tmp_path: Path):
    """Explicit load balancing algorithm in proxy config triggers PASS."""
    conf = """
upstream backend_nodes {
    least_conn;
    server 10.0.0.1:8080;
    server 10.0.0.2:8080;
}
"""
    nginx_conf = tmp_path / "nginx.conf"
    nginx_conf.write_text(conf, encoding="utf-8")

    kp = GeneralSystemDesignKnowledgePack()
    results = kp.evaluate([], target_root=tmp_path)
    lb_res = next(r for r in results if r.rule.id == "SYS-LB-01")

    assert lb_res.rule_status == RuleStatus.PASS
    assert len(lb_res.evidence) > 0
    assert "least_conn" in lb_res.evidence[0].snippet.lower() or "least_conn" in lb_res.evidence[0].note.lower()


# =============================================================================
# 4. SYS-NET-01: Client Timeouts Tests
# =============================================================================


def test_sys_net_01_missing_timeout():
    """HTTP client call with explicit timeout=None or lacking timeout triggers MISCONFIGURED."""
    fact = EvidenceFact(
        kind=EvidenceKind.CALL,
        language="python",
        subject="requests.get",
        file_path=Path("client.py"),
        line_range=(10, 10),
        snippet="requests.get('https://api.external.com/data', timeout=None)",
        extraction_confidence=0.95,
        call_target="requests.get",
    )
    kp = GeneralSystemDesignKnowledgePack()
    results = kp.evaluate([fact])
    net_res = next(r for r in results if r.rule.id == "SYS-NET-01")

    assert net_res.rule_status == RuleStatus.MISCONFIGURED
    assert "timeout" in net_res.misconfiguration.lower()
    assert len(net_res.evidence) == 1


def test_sys_net_01_valid_timeout():
    """HTTP client call with explicit timeout passes."""
    fact = EvidenceFact(
        kind=EvidenceKind.CALL,
        language="python",
        subject="httpx.get",
        file_path=Path("client.py"),
        line_range=(15, 15),
        snippet="httpx.get('https://api.external.com/data', timeout=5.0)",
        extraction_confidence=0.95,
        call_target="httpx.get",
    )
    kp = GeneralSystemDesignKnowledgePack()
    results = kp.evaluate([fact])
    net_res = next(r for r in results if r.rule.id == "SYS-NET-01")

    assert net_res.rule_status == RuleStatus.PASS
    assert len(net_res.evidence) == 1


# =============================================================================
# 5. SYS-HASH-01: Consistent Hashing Tests
# =============================================================================


def test_sys_hash_01_consistent_hash_presence():
    """Consistent hashing ring or virtual nodes detected in facts."""
    fact = EvidenceFact(
        kind=EvidenceKind.CALL,
        language="python",
        subject="HashRing.get_node",
        file_path=Path("partition.py"),
        line_range=(25, 25),
        snippet="ring = HashRing(nodes=['s1', 's2'], vnodes=100)",
        extraction_confidence=0.95,
    )
    kp = GeneralSystemDesignKnowledgePack()
    results = kp.evaluate([fact])
    hash_res = next(r for r in results if r.rule.id == "SYS-HASH-01")

    assert hash_res.rule_status == RuleStatus.PASS
    assert len(hash_res.evidence) > 0


# =============================================================================
# 6. SYS-OUTBOX-01: Transactional Outbox Tests
# =============================================================================


def test_sys_outbox_01_dual_write_hazard(tmp_path: Path):
    """Publishing to message broker inside DB transaction without outbox triggers MISCONFIGURED."""
    code = """
from db import session
from broker import kafka_producer

def create_order(order_data):
    with session.begin():
        db.save(order_data)
        kafka_producer.publish("order_events", order_data)
"""
    order_file = tmp_path / "order.py"
    order_file.write_text(code, encoding="utf-8")

    kp = GeneralSystemDesignKnowledgePack()
    results = kp.evaluate([], target_root=tmp_path)
    outbox_res = next(r for r in results if r.rule.id == "SYS-OUTBOX-01")

    assert outbox_res.rule_status == RuleStatus.MISCONFIGURED
    assert "dual-write" in outbox_res.misconfiguration.lower()


# =============================================================================
# 7. SYS-SHED-01: Queue Capacity Bounds Tests
# =============================================================================


def test_sys_shed_01_unbounded_queue(tmp_path: Path):
    """Instantiating an in-memory queue without maxsize triggers MISCONFIGURED."""
    code = """
import asyncio

class WorkerPool:
    def __init__(self):
        self.queue = asyncio.Queue()
"""
    pool_file = tmp_path / "pool.py"
    pool_file.write_text(code, encoding="utf-8")

    kp = GeneralSystemDesignKnowledgePack()
    results = kp.evaluate([], target_root=tmp_path)
    queue_res = next(r for r in results if r.rule.id == "SYS-SHED-01")

    assert queue_res.rule_status == RuleStatus.MISCONFIGURED
    assert "unbounded" in queue_res.misconfiguration.lower()


def test_sys_shed_01_bounded_queue(tmp_path: Path):
    """Instantiating a queue with explicit maxsize passes."""
    code = """
import asyncio

class WorkerPool:
    def __init__(self):
        self.queue = asyncio.Queue(maxsize=1000)
"""
    pool_file = tmp_path / "pool.py"
    pool_file.write_text(code, encoding="utf-8")

    kp = GeneralSystemDesignKnowledgePack()
    results = kp.evaluate([], target_root=tmp_path)
    queue_res = next(r for r in results if r.rule.id == "SYS-SHED-01")

    assert queue_res.rule_status == RuleStatus.PASS


# =============================================================================
# 8. SYS-CONC-01: Concurrency Lock Deadlines Tests
# =============================================================================


def test_sys_conc_01_untimed_lock_acquisition(tmp_path: Path):
    """Calling lock.acquire() without timeout parameter triggers MISCONFIGURED."""
    code = """
import threading

lock = threading.Lock()

def update_resource():
    lock.acquire()
    try:
        pass
    finally:
        lock.release()
"""
    conc_file = tmp_path / "sync.py"
    conc_file.write_text(code, encoding="utf-8")

    kp = GeneralSystemDesignKnowledgePack()
    results = kp.evaluate([], target_root=tmp_path)
    conc_res = next(r for r in results if r.rule.id == "SYS-CONC-01")

    assert conc_res.rule_status == RuleStatus.MISCONFIGURED
    assert "timeout" in conc_res.misconfiguration.lower()


# =============================================================================
# 9. SYS-DOCKER-01: Container Non-Root Security Tests
# =============================================================================


def test_sys_docker_01_missing_user(tmp_path: Path):
    """Dockerfile without explicit USER directive triggers MISCONFIGURED."""
    dockerfile_content = """FROM python:3.11-slim
WORKDIR /app
COPY . .
CMD ["python", "main.py"]
"""
    df = tmp_path / "Dockerfile"
    df.write_text(dockerfile_content, encoding="utf-8")

    kp = GeneralSystemDesignKnowledgePack()
    results = kp.evaluate([], target_root=tmp_path)
    docker_res = next(r for r in results if r.rule.id == "SYS-DOCKER-01")

    assert docker_res.rule_status == RuleStatus.MISCONFIGURED
    assert "root" in docker_res.misconfiguration.lower()


def test_sys_docker_01_nonroot_user(tmp_path: Path):
    """Dockerfile with explicit non-root USER passes."""
    dockerfile_content = """FROM python:3.11-slim
WORKDIR /app
COPY . .
USER 10001:10001
CMD ["python", "main.py"]
"""
    df = tmp_path / "Dockerfile"
    df.write_text(dockerfile_content, encoding="utf-8")

    kp = GeneralSystemDesignKnowledgePack()
    results = kp.evaluate([], target_root=tmp_path)
    docker_res = next(r for r in results if r.rule.id == "SYS-DOCKER-01")

    assert docker_res.rule_status == RuleStatus.PASS


# =============================================================================
# 10. SYS-K8S-01: Kubernetes Resource Quotas Tests
# =============================================================================


def test_sys_k8s_01_missing_resource_limits(tmp_path: Path):
    """Kubernetes Deployment manifest without resources triggers MISCONFIGURED."""
    k8s_yaml = """apiVersion: apps/v1
kind: Deployment
metadata:
  name: api-server
spec:
  template:
    spec:
      containers:
      - name: api
        image: api:v1.0.0
"""
    manifest = tmp_path / "deployment.yaml"
    manifest.write_text(k8s_yaml, encoding="utf-8")

    kp = GeneralSystemDesignKnowledgePack()
    results = kp.evaluate([], target_root=tmp_path)
    k8s_res = next(r for r in results if r.rule.id == "SYS-K8S-01")

    assert k8s_res.rule_status == RuleStatus.MISCONFIGURED
    assert "resources.requests" in k8s_res.misconfiguration.lower()


# =============================================================================
# 11. SYS-TENANT-01: Multi-Tenancy Tests
# =============================================================================


def test_sys_tenant_01_unscoped_query(tmp_path: Path):
    """Multi-tenant entity with query.all() without tenant_id filter triggers MISCONFIGURED."""
    fact = EvidenceFact(
        kind=EvidenceKind.SCHEMA_DEF,
        language="python",
        subject="tenant_id",
        file_path=Path("models.py"),
        line_range=(5, 5),
        snippet="tenant_id = Column(String, index=True)",
    )
    code = """
def get_all_records(db):
    tenant_id = "tenant-123"
    return db.query(CustomerRecord).all()
"""
    service = tmp_path / "service.py"
    service.write_text(code, encoding="utf-8")

    kp = GeneralSystemDesignKnowledgePack()
    results = kp.evaluate([fact], target_root=tmp_path)
    tenant_res = next(r for r in results if r.rule.id == "SYS-TENANT-01")

    assert tenant_res.rule_status == RuleStatus.MISCONFIGURED
    assert "tenant_id" in tenant_res.misconfiguration.lower()


# =============================================================================
# 12. SYS-MLSERV-01: ML Serving Bounds Tests
# =============================================================================


def test_sys_mlserv_01_unbounded_serving():
    """Model serving generate call without batch limit or timeout triggers MISCONFIGURED."""
    fact = EvidenceFact(
        kind=EvidenceKind.CALL,
        language="python",
        subject="model.generate",
        file_path=Path("inference.py"),
        line_range=(20, 20),
        snippet="outputs = model.generate(input_ids, do_sample=True)",
    )
    kp = GeneralSystemDesignKnowledgePack()
    results = kp.evaluate([fact])
    ml_res = next(r for r in results if r.rule.id == "SYS-MLSERV-01")

    assert ml_res.rule_status == RuleStatus.MISCONFIGURED
    assert "batch" in ml_res.misconfiguration.lower()


# =============================================================================
# 13. KnowledgePackAgent & Swarm Contract Tests
# =============================================================================


def test_knowledge_pack_agent_contract(tmp_path: Path):
    """KnowledgePackAgent satisfies the AGENTS.md swarm contract."""
    kp = GeneralSystemDesignKnowledgePack()
    agent = KnowledgePackAgent(
        agent_id="F-10",
        agent_name="general_system_design_agent",
        knowledge_pack=kp,
    )

    project_context = {
        "target_root": str(tmp_path),
        "run_id": "test_run_123",
        "evidence_facts": [],
    }

    result = agent.run(project_context)

    assert result["agent_id"] == "F-10"
    assert result["agent_name"] == "general_system_design_agent"
    assert result["run_id"] == "test_run_123"
    assert result["concepts_evaluated"] == 11
    assert len(result["decisions"]) == 11

    # Verify decision structure
    first_dec = result["decisions"][0]
    assert "concept_id" in first_dec
    assert "status" in first_dec
    assert "confidence" in first_dec
    assert "evidence" in first_dec
    assert "priority" in first_dec


# =============================================================================
# 14. End-to-End Audit Pipeline Integration Test
# =============================================================================


def test_e2e_pipeline_with_general_systems(tmp_path: Path):
    """General system design agent runs in the real SDAT audit pipeline."""
    # Create a small sample project with a Dockerfile and a Python client
    project_dir = tmp_path / "project"
    project_dir.mkdir()

    (project_dir / "Dockerfile").write_text("FROM python:3.11-slim\nUSER appuser\nCMD [\"python\", \"app.py\"]\n", encoding="utf-8")
    (project_dir / "app.py").write_text("import httpx\nr = httpx.get('https://example.com', timeout=3.0)\n", encoding="utf-8")

    out_dir = tmp_path / "out"

    result = run_audit_pipeline(
        target_root=project_dir,
        output_dir=out_dir,
        project_type="backend",
        max_workers=2,
        enable_cache=False,
    )

    assert result.total_decisions > 0

    # Look for decisions evaluated by the general system design pack
    general_concept_ids = {
        "core.algo-complexity",
        "networking.load-balancing-algorithms",
        "networking.transport-protocols",
        "distributed.consistent-hashing",
        "distributed.sagas-outbox",
        "resilience.backpressure-shedding",
        "concurrency.synchronization",
        "infrastructure.container-security",
        "infrastructure.resource-quotas",
        "compliance.multi-tenancy",
        "ml.serving-infrastructure",
    }
    found_ids = {d.concept_id for d in result.decisions}
    assert general_concept_ids.issubset(found_ids)
