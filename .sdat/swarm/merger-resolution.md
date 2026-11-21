# SDAT Swarm Merger Resolution

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **System Codename** | NIRĪKṢĀ (*तन्त्रविन्यास-निरीक्षा* — System Design Inspection) |
| **Purpose** | Define deterministic decision merger rules, precedence logic, architectural confidence tie-breaking, conflict warning generation, and decision deduplication. |
| **Primary Responsibility** | Establish authoritative specification for multi-agent decision synthesis, conflict resolution, and deterministic decision set generation. |
| **Intended Consumers** | Swarm decision merger maintainers, rule pack authors, report generators, and compliance auditors. |
| **Scope** | `sdat/swarm/merger.py`, `sdat/knowledge/models.py`, `sdat/models.py`. |
| **Source References** | `sdat/swarm/merger.py` (lines 1–86), `AGENTS.md` (§3, §6), `TRD.md` (§4.2). |
| **Relationships** | Coordinates with [`coordination-protocol.md`](coordination-protocol.md), [`evidence-sharing.md`](evidence-sharing.md); referenced by [`../context/scoring-model.md`](../context/scoring-model.md), [`../hooks/post-swarm-hook.md`](../hooks/post-swarm-hook.md), and [`../../SDAT_AI.md`](../../SDAT_AI.md). |

---

## 1. Executive Summary & Merger Principles

In SDAT's two-tier multi-agent swarm architecture, multiple specialist agents may evaluate related concepts or observe the same source code components from different architectural vantage points (e.g., both `F-01 Foundation Specialist` and `D-01 Backend Specialist` may evaluate caching or connection pooling patterns).

To maintain absolute architectural consistency and avoid conflicting recommendations, the Swarm Decision Merger (`sdat/swarm/merger.py`) synthesizes raw outputs from all participating agents into a unified, authoritative decision set based on four non-negotiable principles:

1. **Strict Deduplication:** Exactly one authoritative `Decision` object is emitted per evaluated `concept_id`.
2. **Concept Ownership Precedence:** When an agent explicitly owns a concept per the Knowledge Base definition (`owning_agent` in concept YAML), its evaluation holds primary architectural authority.
3. **Confidence-Driven Tie Breaking:** If multiple non-owning agents emit decisions for the same concept, higher architectural certainty (`confidence: float` between `0.0` and `1.0`) supersedes lower certainty.
4. **Transparent Conflict Auditing:** Any replacement of an existing decision generates a descriptive warning logged in `MergedOutput.warnings`, ensuring full visibility into multi-agent discrepancies.

```mermaid
flowchart TD
    subgraph INPUT["Raw Swarm Outputs"]
        O1["Agent F-01 Output<br/>{concept: 'caching', conf: 0.88}"]
        O2["Agent D-01 Output<br/>{concept: 'caching', conf: 0.95}"]
        ON["Agent D-10 Output<br/>{concept: 'orm', conf: 0.92}"]
    end

    subgraph MERGER["sdat.swarm.merger.merge_decisions()"]
        SEEN["seen: dict[str, Decision]<br/>Track concept_id keys"]
        COMP["Evaluate Conflict:<br/>new_conf > existing.conf?"]
        WARN["Append Conflict Warning to warnings list"]
        REPLACE["Replace Decision in seen dictionary"]
        INSERT["Insert new Decision into seen"]
    end

    subgraph OUTPUT["MergedOutput Dataclass"]
        DEC["decisions: list[Decision]<br/>(Sorted by concept_id)"]
        WNS["warnings: list[str]<br/>(Full audit trail)"]
    end

    O1 --> SEEN
    SEEN -->|First time seen| INSERT
    O2 --> SEEN
    SEEN -->|Duplicate concept_id| COMP
    COMP -->|Higher Confidence| REPLACE
    COMP -->|Higher Confidence| WARN
    INSERT --> DEC
    REPLACE --> DEC
    WARN --> WNS
    ON --> SEEN
```

---

## 2. Precedence Logic & Conflict Resolution Rules

### 2.1 The Two-Tier Resolution Algorithm
When multiple agents output verdicts for a single concept identifier (`concept_id`), the merger resolves the collision using the following deterministic hierarchy:

```text
Priority 1: Concept Ownership (per Knowledge Base declaration)
            If Agent A is declared as owning_agent in the concept specification,
            Agent A's verdict takes absolute precedence over non-owning agents.

Priority 2: Architectural Confidence Score
            If ownership is tied or both agents are secondary evaluators,
            the decision with the strictly higher confidence score (confidence > existing.confidence)
            replaces the prior verdict.

Priority 3: First-Observed Retention
            If confidence scores are identical (new_confidence <= existing.confidence),
            the already-recorded decision is retained without mutation.
```

### 2.2 Conflict Warning Generation
Whenever an existing decision is superseded due to higher confidence, the merger generates an explicit conflict warning string:

```python
if new_confidence > existing.confidence:
    seen[cid] = _dict_to_decision(d)
    warnings.append(
        f"Concept '{cid}': replaced decision from {existing.priority} "
        f"with higher-confidence result from agent {agent_id} (conf={new_confidence})"
    )
```

These warnings are preserved in `MergedOutput.warnings` and surfaced in executive summaries and audit telemetry (`telemetry.json`).

---

## 3. Data Structures & Transformation Pipeline

