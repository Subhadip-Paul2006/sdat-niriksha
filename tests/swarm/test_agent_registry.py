"""Unit and Integration Tests for SDAT Swarm Agent Runtime Registry and Activated Evaluators.

Validates:
1. Explicit runtime tracking of all configured agents (no silent skipping).
2. Distinction between EXECUTED, UNSUPPORTED, and PENDING_IMPLEMENTATION.
3. Real evaluation logic of Database (D-10..D-13), DevOps (D-22..D-25), and Web3 (D-41).
4. Reporting visibility in inventory reports and audit results.
"""

from __future__ import annotations

from pathlib import Path

from sdat.config import SDATConfig
from sdat.models import DecisionStatus, EvidenceFact, EvidenceKind, Priority
from sdat.orchestrator import run_audit_pipeline
from sdat.renderer.renderer import render_inventory
from sdat.swarm.agents.database import (
    BackupRecoverySpecialistAgent,
    DataArchitectAgent,
    MigrationSpecialistAgent,
    QueryPerformanceSpecialistAgent,
)
from sdat.swarm.agents.devops import (
    CICDSpecialistAgent,
    HealthCheckSpecialistAgent,
    IaCSpecialistAgent,
    OrchestrationSpecialistAgent,
)
from sdat.swarm.agents.web3 import Web3SpecialistAgent
from sdat.swarm.registry import (
    AgentDescriptor,
    AgentImplementationStatus,
    AgentRegistrySummary,
    get_default_agent_registry,
)


def test_agent_registry_discovers_configured_agents():
    """Verify registry catalogs configured agents from config/agents without silent omission."""
    registry = get_default_agent_registry()
    descriptors = registry.list_descriptors()

    assert len(descriptors) >= 30, f"Expected at least 30 configured agents, got {len(descriptors)}"

    agent_ids = {d.agent_id for d in descriptors}
    assert "F-01" in agent_ids
    assert "D-01" in agent_ids
    assert "D-10" in agent_ids
    assert "D-22" in agent_ids
    assert "D-41" in agent_ids

    # Verify unimplemented agents are classified as PENDING_IMPLEMENTATION
    pending_agents = [d for d in descriptors if d.status == AgentImplementationStatus.PENDING_IMPLEMENTATION]
    assert len(pending_agents) > 0, "Expected configured agents with pending implementation"
    for pa in pending_agents:
        assert pa.factory is None
        assert "pending implementation" in pa.reason.lower()


def test_agent_registry_resolve_dispatch_plan_backend_project():
    """Verify dispatch plan resolves correct executed, unsupported, and pending agents."""
    registry = get_default_agent_registry()
    cfg = SDATConfig(
        source_path=Path("."),
        project_type="backend",
        scanners=("python",),
        foundation_agents=("F-01",),
        domain_agents=("D-01", "D-10", "D-21", "D-22"),
    )

    context = {
        "target_root": ".",
        "project_type": "backend",
        "evidence_facts": [],
    }

    swarm_agents, summary = registry.resolve_dispatch_plan(cfg, context, correlated_facts=[])

    assert summary.total_configured > 0
    assert summary.executed_count > 0
    assert summary.pending_implementation_count > 0

    executed_ids = {a.agent_id for a in summary.executed_agents}
    assert "F-01" in executed_ids
    assert "D-01" in executed_ids
    assert "D-10" in executed_ids
    assert "D-22" in executed_ids

    # Frontend D-21 should be marked UNSUPPORTED because project is backend with no frontend markers
    unsupported_ids = {a.agent_id for a in summary.unsupported_agents}
    assert "D-21" in unsupported_ids
    assert "D-41" in unsupported_ids

    unsupported_d21 = next(a for a in summary.unsupported_agents if a.agent_id == "D-21")
    assert "workload mismatch" in unsupported_d21.reason.lower() or "no frontend" in unsupported_d21.reason.lower()

    unsupported_d41 = next(a for a in summary.unsupported_agents if a.agent_id == "D-41")
    assert "not selected" in unsupported_d41.reason.lower()


