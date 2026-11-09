"""Comprehensive verification of SDAT-DEF-04: Agent Configuration Integrity.

Verifies:
1. Complete reconciliation of all 20 Foundation agents (F-01 through F-20).
2. Distinction between AVAILABLE / EXECUTABLE agents and PENDING_IMPLEMENTATION agents.
3. Accurate accounting of Domain agents (D-01, D-10..D-13, D-21..D-25, D-41, M-35, M-36).
4. Prevention of duplicate registrations in the Swarm registry.
5. Accurate telemetry lifecycle: CONFIGURED, AVAILABLE, PENDING_IMPLEMENTATION,
   UNSUPPORTED, DISPATCHED, EXECUTED, and FAILED.
6. Execution failure moves dispatched agents to FAILED, never counting them as EXECUTED.
7. Workload-driven applicability filtering across frontend, backend, and fullstack profiles.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from sdat.classifier.models import ProjectProfile, WorkloadCategory
from sdat.config import load_config
from sdat.swarm.registry import AgentRegistry, AgentStatus


@pytest.fixture
def fresh_registry() -> AgentRegistry:
    """Create a fresh agent registry."""
    return AgentRegistry()


def test_all_twenty_foundation_agents_accounted_for(fresh_registry: AgentRegistry):
    """Verify that all F-01 through F-20 Foundation agents are represented in descriptors."""
    foundation_ids = [f"F-{i:02d}" for i in range(1, 21)]

    for fid in foundation_ids:
        assert fid in fresh_registry.descriptors, f"Foundation agent {fid} missing from registry descriptors"
        desc = fresh_registry.descriptors[fid]
        assert desc.tier in (1, "foundation") or desc.category == "foundation"
        assert desc.agent_id == fid

    # F-99 general fallback agent must also be represented
    assert "F-99" in fresh_registry.descriptors
    assert fresh_registry.descriptors["F-99"].tier in (1, "foundation")


def test_foundation_agent_implementation_status(fresh_registry: AgentRegistry):
    """Verify implemented vs pending implementation statuses for Foundation agents."""
    # F-01 and F-10 have runtime factories -> AVAILABLE
    for fid in ("F-01", "F-10"):
        desc = fresh_registry.descriptors[fid]
        assert desc.is_executable is True
        assert desc.status == AgentStatus.AVAILABLE

    # F-02..F-09 have filesystem scopes in config/agents but no Python factories yet -> PENDING_IMPLEMENTATION
    for i in range(2, 10):
        fid = f"F-{i:02d}"
        desc = fresh_registry.descriptors[fid]
        assert desc.is_executable is False
        assert desc.status == AgentStatus.PENDING_IMPLEMENTATION, (
            f"Agent {fid} without executable factory must be PENDING_IMPLEMENTATION, got {desc.status}"
        )

    # F-11..F-20 have no factories -> PENDING_IMPLEMENTATION (not silently dropped!)
    for i in range(11, 21):
        fid = f"F-{i:02d}"
        desc = fresh_registry.descriptors[fid]
        assert desc.is_executable is False
        assert desc.status == AgentStatus.PENDING_IMPLEMENTATION, (
            f"Agent {fid} without implementation must be PENDING_IMPLEMENTATION, got {desc.status}"
        )

    # F-99 fallback agent has no factory -> PENDING_IMPLEMENTATION
    assert fresh_registry.descriptors["F-99"].status == AgentStatus.PENDING_IMPLEMENTATION


def test_domain_agents_integrity(fresh_registry: AgentRegistry):
    """Verify critical domain agents are registered and executable."""
    executable_domain_ids = [
        "D-01",
        "D-10",
        "D-11",
        "D-12",
        "D-13",
        "D-21",
        "D-22",
        "D-23",
        "D-24",
        "D-25",
        "D-41",
        "M-35",
        "M-36",
    ]

    for did in executable_domain_ids:
        assert did in fresh_registry.descriptors, f"Domain agent {did} missing from descriptors"
        desc = fresh_registry.descriptors[did]
        assert desc.is_executable is True, f"Domain agent {did} should have registered factory"
        assert desc.status == AgentStatus.AVAILABLE

    # Domain agents without factories should be PENDING_IMPLEMENTATION
    for did in ("C-43", "C-44", "O-14", "O-15", "R-17", "R-18", "S-30"):
        if did in fresh_registry.descriptors:
            desc = fresh_registry.descriptors[did]
            assert desc.is_executable is False
            assert desc.status == AgentStatus.PENDING_IMPLEMENTATION


def test_no_duplicate_registrations(fresh_registry: AgentRegistry):
    """Ensure every agent ID is strictly unique in descriptors and factories."""
    all_descriptor_ids = list(fresh_registry.descriptors.keys())
    assert len(all_descriptor_ids) == len(set(all_descriptor_ids)), "Duplicate agent descriptors detected!"

    all_factory_ids = list(fresh_registry._factories.keys())
    assert len(all_factory_ids) == len(set(all_factory_ids)), "Duplicate agent factories detected!"


def test_registry_telemetry_lifecycle_accounting(fresh_registry: AgentRegistry):
    """Verify registry telemetry cleanly differentiates all lifecycle states."""
    summary = fresh_registry.get_status_summary()

    assert "total_configured" in summary
    assert "available" in summary
    assert "pending_implementation" in summary
    assert "dispatched" in summary
    assert "executed" in summary
    assert "unsupported" in summary
    assert "failed" in summary

    assert summary["total_configured"] >= 35
    assert summary["available"] >= 14
    assert summary["pending_implementation"] >= 20
    # Before dispatch/execution, dispatched, executed, failed must be 0
    assert summary["dispatched"] == 0
    assert summary["executed"] == 0
    assert summary["failed"] == 0


def test_finalize_execution_records_success_and_failures(fresh_registry: AgentRegistry):
    """Verify failed executions are marked FAILED and NEVER counted as EXECUTED."""
    config = load_config()
    context = {"target_root": "."}
    swarm_agents, summary = fresh_registry.resolve_dispatch_plan(
        config=config,
        project_context=context,
        correlated_facts=[],
    )

    dispatched_ids = {a.agent_id for a in summary.dispatched_agents}
    # Simulate execution where D-01 fails and all other dispatched agents succeed
    failures = {"D-01": "TimeoutError: Agent D-01 execution timed out after 30 seconds"}
    successful = dispatched_ids - {"D-01"}

    updated_summary = fresh_registry.finalize_execution(
        summary=summary,
        successful_agent_ids=successful,
        failed_agent_errors=failures,
    )

    # Execution telemetry must accurately reflect the failure
    assert updated_summary.failed_count == 1
    assert "D-01" in [d.agent_id for d in updated_summary.failed_agents]
    assert "D-01" not in [d.agent_id for d in updated_summary.executed_agents]
    assert len(updated_summary.executed_agents) == len(successful)

    # Descriptors must also be updated
    assert fresh_registry.descriptors["D-01"].status == AgentStatus.FAILED


def test_finalize_execution_strictly_requires_agent_in_successful_set(fresh_registry: AgentRegistry):
    """Verify dispatched agents not in successful_agent_ids are classified FAILED, never EXECUTED."""
    config = load_config()
    context = {"target_root": "."}
    swarm_agents, summary = fresh_registry.resolve_dispatch_plan(
        config=config,
        project_context=context,
        correlated_facts=[],
    )

    # Only F-01 is reported successful; D-01 and others dropped silently without explicit error entry
    successful = {"F-01"}
    failures = {}

    updated_summary = fresh_registry.finalize_execution(
        summary=summary,
        successful_agent_ids=successful,
        failed_agent_errors=failures,
    )

    executed_ids = [d.agent_id for d in updated_summary.executed_agents]
    assert executed_ids == ["F-01"], f"Expected only ['F-01'] executed, got {executed_ids}"
    assert fresh_registry.descriptors["F-01"].status == AgentStatus.EXECUTED

    # Any dispatched agent not in successful set must NOT be EXECUTED
    for aid in [d.agent_id for d in summary.dispatched_agents if d.agent_id != "F-01"]:
        assert aid not in executed_ids
        assert fresh_registry.descriptors[aid].status == AgentStatus.FAILED


def test_registry_descriptor_statuses_and_summary_reflect_unsupported_agents(fresh_registry: AgentRegistry, tmp_path: Path):
    """Verify registry get_status_summary accurately reports unsupported agents for workload."""
    frontend_profile = ProjectProfile(
        primary_type=WorkloadCategory.FRONTEND.value,
        secondary_types=[],
        confidence=0.92,
        applicable_agents=["F-01", "D-21"],
    )
    config = load_config()
    context = {"target_root": str(tmp_path), "project_profile": frontend_profile}
    swarm_agents, summary = fresh_registry.resolve_dispatch_plan(
        config=config,
        project_context=context,
        correlated_facts=[],
        project_profile=frontend_profile,
    )

    status_summary = fresh_registry.get_status_summary()
    assert status_summary["unsupported"] > 0, "Expected unsupported agents in status summary"
    assert status_summary["dispatched"] > 0
    assert fresh_registry.descriptors["D-01"].status == AgentStatus.UNSUPPORTED

    # Finalize execution
    _ = fresh_registry.finalize_execution(summary, {"F-01", "D-21"}, {})
    post_summary = fresh_registry.get_status_summary()
    assert post_summary["executed"] == 2
    assert post_summary["unsupported"] > 0
    assert post_summary["dispatched"] == 0


def test_dispatch_plan_respects_workload_and_filters_unsupported(fresh_registry: AgentRegistry, tmp_path: Path):
    """Verify frontend profile filters out backend agents as UNSUPPORTED."""
    frontend_profile = ProjectProfile(
        primary_type=WorkloadCategory.FRONTEND.value,
        secondary_types=[],
        confidence=0.92,
        languages=[],
        frameworks=[],
        supporting_evidence=["Found React in package.json"],
        conflicting_evidence=[],
        source="test",
        is_user_overridden=False,
        applicable_agents=["F-01", "D-21", "D-22", "D-23"],
    )

    config = load_config()
    context = {"target_root": str(tmp_path), "project_profile": frontend_profile}
    swarm_agents, summary = fresh_registry.resolve_dispatch_plan(
        config=config,
        project_context=context,
        correlated_facts=[],
        project_profile=frontend_profile,
    )

    dispatched_ids = [getattr(a, "agent_id", None) or getattr(a, "name", "") for a in swarm_agents]
    # F-01 is always-on foundation agent
    assert "F-01" in dispatched_ids

    # D-21 is frontend agent and in applicable_agents -> dispatched
    assert "D-21" in dispatched_ids

    # D-01 is backend-only and NOT in frontend applicable_agents -> must NOT be dispatched
    assert "D-01" not in dispatched_ids

    # D-01 must be tracked as UNSUPPORTED for this workload in summary
    unsupported_ids = [d.agent_id for d in summary.unsupported_agents]
    assert "D-01" in unsupported_ids
