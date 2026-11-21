# SDAT Swarm Agent Lifecycle, Timeouts & Error Resilience

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **System Codename** | NIRĪKṢĀ (*तन्त्रविन्यास-निरीक्षा* — System Design Inspection) |
| **Purpose** | Define agent registration lifecycle states, runtime execution states, hard execution timeouts, failure classification, jittered retry mechanics, and telemetry logging. |
| **Primary Responsibility** | Establish the authoritative specification for agent lifecycle transitions, timeout enforcement, failure recovery, and resilient execution. |
| **Intended Consumers** | Swarm runtime maintainers, agent authors, telemetry engineers, and site reliability engineers. |
| **Scope** | `sdat/swarm/registry.py`, `sdat/swarm/orchestrator.py`, `sdat/telemetry/tracker.py`, `sdat/events.py`. |
| **Source References** | `sdat/swarm/registry.py` (lines 6–156), `sdat/swarm/orchestrator.py` (lines 40–50, 165–294, 340–390), `sdat/telemetry/tracker.py`, `TRD.md` (§4.3). |
| **Relationships** | Coordinates with [`coordination-protocol.md`](coordination-protocol.md), [`merger-resolution.md`](merger-resolution.md); enforced by [`../guardrails/safety-boundaries.md`](../guardrails/safety-boundaries.md); referenced by [`../../SDAT_AI.md`](../../SDAT_AI.md). |

---

## 1. Executive Summary & Resilience Principles

SDAT's multi-agent swarm audits production repositories across heterogeneous software architectures. To guarantee that an audit always terminates cleanly and produces transparent, auditable results, SDAT enforces four lifecycle resilience principles:

1. **No Agent Is Silently Skipped:** Every configured agent in `config/agents/` or `config/swarm_agent_map.yaml` is explicitly tracked from registration to final report. Agents that cannot execute are classified as `PENDING_IMPLEMENTATION` or `UNSUPPORTED`, with full justification surfaced in `AgentRegistrySummary`.
2. **Hard Timeout Enforcement:** No agent is permitted to execute indefinitely. A strict, wall-clock timeout (`agent_timeout_seconds=30.0s` by default) cancels runaways and synthesizes transparent fallback verdicts.
3. **Intelligent Error Classification:** The orchestrator strictly separates non-retryable programming defects (which fail fast) from transient errors (which retry with exponential backoff and randomized jitter).
4. **Complete Fault Isolation:** Any unhandled exception or crash inside an agent is caught, logged to telemetry, and isolated to that agent's decision envelope. The rest of the swarm completes unimpeded.

```mermaid
stateDiagram-v2
    [*] --> CONFIGURED: Declared in config/agents or YAML
    CONFIGURED --> PENDING_IMPLEMENTATION: No runtime factory available
    CONFIGURED --> AVAILABLE: Runtime factory registered

    AVAILABLE --> UNSUPPORTED: Ineligible for detected workload
    AVAILABLE --> DISPATCHED: Selected by resolve_dispatch_plan()

    DISPATCHED --> EXECUTING: Worker dequeues task
    EXECUTING --> CACHED: ContentCache hit (0.0ms)
    EXECUTING --> RETRYING: Transient error (attempt <= max_retries)
    RETRYING --> EXECUTING: Backoff + Jitter elapsed

    EXECUTING --> EXECUTED: agent.run() returns decisions
    EXECUTING --> FAILED: Non-retryable error / Retries exhausted
    EXECUTING --> TIMED_OUT: Wall-clock time >= agent_timeout_seconds

    CACHED --> [*]
    EXECUTED --> [*]
    FAILED --> [*]
    TIMED_OUT --> [*]
    UNSUPPORTED --> [*]
    PENDING_IMPLEMENTATION --> [*]
```

---

## 2. Agent Implementation & Lifecycle Status Model

SDAT models an agent's lifecycle using the `AgentImplementationStatus` enum defined in `sdat/swarm/registry.py`:

| Status Enum | Value | Semantic Definition | Action Taken During Audit |
| :--- | :--- | :--- | :--- |
| `CONFIGURED` | `"configured"` | Declared in agent catalogs, scope files, or `sdat.config.yaml`. | Loaded into registry descriptor table. |
| `AVAILABLE` | `"available"` | Has an executable Python runtime factory registered in `AgentRegistry._factories`. | Eligible for workload dispatch evaluation. |
| `PENDING_IMPLEMENTATION` | `"pending_implementation"` | Configured in catalog or map, but Python evaluation logic is not yet implemented. | Logged in summary table; skipped gracefully without failing audit. |
| `UNSUPPORTED` | `"unsupported"` | Has runtime code, but is ineligible for the target codebase's detected workload category. | Excluded from dispatch; reason recorded in `AgentDescriptor.reason`. |
| `DISPATCHED` | `"dispatched"` | Selected by `resolve_dispatch_plan()`, instantiated, and submitted to the daemon thread pool. | Task queued in executor work queue. |
| `EXECUTED` | `"executed"` | Successfully executed in swarm and returned structured decisions. | Decisions passed to merger; telemetry recorded. |
| `FAILED` | `"failed"` | Encountered an unhandled exception, syntax error, or exceeded retries. | Fallback synthetic decision created; error recorded. |

### 2.1 The Agent Registry Summary (`AgentRegistrySummary`)
At the conclusion of dispatch and execution, `AgentRegistry` compiles a complete audit table documenting all 58 canonical agents:

```python
@dataclass
class AgentRegistrySummary:
    total_configured: int = 0
    executed_count: int = 0
    unsupported_count: int = 0
    pending_implementation_count: int = 0
    dispatched_count: int = 0
    failed_count: int = 0
```

This structure renders a dedicated Markdown table in `01-inventory.md` and telemetry artifacts, guaranteeing complete auditability.

