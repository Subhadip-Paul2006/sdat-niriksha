# Common Evidence Model Extraction Skill Specification

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **System Codename** | NIRĪKṢĀ (*तन्त्रविन्यास-निरीक्षा* — System Design Inspection) |
| **Purpose** | Authoritative technical specification for the Common Evidence Model (CEM) transformation pipeline, defining the normalization of raw AST symbols into immutable, strongly-typed EvidenceFact instances, fact bounding rules, and confidence scoring algorithms. |
| **Scope** | `sdat/models.py::EvidenceFact`, `sdat/models.py::EvidenceKind`, `sdat/evidence/aggregator.py`, and `context/evidence-model.md`. |
| **Intended Consumers** | AST scanner developers, evidence aggregation engineers, and swarm agent authors. |
| **Source References** | `sdat/models.py` (lines 143–281), `sdat/evidence/aggregator.py` (lines 1–250), `templates/evidence-fact-contract.json`. |
| **Relationships** | Follows [`ast-scanning.md`](ast-scanning.md); feeds into [`concept-evaluation.md`](concept-evaluation.md); verified by [`../templates/evidence-fact-contract.json`](../templates/evidence-fact-contract.json). |

---

## 1. Executive Summary & Extraction Philosophy

The Common Evidence Model (CEM) serves as SDAT's universal factual substrate. While AST scanners operate across 7 distinct language syntaxes, the evidence extraction skill normalizes raw language-specific syntax nodes into concept-agnostic, immutable, strongly-typed `EvidenceFact` records.

### Core CEM Invariants:
1. **Zero Architectural Judgment:** An `EvidenceFact` records strictly *what exists* in the source code. It carries NO `concept_id`, makes NO determination of correctness, and assigns no severity rating.
2. **Deterministic Immutability:** Facts are frozen dataclasses (`@dataclass(frozen=True)`). Once extracted, a fact cannot be mutated, overridden, or deleted.
3. **Strict Bounding:** Source snippets are strictly capped at 200 characters to prevent memory bloating and ensure privacy.
4. **Verifiable Traceability:** Every fact preserves precise line numbers and relative file paths, enabling human auditors to independently inspect the source line.

```mermaid
flowchart TD
    AST["Raw Language AST Node (e.g. Call, Import, Class)"] --> EXTRACT["Evidence Extraction Logic"]
    EXTRACT --> NORM["Normalize to Common Evidence Model (CEM)"]
    NORM --> BOUND["Snippet Bounding (<=200 chars) & Confidence Scoring"]
    BOUND --> FACT["Immutable EvidenceFact Instance"]
    FACT --> AGGREGATOR["Evidence Aggregator & Swarm Blackboard"]
```

---

## 2. The EvidenceKind Typology

SDAT classifies code observations into 21 strongly-typed `EvidenceKind` enum categories (`sdat/models.py`):

| EvidenceKind | Description | Typical Syntactic Origin |
|:---|:---|:---|
| `IMPORT` | External or internal module dependency import | `import redis`, `import { retry } from 'tenacity'` |
| `CALL` | Direct function, method, or constructor invocation | `requests.get(url)`, `client.set(k, v)` |
| `DECORATOR` | Function, method, or class syntactic decorator | `@circuit_breaker(failure_threshold=5)` |
| `INHERITANCE` | Base class specialization or interface implementation | `class UserService(BaseService):` |
| `INSTANTIATION` | Object constructor allocation | `client = Redis(host='localhost')` |
| `ANNOTATION` | Type annotation or framework metadata marker | `@Autowired`, `@Injectable()` |
| `CONTROL_FLOW` | Branching, loop, or error handling structure | `try ... except`, `while retry_count < 3:` |
| `ASYNC_PATTERN` | Asynchronous execution primitive | `async def`, `await`, `Promise.all()` |
| `CONCURRENCY` | Multi-threading, multi-processing, or worker pool | `ThreadPoolExecutor(max_workers=4)` |
| `CONFIG_KEY` | Key-value application or infrastructure configuration | `CACHE_TTL = 3600`, `timeout: 30` |
| `ENV_VAR` | Environment variable lookup | `os.getenv("DATABASE_URL")` |
| `DB_QUERY` | Raw SQL statement or ORM query method | `db.session.query(User).filter(...)` |
| `SCHEMA_DEF` | Database schema or data structure declaration | `Base.metadata.create_all()` |
| `MIGRATION` | Schema migration script | `alembic/versions/*.py` |
| `DEPENDENCY` | Package manifest dependency entry | `requirements.txt`, `package.json` |
| `FRAMEWORK_MARKER` | Framework identity marker | `FastAPI()`, `express()`, `SpringApplication` |
| `ARCHITECTURE_PATTERN`| Recognized high-level structural pattern | Hexagonal port/adapter, CQRS handler |
| `ABSENT_PATTERN` | Synthesized absence of required resilience pattern | External HTTP call lacking timeout parameter |
| `RUNTIME_TELEMETRY` | Live metric observation | Memory usage, request latency |
| `METRIC_OBSERVATION` | Performance benchmark telemetry | Throughput measurement |
| `LOAD_TEST_RESULT` | Stress or load testing output | RPS at p99 latency |

