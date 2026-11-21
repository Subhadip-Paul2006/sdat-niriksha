# Canonical Evidence Model (CEM) Specification

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **Codename** | NIRĪKṢĀ Phase 0 |
| **Purpose** | Establish the authoritative specification for the Canonical Evidence Model (CEM), `EvidenceFact` dataclass schemas, `EvidenceKind` taxonomy, and extraction confidence semantics. |
| **Single Responsibility** | Define the objective, concept-agnostic structural observation model that completely decouples code scanning from architectural evaluation. |
| **Intended Consumers** | Scanner developers, AST parser maintainers, evidence aggregator authors, specialist agents, and test authors. |
| **Scope** | `sdat/models.py`, `sdat/scanners/`, `sdat/evidence/`, and swarm blackboard structures. |
| **Source References** | `sdat/models.py`, `sdat/evidence/aggregator.py`, `docs/architecture/evidence-model.md`, `AI_INSTRUCTIONS.md` Rule 33. |
| **Related Documents** | [`.sdat/guardrails/anti-hallucination.md`](../guardrails/anti-hallucination.md), [`.sdat/context/system-architecture.md`](system-architecture.md), [`.sdat/templates/evidence-fact-contract.json`](../templates/evidence-fact-contract.json). |

---

## 1. The CEM Architectural Decoupling

In legacy static analysis architectures, code scanners directly emitted architectural conclusions (e.g., flagging "caching missing" or "circuit breaker present"). This created tight, fragile coupling between syntax parsers and high-level architectural theories, making cross-language auditing brittle.

SDAT completely separates **Observation** from **Judgment** through the **Canonical Evidence Model (CEM)**:

```
┌────────────────────────────────────────────────────────┐
│ 1. AST Code Scanners (Python, TS, Go, Rust, Java, etc.)│
│    Extract objective syntactic facts without bias.     │
├────────────────────────────────────────────────────────┤
│ 2. Canonical Evidence Model (CEM)                      │
│    list[EvidenceFact] — typed, immutable, normalized.  │
├────────────────────────────────────────────────────────┤
│ 3. Specialist Swarm Agents (F-XX & D-XX)               │
│    Apply KnowledgePack rules & smells to emit Decisions│
└────────────────────────────────────────────────────────┘
```

> **The Core Rule:** An `EvidenceFact` represents an objective, verifiable observation in the code (e.g. an import, function call, decorator, or config setting). It deliberately carries **no `concept_id`** and makes **no architectural verdict**.

---

## 2. Canonical Enumerations

### 2.1 `EvidenceKind`
Defined in `sdat/models.py`:

```python
class EvidenceKind(str, Enum):
    # Structural AST Observations
    IMPORT = "import"                     # Module or package import (e.g. 'redis', 'pybreaker')
    CALL = "call"                         # Function or method invocation (e.g. 'client.set')
    DECORATOR = "decorator"               # Decorator applied to function/class (e.g. '@retry')
    INHERITANCE = "inheritance"           # Base class declaration in class definition
    INSTANTIATION = "instantiation"       # Class or object instantiation (e.g. 'redis.Redis()')
    ANNOTATION = "annotation"             # Type hint or structural annotation

    # Behavioral & Control Flow
    CONTROL_FLOW = "control_flow"         # Loop, try/except/retry, fallback branch
    ASYNC_PATTERN = "async_pattern"       # Async/await, coroutine, event loop interaction
    CONCURRENCY = "concurrency"           # Threads, multiprocessing, worker channels

    # Configuration & Environment
    CONFIG_KEY = "config_key"             # Key-value declaration in settings/config files
    ENV_VAR = "env_var"                   # Environment variable access or definition

    # Data & Storage
    DB_QUERY = "db_query"                 # SQL statement, ORM query, transaction block
    SCHEMA_DEF = "schema_def"             # DB model, migration table, Pydantic/Zod schema
    MIGRATION = "migration"               # Schema migration step

    # Architecture & Manifest
    DEPENDENCY = "dependency"             # Manifest package dependency (pyproject.toml, package.json)
    FRAMEWORK_MARKER = "framework_marker" # Sentinel file or framework-specific boilerplate
    ARCHITECTURE_PATTERN = "architecture_pattern"

    # Explicit Absence
    ABSENT_PATTERN = "absent_pattern"     # Explicitly verified absence of required safeguard

    # Runtime & Telemetry
    RUNTIME_TELEMETRY = "runtime_telemetry"
    METRIC_OBSERVATION = "metric_observation"
    LOAD_TEST_RESULT = "load_test_result"

    # Backward Compatibility
    LEGACY_SIGNAL = "legacy_signal"
```

