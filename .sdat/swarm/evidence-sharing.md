# SDAT Swarm Evidence Sharing & Blackboard Architecture

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **System Codename** | NIRĪKṢĀ (*तन्त्रविन्यास-निरीक्षा* — System Design Inspection) |
| **Purpose** | Define the Common Evidence Model (CEM) for swarm agents, AST fact structures, cross-agent blackboard sharing, content-hashed task caching, and evidence immutability. |
| **Primary Responsibility** | Establish the authoritative specification for how structural evidence facts are modeled, shared across concurrent agents, and deterministically cached. |
| **Intended Consumers** | Scanner developers, agent authors, caching engineers, and security auditors. |
| **Scope** | `sdat/models.py`, `sdat/swarm/orchestrator.py`, `sdat/cache/store.py`. |
| **Source References** | `sdat/models.py` (lines 138–245), `sdat/swarm/orchestrator.py` (lines 136–164), `sdat/cache/store.py` (lines 1–85), `TRD.md` (§3). |
| **Relationships** | Coordinates with [`coordination-protocol.md`](coordination-protocol.md), [`merger-resolution.md`](merger-resolution.md); referenced by [`../context/evidence-model.md`](../context/evidence-model.md), [`../instructions/scanner-integrity.md`](../instructions/scanner-integrity.md), and [`../../SDAT_AI.md`](../../SDAT_AI.md). |

---

## 1. Executive Summary & The Blackboard Pattern

SDAT decouples source code AST parsing from architectural rule evaluation using an immutable **Blackboard Pattern**. Instead of allowing individual agents to parse source files on disk repeatedly, SDAT's multi-language scanner subsystem analyzes the target codebase once during Stage 2, populating a shared, in-memory repository of strongly typed facts known as the **Common Evidence Model (CEM)**.

### Core Invariants of Evidence Sharing
1. **Facts Are Objective Observations:** An `EvidenceFact` carries no `concept_id` and makes no architectural judgments. It represents a concrete, verifiable structural observation (e.g., an import statement, function invocation, class inheritance, or configuration key).
2. **Strict Fact Immutability:** All evidence data structures are frozen dataclasses (`frozen=True`). Agents read from the blackboard concurrently without locks or data race hazards, and cannot mutate facts.
3. **Names Are Clues, Behavior Is Evidence:** Identifier hints, variable names, and filenames are treated as weak corroborating hints only (`extraction_confidence` vs architectural `confidence`), never as conclusive proof of architectural capability.
4. **Deterministic Task Deduplication:** Swarm task caching uses content-based cryptographic hashing of all evidence facts, ensuring agents re-execute only when underlying code facts change.

```mermaid
flowchart TD
    subgraph STAGE2["Stage 2: Multi-Language AST Scanners"]
        PY["Python Scanner<br/>(tree-sitter / ast)"]
        TS["TypeScript Scanner<br/>(tree-sitter)"]
        GO["Go / Rust Scanners"]
    end

    subgraph BLACKBOARD["Stage 3: Common Evidence Model (CEM) Blackboard"]
        FACTS["project_context['evidence_facts']<br/>tuple[EvidenceFact, ...]<br/>(frozen=True, concept-agnostic)"]
        BUNDLES["project_context['bundles']<br/>list[EvidenceBundle]<br/>(pre-correlated by concept)"]
    end

    subgraph CACHE["Swarm Content-Hashed Cache"]
        HASH["_compute_task_cache_key()<br/>SHA-256 of fact tokens + target_root"]
        STORE["ContentCache<br/>(sdat/cache/store.py)"]
    end

    subgraph SWARM["Stage 4: Concurrent Swarm Agents (Read-Only)"]
        A1["Agent F-01<br/>Foundation Architect"]
        A2["Agent D-01<br/>Backend Specialist"]
        A3["Agent D-10<br/>Data Architect"]
    end

    PY & TS & GO --> FACTS
    FACTS --> BUNDLES
    FACTS --> HASH
    BUNDLES --> HASH
    HASH --> STORE
    FACTS -.->|Immutable Read| A1
    FACTS -.->|Immutable Read| A2
    FACTS -.->|Immutable Read| A3
    STORE -.->|Cache Hit / Miss| A1 & A2 & A3
```

