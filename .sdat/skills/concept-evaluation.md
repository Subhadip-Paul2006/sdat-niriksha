# System Design Concept Evaluation Skill Specification

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **System Codename** | NIRĪKṢĀ (*तन्त्रविन्यास-निरीक्षा* — System Design Inspection) |
| **Purpose** | Authoritative technical specification for the SDAT concept evaluation engine, defining smell matching algorithms, decision status determination, architectural confidence scoring, priority ranking, and multi-agent decision reconciliation. |
| **Scope** | `sdat/swarm/merger.py`, `sdat/models.py::Decision`, `sdat/models.py::DecisionStatus`, and concept smell evaluators. |
| **Intended Consumers** | Swarm agent developers, system design auditors, and scoring engine maintainers. |
| **Source References** | `sdat/models.py` (lines 26–115), `sdat/swarm/merger.py` (lines 1–86), `AGENTS.md` (§3, §5, §6). |
| **Relationships** | Follows [`evidence-extraction.md`](evidence-extraction.md); feeds into [`ai-enrichment.md`](ai-enrichment.md) and [`report-rendering.md`](report-rendering.md); guided by [`../templates/agent-output-contract.json`](../templates/agent-output-contract.json). |

---

## 1. Executive Summary & Evaluation Logic

Concept evaluation transforms objective source code observations (`EvidenceFact`s) into authoritative architectural verdicts (`Decision`s). Evaluation occurs within the concurrent execution of specialist swarm agents.

### The Evaluation Contract
Agents evaluate strictly the concepts they own. For each concept, the agent:
1. Filters the blackboard for facts relevant to the concept.
2. Evaluates the facts against the concept's positive signals, negative indicators, and architectural smells.
3. Determines the authoritative status: `implemented`, `missing`, `misconfigured`, or `unknown`.
4. Computes an architectural confidence score ($0.0 \le \text{confidence} \le 1.0$).
5. Assigns an action priority rating (`critical`, `high`, `medium`, `low`, `info`).

```mermaid
flowchart TD
    FACTS["Evidence Facts Bundle (CEM Facts)"] --> AGENT["Specialist Swarm Agent (F-XX / D-XX)"]
    KB["Concept Definition & Smells (KnowledgePack)"] --> AGENT
    AGENT --> MATCH["Smell Matching & Invariant Check"]
    MATCH --> STATUS{"Determine Decision Status"}
    STATUS -- Structural proof present & smells clean --> IMP["implemented"]
    STATUS -- Required pattern absent --> MIS["missing"]
    STATUS -- Pattern present but smell detected --> CFG["misconfigured"]
    STATUS -- Inconclusive evidence --> UNK["unknown / requires_external_evidence"]

    IMP & MIS & CFG & UNK --> CONF["Calculate Architectural Confidence & Priority"]
    CONF --> DECISION["Structured Decision Record"]
    DECISION --> MERGER["Swarm Merger (Conflict Resolution & Deduplication)"]
```

---

## 2. Decision Status Determination Matrix

The evaluation engine adheres to strict structural evidence contracts defined in `sdat/models.py::Decision`:

| Decision Status | Architectural Definition | Evidence Requirements | Required Decision Attributes |
|:---|:---|:---|:---|
| `implemented` | Concept is correctly and safely implemented. | $\ge 1$ concrete `Evidence` item citing file, line, and snippet. | `misconfiguration=null`, `gaps=[]`, `recommendation=null`, `priority="info"` |
| `missing` | Architectural invariant is completely absent. | `evidence=[]` (cannot cite code that does not exist). | `gaps` non-empty list, `recommendation` non-empty string, priority `critical` or `high` |
| `misconfigured` | Concept exists but exhibits dangerous smells or anti-patterns. | $\ge 1$ concrete `Evidence` item citing the misconfigured code. | `misconfiguration` detailed explanation string, `recommendation` fix string, priority `high` or `critical` |
| `unknown` | Signals are ambiguous or conflicting. | Optional evidence items. | Explanatory note detailing ambiguity |
| `requires_external_evidence` | Verification requires runtime or dynamic telemetry (e.g. load test, database metrics). | Structural facts indicating dynamic dependency. | `gaps` specifying required runtime telemetry metrics |

---

## 3. Smell Matching Algorithms

Smell matching compares extracted `EvidenceFact` properties against declared concept anti-patterns:

### Example 1: Cache Without TTL Smell Evaluation
```python
# Pseudo-evaluation logic in caching_agent (F-01):
write_calls = [f for f in evidence if f.kind == EvidenceKind.CALL and f.subject.endswith((".set", ".put", ".setex"))]

if not write_calls:
    if not cache_client_imports:
        return Decision(status=DecisionStatus.MISSING, gaps=["No caching library detected"], recommendation="Implement Redis caching for hot paths.")
    return Decision(status=DecisionStatus.UNKNOWN)

unexpiring_writes = [f for f in write_calls if f.ttl_observed is False]

if unexpiring_writes:
    return Decision(
        status=DecisionStatus.MISCONFIGURED,
        confidence=0.92,
        priority=Priority.HIGH,
        evidence=[Evidence(file=f.file_path, line=f.line_range[0], snippet=f.snippet)],
        misconfiguration="Cache writes observed without explicit TTL expiration (risk of memory exhaustion and stale reads).",
        recommendation="Provide explicit TTL (e.g. ex=3600) on all cache write operations.",
    )

return Decision(
    status=DecisionStatus.IMPLEMENTED,
    confidence=0.95,
    priority=Priority.INFO,
    evidence=[Evidence(file=write_calls[0].file_path, line=write_calls[0].line_range[0], snippet=write_calls[0].snippet)],
)
```

---

## 4. Architectural Confidence Scoring

Architectural confidence represents the evaluator's degree of certainty that the verdict accurately reflects the true system behavior:

- **High Confidence ($0.85 \le \text{confidence} \le 1.0$):**
  Supported by explicit structural facts (call graph invocations, direct configuration values, constructor parameters).
- **Medium Confidence ($0.65 \le \text{confidence} < 0.85$):**
  Supported by indirect evidence (package dependency plus helper functions, but missing direct call site tracing).
- **Low Confidence ($\text{confidence} < 0.65$):**
  Weak hints, identifier names, or ambiguous control flow.

*Note on Invariant:* Agent architectural `confidence` is distinct from scanner `extraction_confidence`. A scanner may have 1.0 confidence in a syntax node, while an agent has 0.7 confidence in its architectural adequacy.

---

## 5. Merger & Multi-Agent Conflict Resolution

When multiple concurrent agents emit decisions during Stage 4, the Swarm Merger (`sdat/swarm/merger.py`) synthesizes them deterministically:

1. **Deduplication:** Groups decisions by `concept_id`.
2. **Owning Agent Priority:**
   If agent $A$ and agent $B$ both evaluate `foundation.caching`, the merger checks the Knowledge Base `owning_agent`. The declared owner's decision is authoritative.
3. **Confidence Tie-Breaker:**
   If ownership is ambiguous, the decision with higher confidence is selected.
4. **Conflict Warning Logging:**
   Whenever an agent's decision is superseded or overridden, the merger logs a structured warning into `AuditResult.warnings`.
5. **Fallback Agent Resolution:**
   Any detected concepts unclaimed by specialized agents are routed to fallback agent `F-99`.
