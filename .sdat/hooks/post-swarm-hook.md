# Post-Swarm Lifecycle Hook Specification

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **System Codename** | NIRĪKṢĀ (*तन्त्रविन्यास-निरीक्षा* — System Design Inspection) |
| **Purpose** | Audit the merged decision set from `merge_decisions()`, enforce decision deduplication, inspect conflict replacement warnings, and verify fallback agent (`F-99`) assignments. |
| **Hook Identifier** | `HOOK-04:POST-SWARM` |
| **Interception Point** | Stage 4 Exit (Swarm Completion, Result Merging & Conflict Resolution) |
| **Target Events** | `AgentCompleteEvent`, `AgentFailureEvent` (`sdat/events.py`) |
| **Primary Responsibility** | Audit the merged decision set from `merge_decisions()`, enforce decision deduplication, inspect conflict replacement warnings, and verify fallback agent (`F-99`) assignments. |
| **Intended Consumers** | Swarm merger maintainers, scoring engine authors, report generators, and compliance auditors. |
| **Scope** | `sdat/swarm/merger.py`, `sdat/events.py`, `sdat/models.py`, `sdat/orchestrator.py` (lines 395–435). |
| **Source References** | `sdat/swarm/merger.py` (lines 1–86), `sdat/events.py` (lines 63–83), `AGENTS.md` (§3, §6), `TRD.md` (§4.2). |
| **Relationships** | Follows [`pre-swarm-hook.md`](pre-swarm-hook.md); precedes [`post-report-hook.md`](post-report-hook.md); coordinates with [`../swarm/merger-resolution.md`](../swarm/merger-resolution.md); referenced by [`../../SDAT_AI.md`](../../SDAT_AI.md). |

---

## 1. Executive Summary & Hook Purpose

The **Post-Swarm Hook (`HOOK-04`)** establishes the declarative verification boundary between Stage 4 (Swarm Agent Execution & Merging) and Stage 5/6 (AI Enrichment and Final Reporting). Its single responsibility is ensuring that the disparate outputs generated across concurrent agent tasks are deterministically synthesized into an authoritative, collision-free verdict set.

When dozens of specialist agents evaluate an architecture in parallel, race conditions, duplicate concept findings, and conflicting recommendations can emerge. The Post-Swarm Hook enforces rigorous deduplication, verifies confidence-based replacement warnings, and ensures that failed or timed-out agents surface transparent diagnostics rather than vanishing from the audit manifest.

```mermaid
flowchart TD
    AGENTS_DONE["All Dispatched Agents Complete / Fail / Timeout"] --> MERGE["sdat.swarm.merger.merge_decisions(agent_outputs)"]

    MERGE --> MERGED_OUT["MergedOutput Dataclass<br/>(decisions: list[Decision], warnings: list[str])"]

    MERGED_OUT --> AUDIT_DEDUP{"Audit Deduplication Invariant<br/>len(decisions) == len(unique concept_ids)?"}
    AUDIT_DEDUP -- Pass --> AUDIT_SORT{"Audit Lexicographical Order<br/>Is decisions sorted by concept_id?"}
    AUDIT_DEDUP -- Fail --> ERR_DEDUP["CRITICAL: Duplicate concept_id in merged output"]

    AUDIT_SORT -- Pass --> AUDIT_CONFLICTS["Inspect Conflict Warnings in warnings list"]
    AUDIT_SORT -- Fail --> ERR_SORT["CRITICAL: Decisions not deterministically sorted"]

    AUDIT_CONFLICTS --> AUDIT_FAILURES{"Check Failed Agents<br/>Did any agent emit AgentFailureEvent?"}
    AUDIT_FAILURES -- Yes --> VERIFY_FALLBACK["Verify synthetic fallback decision present<br/>(status=UNKNOWN, priority=HIGH/MEDIUM)"]
    AUDIT_FAILURES -- No --> PASS_REPORT(["Proceed to Stage 5/6: Reporting"])

    VERIFY_FALLBACK --> PASS_REPORT
```

---

## 2. Intercepted Events & Payload Contracts

The Post-Swarm Hook intercepts two fine-grained agent lifecycle events defined in `sdat/events.py`:

### 2.1 `AgentCompleteEvent`
Emitted upon an agent completing its evaluation attempt (either fresh or via cache hit):
```python
@dataclass(frozen=True)
class AgentCompleteEvent:
    agent_id: str           # Canonical agent ID (e.g. 'F-01', 'D-01')
    agent_name: str         # Human-readable agent display name
    decisions_count: int    # Number of evaluated concept decisions returned
    duration_ms: float      # Execution duration in milliseconds (0.0 for cache hits)
```

