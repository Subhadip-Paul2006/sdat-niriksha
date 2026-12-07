# SDAT Subagent Delegation Policies — `.sdat/subagents/`

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **System Codename** | NIRĪKṢĀ (*तन्त्रविन्यास-निरीक्षा* — System Design Inspection) |
| **Purpose** | Define canonical delegation policies governing how SDAT's orchestrator assigns work to swarm agents, how workload boundaries are enforced, and what invariants must hold during multi-agent coordination. |
| **Primary Responsibility** | Specify the delegation contract between the `run_audit_pipeline()` orchestrator and the `SwarmOrchestrator`, between the `AgentRegistry` and individual agent instances, and the boundary policies that prevent silent delegation failures. |
| **Intended Consumers** | Extension architects, swarm contributors, pipeline integrators, CI/CD operators. |
| **Scope** | `sdat/orchestrator.py`, `sdat/swarm/orchestrator.py`, `sdat/swarm/registry.py`. |
| **Source References** | `sdat/orchestrator.py` (lines 165–619), `sdat/swarm/registry.py` (`resolve_dispatch_plan`, `finalize_execution`). |

---

## 1. The Delegation Hierarchy

SDAT uses a **two-level delegation hierarchy**:

```
run_audit_pipeline() [sdat/orchestrator.py]
        │
        ├─► AgentRegistry.resolve_dispatch_plan()
        │       Selects the dispatch list from all configured agents
        │       Applies: workload classification filters, config allowlists, evidence signals
        │       Returns: (swarm_agents: list, registry_summary: AgentRegistrySummary)
        │
        └─► SwarmOrchestrator.run_swarm(swarm_agents, project_context)
                Executes agents concurrently with bounded workers
                Applies: timeouts, retries, failure isolation, telemetry
                Returns: MergedOutput (decisions, warnings)
```

---

## 2. Delegation Policies

### Policy D-1: No Silent Delegation Failure

**Rule:** Every configured agent MUST appear in the `AgentRegistrySummary` with an explicit lifecycle status. No agent may be silently omitted.

**Enforcement mechanism:** `AgentRegistry._discover_configured_agents()` catalogues agents from three sources (filesystem, built-in factories, agent map). `resolve_dispatch_plan()` iterates `self._descriptors` exhaustively and classifies every agent as DISPATCHED, UNSUPPORTED, or PENDING_IMPLEMENTATION. The `AgentRegistrySummary` is validated to equal the full descriptor count.

**Failure mode:** If an agent ID appears in config but no descriptor is created, `AgentRegistry._discover_configured_agents()` raises `RuntimeError`.

---

### Policy D-2: Workload-Gated Domain Agent Dispatch

**Rule:** Domain agents MUST only be dispatched when their workload category is confirmed by `ProjectProfile` classification AND/OR by direct AST evidence signals.

**Evidence signals required by agent category:**

| Agent Category | Required Evidence |
|:---|:---|
| Backend (D-01) | `is_backend_workload == True` from `ProjectProfile` |
| Frontend (D-21) | `is_frontend_workload` OR `has_frontend_evidence` (React/Vue/Angular AST markers OR package.json with component paths) |
| Database (D-10..D-13) | `has_database_evidence` (SQL/ORM/migration imports) OR `is_backend_workload` |
| DevOps (D-22..D-25) | `has_devops_evidence` (Dockerfile/k8s/.github/workflows) OR `is_backend_workload` |
| Web3 (D-41) | `has_web3_evidence` (ethers/viem/wagmi/web3 imports) OR `primary_type ∈ {blockchain, web3}` |
| ML/NLP (M-35..M-36) | `has_ml_evidence` (torch/tensorflow/transformers imports) OR `primary_type ∈ {ml-pipeline, nlp}` |
| Other domain | `agent_id ∈ resolved_profile.applicable_agents` |

**Violation consequence:** Agent is marked `UNSUPPORTED` with an explicit `reason` string; a warning is added to `AuditResult.warnings`.

---

### Policy D-3: Foundation Agent Priority

**Rule:** Foundation agents (F-01..F-20, F-99) execute before domain agents and are always-on when their factory is `AVAILABLE` and they appear in the configured `foundation_agents` set.

