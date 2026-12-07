# SDAT Swarm Coordination Protocol

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **System Codename** | NIRĪKṢĀ (*तन्त्रविन्यास-निरीक्षा* — System Design Inspection) |
| **Purpose** | Define multi-agent orchestration principles, task delegation, bounded concurrency with daemon thread pools, task submission, future handling, and cancellation mechanics. |
| **Primary Responsibility** | Establish the authoritative specification for swarm concurrency, thread execution lifecycle, and fault-isolated agent orchestration. |
| **Intended Consumers** | Swarm orchestrator maintainers, agent developers, system architects, and performance engineers. |
| **Scope** | `sdat/swarm/orchestrator.py`, `sdat/swarm/registry.py`, `sdat/models.py`. |
| **Source References** | `sdat/swarm/orchestrator.py` (lines 1–444), `sdat/swarm/registry.py` (lines 1–970), `AGENTS.md` (§1–§11), `TRD.md` (§4). |
| **Relationships** | Coordinates with [`merger-resolution.md`](merger-resolution.md), [`evidence-sharing.md`](evidence-sharing.md), [`lifecycle-and-timeouts.md`](lifecycle-and-timeouts.md); referenced by [`../context/system-architecture.md`](../context/system-architecture.md) and [`../../SDAT_AI.md`](../../SDAT_AI.md). |

---

## 1. Executive Summary & Orchestration Principles

SDAT operates a deterministic, multi-agent inspection swarm designed to audit complex software architectures without relying on opaque, non-deterministic agent workflows. The swarm adheres to four foundational orchestration principles:

1. **Complete Decoupling from AI:** The swarm orchestrator and its constituent specialist agents are 100% deterministic code evaluation engines. They execute structural analysis over verified AST facts and configuration schemas without requiring active LLM inference.
2. **Strict Failure Isolation:** An unhandled exception, syntax error, or infinite loop within an individual agent must never terminate the swarm or corrupt the audit pipeline. Every agent executes inside an isolated task envelope.
3. **Bounded Concurrency with Daemon Workers:** Agent execution is bounded by an explicit thread worker limit (`max_workers=4` by default) utilizing daemon threads. Daemonization guarantees that timed-out or stuck worker threads cannot block operating system process exit.
4. **Observable Task Lifecycle:** Every stage of agent dispatch, execution, retry, completion, or failure emits strongly typed, immutable events to the telemetry subsystem (`sdat/events.py`).

```mermaid
flowchart TD
    subgraph INPUT["Project Context & Evidence"]
        CTX["project_context<br/>(facts, bundles, profile)"]
        REG["AgentRegistry<br/>(58 descriptors)"]
    end

    subgraph DISPATCH["Dispatch Planning"]
        PLAN["resolve_dispatch_plan()<br/>Workload & Evidence Matching"]
    end

    subgraph ORCH["SwarmOrchestrator (sdat/swarm/orchestrator.py)"]
        POOL["_DaemonThreadPoolExecutor<br/>max_workers=4 (daemon=True)"]
        TASK_CTX["_AgentTaskContext<br/>(future, timer, timeout flag)"]
        LOOP["Polling & Timeout Loop<br/>(agent_timeout_seconds=30.0s)"]
    end

    subgraph WORKERS["Concurrent Agent Execution"]
        A1["Agent F-01<br/>Foundation Architect"]
        A2["Agent D-01<br/>Backend Specialist"]
        A3["Agent D-10<br/>Data Architect"]
        AN["Agent D-22<br/>Orchestration Specialist"]
    end

    subgraph MERGE["Synthesis"]
        MERGER["Decision Merger<br/>(sdat/swarm/merger.py)"]
        OUTPUT["MergedOutput<br/>(deduplicated decisions + warnings)"]
    end

    CTX --> PLAN
    REG --> PLAN
    PLAN -->|Eligible Agents| POOL
    POOL --> TASK_CTX
    TASK_CTX --> A1 & A2 & A3 & AN
    A1 & A2 & A3 & AN --> LOOP
    LOOP -->|Agent Output Dicts| MERGER
    MERGER --> OUTPUT
```

---

## 2. Bounded Concurrency & The Daemon Thread Pool

### 2.1 The Need for Daemonization
Standard Python `concurrent.futures.ThreadPoolExecutor` joins non-daemon worker threads upon process termination (`atexit`). If an agent enters an uncooperative CPU loop, a deadlocked C-extension, or an uninterruptible I/O call, standard executor shutdown hangs indefinitely.