def test_database_agents_real_evaluation_logic(tmp_path: Path):
    """Verify Database agents evaluate real evidence and files instead of placeholder empty stubs."""
    # 1. Test D-10 with ORM evidence and raw SQL risk
    orm_fact = EvidenceFact(
        kind=EvidenceKind.IMPORT,
        subject="sqlalchemy",
        language="python",
        file_path=tmp_path / "models.py",
        line_range=(1, 1),
        snippet="from sqlalchemy import Column, Integer, String",
        library="sqlalchemy",
    )
    raw_sql_fact = EvidenceFact(
        kind=EvidenceKind.CALL,
        subject="cursor.execute",
        language="python",
        file_path=tmp_path / "query.py",
        line_range=(10, 10),
        snippet='cursor.execute(f"SELECT * FROM users WHERE id = {user_id}")',
    )

    ctx_misconfig = {
        "target_root": str(tmp_path),
        "evidence_facts": [orm_fact, raw_sql_fact],
    }
    agent_d10 = DataArchitectAgent()
    res_d10 = agent_d10.run(ctx_misconfig)
    assert res_d10["concepts_evaluated"] == 1
    d = res_d10["decisions"][0]
    assert d["concept_id"] == "data.orm"
    assert d["status"] == DecisionStatus.MISCONFIGURED.value
    assert "raw sql" in d["misconfiguration"].lower()

    # 2. Test D-11 Migrations
    agent_d11 = MigrationSpecialistAgent()
    # When missing
    res_missing = agent_d11.run({"target_root": str(tmp_path)})
    assert res_missing["decisions"][0]["status"] == DecisionStatus.MISSING.value

    # When present
    (tmp_path / "alembic.ini").write_text("script_location = alembic\n", encoding="utf-8")
    res_present = agent_d11.run({"target_root": str(tmp_path)})
    assert res_present["decisions"][0]["status"] == DecisionStatus.IMPLEMENTED.value
    assert res_present["decisions"][0]["confidence"] >= 0.9

    # 3. Test D-12 Indexing
    agent_d12 = QueryPerformanceSpecialistAgent()
    idx_fact = EvidenceFact(
        kind=EvidenceKind.CALL,
        subject="create_index",
        language="python",
        file_path=tmp_path / "schema.py",
        line_range=(5, 5),
        snippet="Index('idx_user_email', User.email, unique=True)",
    )
    res_idx = agent_d12.run({"target_root": str(tmp_path), "evidence_facts": [idx_fact]})
    assert res_idx["decisions"][0]["status"] == DecisionStatus.IMPLEMENTED.value

    # 4. Test D-13 Backup
    agent_d13 = BackupRecoverySpecialistAgent()
    (tmp_path / "backup.sh").write_text("#!/bin/bash\npg_dump mydb > backup.sql\n", encoding="utf-8")
    res_bkp = agent_d13.run({"target_root": str(tmp_path)})
    assert res_bkp["decisions"][0]["status"] == DecisionStatus.IMPLEMENTED.value


def test_devops_agents_real_evaluation_logic(tmp_path: Path):
    """Verify DevOps agents evaluate container hygiene, CI/CD, and probes."""
    # 1. D-22 Orchestration (Dockerfile with latest tag misconfiguration)
    df = tmp_path / "Dockerfile"
    df.write_text("FROM python:latest\nUSER root\nCMD ['python']\n", encoding="utf-8")
    agent_d22 = OrchestrationSpecialistAgent()
    res_d22 = agent_d22.run({"target_root": str(tmp_path)})
    dec_d22 = res_d22["decisions"][0]
    assert dec_d22["status"] == DecisionStatus.MISCONFIGURED.value
    assert "latest" in dec_d22["misconfiguration"].lower()

    # 2. D-23 CI/CD workflow
    wf_dir = tmp_path / ".github" / "workflows"
    wf_dir.mkdir(parents=True, exist_ok=True)
    wf_file = wf_dir / "ci.yml"
    wf_file.write_text("name: CI\non: [push]\njobs:\n  test:\n    runs-on: ubuntu-latest\n    steps:\n      - run: pytest tests -q\n", encoding="utf-8")
    agent_d23 = CICDSpecialistAgent()
    res_d23 = agent_d23.run({"target_root": str(tmp_path)})
    assert res_d23["decisions"][0]["status"] == DecisionStatus.IMPLEMENTED.value

    # 3. D-24 IaC
    (tmp_path / "main.tf").write_text('provider "aws" {}\nresource "aws_s3_bucket" "b" {}\n', encoding="utf-8")
    agent_d24 = IaCSpecialistAgent()
    res_d24 = agent_d24.run({"target_root": str(tmp_path)})
    assert res_d24["decisions"][0]["status"] == DecisionStatus.IMPLEMENTED.value

    # 4. D-25 Health Checks
    health_fact = EvidenceFact(
        kind=EvidenceKind.CALL,
        subject="/healthz",
        language="python",
        file_path=tmp_path / "main.py",
        line_range=(12, 12),
        snippet='@app.get("/healthz")\ndef health(): return {"status": "ok"}',
    )
    agent_d25 = HealthCheckSpecialistAgent()
    res_d25 = agent_d25.run({"target_root": str(tmp_path), "evidence_facts": [health_fact]})
    assert res_d25["decisions"][0]["status"] == DecisionStatus.IMPLEMENTED.value