---

## 2. The `EvidenceFact` Data Model

The atomic unit of architectural evidence is `sdat.models.EvidenceFact`. It captures AST and configuration facts in a language-agnostic schema:

```python
@dataclass(frozen=True)
class EvidenceFact:
    kind: EvidenceKind
    subject: str                         # Target symbol/module/key (e.g. 'redis', 'retry')
    language: str                        # 'python', 'typescript', 'go', etc.
    file_path: Path
    line_range: tuple[int, int] | None
    snippet: str                         # Verbatim source code snippet (<= 200 chars)
    scope: str | None = None             # Enclosing function or class name
    call_target: str | None = None       # Resolved/qualified call target
    call_args_schema: str | None = None  # Summary of arguments passed
    parent_symbol: str | None = None     # Base class or decorated symbol
    value_observed: str | None = None    # Config or constant value
    value_schema: str | None = None      # Type/format of observed value
    extraction_confidence: float = 1.0   # Scanner certainty (not architectural verdict)
    identifier_hints: tuple[str, ...] = field(default_factory=tuple)
    framework: str | None = None         # 'fastapi', 'express', etc.
    library: str | None = None           # 'tenacity', 'redis-py', etc.
    ttl_observed: bool | None = None
    retry_count_observed: int | None = None
    timeout_observed: bool | None = None
    circuit_breaker_threshold: int | None = None
```

### 2.1 Canonical Evidence Kinds (`EvidenceKind`)
The `kind` field partitions observations into rigorous semantic categories:

| Category | `EvidenceKind` Values | Description |
| :--- | :--- | :--- |
| **Structural** | `IMPORT`, `CALL`, `DECORATOR`, `INHERITANCE`, `INSTANTIATION`, `ANNOTATION` | AST structure: library imports, method calls, class hierarchies, decorators. |
| **Behavioral** | `CONTROL_FLOW`, `ASYNC_PATTERN`, `CONCURRENCY` | Control structures: retry loops, async/await, worker pools, threading. |
| **Configuration** | `CONFIG_KEY`, `ENV_VAR` | Configuration variables in YAML, JSON, `.env`, or configuration code. |
| **Data & Storage** | `DB_QUERY`, `SCHEMA_DEF`, `MIGRATION` | SQL statements, ORM model definitions, migration scripts. |
| **Architecture** | `DEPENDENCY`, `FRAMEWORK_MARKER`, `ARCHITECTURE_PATTERN` | Manifest package dependencies (`pyproject.toml`, `package.json`), entry points. |
| **Explicit Absence** | `ABSENT_PATTERN` | Verifiably absent required safeguards (e.g., no timeout parameter on HTTP call). |
| **Runtime / External** | `RUNTIME_TELEMETRY`, `METRIC_OBSERVATION`, `LOAD_TEST_RESULT` | External live telemetry, APM traces, latency measurements. |

### 2.2 Immutability Guarantees
In `EvidenceFact.__post_init__()`, fields are normalized to immutable primitives:
- `line_range` is coerced to a frozen `tuple[int, int]`.
- `file_path` is normalized to `pathlib.Path`.
- `identifier_hints` is coerced to a frozen `tuple[str, ...]`.
Any attempt by an agent or hook to perform `fact.subject = "new"` raises `dataclasses.FrozenInstanceError`.

---

## 3. Content-Based Task Caching Subsystem

To eliminate redundant evaluations during incremental audits, `SwarmOrchestrator` implements deterministic task deduplication via `ContentCache` (`sdat/cache/store.py`).

### 3.1 Task Cache Key Derivation (`_compute_task_cache_key`)
The cache key is sensitive to the exact contents of all evidence facts, pre-correlated bundles, and target workspace path:

