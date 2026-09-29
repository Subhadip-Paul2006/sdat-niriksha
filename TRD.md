# Technical Requirements Document — System Design Audit Tool (SDAT)

**Status:** Active — v0.1.0 architecture specification
**Owner:** Subhadip Paul
**Last updated:** 2026-09-30

This document defines HOW SDAT achieves the requirements specified in `PRD.md`. It is normative — any code that deviates from it without a documented `PHASES.md` exception is a bug.

SDAT integrates with **[Archify](https://github.com/tt-a1i/archify)** for visualization of audit findings. Archify's typed JSON IR (intermediate representation) with schema validation, agent-driven layout judgment, and atomic validation/delivery gates provides a natural extension point for converting SDAT's structured reports into interactive diagrams.

---

## 1. System Topology

```mermaid
flowchart TD
    subgraph HR["🏠 Host Repository (Target)"]
        subgraph SDAT[".system-design-tool/ (Submodule)"]
            direction TB
            subgraph L1["📚 Layer 1: Knowledge Base"]
                IDX["INDEX.yaml<br/>Concept Registry"]
                CON["concepts/<br/>120+ Markdown Files"]
                IDX <--> CON
            end
            subgraph L15["🔍 Layer 1.5: Scanners"]
                PY["Python Scanner"]
                TS["TypeScript Scanner"]
                GO["Go Scanner"]
                PHP["PHP Scanner"]
                JV["Java/Kotlin Scanner"]
                RB["Ruby Scanner"]
                FE["Frontend Scanners<br/>React / Vue / Svelte / Angular"]
                REG["registry.yaml<br/>Extension → Scanner Map"]
            end
            subgraph L2["🤖 Layer 2: AI Auditor"]
                CTX["Context Builder"]
                PROMPTS["Prompt Bundle<br/>01-inventory, 02-gaps,<br/>03-misconfig, schema"]
                ADAPTERS["Provider Adapters<br/>CC | Ollama | Cursor | AG | None"]
                VAL["JSON Schema Validator"]
            end
            subgraph L3["📄 Layer 3: Renderer"]
                RI["render_inventory.py"]
                RG["render_gaps.py"]
                RM["render_misconfig.py"]
                TMPL["Jinja2 Templates"]
            end
            subgraph L4["🎨 Layer 4: Archify Integration (Optional)"]
                PARSE["Report Parser"]
                IR["JSON IR Generator"]
                DIAG["Diagram Renderer"]
                HTML["Single-File HTML Output"]
            end
        end
        subgraph OUT["📁 docs/audit/ (Output)"]
            I["01-inventory.md"]
            G["02-gaps.md"]
            M["03-misconfigurations.md"]
        end
        subgraph CACHE["💾 .sdat-cache/ (Gitignored)"]
            SIG["signals.json"]
            DEC["decisions.json"]
            MAN["manifest.json"]
        end
    end

    L15 -->|signals.json| L2
    L1 -->|INDEX.yaml| L2
    L2 -->|decisions.json| L3
    L3 --> OUT
    L3 -.->|optional| L4
    L4 --> HTML
    SIG --> CACHE
    DEC --> CACHE
    MAN --> CACHE
```

**Data flow is strictly unidirectional:** Scanners → signals.json → AI Auditor → decisions.json → Renderer → reports. No layer feeds back into an earlier one.

### Layer Dependency Matrix

| Layer | Depends On | Produces | Consumers |
|-------|-----------|----------|-----------|
| L1: Knowledge Base | concept markdown files | INDEX.yaml | L2 (AI Auditor) |
| L1.5: Scanners | L1 concepts, target source | signals.json | L2 (AI Auditor) |
| L2: AI Auditor | L1.5 signals, L1 concepts | decisions.json | L3 (Renderer) |
| L3: Renderer | L2 decisions | docs/audit/*.md | Users, L4 (optional) |
| L4: Archify (opt.) | L3 reports | HTML diagrams | Stakeholders |

---

## 2. Component Architecture

### 2.1 Layer 1 — Knowledge Base

**Location:** `concepts/` directory, shipped as plain markdown + a generated index.

**Structure:**

```
concepts/
├── INDEX.yaml                      # machine-readable concept registry
├── VERSION                         # semver string, e.g. "1.4.2"
├── CONTRIBUTING.md                 # concept file schema & PR process
├── caching/
│   ├── redis-caching.md
│   ├── cdn-caching.md
│   ├── application-level-caching.md
│   └── cache-invalidation-strategies.md
├── reliability/
│   ├── circuit-breaker.md
│   ├── retries-with-backoff.md
│   ├── bulkhead-pattern.md
│   └── graceful-shutdown.md
├── live-streaming/
│   ├── hls-dash-streaming.md
│   ├── webrtc-signaling.md
│   ├── rtsp-rtmp-ingestion.md
│   ├── media-transcoding.md
│   └── adaptive-bitrate.md
├── voice-audio/
│   ├── sip-voip-signaling.md
│   ├── audio-codecs.md
│   ├── speech-to-text.md
│   ├── text-to-speech.md
│   └── voice-activity-detection.md
├── nlp/
│   ├── tokenization.md
│   ├── named-entity-recognition.md
│   ├── sentiment-analysis.md
│   ├── text-embeddings.md
│   └── rag-pipeline.md
├── transformers-ai/
│   ├── transformer-architecture.md
│   ├── attention-mechanisms.md
│   ├── model-serving.md
│   ├── model-quantization.md
│   └── llm-orchestration.md
├── ml-infrastructure/
│   ├── ml-pipelines.md
│   ├── feature-stores.md
│   ├── model-registry.md
│   └── experiment-tracking.md
├── networking/
│   ├── tcp-udp.md
│   ├── http2-http3.md
│   ├── websocket.md
│   ├── message-queues.md
│   └── service-mesh.md
├── cybersecurity/
│   ├── threat-modeling.md
│   ├── zero-trust.md
│   ├── siem-soc.md
│   ├── waf-ddos.md
│   └── compliance.md
├── ... (remaining categories)
```

Each concept file follows this schema:

```yaml
---
id: caching.redis-caching
category: caching
maturity: stable              # stable | experimental | deprecated
languages: [python, typescript, go, php, java, kotlin, ruby]
tags: [key-value, distributed, in-memory]
related: [caching.cdn-caching, caching.cache-invalidation]
---
# Redis Caching

## Definition
Caching layer using Redis as a key-value store ...

## Why It Matters
Reduces load on primary database, decreases p99 latency ...

## Signals (Presence)
- Imports of `redis-py`, `ioredis`, `go-redis`, `predis`, `jedis`
- Connection initialization on application startup
- `GET`/`SET` calls in request path

## Signals (Misconfiguration)
- No TTL set on cached values
- Single-instance deployment (no replication)
- No eviction policy configured
- Cache key with no namespace prefix

## Anti-Patterns
- Caching user-specific data without isolation
- Cache stampede on key expiry
- Using Redis as primary data store
```

**`INDEX.yaml`** is generated from the markdown frontmatter via `make rebuild-kb-index`. The AI auditor consumes `INDEX.yaml` for concept enumeration and the markdown files for context.

**Versioning:** The knowledge base is semver-versioned in `concepts/VERSION`. Breaking changes (renaming IDs, removing concepts) require a major bump. The `signals.json` artifact records which KB version produced it, so historical runs remain reproducible.

### 2.2 Layer 1.5 — Language Scanners

**Location:** `scanners/` directory.

**Interface (every scanner MUST implement):**

```python
class LanguageScanner(Protocol):
    language_id: str
    file_extensions: tuple[str, ...]
    registry_key: str

    def discover_files(self, root: Path) -> list[Path]: ...
    def extract_signals(self, files: list[Path]) -> list[Signal]: ...
```

**`Signal` data model:**

```python
@dataclass(frozen=True)
class Signal:
    concept_id: str           # links to concepts/INDEX.yaml
    kind: Literal["presence", "absence", "weakness", "config"]
    file_path: Path
    line_range: tuple[int, int] | None
    evidence: str             # the line / snippet that triggered the signal
    confidence: float         # 0.0 .. 1.0
    metadata: dict[str, Any]
```

**Signal Kinds:**

| Kind | Meaning | Example |
|------|---------|---------|
| `presence` | Concept is detected in code | `import redis` → Redis caching present |
| `absence` | Concept SHOULD be present but isn't found | No retry logic in HTTP calls |
| `weakness` | Concept exists but has gaps | Cache with no TTL |
| `config` | Configuration-level observation | `max_connections=5` on a production pool |

**Per-language implementation strategy:**

| Language | Tech | Notes |
|----------|------|-------|
| Python | `tree-sitter-python` + `ast` for stdlib awareness | Highest priority — most common |
| TypeScript / JavaScript | `tree-sitter-typescript` + `tree-sitter-javascript` | Shared scanner, config flag for dialect |
| Go | `tree-sitter-go` | Simpler AST, fast |
| PHP | `tree-sitter-php` | Handles Laravel + Symfony idioms |
| Java | `tree-sitter-java` | Plus a Kotlin scanner using `tree-sitter-kotlin` |
| Ruby | `tree-sitter-ruby` | Rails-aware heuristics |
| React / Next.js | Heuristic on top of JS/TS scanner (file naming + framework markers) | Frontend-specific signals |
| Vue | Heuristic on top of JS/TS scanner + `.vue` SFC awareness | |
| Svelte | Heuristic on top of JS/TS scanner | |
| Angular | Heuristic on top of TS scanner | |

**Registry:** `scanners/registry.yaml` declares which scanners apply to which file extensions.

```yaml
scanners:
  python:
    extensions: [".py"]
    module: "scanners.python_scanner"
  typescript:
    extensions: [".ts", ".tsx", ".js", ".jsx"]
    module: "scanners.typescript_scanner"
  go:
    extensions: [".go"]
    module: "scanners.go_scanner"
  php:
    extensions: [".php"]
    module: "scanners.php_scanner"
  java:
    extensions: [".java", ".kt"]
    module: "scanners.java_scanner"
  ruby:
    extensions: [".rb"]
    module: "scanners.ruby_scanner"
  react:
    extends: typescript
    markers: ["react", "next", "jsx"]
    module: "scanners.react_scanner"
  vue:
    extends: typescript
    markers: ["vue", "nuxt"]
    module: "scanners.vue_scanner"
```

Adding a new language = one new file + one registry entry.

**Output contract:** Every scanner writes to the same `signals.json` schema:

```json
{
  "kb_version": "1.4.2",
  "scanned_at": "2026-09-30T14:22:01Z",
  "target_root": "/abs/path/to/target",
  "language_breakdown": {
    "python": {"files": 45, "signals": 23},
    "typescript": {"files": 32, "signals": 18}
  },
  "signals": [
    {
      "concept_id": "caching.redis-caching",
      "kind": "presence",
      "file_path": "src/services/user_service.py",
      "line_range": [42, 45],
      "evidence": "import redis\nr = redis.Redis(host=...)",
      "confidence": 0.95,
      "metadata": {}
    }
  ]
}
```

### 2.3 Layer 2 — AI Auditor

**Location:** `auditor/` directory.

**The auditor's job is the only part that uses an LLM.** Everything upstream and downstream is deterministic.

```mermaid
flowchart TB
    subgraph INPUT["Input"]
        SIG["signals.json"]
        KB["concepts/ Knowledge Base"]
    end
    subgraph AUDITOR["AI Auditor Pipeline"]
        CTX["Context Builder<br/>(1-2K token summary)"]
        P1["Prompt 01:<br/>Inventory Assessment"]
        P2["Prompt 02:<br/>Gap Detection"]
        P3["Prompt 03:<br/>Misconfiguration Detection"]
        LLM["LLM Provider<br/>(Claude Code / Ollama / Cursor / AG)"]
        VAL["JSON Schema Validator"]
    end
    subgraph OUTPUT["Output"]
        DEC["decisions.json"]
    end

    SIG --> CTX
    KB --> CTX
    CTX -->|"2K summary"| P1 & P2 & P3
    P1 --> LLM
    P2 --> LLM
    P3 --> LLM
    LLM -->|"JSON responses"| VAL
    VAL --> DEC
```

**Interface:**

```python
class Auditor(Protocol):
    provider_id: str  # "claude-code" | "cursor" | "antigravity" | "ollama" | "none"

    def audit(
        self,
        signals: list[Signal],
        knowledge_base: KnowledgeBase,
        target_context: TargetContext,
    ) -> list[Decision]: ...
```

**`Decision` data model:**

```python
@dataclass(frozen=True)
class Decision:
    concept_id: str
    status: Literal["implemented", "missing", "misconfigured"]
    confidence: float
    evidence: list[Evidence]    # each has file_path + line_range + snippet
    recommendation: str         # 1-3 sentences, may be empty if implemented
    priority: Literal["critical", "high", "medium", "low", "n/a"]
```

**Provider adapters** (each is a thin shim around an external CLI):

| Provider | Adapter File | Invocation |
|----------|-------------|------------|
| Claude Code | `auditor/adapters/claude_code.py` | `claude -p --bare --allowedTools "Read,Glob,Grep" --output-format stream-json` |
| Cursor | `auditor/adapters/cursor.py` | `agent -p --output-format json --force` |
| Anti-gravity | `auditor/adapters/antigravity.py` | `agy --prompt-file <path> --settings ~/.gemini/antigravity-cli/settings.json` |
| Ollama (local) | `auditor/adapters/ollama.py` | HTTP POST to `http://127.0.0.1:11434/api/generate` with `:7b` |
| None (stub) | `auditor/adapters/none.py` | Emits one `Decision` per signal with `status="unknown"` |

**Prompt bundle** lives at `auditor/prompts/`:

```
auditor/prompts/
├── 00-context-builder.md       # builds a tight repo summary first
├── 01-inventory.md             # decides which concepts are implemented
├── 02-gaps.md                  # decides which concepts are missing
├── 03-misconfigurations.md     # decides which concepts are misconfigured
└── schema-decision.json        # JSON schema the LLM must conform to
```

**Prompt design principles:**
- Force JSON-schema output (per RULE 25 / RULE 4 of AI_INSTRUCTIONS.md, no free-form prose)
- Require evidence with file paths and line ranges
- Cap each prompt at ~10K tokens of input via aggressive excerpt selection
- The context-builder prompt runs first and produces a 1-2K token summary that the three audit prompts consume

**Audit invocation flow:**

```
1. orchestrator.py builds context summary (max 2K tokens)
2. orchestrator.py invokes 01-inventory.md prompt
3. orchestrator.py invokes 02-gaps.md prompt
4. orchestrator.py invokes 03-misconfigurations.md prompt
5. orchestrator.py validates each response against schema-decision.json
6. orchestrator.py writes decisions.json
```

### 2.4 Layer 3 — Renderer

**Location:** `renderer/` directory.

**Pure templating. No LLM calls. Deterministic.**

```mermaid
flowchart LR
    subgraph IN["Input"]
        DEC["decisions.json<br/>(AI output)"]
        KB["INDEX.yaml<br/>(concept metadata)"]
    end
    subgraph PROC["Processing"]
        GRP["Group by Category"]
        SRT["Sort by Priority"]
        FMT["Format Findings"]
    end
    subgraph OUT["Output"]
        T1["inventory.md.j2"]
        T2["gaps.md.j2"]
        T3["misconfig.md.j2"]
        R1["01-inventory.md"]
        R2["02-gaps.md"]
        R3["03-misconfigurations.md"]
    end

    DEC --> PROC
    KB --> PROC
    PROC --> T1 & T2 & T3
    T1 --> R1
    T2 --> R2
    T3 --> R3
```

```
renderer/
├── render_inventory.py
├── render_gaps.py
├── render_misconfigurations.py
└── templates/
    ├── inventory.md.j2
    ├── gaps.md.j2
    └── misconfigurations.md.j2
```

Templates are Jinja2. Output is grouped by category, then by priority within category. Every finding block includes:

```markdown
### [{category}] {concept_name}
- **Status:** implemented | missing | misconfigured
- **Priority:** critical | high | medium | low
- **Confidence:** {confidence}/1.0
- **Evidence:** `{file_path}:{line_range}`
  ```language
  {snippet}
  ```
- **Recommendation:** {recommendation}
```

### 2.5 Layer 4 — Archify Integration (Optional)

**Location:** `archify/` directory (shipped as a submodule or bundled).

Archify converts SDAT's structured reports into interactive diagrams. It parses the three markdown reports and generates:

- **Architecture diagrams** from inventory findings (showing implemented components)
- **Workflow diagrams** from gaps analysis (showing missing process flows)
- **Data-flow diagrams** from misconfigurations (showing risk propagation paths)

```mermaid
flowchart LR
    subgraph SDAT_REPORTS["📄 SDAT Reports"]
        INV["01-inventory.md"]
        GAP["02-gaps.md"]
        MIS["03-misconfigurations.md"]
    end
    subgraph ARCHIFY_PROC["🎨 Archify Processing"]
        PARSER["Report Parser<br/>Extract structured data"]
        IR_BUILD["JSON IR Builder<br/>Archify Intermediate Representation"]
        LAYOUT["Layout Engine<br/>Agent-driven positioning"]
        VALIDATE["Validation Gate<br/>Schema + visual checks"]
    end
    subgraph OUTPUT["📦 Output"]
        HTML["Single-File HTML<br/>Interactive diagrams"]
        PNG["PNG Export"]
        MERMAID["Mermaid Source"]
        SVG["SVG Export"]
    end

    SDAT_REPORTS --> PARSER --> IR_BUILD --> LAYOUT --> VALIDATE
    VALIDATE --> HTML & PNG & MERMAID & SVG
```

**Archify's five diagram types map to SDAT reports:**

| SDAT Report | Archify Type | What It Visualizes |
|-------------|-------------|-------------------|
| 01-inventory.md | Architecture | Implemented components, services, and their relationships |
| 02-gaps.md | Workflow | CI/CD flows, approval chains, where architecture breaks |
| 03-misconfigurations.md | Data Flow | How data moves through misconfigured components |
| All three | Sequence | API call flows, auth chains, async traces |
| All three | Lifecycle | Component states, retry flows, terminal outcomes |

---

## 3. Data Models

### 3.1 Knowledge Base Entry

See `concepts/` schema in §2.1.

### 3.2 Signal

See §2.2.

### 3.3 Decision

See §2.3.

### 3.4 Audit Run Manifest

Every audit run produces `.sdat-cache/run-<timestamp>/manifest.json`:

```json
{
  "run_id": "2026-09-30T14:22:01Z",
  "sdat_version": "0.1.0",
  "kb_version": "1.4.2",
  "archify_compatible": true,
  "auditor_provider": "claude-code",
  "scanners_invoked": ["python", "typescript", "go"],
  "concepts_evaluated": 127,
  "concepts_implemented": 34,
  "concepts_missing": 71,
  "concepts_misconfigured": 12,
  "concepts_unknown": 10,
  "target_root": "/abs/path/to/target",
  "git_head": "abc1234",
  "duration_seconds": 187.3
}
```

This makes runs reproducible and diff-able (Phase 8). The `archify_compatible` flag indicates whether the output format is compatible with Archify's parser.

### 3.5 Archify Intermediate Representation (IR)

When Archify integration is enabled, the renderer also produces an IR file:

```json
{
  "schema_version": "1.0.0",
  "source": "sdat",
  "run_id": "2026-09-30T14:22:01Z",
  "diagrams": [
    {
      "type": "architecture",
      "title": "Implemented Components",
      "nodes": [
        {"id": "redis-cache", "label": "Redis Cache", "type": "service"},
        {"id": "postgres", "label": "PostgreSQL", "type": "database"}
      ],
      "edges": [
        {"from": "app", "to": "redis-cache", "label": "reads/writes"},
        {"from": "app", "to": "postgres", "label": "queries"}
      ]
    }
  ]
}
```

---

## 4. Protocols & Integrations

### 4.1 External Tool Invocation

Every external CLI invocation goes through `orchestrator.py` which:
1. Tokenizes the command into discrete args (no `shell=True`, ever — see AI_INSTRUCTIONS RULE 12)
2. Validates against an allowlist
3. Captures stdout / stderr separately
4. Times out after 600 seconds
5. Cleans up child processes on interrupt

### 4.2 GitHub REST API

**The tool does NOT call the GitHub API.** Submodule installation is the user's responsibility. This is a hard architectural constraint (see PRD §10, SECURITY §3).

### 4.3 Model Context Protocol (MCP)

**Phase 7 only.** If a language scanner would benefit from MCP-based tool use, it MAY expose itself as an MCP server. Until Phase 7, scanners are plain Python modules called via the orchestrator.

### 4.4 Archify Integration Protocol

```mermaid
sequenceDiagram
    participant O as Orchestrator
    participant R as Renderer
    participant AP as Archify Parser
    participant IR as IR Builder
    participant HTML as HTML Output

    O->>R: decisions.json + signals.json
    R->>R: Render 3 markdown reports
    R->>AP: Pass reports path
    AP->>AP: Parse inventory.md → components
    AP->>AP: Parse gaps.md → missing flows
    AP->>AP: Parse misconfig.md → risk paths
    AP->>IR: Build JSON IR with 5 diagram types
    IR->>IR: Agent-driven layout
    IR->>IR: Schema validation
    IR->>HTML: Generate single-file HTML
    HTML->>HTML: Embed interactive renderer
    HTML-->>O: diagrams/audit-<timestamp>.html
```

### 4.5 Archify Architecture Diagram Reference

Archify's architecture diagram type shows components, services, storage, and boundaries — ideal for visualizing SDAT's inventory findings:

```mermaid
architecture-beta
    group app[Application Layer] in center

    service cache[Redis Cache] in bottom
    service db[(PostgreSQL)] in bottom
    service mq[Message Queue] in bottom
    service api[REST API] in top

    api:R --> L:cache
    api:R --> L:db
    api:R --> L:mq
```

### 4.6 Archify Workflow Diagram Reference

```mermaid
flowchart LR
    subgraph CI["CI/CD Pipeline"]
        direction TB
        A[Code Commit] --> B[SDAT Scan]
        B --> C{Any Critical?}
        C -->|Yes| D[Block Deploy]
        C -->|No| E[Deploy to Prod]
        B --> F[Archify Diagram]
        F --> G[Post to PR]
    end
```

---

## 5. Storage & State

| Artifact | Location | Lifecycle |
|----------|----------|-----------|
| Knowledge base | `concepts/` (in repo) | Versioned via Git |
| Signals | `.sdat-cache/run-<ts>/signals.json` | Per-run, retained |
| Decisions | `.sdat-cache/run-<ts>/decisions.json` | Per-run, retained |
| Reports | `docs/audit/*.md` | Per-run, overwritten |
| Manifest | `.sdat-cache/run-<ts>/manifest.json` | Per-run, retained |
| Archify IR | `.sdat-cache/run-<ts>/archify-ir.json` | Per-run, retained (if Archify enabled) |
| Archify Output | `docs/audit/diagrams/` | Per-run, retained (if Archify enabled) |
| KB index | `concepts/INDEX.yaml` | Regenerated via `make rebuild-kb-index` |

`.sdat-cache/` is `.gitignore`d. It is not part of the audit deliverable — it's an internal debugging surface.

---

## 6. Configuration

**`config.yaml`** (checked in, no secrets):

```yaml
scanners:
  enabled: [python, typescript, go, php, java, ruby, react, vue, svelte, angular]
  max_files_per_scan: 50000
  file_size_limit_mb: 5
  exclude_paths:
    - node_modules
    - .git
    - dist
    - build
    - __pycache__
    - vendor
    - .next
    - .sdat-cache

auditor:
  provider: claude-code       # or: cursor | antigravity | ollama | none
  timeout_seconds: 600
  context_budget_tokens: 10000
  retry_on_malformed: true
  max_retries: 1

renderer:
  output_dir: docs/audit
  group_by: category          # or: priority
  snippet_max_lines: 8
  include_archify: false      # generate Archify-compatible output

archify:
  enabled: false
  output_dir: docs/audit/diagrams
  diagram_types: [architecture, workflow, data-flow]
  include_mermaid_source: true

paths:
  exclude:
    - node_modules
    - .git
    - dist
    - build
    - __pycache__
    - vendor
    - .next
    - .sdat-cache
```

**`.env.example`** (no real secrets — see SECURITY.md §6):

```
LLM_PROVIDER=claude-code
AUDITOR_TIMEOUT_SECONDS=600
# Never put real API keys in .env — see SECURITY.md §6
```

---

## 7. Error Handling

| Failure Mode | Behavior |
|--------------|----------|
| Scanner crashes on a file | Log warning, skip file, continue |
| Scanner finds 0 signals for a language | Normal — language not used in target |
| AI auditor CLI not installed | Fail fast with clear message + install instructions |
| AI auditor times out | Fail the audit, retain partial signals for manual inspection |
| AI auditor returns malformed JSON | Retry once with stricter prompt; on second failure, mark all decisions as `unknown` and surface a clear warning |
| Renderer template missing | Fail the audit; templates are mandatory |
| Target path is a drive root | Refuse with `PermissionError` (RULE 13 of AI_INSTRUCTIONS.md) |
| Target path outside registered workspace | Refuse with `PermissionError` |
| Archify parser fails | Log warning, continue without diagrams; reports still generated |
| KB version mismatch | Fail with clear error; suggest `make rebuild-kb-index` |

---

## 8. Performance Budget

| Stage | Budget | Notes |
|-------|--------|-------|
| Scanner invocation | 60s for 100k LOC | Tree-sitter parse, single-threaded is fine |
| Signal serialization | <1s | Pure JSON I/O |
| AI auditor context build | <2s | Grep + excerpt selection |
| AI auditor invocation | 600s timeout | Wall clock, includes LLM latency |
| Rendering | <1s | Jinja2 templating |
| Archify IR generation | <5s | JSON transformation |
| Archify diagram rendering | <10s | Agent-driven layout |
| **Total** | **<10 minutes** | Aligns with PRD NFR-1 |

---

## 9. API Surface

### 9.1 Python API

```python
from sdat.orchestrator import Orchestrator
from sdat.config import Config

config = Config.from_file(".system-design-tool/config.yaml")
orchestrator = Orchestrator(config)

# Run full audit
manifest = orchestrator.run_audit(target_root=Path("../"))

# Access results
print(manifest.signals_count)
print(manifest.decisions_summary)

# Generate Archify diagrams
if config.archify.enabled:
    from sdat.archify import generate_diagrams
    diagrams = generate_diagrams(manifest)
    diagrams.save("docs/audit/diagrams/")
```

### 9.2 CLI API

```bash
# Full audit
make audit TARGET=../

# Scan only (no AI)
make scan TARGET=../

# Rebuild knowledge base index
make rebuild-kb-index

# Run with specific provider
make audit TARGET=../ AUDITOR_PROVIDER=ollama

# Run with Archify diagrams
make audit TARGET=../ ARCHIFY_ENABLED=true
```

---

## 10. Architectural Decisions Log

| ADR | Decision | Reason |
|-----|----------|--------|
| ADR-001 | Submodule, not vendored | Keep target repo clean; one-line update |
| ADR-002 | Knowledge base bundled in repo, not fetched | Works offline, deterministic versions |
| ADR-003 | Scanner → AI Auditor → Renderer separation | Each layer independently testable |
| ADR-004 | tree-sitter for all language scanners | Consistent AST quality across languages |
| ADR-005 | JSON-schema-enforced AI output | Removes parsing fragility |
| ADR-006 | `claude-code` is the default AI auditor | Highest reliability of structured output (as of 2026-09) |
| ADR-007 | Ollama as a first-class provider | Honors local-first AI guarantee (AI_INSTRUCTIONS RULE 24) |
| ADR-008 | No GitHub API integration ever | Honors no-remote-side-effects constraint (PRD FR-10) |
| ADR-009 | Reports overwrite per-run | Diff against prior via `git diff` on `docs/audit/` |
| ADR-010 | Deterministic rendering only — no LLM in renderer | Honors reproducibility (NFR-3) |
| ADR-011 | Archify as optional Layer 4 | Visualization is valuable but not core to audit correctness |
| ADR-012 | 18 knowledge base categories | Covers modern system design: AI/ML, live streaming, voice, NLP, cybersecurity |
| ADR-013 | Single-file HTML output for Archify | Maximum portability — no server required to view diagrams |
| ADR-014 | Archify IR is JSON-schema-validated | Same robustness as AI auditor decisions |

---

## 11. Knowledge Base Category Map

```mermaid
graph TD
    subgraph KB["📚 Knowledge Base — 18 Categories"]
        C1["1. Caching"]
        C2["2. Reliability"]
        C3["3. Data Management"]
        C4["4. Security"]
        C5["5. Observability"]
        C6["6. Performance"]
        C7["7. Scalability"]
        C8["8. API Design"]
        C9["9. Storage"]
        C10["10. Container & Orchestration"]
        C11["11. CI/CD & GitOps"]
        C12["12. Live Streaming & Media"]
        C13["13. Voice & Audio"]
        C14["14. NLP & Text Processing"]
        C15["15. Transformers & AI Models"]
        C16["16. AI/ML Infrastructure"]
        C17["17. Networking & Communication"]
        C18["18. Cybersecurity"]
    end

    subgraph SCAN["🔍 Scanner Signals"]
        S1["Presence"]
        S2["Absence"]
        S3["Weakness"]
        S4["Config"]
    end

    subgraph AUD["🤖 AI Auditor"]
        D1["Implemented"]
        D2["Missing"]
        D3["Misconfigured"]
    end

    subgraph VIZ["🎨 Archify Diagrams"]
        V1["Architecture"]
        V2["Workflow"]
        V3["Sequence"]
        V4["Data Flow"]
        V5["Lifecycle"]
    end

    KB --> SCAN --> AUD --> VIZ
```

---

## 12. Signal-to-Decision Pipeline

```mermaid
flowchart TD
    subgraph SCAN_OUT["Scanner Output: signals.json"]
        S1["presence: caching.redis-caching<br/>src/cache.py:42"]
        S2["absence: reliability.circuit-breaker<br/>NO EVIDENCE"]
        S3["weakness: security.rate-limiting<br/>src/api.py:15 (no TTL)"]
        S4["presence: live-streaming.webrtc<br/>src/webrtc.py:8"]
        S5["absence: voice-audio.sip-signaling<br/>NO EVIDENCE"]
        S6["presence: nlp.text-embeddings<br/>src/embeddings.py:3"]
    end

    subgraph AUDITOR["AI Auditor Evaluation"]
        E1["redis-caching → implemented<br/>confidence: 0.95"]
        E2["circuit-breaker → missing<br/>priority: high"]
        E3["rate-limiting → misconfigured<br/>priority: critical"]
        E4["webrtc → implemented<br/>confidence: 0.88"]
        E5["sip-signaling → missing<br/>priority: medium"]
        E6["text-embeddings → implemented<br/>confidence: 0.92"]
    end

    subgraph DECISIONS["decisions.json"]
        D1["implemented: 2"]
        D2["missing: 2"]
        D3["misconfigured: 1"]
    end

    SCAN_OUT --> AUDITOR --> DECISIONS
```
