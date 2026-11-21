# Post-Scan Lifecycle Hook Specification

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **System Codename** | NIRĪKṢĀ (*तन्त्रविन्यास-निरीक्षा* — System Design Inspection) |
| **Purpose** | Audit raw AST fact extraction counts, enforce `EvidenceFact` schema conformance, verify snippet length constraints, and validate cache efficiency and aggregation fidelity. |
| **Hook Identifier** | `HOOK-02:POST-SCAN` |
| **Interception Point** | Stage 2 & Stage 3 Boundary (Scanner Completion & Evidence Aggregation) |
| **Target Events** | `ScannerCompleteEvent`, `EvidenceAggregationEvent` (`sdat/events.py`) |
| **Primary Responsibility** | Audit raw AST fact extraction counts, enforce `EvidenceFact` schema conformance, verify snippet length constraints, and validate cache efficiency and aggregation fidelity. |
| **Intended Consumers** | AST scanner developers, evidence aggregation engineers, QA auditors, and performance engineers. |
| **Scope** | `sdat/scanner/`, `sdat/orchestrator.py` (lines 280–350), `sdat/events.py`, `sdat/models.py`. |
| **Source References** | `sdat/events.py` (lines 36–48), `sdat/models.py` (lines 143–245), `sdat/orchestrator.py` (lines 310–350), `TRD.md` (§3.2). |
| **Relationships** | Follows [`pre-scan-hook.md`](pre-scan-hook.md); precedes [`pre-swarm-hook.md`](pre-swarm-hook.md); referenced by [`../context/evidence-model.md`](../context/evidence-model.md) and [`../../SDAT_AI.md`](../../SDAT_AI.md). |

---

## 1. Executive Summary & Hook Purpose

The **Post-Scan Hook (`HOOK-02`)** establishes the declarative verification boundary between Stage 2 (Multi-Language AST Scanning) and Stage 4 (Swarm Agent Evaluation). Its single responsibility is ensuring that the extracted facts on the blackboard represent genuine, well-formed structural observations derived directly from target source code.

In static analysis pipelines, broken tree-sitter parsers, syntax errors in target codebases, or scanner bugs can produce empty fact sets, truncated snippets, or malformed data structures. The Post-Scan Hook audits these metrics before swarm agents consume evidence, preventing downstream agents from making erroneous verdicts based on defective scanner output.

```mermaid
flowchart TD
    S2_DONE["Stage 2 Scanners Complete<br/>(Python, TS, Go, Rust)"] --> EVT_SC["Emit ScannerCompleteEvent<br/>(language, files_scanned, facts_extracted, duration_ms)"]

    EVT_SC --> AUDIT_FACTS{"Audit Fact Extraction<br/>facts_extracted >= 0?"}
    AUDIT_FACTS -- Yes --> VAL_SCHEMA["Validate EvidenceFact Schema<br/>- kind is valid EvidenceKind<br/>- snippet <= 200 chars<br/>- file_path is relative Path<br/>- line_range is tuple[int, int]"]

    VAL_SCHEMA --> S3_AGG["Stage 3: EvidenceAggregator.correlate() & aggregate()"]
    S3_AGG --> EVT_AGG["Emit EvidenceAggregationEvent<br/>(total_raw_facts, correlated_facts, bundles_created)"]

    EVT_AGG --> AUDIT_RATIO{"Audit Correlation Ratio<br/>correlated_facts <= total_raw_facts?"}
    AUDIT_RATIO -- Valid --> PASS_SWARM(["Proceed to Stage 4: Swarm Dispatch"])
    AUDIT_RATIO -- Anomaly --> WARN_LOG["Record Telemetry Anomaly Warning"]
    WARN_LOG --> PASS_SWARM
```

---

## 2. Intercepted Events & Payload Contracts

The Post-Scan Hook intercepts two immutable event classes defined in `sdat/events.py`:

### 2.1 `ScannerCompleteEvent`
Emitted by `sdat/orchestrator.py` immediately after an individual language scanner completes scanning its discovered candidate files:
```python
@dataclass(frozen=True)
class ScannerCompleteEvent:
    language: str           # Language identifier (e.g. 'python', 'typescript', 'go')
    files_scanned: int      # Count of successfully parsed source files
    facts_extracted: int    # Total raw EvidenceFact instances generated
    duration_ms: float      # Elapsed scanning duration in milliseconds
```

