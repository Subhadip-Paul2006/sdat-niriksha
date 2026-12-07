# Pre-Swarm Lifecycle Hook Specification

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **System Codename** | NIRĪKṢĀ (*तन्त्रविन्यास-निरीक्षा* — System Design Inspection) |
| **Purpose** | Audit `ProjectProfile` workload classification, validate planned dispatch lists against the 58 canonical agents, enforce `UNSUPPORTED` exclusion of ineligible domain agents, and verify fallback dispatch for unclassified projects. |
| **Hook Identifier** | `HOOK-03:PRE-SWARM` |
| **Interception Point** | Stage 4 Entry (Swarm Dispatch Planning & Concurrency Initialization) |
| **Target Event** | `SwarmDispatchEvent` (`sdat/events.py`) |
| **Primary Responsibility** | Audit `ProjectProfile` workload classification, validate planned dispatch lists against the 58 canonical agents, enforce `UNSUPPORTED` exclusion of ineligible domain agents, and verify fallback dispatch for unclassified projects. |
| **Intended Consumers** | Swarm orchestrator maintainers, workload classifier engineers, compliance officers, and system architects. |
| **Scope** | `sdat/swarm/registry.py`, `sdat/classifier/models.py`, `sdat/orchestrator.py` (lines 350–400), `sdat/events.py`. |
| **Source References** | `sdat/swarm/registry.py` (lines 500–600), `sdat/events.py` (lines 51–55), `AGENTS.md` (§1, §10), `TRD.md` (§4.1). |
| **Relationships** | Follows [`post-scan-hook.md`](post-scan-hook.md); precedes [`post-swarm-hook.md`](post-swarm-hook.md); coordinates with [`../swarm/coordination-protocol.md`](../swarm/coordination-protocol.md); referenced by [`../../SDAT_AI.md`](../../SDAT_AI.md). |

---

## 1. Executive Summary & Hook Purpose

The **Pre-Swarm Hook (`HOOK-03`)** establishes the declarative verification boundary between Stage 3 (Evidence Aggregation & Classification) and Stage 4 (Swarm Agent Execution). Its single responsibility is ensuring that only eligible, architecturally relevant agents are dispatched into the worker pool.

Evaluating irrelevant domain rules against an incompatible codebase (for example, executing Kubernetes orchestration audits or Web3 smart contract rules against a pure CLI utility) produces voluminous false positives, degrades confidence scores, and wastes computational resources. The Pre-Swarm Hook validates that the dispatch plan resolved by `AgentRegistry.resolve_dispatch_plan()` matches the deterministic workload profile of the target project.

```mermaid
flowchart TD
    S3_DONE["Stage 3: Correlated Facts & Bundles Ready"] --> CLASSIFY["ProjectWorkloadClassifier.classify()<br/>Produces ProjectProfile"]

    CLASSIFY --> AUDIT_PROF{"Audit ProjectProfile<br/>Is Workload Classified?"}
    AUDIT_PROF -- Classified (e.g. backend) --> MATCH["Match Applicable Domain Agents<br/>(D-01, D-10..D-13, D-22..D-25)"]
    AUDIT_PROF -- Unknown / Unclassified --> FALLBACK["Disable Domain Agents<br/>Mark as UNSUPPORTED with reason"]

    MATCH --> ADD_FOUNDATION["Add Tier 1 Foundation Agents<br/>(F-01..F-20: Always On)"]
    FALLBACK --> ADD_FOUNDATION

    ADD_FOUNDATION --> DISPATCH_LIST["Assemble Dispatched Swarm Agents"]
    DISPATCH_LIST --> EVT_SWARM["Emit SwarmDispatchEvent<br/>(active_agents: tuple, max_workers: int)"]

    EVT_SWARM --> AUDIT_CONCURRENCY{"Audit Concurrency Bounds<br/>max_workers >= 1?"}
    AUDIT_CONCURRENCY -- Valid --> RUN_SWARM(["Proceed to SwarmOrchestrator.run_swarm()"])
    AUDIT_CONCURRENCY -- Invalid --> FORCE_DEFAULT["Enforce max_workers = 4"]
    FORCE_DEFAULT --> RUN_SWARM
```

---

## 2. Intercepted Event & Payload Contract

The Pre-Swarm Hook intercepts the `SwarmDispatchEvent` defined in `sdat/events.py`:

```python
@dataclass(frozen=True)
class SwarmDispatchEvent:
    active_agents: tuple[str, ...]   # Tuple of canonical agent IDs scheduled for execution (e.g. ('F-01', 'D-01'))
    max_workers: int                 # Thread pool worker capacity limit (e.g. 4)
```

### 2.1 Context Dependencies
In addition to the event payload, the Pre-Swarm boundary has access to the enclosing `project_context` dictionary:
- `project_context["project_profile"]`: The structured `ProjectProfile` dictionary containing `primary_type`, `secondary_types`, `confidence`, and `applicable_agents`.
- `project_context["evidence_facts"]`: Sequence of correlated `EvidenceFact`s.
- `project_context["bundles"]`: Concept-correlated evidence bundles.

