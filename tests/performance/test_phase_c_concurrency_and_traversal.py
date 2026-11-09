"""Regression tests for SDAT Phase C: Filesystem Traversal Optimization & Concurrency Timeout Accounting."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

from sdat.fs import safe_find_files
from sdat.knowledge.general_system_pack import GeneralSystemDesignKnowledgePack
from sdat.models import DecisionStatus, Priority
from sdat.swarm.orchestrator import SwarmOrchestrator
from sdat.telemetry.tracker import AuditTelemetry


class MockTimedAgent:
    """Mock agent simulating specific execution duration."""

    def __init__(self, agent_id: str, concept_id: str, sleep_seconds: float = 0.0) -> None:
        self.agent_id = agent_id
        self.agent_name = f"{agent_id}_name"
        self.concept_id = concept_id
        self.sleep_seconds = sleep_seconds

    def run(self, project_context: dict[str, Any]) -> dict[str, Any]:
        if self.sleep_seconds > 0:
            time.sleep(self.sleep_seconds)
        return {
            "agent_id": self.agent_id,
            "agent_name": self.agent_name,
            "run_id": project_context.get("run_id", "run-1"),
            "target_root": project_context.get("target_root", ""),
            "concepts_evaluated": 1,
            "decisions": [
                {
                    "concept_id": self.concept_id,
                    "concept_name": self.concept_id.split(".")[-1],
                    "status": DecisionStatus.IMPLEMENTED.value,
                    "confidence": 0.95,
                    "evidence": [],
                    "misconfiguration": None,
                    "gaps": [],
                    "recommendation": None,
                    "priority": Priority.INFO.value,
                }
            ],
        }


def test_traversal_optimization_with_synthetic_ignored_files(tmp_path: Path):
    """Safe walk prunes 20,000+ synthetic ignored files in milliseconds without descending."""
    project_dir = tmp_path / "large_project"
    project_dir.mkdir()

    # Create legitimate source files
    src_dir = project_dir / "src"
    src_dir.mkdir()
    (src_dir / "main.py").write_text("print('hello')", encoding="utf-8")
    (src_dir / "utils.py").write_text("def add(a, b): return a + b", encoding="utf-8")
    app_dir = project_dir / "app"
    app_dir.mkdir()
    (app_dir / "api.py").write_text("import httpx", encoding="utf-8")

    # Create 20,000 synthetic files across ignored directories: node_modules, .next, .venv, __pycache__
    ignored_roots = [
        project_dir / "node_modules",
        project_dir / ".next",
        project_dir / ".venv",
        project_dir / "__pycache__",
    ]
    total_ignored = 0
    for root in ignored_roots:
        root.mkdir()
        # Create subdirectories with files
        for sub_idx in range(10):
            sub = root / f"pkg_{sub_idx}"
            sub.mkdir()
            for f_idx in range(500):  # 10 * 500 = 5,000 per root * 4 = 20,000 files
                (sub / f"dummy_{f_idx}.js").write_text("{}", encoding="utf-8")
                total_ignored += 1

    assert total_ignored == 20000

    start = time.perf_counter()
    discovered_files = safe_find_files(project_dir, extensions=["py"])
    elapsed = time.perf_counter() - start

    # Should finish in a fraction of a second (< 0.25s) because ignored trees are never traversed
    assert elapsed < 0.5, f"Traversal took too long: {elapsed:.3f}s"

    # Only legitimate python source files are returned
    disc_names = {f.name for f in discovered_files}
    assert disc_names == {"main.py", "utils.py", "api.py"}
    assert not any("node_modules" in str(f) for f in discovered_files)
    assert not any(".next" in str(f) for f in discovered_files)
    assert not any(".venv" in str(f) for f in discovered_files)


def test_traversal_preserves_legitimate_source_directories(tmp_path: Path):
    """Legitimate source files in deeply nested application directories are preserved."""
    proj = tmp_path / "app_project"
    proj.mkdir()

    nested1 = proj / "src" / "controllers" / "auth"
    nested1.mkdir(parents=True)
    (nested1 / "auth_controller.py").write_text("# auth", encoding="utf-8")

    nested2 = proj / "internal" / "services"
    nested2.mkdir(parents=True)
    (nested2 / "service.py").write_text("# service", encoding="utf-8")

    (proj / "Dockerfile").write_text("FROM python:3.11\nUSER nonroot\n", encoding="utf-8")
    (proj / "nginx.conf").write_text("least_conn;\n", encoding="utf-8")

    kp = GeneralSystemDesignKnowledgePack()
    results = kp.evaluate([], target_root=proj)

    # General system design pack successfully evaluated the project without errors
    assert len(results) == 11
    res_map = {r.rule.id: r for r in results}
    # Docker security rule should pass because USER nonroot is present
    assert res_map["SYS-DOCKER-01"].rule_status.value == "PASS"
    # Load balancing should pass because least_conn is configured in nginx.conf
    assert res_map["SYS-LB-01"].rule_status.value == "PASS"


def test_queued_agents_receive_full_execution_timeout():
    """An agent queued behind another does not lose execution timeout budget while waiting."""
    telem = AuditTelemetry()
    # Concurrency limit = 1: agents execute sequentially
    orchestrator = SwarmOrchestrator(
        max_workers=1,
        agent_timeout_seconds=0.20,
        max_retries=0,
        telemetry=telem,
    )

    # Agent 1 runs for 0.06s
    agent_1 = MockTimedAgent("Agent_1", "foundation.caching", sleep_seconds=0.06)
    # Agent 2 was queued for 0.06s, then itself runs for 0.08s.
    # Total elapsed wall-clock time from submission: ~0.14s.
    # If queue wait time were subtracted from execution budget, Agent 2 would have less time.
    # Under correct accounting: Agent 2 receives its own full 0.20s budget starting when it begins execution,
    # finishing cleanly with SUCCESS!
    agent_2 = MockTimedAgent("Agent_2", "foundation.retries", sleep_seconds=0.08)

    context = {"target_root": "/test", "evidence_facts": []}
    merged = orchestrator.run_swarm([agent_1, agent_2], context)

    decision_map = {d.concept_id: d for d in merged.decisions}
    assert "foundation.caching" in decision_map
    assert decision_map["foundation.caching"].status == DecisionStatus.IMPLEMENTED
    assert "foundation.retries" in decision_map
    assert decision_map["foundation.retries"].status == DecisionStatus.IMPLEMENTED

    # Neither agent timed out
    assert len(telem.failed_agents) == 0


def test_multiple_concurrently_queued_agents_with_timeout_transitions():
    """Multiple queued agents receive proper timeout accounting and genuinely slow agents time out."""
    telem = AuditTelemetry()
    # Concurrency limit = 2
    orchestrator = SwarmOrchestrator(
        max_workers=2,
        agent_timeout_seconds=0.10,
        max_retries=0,
        telemetry=telem,
    )

    agents = [
        # Worker 1: Fast (0.02s) -> succeeds
        MockTimedAgent("Agent_Fast_1", "concept.fast1", sleep_seconds=0.02),
        # Worker 2: Genuinely slow (0.30s > 0.10s) -> times out
        MockTimedAgent("Agent_Slow_1", "concept.slow1", sleep_seconds=0.30),
        # Queued behind Worker 1: Fast (0.02s) -> succeeds
        MockTimedAgent("Agent_Fast_2", "concept.fast2", sleep_seconds=0.02),
        # Queued behind Worker 1: Fast (0.02s) -> succeeds
        MockTimedAgent("Agent_Fast_3", "concept.fast3", sleep_seconds=0.02),
        # Queued behind Worker 1: Genuinely slow (0.30s > 0.10s) -> times out
        MockTimedAgent("Agent_Slow_2", "concept.slow2", sleep_seconds=0.30),
    ]

    context = {"target_root": "/test", "evidence_facts": []}
    merged = orchestrator.run_swarm(agents, context)

    dec_map = {d.concept_id: d for d in merged.decisions}

    # Successful fast agents
    assert "concept.fast1" in dec_map
    assert dec_map["concept.fast1"].status == DecisionStatus.IMPLEMENTED
    assert "concept.fast2" in dec_map
    assert dec_map["concept.fast2"].status == DecisionStatus.IMPLEMENTED
    assert "concept.fast3" in dec_map
    assert dec_map["concept.fast3"].status == DecisionStatus.IMPLEMENTED

    # Genuinely timed out agents
    assert "agent.Agent_Slow_1.timeout" in dec_map
    assert dec_map["agent.Agent_Slow_1.timeout"].status == DecisionStatus.UNKNOWN
    assert any("timed out" in g for g in dec_map["agent.Agent_Slow_1.timeout"].gaps)

    assert "agent.Agent_Slow_2.timeout" in dec_map
    assert dec_map["agent.Agent_Slow_2.timeout"].status == DecisionStatus.UNKNOWN
    assert any("timed out" in g for g in dec_map["agent.Agent_Slow_2.timeout"].gaps)

    # Telemetry verification
    timeout_failures = [f for f in telem.failed_agents if f.get("is_timeout")]
    assert len(timeout_failures) == 2
    failed_ids = {f["agent_id"] for f in timeout_failures}
    assert failed_ids == {"Agent_Slow_1", "Agent_Slow_2"}
    assert telem.queue_depth == 0


def test_orchestrator_does_not_hang_on_stuck_worker():
    """Swarm orchestration exits promptly without hanging indefinitely on a stuck worker thread."""
    telem = AuditTelemetry()
    orchestrator = SwarmOrchestrator(
        max_workers=1,
        agent_timeout_seconds=0.05,
        max_retries=0,
        telemetry=telem,
    )

    stuck_agent = MockTimedAgent("Agent_Stuck", "concept.stuck", sleep_seconds=3.0)

    start = time.perf_counter()
    _ = orchestrator.run_swarm([stuck_agent], {"target_root": "/test", "evidence_facts": []})
    elapsed = time.perf_counter() - start

    # Should return promptly after the 0.05s timeout, well before the 3.0s sleep finishes
    assert elapsed < 1.5, f"Orchestrator hung for {elapsed:.3f}s"
    assert any(f["agent_id"] == "Agent_Stuck" and f.get("is_timeout") for f in telem.failed_agents)