**Execution order:** Per `sdat/orchestrator.py` Phase 3, `SwarmOrchestrator` executes all dispatched agents concurrently within `max_workers` bounded thread pool, but foundation agents are always included in the dispatch list when available.

**Fallback:** If `foundation_agents` config set is empty, all AVAILABLE foundation agents are dispatched.

---

### Policy D-4: Agent Timeout and Retry Isolation

**Rule:** Each agent runs with an isolated timeout (`agent_timeout_seconds`, default 30s). A failed or timed-out agent MUST NOT cancel or degrade sibling agents.

**Retry policy:** `max_retries=2` with `backoff_base_seconds=0.25` exponential backoff. After `max_retries` exhausted, the agent is marked `FAILED` and its decisions are excluded from the merged output.

**Source:** `SwarmOrchestrator.__init__()` in `sdat/swarm/orchestrator.py`.

---

### Policy D-5: Decision Ownership and Non-Duplication

**Rule:** Each `concept_id` MUST have exactly one authoritative `Decision` in the merged output. If two agents both emit decisions for the same concept, the merger applies:
1. Prefer the agent listed as `owning_agent` in the concept's KB YAML.
2. If tie: prefer higher `confidence` score.
3. If still tied: prefer the agent with lower agent ID (lexicographic).

**Source:** `sdat/swarm/merger-resolution.md`, `sdat.swarm.merger.merge_decisions()`.

---

### Policy D-6: Context Immutability During Delegation

**Rule:** The `project_context` dict passed to agents is a read-only snapshot. Agents MUST NOT mutate `project_context`, `evidence_facts`, or `signals`. All agent output is returned via the `Decision` output contract and never by modifying shared state.

**Enforcement:** `EvidenceFact` dataclasses are `frozen=True`. The `project_context` dict is constructed once before swarm dispatch and passed by reference; agents receiving it are architecturally prohibited from writing back to it.

---

### Policy D-7: AI Enrichment as Post-Swarm Delegation

**Rule:** AI enrichment (Phase 4) is **always delegated after** swarm completion (Phase 3). AI enrichment MUST NOT influence agent decisions. It operates exclusively on the merged `decisions` list and produces supplementary `remediations` and `executive_summary` output.

**Fail-open guarantee:** If AI enrichment fails (network error, quota, model unavailability), the audit continues and returns the deterministic `AuditResult` without enrichment. No exception propagates to the caller.

---

### Policy D-8: Research Agent Delegation Boundaries

**Rule:** The `ResearchAgent` (`sdat/ai/research.py`) may be delegated only when `config.research_enabled == True` AND `enable_ai == True` AND `resolved_ai_config.is_available == True`. Research output is provided as `research_report` context to AI enrichment **only**. Research findings MUST NEVER be used as proof of target implementation.

---

## 3. Configuration Allowlists

Delegation can be restricted via `sdat.config.yaml`:

```yaml
foundation_agents:    # Allowlist: only these foundation agent IDs are dispatched
  - F-01
  - F-10
domain_agents:        # Allowlist: only these domain agent IDs are dispatched
  - D-01
  - D-21
```

If either allowlist is empty (default), all AVAILABLE agents of that tier are eligible for dispatch.

---

## 4. Delegation Contract — Agent Output

Every delegated agent MUST return an output matching `AGENTS.md §3` schema:

```json
{
  "agent_id": "F-01",
  "decisions": [
    {
      "concept_id": "foundation.caching",
      "status": "implemented | missing | misconfigured | unknown",
      "confidence": 0.0 to 1.0,
      "evidence": [{"file": "...", "line": N, "snippet": "..."}],
      "gaps": [],
      "recommendation": null,
      "priority": "critical | high | medium | low | info"
    }
  ]
}
```

Agents returning malformed or empty output are treated as `FAILED` and their decisions are excluded.

---

## 5. Related Documentation

- [`../agents/README.md`](../agents/README.md) — Full agent catalog with IDs, concepts, and runtime status.
- [`../swarm/coordination-protocol.md`](../swarm/coordination-protocol.md) — Worker pool coordination.
- [`../swarm/merger-resolution.md`](../swarm/merger-resolution.md) — Decision deduplication policy.
- [`../swarm/lifecycle-and-timeouts.md`](../swarm/lifecycle-and-timeouts.md) — Timeout and retry specification.
- `sdat/swarm/registry.py` — Runtime source of truth.