def test_web3_agent_real_evaluation_logic(tmp_path: Path):
    """Verify Web3 agent evaluates key hygiene, RPC retry resilience, and transaction lifecycle."""
    agent_w3 = Web3SpecialistAgent()

    # Key management: detect exposed raw private key
    exposed_key_fact = EvidenceFact(
        kind=EvidenceKind.CONFIG_KEY,
        subject="private_key",
        language="python",
        file_path=tmp_path / "signer.py",
        line_range=(4, 4),
        snippet='private_key = "0x1234567890abcdef1234567890abcdef1234567890abcdef1234567890abcdef"',
    )
    # RPC retry: single static URL
    rpc_fact = EvidenceFact(
        kind=EvidenceKind.CALL,
        subject="ethclient.Dial",
        language="go",
        file_path=tmp_path / "main.go",
        line_range=(8, 8),
        snippet='client, err := ethclient.Dial("https://mainnet.infura.io/v3/key")',
    )

    res = agent_w3.run({"target_root": str(tmp_path), "evidence_facts": [exposed_key_fact, rpc_fact]})
    decisions = {d["concept_id"]: d for d in res["decisions"]}

    assert "web3.key-management" in decisions
    assert decisions["web3.key-management"]["status"] == DecisionStatus.MISCONFIGURED.value
    assert decisions["web3.key-management"]["priority"] == Priority.CRITICAL.value

    assert "web3.rpc-retry" in decisions
    assert decisions["web3.rpc-retry"]["status"] == DecisionStatus.MISCONFIGURED.value
    assert "single direct rpc" in decisions["web3.rpc-retry"]["misconfiguration"].lower()


def test_render_inventory_includes_swarm_agent_status_table():
    """Verify report rendering includes Swarm Agent Execution & Implementation Status table."""
    summary = AgentRegistrySummary(
        total_configured=45,
        executed_count=8,
        unsupported_count=4,
        pending_implementation_count=33,
        executed_agents=[
            AgentDescriptor(agent_id="F-01", name="Foundation Specialist", category="foundation", status=AgentImplementationStatus.EXECUTED, reason="Active rules evaluation"),
            AgentDescriptor(agent_id="D-10", name="Data Architect", category="data", status=AgentImplementationStatus.EXECUTED, reason="Active ORM audit"),
        ],
        unsupported_agents=[
            AgentDescriptor(agent_id="D-21", name="Frontend Specialist", category="frontend", status=AgentImplementationStatus.UNSUPPORTED, reason="Workload mismatch"),
        ],
        pending_agents=[
            AgentDescriptor(agent_id="D-15", name="Event Streaming Specialist", category="streaming", status=AgentImplementationStatus.PENDING_IMPLEMENTATION, reason="Pending implementation"),
        ],
    )

    rendered = render_inventory(decisions=[], target_root="/test/repo", agent_summary=summary)

    assert "## Swarm Agent Execution & Implementation Status" in rendered
    assert "**Total Configured Agents:** 45" in rendered
    assert "**Executed Agents:** 8" in rendered
    assert "**Unsupported Agents (Workload Ineligible):** 4" in rendered
    assert "**Pending Implementation (Unimplemented):** 33" in rendered
    assert "| **F-01** | Foundation Specialist | `foundation` | `EXECUTED` |" in rendered
    assert "| **D-21** | Frontend Specialist | `frontend` | `UNSUPPORTED` |" in rendered
    assert "| **D-15** | Event Streaming Specialist | `streaming` | `PENDING_IMPLEMENTATION` |" in rendered


def test_run_audit_pipeline_end_to_end_populates_registry_summary(tmp_path: Path):
    """Verify run_audit_pipeline end-to-end resolves AgentRegistry and attaches summary to AuditResult."""
    (tmp_path / "app.py").write_text("import redis\nimport sqlalchemy\n", encoding="utf-8")
    reports_dir = tmp_path / "reports"

    cfg = SDATConfig(
        source_path=tmp_path,
        project_type="backend",
        scanners=("python",),
        foundation_agents=("F-01",),
        domain_agents=("D-01", "D-10", "D-22"),
    )

    audit_res = run_audit_pipeline(
        target_root=tmp_path,
        output_dir=reports_dir,
        project_type="backend",
        config=cfg,
        enable_ai=False,
    )

    assert audit_res.agent_summary is not None
    assert audit_res.agent_summary.executed_count > 0
    assert audit_res.agent_summary.pending_implementation_count > 0

    # Verify inventory report has status table
    inv_content = Path(audit_res.inventory_path).read_text(encoding="utf-8")
    assert "## Swarm Agent Execution & Implementation Status" in inv_content
    assert "Pending Implementation" in inv_content

    # Verify warnings contain notices for pending implementation agents
    has_pending_warning = any("pending_implementation" in w for w in audit_res.warnings)
    assert has_pending_warning, "Expected warning for agents pending implementation"