---

## 3. Hard Execution Timeouts

### 3.1 Timeout Parameters & Defaults
Swarm timeouts are configured during `SwarmOrchestrator` instantiation:
- `agent_timeout_seconds: float = 30.0`: Maximum allowed execution duration per agent.
- Configurable via `sdat.config.yaml` (`swarm.agent_timeout_seconds`) or CLI `--agent-timeout`.

### 3.2 Polling Detection & Threadpool Replenishment
In `sdat/swarm/orchestrator.py`, the orchestrator tracks active execution time per task:

```python
if task.started_event.is_set() and task.started_at is not None:
    exec_elapsed = now - task.started_at
    if exec_elapsed >= self.agent_timeout_seconds:
        task.timed_out = True
        completed_tasks.append(task)
```

When a task exceeds `agent_timeout_seconds`:
1. **Cancellation:** `task.future.cancel()` is invoked immediately.
2. **Worker Pool Replenishment:** Because the stuck thread may remain blocked in non-cooperative code (e.g., regex catastrophic backtracking or C-extension blocking), the orchestrator dynamically expands the pool:
   ```python
   executor._max_workers += 1
   executor._adjust_thread_count()
   ```
   This prevents a single hung agent from starving other queued agents of execution threads.
3. **Telemetry & Fallback:** A high-priority fallback decision is synthesized:
   ```python
   {
       "concept_id": f"agent.{task.agent_id}.timeout",
       "concept_name": f"{task.agent_id} Timeout",
       "status": "unknown",
       "confidence": 0.0,
       "priority": "high",
       "gaps": [f"Agent {task.agent_id} timed out after {self.agent_timeout_seconds}s"],
       "recommendation": "Increase agent_timeout_seconds or investigate slow execution paths."
   }
   ```

---

## 4. Error Classification & Jittered Retry Mechanics

### 4.1 Non-Retryable Programming Errors (Fast-Fail)
Certain exceptions indicate structural, syntactic, or fundamental programming defects that will never succeed on retry. Retrying them merely wastes compute and delays the audit.

`sdat/swarm/orchestrator.py` defines `NON_RETRYABLE_EXCEPTIONS`:
```python
NON_RETRYABLE_EXCEPTIONS = (
    TypeError,
    ValueError,
    KeyError,
    AttributeError,
    SyntaxError,
    ImportError,
    PermissionError,
    IndexError,
)
```

If an agent raises any exception matching this tuple:
- The retry loop terminates immediately (`break`).
- The failure is isolated, and the error message is recorded.
- No further retry attempts are executed.

### 4.2 Retryable Transient Errors
Errors not in `NON_RETRYABLE_EXCEPTIONS` (such as temporary filesystem contention, transient OS errors, or transient rate limits) are eligible for retry up to `self.max_retries` (default `2`, giving `1 + 2 = 3` total attempts).

### 4.3 Exponential Backoff with Randomized Jitter
To prevent retry storms and lock contention, retries apply exponential backoff combined with randomized jitter:

$$\text{backoff} = \text{backoff\_base\_seconds} \times 2^{\text{attempt} - 1}$$
$$\text{jitter} \sim \text{Uniform}(0.0, \text{backoff} \times 0.1)$$
$$\text{delay} = \text{backoff} + \text{jitter}$$

In Python (`sdat/swarm/orchestrator.py`):
```python
backoff = self.backoff_base_seconds * (2 ** (attempt - 1))
jitter = random.uniform(0.0, backoff * 0.1)
time.sleep(backoff + jitter)
```

With `backoff_base_seconds = 0.25`:
- Attempt 1 failure $\rightarrow$ Backoff: $0.25\text{s} + [0.0\text{--}0.025\text{s}]$ jitter.
- Attempt 2 failure $\rightarrow$ Backoff: $0.50\text{s} + [0.0\text{--}0.050\text{s}]$ jitter.
- Attempt 3 failure $\rightarrow$ Fast-fail to fallback decision.

---

## 5. Telemetry & Observable State Tracking

Every lifecycle event and failure transition updates `AuditTelemetry` (`sdat/telemetry/tracker.py`):

1. **Agent Timing:** `with self.telemetry.time_agent(agent_id):` measures exact CPU and wall-clock execution time.
2. **Retry Recording:** `self.telemetry.record_retry(agent_id)` increments the agent's retry counter.
3. **Failure Recording:** `self.telemetry.record_agent_failure(agent_id, err_msg, is_timeout=is_timeout)` catalogs the error string, stack trace, and timeout flag.
4. **Queue Depth:** `self.telemetry.queue_depth` is actively updated on every loop iteration, reflecting the count of pending unstarted tasks.

---

## 6. Resilience Contracts for Agent Developers

When developing new specialist agents for SDAT, developers must uphold these contracts:

1. **Pure Function Semantics:** `agent.run(project_context)` must be idempotent and side-effect free. It must never write to target disk, alter global environment variables, or spawn unmonitored non-daemon threads.
2. **No Infinite Loops:** AST walking and fact evaluation must guarantee termination over cyclic graph references.
3. **Respect Immutability:** Never attempt to modify `project_context["evidence_facts"]` or other shared blackboard collections.
4. **Catch Domain Exceptions:** Handle known library-specific parse exceptions internally and emit `UNKNOWN` decisions rather than letting raw exceptions escape to the orchestrator.

---

## 7. Related Documentation

- [`coordination-protocol.md`](coordination-protocol.md) — Swarm concurrency, daemon thread pools, and task execution.
- [`merger-resolution.md`](merger-resolution.md) — Conflict resolution and decision deduplication.
- [`../guardrails/safety-boundaries.md`](../guardrails/safety-boundaries.md) — Read-only execution safety and process boundary controls.