To prevent SDAT from freezing in continuous integration pipelines or terminal sessions, `sdat/swarm/orchestrator.py` subclasses `concurrent.futures.ThreadPoolExecutor` into `_DaemonThreadPoolExecutor`:

```python
class _DaemonThreadPoolExecutor(concurrent.futures.ThreadPoolExecutor):
    """ThreadPoolExecutor spawning daemon threads so timed-out tasks cannot block process exit."""
```

### 2.2 Worker Adjustment & Thread Creation
When `_adjust_thread_count()` is invoked, `_DaemonThreadPoolExecutor` overrides the default worker thread initialization to pass `daemon=True` to `threading.Thread`:

```python
t = threading.Thread(
    name=thread_name,
    target=worker_func,
    args=(
        weakref.ref(self, weakref_cb),
        self._work_queue,
        self._initializer,
        self._initargs,
    ),
    daemon=True,
)
t.start()
```

### 2.3 Concurrency Bounds & Starvation Prevention
The orchestrator maintains bounded concurrency through `self.max_workers` (default `4`, minimum `1`):
- If the agent queue depth exceeds `max_workers`, surplus tasks wait in `self._work_queue`.
- **Starvation Recovery:** When an agent task times out, the underlying thread may remain occupied by uncooperative code. To prevent the remaining queued agents from starving on a depleted pool, `SwarmOrchestrator` dynamically increments `executor._max_workers += 1` and calls `executor._adjust_thread_count()`, replenishing the pool's capacity for pending agents.

---

## 3. Task Context & Delegation Lifecycle

### 3.1 `_AgentTaskContext` Data Structure
Each dispatched agent is wrapped in a private `_AgentTaskContext` instance before submission:

| Field | Type | Description |
| :--- | :--- | :--- |
| `agent` | `SwarmAgent \| Any` | The agent instance implementing `run(project_context)`. |
| `agent_id` | `str` | Canonical agent identifier (e.g., `F-01`, `D-01`). |
| `agent_name` | `str` | Human-readable agent display name. |
| `future` | `concurrent.futures.Future \| None` | The asynchronous future returned by executor submission. |
| `started_event` | `threading.Event` | Synchronous event flagged when the worker thread actually begins `run()`. |
| `started_at` | `float \| None` | High-resolution timestamp (`time.perf_counter()`) of execution start. |
| `timed_out` | `bool` | Boolean flag indicating whether the task exceeded `agent_timeout_seconds`. |

### 3.2 Submission Protocol
The orchestrator schedules tasks via `run_swarm(agents, project_context)`:
1. Validates the dispatch list. If empty, returns immediately with `MergedOutput(decisions=[], warnings=["No agents configured in dispatch set."])`.
2. Emits `SwarmDispatchEvent(active_agents=(...), max_workers=N)` via `self.event_callback`.
3. Instantiates `_DaemonThreadPoolExecutor(max_workers=self.max_workers)`.
4. Submits each agent via `executor.submit(_worker_entry, t_ctx)`.

```python
def _worker_entry(task: _AgentTaskContext) -> dict[str, Any]:
    task.started_at = time.perf_counter()
    task.started_event.set()
    return self._execute_agent_with_retry(task.agent, project_context)
```

---

## 4. Active Polling, Timeout Enforcement & Cancellation

### 4.1 Non-Blocking Polling Loop
Rather than using `concurrent.futures.wait(..., return_when=ALL_COMPLETED)` which blocks the orchestrator thread, `SwarmOrchestrator` runs an active polling loop over `pending` tasks:

```python
pending = list(tasks)
while pending:
    if self.telemetry:
        self.telemetry.queue_depth = sum(1 for t in pending if not t.started_event.is_set())

    now = time.perf_counter()
    completed_tasks: list[_AgentTaskContext] = []

    for task in pending:
        # 1. Has future completed normally or raised?
        if task.future and task.future.done():
            completed_tasks.append(task)
            continue

        # 2. Has the agent actually begun executing?
        if task.started_event.is_set() and task.started_at is not None:
            exec_elapsed = now - task.started_at
            if exec_elapsed >= self.agent_timeout_seconds:
                task.timed_out = True
                completed_tasks.append(task)
```