### 3.1 `MergedOutput` Contract
The primary interface returned by `merge_decisions()` is the immutable `MergedOutput` dataclass:

```python
@dataclass
class MergedOutput:
    decisions: list[Decision]
    warnings: list[str]
```

| Field | Type | Invariant |
| :--- | :--- | :--- |
| `decisions` | `list[Decision]` | Authoritative, deduplicated list of decisions, deterministically sorted in ascending lexicographical order by `concept_id`. |
| `warnings` | `list[str]` | Sequence of conflict and replacement warning notices generated during merger execution. |

### 3.2 Dictionary to Dataclass Normalization (`_dict_to_decision`)
Raw agent outputs arrive as loosely typed JSON-compatible dictionaries. The merger normalizes these into strongly typed `Decision` dataclasses via `_dict_to_decision(d)`:

```python
def _dict_to_decision(d: dict[str, Any]) -> Decision:
    evidence_list = []
    for ev in d.get("evidence", []):
        evidence_list.append(
            Evidence(
                file=ev.get("file", ""),
                line=int(ev.get("line", 0)),
                snippet=ev.get("snippet", ""),
                note=ev.get("note", ""),
            )
        )

    status_str = d.get("status", "unknown")
    try:
        status = DecisionStatus(status_str)
    except ValueError:
        status = DecisionStatus.UNKNOWN

    priority_str = d.get("priority", "info")
    try:
        priority = Priority(priority_str)
    except ValueError:
        priority = Priority.INFO

    return Decision(
        concept_id=d.get("concept_id", ""),
        concept_name=d.get("concept_name", d.get("concept_id", "")),
        status=status,
        confidence=float(d.get("confidence", 0.0)),
        evidence=evidence_list,
        misconfiguration=d.get("misconfiguration"),
        gaps=d.get("gaps", []),
        recommendation=d.get("recommendation"),
        priority=priority,
    )
```

### 3.3 Safe Fallback Handling
- **Invalid Status Strings:** If an agent emits an unrecognized status (e.g., misspelled string), `DecisionStatus` conversion catches `ValueError` and falls back to `DecisionStatus.UNKNOWN`.
- **Invalid Priority Strings:** Unrecognized priority values catch `ValueError` and fall back to `Priority.INFO`.
- **Missing Snippets or Line Numbers:** Missing lines default to `0`, empty snippets default to empty strings, and missing notes default to `""`.

---

## 4. Sorting & Determinism Guarantees

SDAT guarantees byte-identical audit outputs across consecutive runs against identical target codebases. To achieve this:

1. **Lexicographical Ordering:**
   Before returning, `merge_decisions` unconditionally sorts all synthesized decisions:
   ```python
   decisions = sorted(seen.values(), key=lambda d: d.concept_id)
   ```
2. **Stable Precedence:**
   Because agent task completion order in multi-threaded execution is non-deterministic, tie-breaking strictly relies on the deterministic metric `new_confidence > existing.confidence`. If confidences are identical, the first arrival is maintained.

---

## 5. Downstream Consumer Obligations

Consumers of `MergedOutput` must adhere to these contracts:

### 5.1 Report Generators (`sdat/reporting/`)
- Must render decisions strictly in the order provided by `MergedOutput.decisions` or grouped by the canonical category taxonomy (`foundation`, `backend`, `database`, `frontend`, etc.).
- Must display all conflict warnings in the diagnostics or telemetry section of the final report.

### 5.2 Scoring Subsystem (`sdat/context/scoring-model.md`)
- The 4-tier health scoring engine calculates repository scores using only the deduplicated `MergedOutput.decisions`.
- Suppressed or superseded decisions are completely omitted from score calculations, preventing double-counting of concept penalties.

### 5.3 AI Enrichment Gateway (`sdat/ai/gateway.py`)
- When generating narrative remediation suggestions, the AI layer consumes only authoritative decisions from `MergedOutput`. It never inspects intermediate or superseded agent outputs.

---

## 6. Edge Cases & Boundary Behaviors

| Scenario | Merger Behavior | Resulting State |
| :--- | :--- | :--- |
| **Empty Agent Outputs** | `merge_decisions([])` receives an empty list. | Returns `MergedOutput(decisions=[], warnings=[])`. |
| **Identical Confidence Tie** | Agent 1 and Agent 2 emit `conf=0.85` for same `concept_id`. | Agent 1's decision is retained; Agent 2's is discarded; no warning is logged. |
| **Missing Evidence Citations** | Agent emits `status="implemented"` with empty evidence list. | Decision is parsed normally, but flagged in quality audit as an evidence deficiency. |
| **Zero Concepts Evaluated** | Agent encounters isolated failure and outputs synthetic fallback decision. | Synthetic decision `agent.{agent_id}.status` is incorporated into `decisions` list for reporting. |

---

## 7. Related Documentation

- [`coordination-protocol.md`](coordination-protocol.md) — Swarm dispatch, concurrency, and task execution lifecycle.
- [`evidence-sharing.md`](evidence-sharing.md) — Structural AST evidence model and cross-agent blackboard facts.
- [`../context/scoring-model.md`](../context/scoring-model.md) — Mathematical calculation of architecture scores from decisions.
- [`../hooks/post-swarm-hook.md`](../hooks/post-swarm-hook.md) — Declarative lifecycle hook intercepting swarm completion and merger output.