```python
def _compute_task_cache_key(self, agent_id: str, project_context: dict[str, Any]) -> str:
    facts = project_context.get("evidence_facts", [])
    fact_tokens: list[str] = []
    for f in facts:
        if hasattr(f, "kind"):
            kind_val = getattr(f.kind, "value", str(f.kind))
            snippet_hash = ContentCache.hash_content(getattr(f, "snippet", ""))[:12]
            fact_tokens.append(f"{f.file_path}:{f.line_range}:{kind_val}:{f.subject}:{snippet_hash}")
        elif isinstance(f, dict):
            snippet_hash = ContentCache.hash_content(str(f.get("snippet", "")))[:12]
            fact_tokens.append(f"{f.get('file_path')}:{f.get('line_range')}:{f.get('kind')}:{f.get('subject')}:{snippet_hash}")

    fact_tokens.sort()
    facts_digest = ContentCache.hash_content("\n".join(fact_tokens))

    bundle_tokens: list[str] = []
    for bundle in project_context.get("bundles", []):
        concept_id = getattr(bundle, "concept_id", "")
        for fact in getattr(bundle, "facts", ()):
            snippet_hash = ContentCache.hash_content(getattr(fact, "snippet", ""))[:12]
            kind = getattr(getattr(fact, "kind", ""), "value", getattr(fact, "kind", ""))
            bundle_tokens.append(
                f"{concept_id}:{fact.file_path}:{fact.line_range}:{kind}:{fact.subject}:{snippet_hash}"
            )
    bundles_digest = ContentCache.hash_content("\n".join(sorted(bundle_tokens)))
    target_root = str(project_context.get("target_root", ""))
    payload = f"{agent_id}:{target_root}:{facts_digest}:{bundles_digest}"
    return f"agent_task_{ContentCache.hash_content(payload)}"
```

### 3.2 Cache Invalidation & Salt Invariants
1. **Fact Mutation:** If even a single byte changes in a source file affecting a snippet or line range, `facts_digest` changes, invalidating the cache key automatically.
2. **Agent Identity:** The cache key is prefixed with `agent_id`, preventing cross-agent cache collisions.
3. **Workspace Isolation:** The absolute `target_root` is included, preventing cross-project pollution.
4. **Secret Sanitization:** Before cache persistence, `ContentCache` scrubs regex patterns matching API tokens, private keys (`PEM`), and passwords, preventing accidental credential storage in `.sdat_cache/`.

---

## 4. Evidence Citation & Verification Protocol

When an agent emits an architectural decision (`Decision`), it must cite verified structural facts from the blackboard.

### 4.1 Citation Rules (`AGENTS.md` §5)
1. **Mandatory Citations:** Every `implemented` or `misconfigured` verdict MUST include at least one concrete evidence entry containing:
   - `file`: Path to the source file relative to `target_root`.
   - `line`: Specific integer line number where the AST fact was observed.
   - `snippet`: Verbatim source code extract ($\le 200$ characters).
   - `note`: Architectural commentary explaining why this snippet constitutes proof.
2. **Prohibition of Hallucinated Citations:** An agent must NEVER invent file paths or line numbers. Citing a file that does not exist in `project_context["evidence_facts"]` is a critical auditor violation.
3. **Weak vs Strong Corroboration:**
   - **Weak:** `identifier_hints=("cache",)` or filename `cache_service.py`.
   - **Strong:** `EvidenceKind.CALL` targeting `redis.Redis.set` with explicit `ex=300` TTL argument.
   - High architectural confidence ($>0.8$) requires strong structural evidence.

---

## 5. Security & Threat Boundaries

1. **Read-Only Memory Access:** The blackboard exists entirely in process memory. Swarm agents are granted read-only access to facts and have no filesystem write handles to the target codebase.
2. **No Data Leakage Across Runs:** In multi-tenant environments or CI servers using `--isolate-runs`, cache keys incorporate randomized session run IDs to guarantee complete isolation.
3. **Zero Dynamic Code Execution:** AST facts are extracted statically. At no point during evidence sharing is target code executed, evaluated, or imported into the Python runtime.

---

## 6. Related Documentation

- [`coordination-protocol.md`](coordination-protocol.md) — Swarm dispatch, concurrency, and task execution.
- [`merger-resolution.md`](merger-resolution.md) — Multi-agent decision synthesis and conflict resolution.
- [`../context/evidence-model.md`](../context/evidence-model.md) — Deep-dive Common Evidence Model specification.
- [`../instructions/scanner-integrity.md`](../instructions/scanner-integrity.md) — AST scanner guarantees and snippet extraction rules.
