# SDAT Scanner Integrity & Evidence Extraction Standards

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **Purpose** | Establish authoritative engineering rules for static AST scanners and structural evidence extraction. |
| **Primary Responsibility** | Enforce the separation between observation and interpretation, ensure deterministic AST parsing, and maintain typed `EvidenceFact` contracts. |
| **Intended Consumers** | Scanner developers, AST parser maintainers, and specialist agent authors. |
| **Scope** | `sdat/scanners/`, `sdat/evidence/`, `sdat/models.py`, and multi-language parser backends. |
| **Source References** | `AI_INSTRUCTIONS.md` Rule 33, `docs/architecture/evidence-model.md`, `sdat/models.py`. |
| **Relationships** | Referenced by [`.sdat/skills/ast-scanning.md`](../skills/ast-scanning.md) and [`.sdat/context/evidence-model.md`](../context/evidence-model.md); enforced by [`.sdat/guardrails/anti-hallucination.md`](../guardrails/anti-hallucination.md). |

---

## 1. The Core Principle: Scanners Observe, Agents Decide

Legacy static analysis tools often conflate code parsing with architectural judgment (e.g. a scanner flagging *"caching missing"* directly from AST traversal). SDAT strictly decouples these two concerns:

```
┌────────────────────────────────────────────────────────┐
│ 1. SCANNERS OBSERVE                                    │
│ Extract objective, typed structural facts from AST.    │
│ No concept bias. No architectural verdicts.            │
├────────────────────────────────────────────────────────┤
│ 2. AGENTS DECIDE                                       │
│ Evaluate collected evidence facts against domain rules │
│ and system-design smells to render architectural       │
│ verdicts (implemented, misconfigured, missing).        │
└────────────────────────────────────────────────────────┘
```

### Invariants:
1. **No Pre-Emptive Concept Assignment:** Scanners report what code does (`EvidenceFact`), not whether a concept is satisfied or violated. Scanners must never emit `DecisionStatus` or concept verdicts.
2. **Deterministic Extraction:** Identical source code must always produce identical `EvidenceFact` streams, regardless of runtime platform or scan execution order.
3. **No Network or Execution:** Scanners must never execute target source code or make network calls. Parsing is performed strictly via AST traversal (e.g. `ast` in Python, Tree-sitter for polyglot languages).

---

## 2. Evidence vs. Hints: The Axiom of Structural Proof

> **"Names are clues. Behavior is evidence."**

### 2.1 Identifier Names are Weak Hints
- A file named `circuit_breaker.py`, a class named `CacheManager`, or a function named `retry_call()` is a **weak corroborating hint**.
- Symbol names alone **never prove** an architectural concept is implemented. A file named `cache.py` might contain dead code, an empty stub, or a broken dictionary with no eviction or TTL.
- **Rule:** Agents must **never** output `status: "implemented"` solely because a filename, class name, or function name matches a concept keyword.

### 2.2 What Constitutes Structural Evidence?
Structural evidence requires verifiable behavioral operations:
- Concrete client library imports (e.g. `import redis`, `from pybreaker import CircuitBreaker`).
- Object instantiations with configuration arguments (e.g. `redis.Redis(host=..., port=...)`).
- Execution calls and wrap patterns (e.g. `@breaker`, `client.set(key, val, ex=3600)`).
- Control-flow loops, exponential backoff calculations, jitter additions, or fallback handlers.

---

## 3. Extraction Confidence vs. Architectural Confidence

SDAT strictly separates parser certainty from architectural assessment certainty:

```mermaid
flowchart LR
    PARSER["Static Scanner (AST)"] -->|Produces| FACT["EvidenceFact"]
    FACT -->|Has attribute| C_EXT["extraction_confidence (0.0 - 1.0)<br/>Scanner's certainty of parsing accuracy"]
    
    FACT --> AGENT["Specialist Agent"]
    AGENT -->|Produces| DECISION["Decision"]
    DECISION -->|Has attribute| C_ARCH["confidence (0.0 - 1.0)<br/>Agent's architectural certainty of verdict"]
```

