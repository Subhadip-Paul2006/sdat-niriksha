# Product Requirements Document — System Design Audit Tool (SDAT)

**Status:** Active — v0.2.0 specification (Swarm Edition)
**Owner:** Subhadip Paul
**Last updated:** 2026-09-30

SDAT is a portable, submodule-deployable system-design auditor. It scans any codebase, dispatches a **swarm of 10 domain-specialized AI agents** that audit the project in parallel, and produces four reports — swarm transparency report, inventory, gaps, and misconfigurations.

SDAT pairs with **[Archify](https://github.com/tt-a1i/archify)** for interactive diagram generation from audit findings. Archify produces self-contained HTML files with architecture, workflow, sequence, data-flow, and lifecycle diagrams — all exportable as Mermaid, PNG, or SVG.

```mermaid
flowchart LR
    subgraph INPUT["📥 Input"]
        REPO["Target Repository<br/>(any language)"]
    end
    subgraph SDAT["🔧 SDAT"]
        SCAN["Scanner Layer"]
        AUD["AI Auditor"]
        REND["Renderer"]
    end
    subgraph OUTPUT["📤 Output"]
        INV["01-inventory.md<br/>What exists"]
        GAP["02-gaps.md<br/>What's missing"]
        MIS["03-misconfig.md<br/>What's broken"]
    end
    subgraph ARCH["🎨 Archify"]
        DIAG["Interactive Diagrams<br/>Architecture · Workflow<br/>Sequence · Data Flow<br/>Lifecycle"]
    end

    REPO --> SCAN --> AUD --> REND
    REND --> OUTPUT
    OUTPUT -.->|optional| ARCH
```

---

## 1. Product Vision

SDAT bridges the gap between *theoretical* system design knowledge and *practical* codebase analysis. It answers three questions every engineer faces when joining or auditing a project:

1. **What is already here?** (Inventory)
2. **What should be here but isn't?** (Gaps)
3. **What is here but broken?** (Misconfigurations)

The tool is designed to be:
- **Portable** — drop into any repo as a submodule
- **Language-agnostic** — supports 8+ languages and 5 frontend frameworks
- **AI-enhanced but deterministic** — the scanner and renderer are pure logic; only the auditor uses an LLM
- **Offline-capable** — the knowledge base ships in-repo; no cloud APIs required

---

## 2. User Personas

### 2.1 Open-Source Contributor

**Goal:** Quickly understand a new project's architecture and identify risk areas.
**Scenario:** Subhadip joins an unfamiliar FastAPI project. He runs `make audit` and within minutes knows which patterns are implemented, which are missing (e.g., no circuit breaker), and which are misconfigured (e.g., Redis without TTL).

### 2.2 Hackathon Team

**Goal:** Assess a forked starter repo and identify what needs building.
**Scenario:** A team forks a MERN starter. SDAT reveals the starter lacks rate limiting, logging, and proper error handling. The team prioritizes these gaps before building features.

### 2.3 Engineering Auditor

**Goal:** Review a colleague's project and suggest improvements with evidence.
**Scenario:** Before a production deployment, an engineer runs SDAT and surfaces critical misconfigurations: JWT without audience validation, unbounded pagination, no graceful shutdown.

### 2.4 System Design Learner

**Goal:** See how textbook concepts map onto real code.
**Scenario:** A student studying distributed systems runs SDAT against popular OSS repos to see circuit breakers, connection pools, and caching in production code.

### 2.5 AI/ML Engineer

**Goal:** Audit ML pipelines, model serving setups, and data infrastructure.
**Scenario:** An ML engineer runs SDAT against their model serving repo and discovers missing concept: model versioning, no feature store integration, and missing A/B testing infrastructure.

### 2.6 Live Streaming / Voice Engineer

**Goal:** Validate real-time media infrastructure against best practices.
**Scenario:** An engineer building a WebRTC video platform runs SDAT and finds gaps in adaptive bitrate, TURN server configuration, and media transcoding pipelines.

### 2.7 Cybersecurity Engineer

**Goal:** Audit security posture across networking, auth, and compliance layers.
**Scenario:** A security engineer runs SDAT against a microservices deployment and surfaces missing mTLS, no WAF rules, missing audit logging, and unencrypted secrets in config files.

---

## 3. Functional Requirements

### FR-1 — Submodule Deployment

SDAT deploys as a Git submodule inside the target repository at `.system-design-tool/`. One-command installation:

```bash
git submodule add https://github.com/<user>/system-design-tool.git .system-design-tool
git submodule update --init --recursive
```

**Rationale:** Submodules keep the target repo clean, enable one-line updates, and avoid vendoring conflicts.

### FR-2 — Scanner Layer

SDAT includes language-specific scanners that detect system-design concepts via AST analysis (tree-sitter) and regex heuristics.

| Scanner | Languages | Key Signals |
|---------|-----------|-------------|
| Python | `.py` | FastAPI, Django, Flask patterns |
| TypeScript | `.ts`, `.tsx`, `.js`, `.jsx` | Express, NestJS patterns |
| Go | `.go` | Go kit, Chi, Echo patterns |
| PHP | `.php` | Laravel, Symfony patterns |
| Java | `.java`, `.kt` | Spring Boot, Micronaut patterns |
| Ruby | `.rb` | Rails patterns |
| React | JSX/TSX | CSRF, client-side routing, asset loading |
| Vue | `.vue` | SFC patterns, auth guards |
| Svelte | `.svelte` | Store patterns, SSR |
| Angular | `.ts` + templates | Dependency injection, guards |

### FR-3 — Knowledge Base

The knowledge base is a curated collection of system-design concept definitions stored as markdown files with YAML frontmatter.

**Minimum v0.1 categories (7):**
1. Caching — Redis, CDN, application-level, invalidation strategies
2. Reliability — Circuit breaker, retries, bulkhead, graceful shutdown
3. Data — Connection pooling, query optimization, transactions
4. Security — Auth, input validation, secret management, CORS, rate limiting
5. Observability — Logging, metrics, tracing, APM
6. Performance — Async patterns, pagination, compression
7. Scalability — Sharding, partitioning, load balancing

**Extended categories (18 total across all phases):**
8. API Design — REST, GraphQL, gRPC, versioning, idempotency
9. Storage — Object, block, file, time-series, document, graph, data lake
10. Container & Orchestration — Docker, Kubernetes, Helm, service mesh
11. CI/CD & GitOps — Pipelines, IaC, blue/green, canary, immutable infra
12. **Live Streaming & Media** — HLS/DASH, WebRTC, RTSP/RTMP, transcoding, adaptive bitrate, DRM
13. **Voice & Audio** — SIP/VoIP, codecs (Opus, AAC), real-time processing, speech-to-text, text-to-speech, VAD, noise cancellation
14. **NLP & Text Processing** — Tokenization, NER, sentiment, text classification, entity linking, embeddings, RAG
15. **Transformers & AI Models** — Attention, model serving (vLLM, Triton), quantization, LoRA/PEFT, prompt patterns, LLM orchestration
16. **AI/ML Infrastructure** — ML pipelines, feature stores, model registry, experiment tracking, GPU clusters, inference optimization, A/B testing, data labeling
17. **Networking & Communication** — TCP/UDP, HTTP/2 & 3, WebSocket, gRPC streaming, message queues, service communication, network topology
18. **Cybersecurity** — Threat modeling, pentesting, vulnerability scanning, SIEM/SOC, zero trust, IDS/IPS, cryptographic protocols, compliance (SOC2, HIPAA, GDPR)

### FR-4 — Swarm of Domain-Specialized Agents

The AI auditor MUST operate as a **swarm of 10 domain-specialized agents**, each owning a non-overlapping slice of the system-design surface area:

| Agent ID | Name | Owns |
|----------|------|------|
| A-01 | API Surface Agent | HTTP endpoints, REST/GraphQL contracts, versioning, pagination, idempotency, rate-limiting |
| A-02 | Authentication & Authorization Agent | AuthN, AuthZ, sessions, JWT, OAuth, RBAC, CORS, CSRF |
| A-03 | Billing & Tokenization Agent | Pricing logic, quota enforcement, metered usage, token counting, invoice generation, payment webhooks |
| A-04 | Data Layer Agent | Schemas, migrations, ORMs, connection pooling, transactions, query patterns, N+1 |
| A-05 | Caching & Performance Agent | Redis/Memcached, CDN, HTTP cache headers, ETag, in-memory caches |
| A-06 | Reliability Agent | Retries, circuit breakers, bulkheads, graceful shutdown, health checks |
| A-07 | Observability Agent | Structured logging, metrics, tracing, error tracking, audit logs |
| A-08 | Async & Messaging Agent | Queues, pub/sub, event buses, webhook handlers, background workers |
| A-09 | Infrastructure & Deployment Agent | Dockerfiles, k8s manifests, CI/CD, secrets management, health probes |
| A-10 | AI/LLM Integration Agent | Prompt templates, model serving, embeddings, RAG, vector DBs, token budgets |

**Hard requirements:**

- Each concept in the knowledge base MUST declare its `owning_agent` in frontmatter
- Agents MUST NOT emit decisions for concepts outside their declared scope (redirects are first-class — see FR-4.5)
- Agents MUST run in parallel with bounded concurrency (`max_concurrent_agents`, default 4)
- The swarm MUST produce a transparency report listing every agent, its duration, its findings, and any redirects

### FR-4.5 — Redirects (Cross-Agent Concept Discovery)

When an agent finds evidence of a concept outside its scope, it MUST emit a redirect record pointing to the correct owning agent. The orchestrator MAY re-dispatch the redirected concept to its correct agent if budget remains.

This prevents silent scope creep (two agents both emitting conflicting decisions for the same concept) and ensures out-of-scope findings are visible rather than dropped.

### FR-5 — Four Report Types

| Report | File | Purpose | Consumer |
|--------|------|---------|----------|
| **Swarm Report** | `00-swarm-report.md` | Which agents ran, what each found, redirects, coverage map | Anyone (read first) |
| **Inventory** | `01-inventory.md` | What concepts are implemented, with evidence | Engineers onboarding, auditors |
| **Gaps** | `02-gaps.md` | What concepts should be present but aren't | Hackathon teams, architecture reviews |
| **Misconfigurations** | `03-misconfigurations.md` | What exists but is broken or fragile | Security reviews, pre-deployment checks |

Each finding includes: concept name, category, owning agent ID, status, confidence score, evidence (file path + line range + code snippet), and recommendation. The owning agent ID lets users trace every finding back to the specialist that found it.

### FR-5.5 — AI Provider Adapters (Pluggable)

The swarm operates through provider adapters. Multiple adapters are supported:

| Provider | Adapter | Invocation |
|----------|---------|------------|
| Claude Code | `claude_code.py` | `claude -p --bare --output-format stream-json` |
| Ollama (local) | `ollama.py` | HTTP POST to `127.0.0.1:11434/api/generate` |
| Cursor | `cursor.py` | `agent -p --output-format json --force` |
| Anti-Gravity | `antigravity.py` | `agy --prompt-file <path> --settings ~/.gemini/antigravity-cli/settings.json` |
| None (stub) | `none.py` | Returns `unknown` for all concepts |

The `none` provider enables offline, no-API-key audits. Bounded concurrency protects local Ollama from parallel overload.

### FR-6 — Deterministic Renderer

The renderer produces markdown reports from decisions. No LLM calls. Byte-identical output for identical input (deterministic). Uses Jinja2 templates. Renders four files: swarm report, inventory, gaps, misconfigurations.

### FR-7 — Archify Integration

SDAT reports can be consumed by Archify for visual diagram generation. The optional integration:

1. Parses `01-inventory.md` to generate architecture diagrams
2. Parses `02-gaps.md` to generate gap analysis workflow diagrams
3. Parses `03-misconfigurations.md` to generate data-flow diagrams showing risk paths
4. Parses `00-swarm-report.md` to annotate diagrams with the agent that produced each finding
5. Outputs single-file HTML with interactive diagram rendering (Mermaid-compatible)

### FR-8 — Archify Visualization Support

SDAT findings integrate with Archify's five diagram types:

```mermaid
flowchart TD
    subgraph SDAT_OUT["📄 SDAT Reports"]
        INV["01-inventory.md"]
        GAP["02-gaps.md"]
        MIS["03-misconfigurations.md"]
    end
    subgraph ARCHIFY["🎨 Archify Diagrams"]
        ARCH_D["🏗️ Architecture<br/>Component layout"]
        WF_D["🔄 Workflow<br/>CI/CD & processes"]
        SEQ_D["📋 Sequence<br/>API call flows"]
        DF_D["🔄 Data Flow<br/>Data lineage & PII"]
        LC_D["♻️ Lifecycle<br/>States & transitions"]
    end
    SDAT_OUT --> ARCHIFY
```

| SDAT Report | Archify Diagram Type | Purpose |
|-------------|---------------------|---------|
| 01-inventory.md | Architecture | Visualize implemented components and their relationships |
| 02-gaps.md | Workflow | Show where architecture breaks down and what processes are missing |
| 03-misconfigurations.md | Data Flow | Trace how data moves through misconfigured components |

---

## 4. Non-Functional Requirements

### NFR-1 — Performance

| Stage | Budget | Notes |
|-------|--------|-------|
| Scanner invocation | 60s for 100k LOC | Tree-sitter parse, single-threaded |
| Signal serialization | <1s | Pure JSON I/O |
| Per-agent context build | <2s each, parallelizable | Grep + excerpt selection |
| Per-agent invocation | 600s timeout, parallel up to `max_concurrent_agents` | Wall clock |
| All agents complete | 600s typical, 1800s hard ceiling | With `max_concurrent_agents=4`, ~135s typical |
| Merger | <1s | Pure JSON |
| Rendering | <1s | Jinja2 templating |
| **Total** | **<10 minutes** | Full swarm audit end-to-end |

### NFR-2 — Portability

- Runs on Linux, macOS, Windows (via WSL2 or Git Bash)
- Zero mandatory cloud dependencies
- Knowledge base ships in-repo
- Submodule deployment works with any Git hosting provider

### NFR-3 — Determinism

- Scanner output is deterministic for identical inputs
- Renderer output is byte-identical for identical decisions.json
- Knowledge base is semver-versioned
- `.sdat-cache/` records KB version for reproducibility

### NFR-4 — Safety

- Read-only against target repo — never modifies source code
- Skips secret files (`.env`, `*.key`, `*.pem`)
- Never executes target repo code
- Path validation prevents filesystem escape
- No remote Git operations (no push, no PR creation)

### NFR-5 — Extensibility

- Adding a new concept = one markdown file in `concepts/`
- Adding a new language = one scanner file + one registry entry
- Adding a new AI provider = one adapter file
- Community contributions to knowledge base require zero Python code changes

---

## 5. Success Metrics

| Metric | Target |
|--------|--------|
| Concepts in knowledge base | 120+ across 18 categories |
| Languages supported | 8+ |
| Frontend frameworks | 5+ |
| Scanner accuracy | ≥85% concept detection rate on test fixtures |
| Agent coverage | ≥90% of concepts assigned to exactly one agent (≤10% on A-99: General) |
| Agent audit accuracy | ≥75% of agent decisions are correct (as judged by manual review) |
| Swarm audit duration | <10 minutes for 100k LOC repo |
| Swarm transparency | Every run produces a swarm report with ≥95% agent success rate |
| False positive rate | <15% on misconfiguration findings |
| Community contributions | 10+ external concept PRs within 6 months of v1.0 |
| Additional agent contributions | 3+ community-contributed agents (Phase 13) within 12 months |

---

## 6. Glossary

| Term | Definition |
|------|-----------|
| **SDAT** | System Design Audit Tool — this product |
| **Archify** | Agent skill for generating interactive diagrams from descriptions or source code |
| **Signal** | A detected pattern in source code linking to a concept (presence, absence, weakness, config) |
| **Decision** | An AI-evaluated verdict on a concept (implemented, missing, misconfigured) |
| **Concept** | A system-design pattern or practice defined in the knowledge base |
| **Scanner** | Language-specific module that detects signals in source code |
| **Auditor** | The AI layer that evaluates signals into decisions |
| **Renderer** | The templating layer that produces markdown reports |
| **Knowledge Base** | The curated collection of concept definitions (concepts/) |
| **Mermaid** | Diagram-as-code syntax supported by Archify for diagram rendering |