### 4.2 Timeout Cancellation & Fallback Verdicts
When `exec_elapsed >= self.agent_timeout_seconds` (default `30.0s`):
1. The orchestrator flags `task.timed_out = True`.
2. Calls `task.future.cancel()` to signal cancellation to the thread runtime.
3. Records the timeout in telemetry: `self.telemetry.record_agent_failure(task.agent_id, err_msg, is_timeout=True)`.
4. Synthesizes an explicit, transparent fallback `Decision`:
   - `concept_id`: `agent.{task.agent_id}.timeout`
   - `concept_name`: `{task.agent_id} Timeout`
   - `status`: `DecisionStatus.UNKNOWN`
   - `confidence`: `0.0`
   - `priority`: `Priority.HIGH`
   - `gaps`: `["Agent {task.agent_id} timed out after {self.agent_timeout_seconds}s"]`
   - `recommendation`: `"Increase agent_timeout_seconds or investigate slow execution paths."`
5. Appends the synthetic failure output to `agent_outputs` so report generation reflects the exact failure rather than silently omitting the concept.

---

## 5. Agent Protocol Contract

Every agent participating in the swarm must satisfy the `SwarmAgent` runtime protocol defined in `sdat/swarm/orchestrator.py`:

```python
@runtime_checkable
class SwarmAgent(Protocol):
    """Protocol implemented by all SDAT Swarm agents."""

    agent_id: str
    agent_name: str

    def run(self, project_context: dict[str, Any]) -> dict[str, Any]:
        """Execute agent evaluation and return structured decision dict."""
        ...
```

### 5.1 Input Contract (`project_context`)
The `project_context` dictionary delivered to `agent.run()` contains:
- `target_root`: Absolute filesystem path to the audited project root.
- `evidence_facts`: Sequence of strongly typed `EvidenceFact` dataclasses extracted by scanners.
- `bundles`: Pre-correlated concept evidence bundles (`EvidenceBundle`).
- `project_profile`: Structural `ProjectProfile` containing classified workloads, confidence scores, and framework detections.
- `research_report`: Optional peer pattern analysis and literature findings (informational context only; never target proof).
- `run_id`: Unique audit run UUID string.

### 5.2 Output Contract
The dictionary returned by `agent.run()` must conform to `AGENTS.md` (§3):
- `agent_id`: Canonical ID matching the agent descriptor.
- `agent_name`: Formal agent name.
- `run_id`: The matching audit run UUID.
- `target_root`: Absolute path to audited project.
- `concepts_evaluated`: Integer count of concepts evaluated.
- `decisions`: List of evaluated decision dictionaries matching the `Decision` schema.

---

## 6. Event Notification & Telemetry Lifecycle

The orchestrator publishes fine-grained lifecycle events through `self.event_callback` at exact transition boundaries:

| Event Class (`sdat/events.py`) | Trigger Condition | Payload Fields |
| :--- | :--- | :--- |
| `SwarmDispatchEvent` | Swarm dispatch begins in `run_swarm()` | `active_agents: tuple[str, ...]`, `max_workers: int` |
| `AgentStartEvent` | Agent begins execution attempt | `agent_id: str`, `agent_name: str` |
| `AgentCompleteEvent` | Agent successfully completes or returns cached verdict | `agent_id: str`, `agent_name: str`, `decisions_count: int`, `duration_ms: float` |
| `AgentRetryEvent` | Transient error occurs and retry is scheduled | `agent_id: str`, `attempt: int`, `max_retries: int`, `error: str` |
| `AgentFailureEvent` | Exhausted retries, non-retryable error, or timeout | `agent_id: str`, `error: str` |

---

## 7. Operational Invariants

1. **Zero Uncaught Exceptions:** No exception inside `agent.run()` is permitted to escape `SwarmOrchestrator.run_swarm()`. All errors are captured, categorized, isolated, and synthesized into fallback decisions.
2. **Deterministic Output:** Given identical inputs and cache state, `run_swarm()` returns identical decisions, ordered deterministically by `concept_id` in the merger.
3. **No Thread Leaks:** All executor threads are marked `daemon=True`, preventing orphaned background threads from holding system processes alive.
4. **Queue Transparency:** The orchestrator continuously calculates and exposes `telemetry.queue_depth` to reflect actual backlog accurately.

---

## 8. Related Documentation

- [`merger-resolution.md`](merger-resolution.md) — Conflict resolution and decision deduplication algorithm.
- [`evidence-sharing.md`](evidence-sharing.md) — Structural facts, evidence immutability, and content hashing.
- [`lifecycle-and-timeouts.md`](lifecycle-and-timeouts.md) — Detailed agent lifecycle states and error classification.
- [`../context/system-architecture.md`](../context/system-architecture.md) — SDAT 6-stage audit lifecycle and system design.