### 2.2 `AgentFailureEvent`
Emitted if an agent encounters an unhandled exception, non-retryable error, or wall-clock timeout:
```python
@dataclass(frozen=True)
class AgentFailureEvent:
    agent_id: str           # Canonical agent ID of failed task
    error: str              # Verbatim error message or timeout notice
```

---

## 3. Mandatory Invariants & Validation Checks

Any compliance auditor or observer monitoring the Post-Swarm boundary MUST verify the following five invariant checks:

### Check 1: Strict Decision Deduplication
- **Requirement:** Exactly one authoritative `Decision` object must exist per unique `concept_id` in the synthesized audit output.
- **Verification Assertion:**
  ```python
  concept_ids = [d.concept_id for d in merged_output.decisions]
  assert len(concept_ids) == len(set(concept_ids)), "Duplicate concept_ids detected in merged output."
  ```

### Check 2: Deterministic Lexicographical Sorting
- **Requirement:** `MergedOutput.decisions` must be ordered strictly in ascending alphabetical order by `concept_id`. This guarantees byte-identical reporting across runs regardless of concurrent thread completion order.
- **Verification Assertion:**
  ```python
  assert merged_output.decisions == sorted(merged_output.decisions, key=lambda d: d.concept_id)
  ```

### Check 3: Conflict Replacement Warning Auditing
- **Requirement:** Whenever a decision from one agent replaces a decision from another agent due to higher architectural confidence (`new_confidence > existing.confidence`), an explicit warning must be appended to `MergedOutput.warnings`.
- **Expected String Format:**
  `"Concept '{cid}': replaced decision from {existing.priority} with higher-confidence result from agent {agent_id} (conf={new_confidence})"`
- **Audit Verification:** All conflict strings must be preserved and forwarded to `AuditResult.warnings` for report rendering.

### Check 4: Fallback Agent (`F-99 General Agent`) Assignment
- **Requirement:** In the Knowledge Base, any concept that has no assigned specialist owner or whose assigned owner was not dispatched falls back to `F-99 General Agent`.
- **Invariant:** No evaluated concept may be orphaned without a valid `agent_id` attribution.

### Check 5: Transparent Failure Envelope
- **Requirement:** If an agent raises an unhandled error or times out, it must NEVER vanish silently from the audit.
- **Specification:** The orchestrator must generate a synthetic fallback `Decision`:
  - `concept_id`: `agent.{agent_id}.status` or `agent.{agent_id}.timeout`
  - `status`: `DecisionStatus.UNKNOWN`
  - `confidence`: `0.0`
  - `gaps`: Contains the verbatim error or timeout message.
  - `recommendation`: Concrete recovery guidance.
- This ensures the audit consumer is explicitly informed of the failure in `01-inventory.md` and `02-gaps.md`.

---

## 4. Synthesis Metrics & Scoring Contracts

The deduplicated decision set emitted by `HOOK-04` forms the sole factual input to downstream scoring and reporting:
- **Decision Partition Accounting:**
  $$\text{Total Decisions} = \text{Implemented} + \text{Missing} + \text{Misconfigured} + \text{Requires External} + \text{Unknown}$$
- **Scoring Invariant:** The scoring engine computes repository architecture scores based only on deduplicated decisions. Superseded decisions are completely purged from scoring calculations.

---

## 5. Error Handling & Recovery Protocols

| Swarm Synthesis Anomaly | System Response | Telemetry Action |
| :--- | :--- | :--- |
| Zero decisions returned across all agents | Emit warning: `"No decisions emitted by dispatched agents."` | Audit completes with 0 findings |
| Agent throws non-retryable exception | Isolated to synthetic `UNKNOWN` decision | Recorded in `telemetry.failed_agents` |
| Agent times out after 30.0s | Threadpool expanded; synthetic timeout decision created | Marked `is_timeout=True` in telemetry |
| Conflicting statuses for same concept | Resolved by confidence score; warning generated | Warning surfaced in final report header |

---

## 6. Related Documentation

- [`README.md`](README.md) — Master hooks architecture and event index.
- [`pre-swarm-hook.md`](pre-swarm-hook.md) — Preceding swarm dispatch validation hook.
- [`post-report-hook.md`](post-report-hook.md) — Downstream report artifact and telemetry hook.
- [`../swarm/merger-resolution.md`](../swarm/merger-resolution.md) — Multi-agent decision synthesis and conflict resolution.
- [`../context/scoring-model.md`](../context/scoring-model.md) — 4-tier mathematical scoring model.