---

## 3. The EvidenceFact Data Contract

Every extracted observation maps to the frozen `EvidenceFact` dataclass matching `.sdat/templates/evidence-fact-contract.json`:

```python
@dataclass(frozen=True)
class EvidenceFact:
    kind: EvidenceKind
    subject: str                                  # Target symbol or module (e.g. "redis.Redis.set")
    language: str                                 # "python", "typescript", "go", "rust", etc.
    file_path: Path                               # Relative path to source file
    line_range: tuple[int, int] | None            # [start_line, end_line] (1-indexed)
    snippet: str                                  # Source code context (capped at 200 chars)
    scope: str | None = None                      # Enclosing function or class name
    call_target: str | None = None                # Canonical callable symbol
    call_args_schema: str | None = None           # Positional/keyword argument signature
    parent_symbol: str | None = None              # Enclosing class or module symbol
    value_observed: str | None = None             # Literal configuration or parameter value
    value_schema: str | None = None               # Inferred data type schema
    extraction_confidence: float = 1.0            # Syntactic extraction certainty (0.0 to 1.0)
    identifier_hints: tuple[str, ...] = ()        # Substring hints (e.g. ("cache", "redis"))
    framework: str | None = None                  # Associated framework (e.g. "fastapi")
    library: str | None = None                    # Associated library (e.g. "redis-py")
    ttl_observed: bool | None = None              # True if TTL parameter observed on write
    retry_count_observed: int | None = None       # Max retry attempt count if configured
    timeout_observed: bool | None = None          # True if timeout duration parameter present
    circuit_breaker_threshold: int | None = None  # Breaker trip threshold count
```

### Fact Normalization & Transformation Pipeline

1. **Snippet Bounding:**
   If a raw source code snippet exceeds 200 characters, the extractor truncates it safely with an ellipsis (`...`) ensuring `len(snippet) <= 200`.

2. **Extraction Confidence Scoring:**
   - `1.0`: Direct, unambiguous AST node (e.g. standard library import or explicit decorator).
   - `0.85–0.95`: Method invocation where receiver type is inferred via local assignment (`client = redis.Redis(); client.set(...)`).
   - `0.50–0.70`: Dynamic invocation, reflection, or unaliased loose symbol where binding is ambiguous.

3. **Specialized Parameter Extraction:**
   Extractors inspect arguments to populate domain flags:
   - For cache write calls (`set`, `put`): inspect keyword arguments for `ex`, `px`, `ttl`, setting `ttl_observed = True/False`.
   - For HTTP calls (`get`, `post`): inspect keyword arguments for `timeout`, setting `timeout_observed = True/False`.
   - For retry wrappers: extract integer attempt count into `retry_count_observed`.

---

## 4. Cross-File Correlation & Absence Synthesis

Raw facts extracted from individual files pass to the `EvidenceAggregator` (`sdat/evidence/aggregator.py`):
1. **Cross-File Linkage:** Matches an import in `app/dependencies.py` to an instantiation in `app/services.py` and a method call in `app/routes/users.py`.
2. **Absence Synthesis (`ABSENT_PATTERN`):**
   When the aggregator observes an external network call (`kind=CALL`, `subject="requests.post"`) but detects `timeout_observed=False` across all correlated calls, it synthesizes an `ABSENT_PATTERN` fact indicating the absence of timeout protection.