### 2.2 `EvidenceAggregationEvent`
Emitted upon completing fact correlation, deduplication, and concept bundle synthesis in `EvidenceAggregator`:
```python
@dataclass(frozen=True)
class EvidenceAggregationEvent:
    total_raw_facts: int    # Cumulative raw facts extracted across all active scanners
    correlated_facts: int   # Deduplicated, normalized facts preserved for evaluation
    bundles_created: int    # Count of concept-aligned EvidenceBundle instances assembled
```

---

## 3. Mandatory Invariants & Validation Checks

Any compliance audit or observer monitoring the Post-Scan boundary MUST verify the following four invariant checks:

### Check 1: Fact Extraction Completeness & Zero-Fact Auditing
- **Requirement:** If a target repository contains verified, eligible source files for a given active language scanner (`files_scanned > 0`), the scanner must extract structural facts unless the files are completely empty.
- **Verification Rule:** If `files_scanned > 5` and `facts_extracted == 0`, the hook flags a `ScannerZeroFactsWarning`. This alerts maintainers that grammar rules, parser queries, or AST node walkers may have failed to match target idioms.

### Check 2: Schema Conformance & Snippet Length Cap
- **Requirement:** Every extracted fact MUST strictly adhere to the `EvidenceFact` dataclass contract (`sdat/models.py`).
- **Snippet Length Constraint:** `len(fact.snippet) <= 200` characters. Verbatim snippet extraction must never inject unbounded file blocks into memory or reports.
- **Verification Assertions:**
  ```python
  assert isinstance(fact.kind, EvidenceKind), f"Invalid kind: {fact.kind}"
  assert fact.line_range is None or (len(fact.line_range) == 2 and fact.line_range[0] <= fact.line_range[1])
  assert len(fact.snippet) <= 200, f"Snippet exceeded 200 chars: {len(fact.snippet)}"
  assert 0.0 <= fact.extraction_confidence <= 1.0, f"Invalid extraction confidence: {fact.extraction_confidence}"
  ```

### Check 3: Scanner Fault Isolation
- **Requirement:** An unhandled exception during parsing of a single malformed source file must never terminate the entire scan.
- **Orchestration Specification (`sdat/orchestrator.py`):**
  - Scanner file processing is wrapped in a file-level `try/except Exception as exc:` block.
  - Failures record telemetry via `telemetry.record_agent_failure(f"scanner_{scanner.language_id}", str(exc))`.
  - The scanner continues processing remaining candidate files without crashing.

### Check 4: Cache Hit Ratio & File-Hash Integrity
- **Requirement:** When caching is enabled (`enable_cache=True`), files whose SHA-256 hash has not changed must resolve from cache without triggering tree-sitter AST re-parsing.
- **Verification Metric:** `cache_hit_ratio = cached_files / total_files`. Telemetry logs cache hits to ensure incremental audits achieve sub-second execution times.

---

## 4. Evidence Aggregation & Bundle Integrity

During Stage 3, `EvidenceAggregator` consolidates raw facts:
1. **Deduplication:** Redundant observations across overlapping parser rules are deduplicated.
2. **Correlation:** Related facts (e.g., an import of `redis` and a subsequent `client.set()` invocation) are correlated via shared symbol scopes.
3. **Fidelity Invariant:**
   $$\text{correlated\_facts} \le \text{total\_raw\_facts}$$
   The count of correlated facts must never exceed the total raw facts extracted. Any inflation indicates a duplication bug in the aggregator.

---

## 5. Error Handling & Diagnostic Signals

| Diagnostic Condition | Severity | System Response | Telemetry Action |
| :--- | :--- | :--- | :--- |
| Single file AST parse failure | Low | Skip file, continue scan | Logged in `telemetry.failed_agents` with filename |
| All files produce 0 facts | Medium | Complete scan, emit warning | Warning added to `AuditManifest.warnings` |
| Snippet exceeds 200 chars | High | Truncate to 197 chars + `...` | Warning logged to parser debug stream |
| Corrupted cache entry | Low | Invalidate key, re-scan file | Cache entry overwritten with fresh parse |

---

## 6. Related Documentation

- [`README.md`](README.md) — Master hooks architecture overview.
- [`pre-scan-hook.md`](pre-scan-hook.md) — Preceding workspace validation hook.
- [`pre-swarm-hook.md`](pre-swarm-hook.md) — Downstream swarm dispatch validation hook.
- [`../context/evidence-model.md`](../context/evidence-model.md) — Common Evidence Model (CEM) specification.
- [`../instructions/scanner-integrity.md`](../instructions/scanner-integrity.md) — AST scanner integrity and extraction standards.