1. **`extraction_confidence` (0.0 to 1.0):**  
   Measures how certain the AST scanner is about the extracted syntax.
   - `1.0`: Direct, unambiguous AST node match (e.g. explicit Python AST `Call` node with resolved module import).
   - `0.8`: Dynamic invocation or partially resolved symbol reference.
   - `< 0.5`: Regex pattern fallback or loose heuristic extraction.
2. **`confidence` (0.0 to 1.0):**  
   Measures the agent's architectural judgment on whether the concept requirements are genuinely satisfied.
   - High confidence (> 0.8) requires strong structural evidence (verified calls, configured TTL, fallback handlers).
   - Weak signals (e.g. import present but no calls observed) must result in lower confidence or `misconfigured`/`missing` status.

---

## 4. The Canonical `EvidenceKind` Schema

All extracted structural facts must map to a standardized `EvidenceKind` from `sdat.models`:

| `EvidenceKind` | Category | Description | Example |
| :--- | :--- | :--- | :--- |
| `IMPORT` | Structural AST | Module or library imported | `import redis`, `from tenacity import retry` |
| `CALL` | Structural AST | Function or method invocation | `client.set("user", data, ex=300)` |
| `DECORATOR` | Structural AST | Decorator applied to function/class | `@cache(ttl=60)`, `@retry(stop=stop_after_attempt(3))` |
| `INSTANTIATION` | Structural AST | Class instantiation | `pool = ConnectionPool(max_size=20)` |
| `INHERITANCE` | Structural AST | Base class inheritance | `class CustomBreaker(CircuitBreaker):` |
| `ANNOTATION` | Structural AST | Type hint or structural marker | `@dataclass(frozen=True)` |
| `CONTROL_FLOW` | Behavioral | Loop, branch, fallback logic | `try: ... except Exception: fallback()` |
| `ASYNC_PATTERN` | Behavioral | Async/await, coroutines | `async for msg in stream:` |
| `CONCURRENCY` | Behavioral | Threading, multiprocessing, channels | `executor = ThreadPoolExecutor(max_workers=8)` |
| `CONFIG_KEY` | Configuration | Key-value settings in YAML/JSON/INI | `pool_size: 50`, `timeout_seconds: 30` |
| `ENV_VAR` | Configuration | Environment variable lookup | `os.getenv("DATABASE_URL")` |
| `DB_QUERY` | Data / Storage | SQL execution or ORM call | `session.query(User).filter_by(...)` |
| `SCHEMA_DEF` | Data / Storage | Database schema, migration table, Pydantic | `class User(Base): __tablename__ = "users"` |
| `MIGRATION` | Data / Storage | Schema migration definition | `op.add_column("accounts", ...)` |
| `DEPENDENCY` | Manifest | Package declared in pyproject/package.json | `"redis": "^5.0.0"` |
| `FRAMEWORK_MARKER`| Manifest | Framework sentinel or boilerplate file | `FastAPI()`, `Django settings.py` |
| `ARCHITECTURE_PATTERN` | Architecture | Detected structural design pattern | Repository pattern, CQRS, Hexagonal port |
| `ABSENT_PATTERN`| Negative Evidence | Verified absence of required safeguard | Explicit lack of TTL parameter in cache set call |

---

## 5. Snippet Safety & Content Sanitization

When extracting verbatim code snippets from source files:
- **Length Constraint:** Snippets must be concise and bounded (typically `<= 200 characters`).
- **Secret Sanitization:** If a snippet captures an inline string assignment resembling a credential (e.g. `password = "xyz"`), the value must be masked before recording the `EvidenceFact`.
- **Clean Formatting:** Strip excess leading/trailing whitespace and control characters.

---

## 6. Backward Compatibility & `SignalBridge`

To maintain backward compatibility with legacy test suites and signal rules:
- The `Signal` class, `FileSignals`, and `extract_signals()` methods must remain fully operational.
- The `SignalBridge` class (`sdat/models.py`) converts modern `EvidenceFact` records into legacy `Signal` records transparently.
- Introducing new scanner features must **never** break existing scanner unit tests or CLI workflows.