---

## 3. Mandatory Invariants & Validation Checks

Any compliance audit or observer monitoring the Pre-Swarm boundary MUST verify the following five invariant checks:

### Check 1: Workload Classification Alignment ("Names are clues. Behavior is evidence.")
- **Requirement:** Workload classification in `ProjectProfile` must be driven by structural AST facts, configuration manifests, and dependency declarations, NEVER by programming language detection alone.
- **Rule:** A Python codebase must NOT automatically trigger `backend` agents if it contains only CLI parser definitions (`argparse`, `click`) without Web framework markers (`fastapi`, `flask`, `django`).
- **Verification Rule:** If `resolved_profile.primary_type == "unknown"`, domain agents must not be dispatched.

### Check 2: Selective Domain Agent Dispatch & `UNSUPPORTED` Tracking
- **Requirement:** Configured domain agents that are ineligible for the target codebase's workload MUST be marked `UNSUPPORTED` in `AgentRegistrySummary`. They must NEVER be dispatched to the thread pool, and must NEVER be silently omitted.
- **Example:** In a pure backend API project (`primary_type = "backend"`):
  - `D-01 Backend Specialist` $\rightarrow$ `DISPATCHED`
  - `D-10 Data Architect` $\rightarrow$ `DISPATCHED` (if DB markers exist)
  - `D-21 Frontend Specialist` $\rightarrow$ `UNSUPPORTED` (Reason: `"Workload 'backend' is ineligible for frontend agent D-21"`)
  - `D-41 Web3 Specialist` $\rightarrow$ `UNSUPPORTED` (Reason: `"No Web3 or blockchain markers detected"`)

### Check 3: Universal Foundation Agent Invariant
- **Requirement:** Tier 1 Foundation agents (`F-01` through `F-20`) audit universal distributed systems principles (caching, configuration, error handling, rate limiting, logging) and must remain eligible across ALL projects regardless of stack.
- **Verification Rule:** Active foundation agents configured in `config.foundation_agents` must be included in `active_agents` unless explicitly disabled in configuration.

### Check 4: Unclassified Project Fallback Guarantee
- **Requirement:** If a target repository cannot be deterministically classified (`primary_type == "unknown"`):
  1. All domain agents (`D-01`..`D-25`, `D-41`, `M-35`..`M-38`) are classified as `UNSUPPORTED`.
  2. The reason string is explicitly set to: `"Project workload classification is 'unknown'; domain agents are disabled for unclassified projects."`
  3. Foundation agents execute normally, ensuring the audit returns actionable baseline findings rather than failing.

### Check 5: Bounded Concurrency Validation
- **Requirement:** `max_workers` in `SwarmDispatchEvent` must be a strictly positive integer ($\ge 1$), capped at reasonable thread pool bounds (default `4`).
- **Safety Assertion:**
  ```python
  assert event.max_workers >= 1, f"Invalid max_workers: {event.max_workers}"
  ```

---

## 4. Canonical 58 Agent Dispatch Traceability

`AgentRegistry` guarantees traceability for all 58 canonical agents:
- **Dispatched Set:** $\text{Dispatched} \subseteq \text{Available Agents}$
- **Full Accounting Partition:**
  $$\text{Total Configured (58)} = \text{Dispatched} + \text{Unsupported} + \text{Pending Implementation}$$
No agent descriptor may be omitted from this accounting equation during dispatch planning.

---

## 5. Error Handling & Recovery Protocols

| Anomaly Condition | Hook Action | Telemetry Impact |
| :--- | :--- | :--- |
| Empty dispatch list (`active_agents=()`) | Short-circuit swarm; return `MergedOutput` with warning | `telemetry.queue_depth = 0` |
| `max_workers < 1` | Automatically clamp to `max_workers = 1` | Warning logged to system diagnostics |
| Unrecognized agent ID in config | Auto-create descriptor with `PENDING_IMPLEMENTATION` | Added to `AgentRegistrySummary.pending_agents` |
| Conflict between override & facts | User override takes precedence (`CLI --project-type`) | Recorded in `AuditManifest.user_override` |

---

## 6. Related Documentation

- [`README.md`](README.md) — Master hooks architecture and event index.
- [`post-scan-hook.md`](post-scan-hook.md) — Preceding scanner completion hook.
- [`post-swarm-hook.md`](post-swarm-hook.md) — Downstream decision merger and completion hook.
- [`../swarm/coordination-protocol.md`](../swarm/coordination-protocol.md) — Multi-agent orchestration principles and thread model.
- [`../swarm/lifecycle-and-timeouts.md`](../swarm/lifecycle-and-timeouts.md) — Agent lifecycle states and failure classification.