### 2.2 `EvidenceSourceType`
Classifies the provenance of observed or required evidence:
- `STATIC_CODE`: Source AST, symbols, calls, imports, control flow branches.
- `CONFIGURATION`: Config files, environment variables, YAML/JSON parameter settings.
- `DECLARED_ARCHITECTURE`: Infrastructure-as-code, Dockerfiles, Kubernetes manifests, HLD/LLD documents.
- `RUNTIME_TELEMETRY`: External live metrics, APM telemetry, P99 latencies, pool load.

---

## 3. The `EvidenceFact` Dataclass Contract

The atomic building block of the CEM is the immutable `EvidenceFact` dataclass in `sdat/models.py`:

```python
@dataclass(frozen=True)
class EvidenceFact:
    kind: EvidenceKind
    subject: str                         # Target symbol/module/key (e.g. 'redis', 'retry')
    language: str                        # 'python', 'typescript', 'go', 'rust', etc.
    file_path: Path                      # Path to source file relative to target root
    line_range: tuple[int, int] | None   # (start_line, end_line)
    snippet: str                         # Verbatim source code snippet (<= 200 chars)
    scope: str | None = None             # Enclosing function or class name
    call_target: str | None = None       # Resolved/qualified call target
    call_args_schema: str | None = None  # Summary of arguments passed
    parent_symbol: str | None = None     # Base class or decorated symbol
    value_observed: str | None = None    # Config or constant value
    value_schema: str | None = None      # Type/format of observed value
    extraction_confidence: float = 1.0   # Scanner extraction certainty (0.0 to 1.0)
    identifier_hints: tuple[str, ...] = ()# Weak corroborating hints only
    framework: str | None = None         # 'fastapi', 'express', 'gin', etc.
    library: str | None = None           # 'tenacity', 'redis-py', 'pino', etc.
    ttl_observed: bool | None = None     # True if explicit TTL parameter was parsed
    retry_count_observed: int | None = None
    timeout_observed: bool | None = None
    circuit_breaker_threshold: int | None = None
```

### Post-Init Invariants & Normalization
1. **Type Normalization:** Automatically coerces `file_path` to `pathlib.Path`, `line_range` to a tuple, and `identifier_hints` to an immutable tuple.
2. **Snippet Clamping:** Any snippet exceeding 200 characters is deterministically clamped to `snippet[:200]` to avoid prompt token explosion.
3. **Extraction Confidence Validation:** Enforces `0.0 <= extraction_confidence <= 1.0`, raising `ValueError` on violations.

---

## 4. Confidence Semantics: Extraction vs Architectural

SDAT rigorously separates syntactic extraction certainty from architectural judgment certainty:

```
┌────────────────────────────────────────────────────────┐
│ extraction_confidence (on EvidenceFact)                │
│ "How certain is the AST scanner that this code snippet │
│  matches the syntactic pattern?"                       │
│  - 1.0: Precise AST visitor node match                 │
│  - 0.8: Unambiguous regex/token stream match           │
│  - 0.5: Weak heuristic or dynamic call pattern         │
├────────────────────────────────────────────────────────┤
│ confidence (on Decision)                               │
│ "How certain is the specialist agent that the system   │
│  implements, misses, or misconfigures the concept?"    │
│  - 0.95: Full structural proof with validated params   │
│  - 0.85: Library imported and called, params default   │
│  - 0.40: Import present but call graph unobserved      │
└────────────────────────────────────────────────────────┘
```

---

## 5. Fact Deduplication & Aggregation (`sdat/evidence/aggregator.py`)

The `EvidenceAggregator` consolidates facts extracted across multiple files and scanner workers:
- **Deduplication Key:** `(file_path, line_range, kind, subject, call_target)`
- **Indexing:** Indexes facts by `kind`, `language`, and `library` to enable $O(1)$ blackboard lookups during agent execution.
- **Legacy Signal Bridge:** Converts `EvidenceFact`s into legacy `Signal` instances for backward compatibility with v0.3 agents while preserving full provenance.
