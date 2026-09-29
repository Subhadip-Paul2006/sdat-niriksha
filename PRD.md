# Product Requirements Document — System Design Audit Tool (SDAT)

**Status:** Active — v0.3.0 specification (Swarm + Research Edition)
**Owner:** Subhadip Paul
**Last updated:** 2026-09-30

SDAT is a portable, submodule-deployable system-design auditor. It scans any codebase, **classifies the project type(s)**, **researches similar projects** on the internet/books/GitHub, dispatches a **swarm of domain-specialized AI agents** that audit in parallel, and produces four reports — research summary, swarm transparency, inventory, gaps, and misconfigurations.

SDAT pairs with **[Archify](https://github.com/tt-a1i/archify)** for interactive diagram generation from audit findings.

---

## 1. Product Vision

SDAT bridges the gap between *theoretical* system design knowledge and *practical* codebase analysis. It answers four questions:

1. **What kind of project is this?** (Classifier — can be a combo of 10+ types)
2. **What do similar projects do well?** (Research Agent — internet, books, GitHub)
3. **What is already here?** (Inventory)
4. **What should be here but isn't, or is broken?** (Gaps + Misconfigurations)

The tool is designed to be:
- **Universal** — supports 14+ languages, 5+ frontend frameworks, and 24 project categories
- **Intelligent** — classifies the project, researches peers, then audits
- **Portable** — drop into any repo as a submodule
- **AI-enhanced but deterministic** — scanner and renderer are pure logic; only the auditor and researcher use LLMs
- **Offline-capable** — knowledge base ships in-repo; research is optional

---

## 2. User Personas

### 2.1 Open-Source Contributor

**Goal:** Understand a new project's architecture and identify risk areas.
**Scenario:** Subhadip joins an unfamiliar Rust project. SDAT classifies it as "Systems Software + Networking", researches similar Rust projects, then audits with the right swarm subset.

### 2.2 Hackathon Team

**Goal:** Assess a forked starter and identify what needs building.
**Scenario:** A team forked a React Native + FastAPI + Web3 starter. SDAT detects 4 project types, runs relevant agents, and produces a combined audit in under 10 minutes.

### 2.3 Engineering Auditor

**Goal:** Review a project with evidence-based suggestions.
**Scenario:** An engineer runs SDAT on a Go + Kubernetes + ML project. The research agent surfaces patterns from similar production-grade projects. The swarm catches misconfigurations.

### 2.4 System Design Learner

**Goal:** See how textbook concepts map onto real code across domains.
**Scenario:** A student audits projects in 5 different categories (web, ML, blockchain, CLI, networking) and compares the reports.

### 2.5 Niche Domain Engineer

**Goal:** Audit projects in emerging or specialized domains (blockchain, IoT, OS dev, agentic automation).
**Scenario:** A blockchain engineer runs SDAT on a Solidity project. SDAT classifies it as "Blockchain/Web3", activates the relevant swarm agents, and audits smart-contract patterns.

### 2.6 OS / Systems Engineer

**Goal:** Audit C/Rust projects for kernel-level, embedded, or OS-level design patterns.
**Scenario:** An engineer building a Linux kernel module runs SDAT. SDAT classifies as "OS Building + Hardware/IoT", selects C/Rust scanners, and audits memory safety, concurrency, and driver patterns.

### 2.7 Research Scientist

**Goal:** Audit ML/NLP/AI projects for research-grade vs. production-grade design.
**Scenario:** A researcher runs SDAT on a PyTorch + RAG + agent project. SDAT classifies multiple AI sub-domains, activates A-10 and related agents, and audits experiment tracking, model versioning, and prompt engineering patterns.

---

## 3. Project Classification Taxonomy

SDAT classifies the target repository against 24 project types. A project can match **one or more** types (multi-label classification).

| # | Category | Detection Signals |
|---|----------|-------------------|
| 1 | **Networking** | Socket code, TCP/UDP servers, packet handling, network protocols, DNS, HTTP clients |
| 2 | **Cybersecurity** | Encryption, auth flows, pentest tools, WAF, SIEM, zero-trust configs |
| 3 | **Blockchain / Web3** | Smart contracts, Solidity/Vyper, wallet integration, consensus code, Merkle trees |
| 4 | **Hardware / IoT** | Embedded C, microcontrollers, sensor drivers, firmware, GPIO, MQTT, LoRa |
| 5 | **Machine Learning** | Training loops, model weights, PyTorch/TensorFlow, feature pipelines, GPU code |
| 6 | **NLP** | Tokenization, embeddings, transformer models, text classification, spaCy/HuggingFace |
| 7 | **Computer Vision** | CNN, R-CNN, YOLO, image pipelines, OpenCV, object detection |
| 8 | **Graph Neural Networks** | PyG/DGL, graph datasets, node/edge features, GAT/GCN layers |
| 9 | **Sequential Models** | RNN, LSTM, GRU, time-series forecasting, sequence-to-sequence |
| 10 | **Transformers** | Attention layers, HuggingFace models, tokenizers, LLM serving, vLLM/Triton |
| 11 | **Frontend (Web)** | React, Vue, Svelte, Angular, Next.js, SPA patterns, routing |
| 12 | **Backend (Web)** | REST/GraphQL/gRPC APIs, server frameworks, middleware, ORMs |
| 13 | **RAG / LangChain** | Retrieval pipelines, vector DBs, chunking, embedding stores, agent chains |
| 14 | **CLI Tools** | Click/Typer/Clap, terminal UI, stdin/stdout processing, shell completions |
| 15 | **Workflow / Automation** | CI/CD pipelines, Airflow, Prefect, job schedulers, DAGs |
| 16 | **Plugins** | Plugin architectures, hook systems, extension points, plugin loaders |
| 17 | **Packages / Libraries** | Published packages, SDKs, public APIs, library documentation |
| 18 | **Personal LLM / Fine-tuning** | LoRA/PEFT, GGUF quantization, Ollama models, local inference |
| 19 | **Multi-Agent Orchestration** | Agent frameworks, task delegation, A2A protocols, agent swarms |
| 20 | **Bots (Telegram/Discord/Slack)** | Bot APIs, webhook handlers, message handlers, slash commands |
| 21 | **Security / Hacking Tools** | Pentest frameworks, exploit modules, fuzzers, scanners |
| 22 | **Mobile (Android / iOS)** | Swift/Kotlin, Flutter/Dart, mobile SDKs, app bundles, platform-specific APIs |
| 23 | **Database Projects** | Query engines, ORMs, migration tools, connection pooling, replication |
| 24 | **Agentic Automation** | Browser automation, RPA, tool-use agents, task automation |

**Classification output** (`project-classification.json`):

```json
{
  "primary": ["backend-web", "ai-ml"],
  "secondary": ["rag-langchain"],
  "confidence": {
    "backend-web": 0.94,
    "ai-ml": 0.87,
    "rag-langchain": 0.71
  },
  "languages_detected": ["python", "typescript"],
  "frameworks_detected": ["fastapi", "react", "langchain"],
  "recommended_agents": ["A-01", "A-04", "A-10", "A-03"],
  "skip_agents": ["A-08"],
  "reasoning": "FastAPI backend with LangChain RAG pipeline. No async messaging detected."
}
```

---

## 4. Functional Requirements

### FR-1 — Submodule Deployment

SDAT deploys as a Git submodule inside the target repository at `.system-design-tool/`. One-command installation.

### FR-2 — Scanner Layer

SDAT includes language-specific scanners that detect system-design concepts via AST analysis (tree-sitter) and regex heuristics.

| Scanner | Languages | Key Signals |
|---------|-----------|-------------|
| Python | `.py` | FastAPI, Django, Flask, PyTorch, scikit-learn |
| TypeScript | `.ts`, `.tsx`, `.js`, `.jsx` | Express, NestJS, React, Next.js |
| Go | `.go` | Go kit, Chi, Echo, gRPC |
| Rust | `.rs` | Tokio, Actix, Axum, Warp, embedded |
| C / C++ | `.c`, `.cpp`, `.h`, `.hpp` | POSIX, kernel modules, embedded, drivers |
| PHP | `.php` | Laravel, Symfony |
| Java | `.java`, `.kt` | Spring Boot, Micronaut |
| Ruby | `.rb` | Rails |
| Swift | `.swift` | iOS, macOS, SwiftUI, Vapor |
| Dart / Flutter | `.dart` | Flutter widgets, platform channels, Dart FFI |
| React | JSX/TSX | CSRF, client-side routing, asset loading |
| Vue | `.vue` | SFC patterns, auth guards |
| Svelte | `.svelte` | Store patterns, SSR |
| Angular | `.ts` + templates | Dependency injection, guards |

### FR-3 — Project Classifier

Before the audit begins, SDAT MUST classify the target project:

1. Run all scanners in **lightweight mode** (fast signal sampling, ~5% file coverage)
2. Analyze `package.json`, `pyproject.toml`, `Cargo.toml`, `go.mod`, `composer.json`, `Podfile`, `pubspec.yaml`, `Makefile`, `Dockerfile`, etc.
3. Analyze directory structure (`ios/`, `android/`, `firmware/`, `contracts/`, `models/`, `plugins/`, etc.)
4. Output `project-classification.json` with primary/secondary categories, confidence scores, detected languages/frameworks, and recommended agent set
5. Use the classification to dynamically select which swarm agents to dispatch (see FR-4.7)

### FR-4 — Swarm of Domain-Specialized Agents

The AI auditor MUST operate as a **swarm of agents**, dynamically selected based on project classification:

| Agent ID | Name | Owns | Triggered By |
|----------|------|------|-------------|
| A-01 | API Surface Agent | HTTP endpoints, REST/GraphQL, versioning, pagination, idempotency | backend-web, cli-tools |
| A-02 | Authentication & Authorization Agent | AuthN, AuthZ, sessions, JWT, OAuth, RBAC, CORS, CSRF | backend-web, cybersecurity, blockchain-web3, bots |
| A-03 | Billing & Tokenization Agent | Pricing, quotas, metered usage, token counting, invoices, webhooks | backend-web, rag-langchain, personal-llm |
| A-04 | Data Layer Agent | Schemas, migrations, ORMs, connection pooling, transactions, queries | backend-web, database-projects, ml, rag-langchain |
| A-05 | Caching & Performance Agent | Redis/Memcached, CDN, HTTP cache headers, ETag | backend-web, networking |
| A-06 | Reliability Agent | Retries, circuit breakers, bulkheads, graceful shutdown | backend-web, networking, os-building, hardware-iot |
| A-07 | Observability Agent | Logging, metrics, tracing, error tracking | backend-web, networking, os-building, agentic-automation |
| A-08 | Async & Messaging Agent | Queues, pub/sub, event buses, webhooks, workers | backend-web, workflow-automation, agentic-automation |
| A-09 | Infrastructure & Deployment Agent | Docker, k8s, CI/CD, secrets, health probes | backend-web, os-building, hardware-iot |
| A-10 | AI/LLM Integration Agent | Prompts, model serving, embeddings, RAG, vector DBs | ml, nlp, transformers, rag-langchain, personal-llm, multi-agent |
| A-11 | Computer Vision Agent | CNN, R-CNN, YOLO, detection pipelines, OpenCV | computer-vision |
| A-12 | GNN / Graph Agent | Graph datasets, PyG/DGL, GAT/GCN, node/edge features | graph-neural-networks |
| A-13 | Sequential / Time-Series Agent | RNN, LSTM, GRU, forecasting, seq2seq | sequential-models |
| A-14 | Mobile Development Agent | SwiftUI, platform channels, app lifecycle, Flutter widgets, Dart FFI | mobile-android-ios |
| A-15 | Blockchain / Web3 Agent | Smart contracts, wallets, consensus, Merkle proofs, gas optimization | blockchain-web3 |
| A-16 | Security / Pentest Agent | Vulnerability patterns, injection, auth bypass, pentest frameworks | cybersecurity, hacking-tools |
| A-17 | OS / Embedded Agent | Memory safety, kernel interfaces, driver patterns, concurrency primitives | os-building, hardware-iot |
| A-18 | Bot / Integration Agent | Bot APIs, webhook handlers, message routing, rate limiting | bots |
| A-19 | Database Internals Agent | Storage engines, indexing, query optimization, replication, WAL | database-projects |
| A-20 | Agentic Automation Agent | Browser automation, tool-use loops, task decomposition, RPA patterns | agentic-automation |

**Hard requirements:**

- Each concept in the knowledge base MUST declare its `owning_agent` in frontmatter
- The orchestrator dispatches ONLY agents recommended by the classifier (plus A-06, A-07 always)
- Unclassified concepts (no `owning_agent` matching a dispatched agent) go to `A-99: General`
- Agents MUST NOT emit decisions for concepts outside their declared scope
- The swarm MUST produce a transparency report listing dispatched agents, skipped agents, and reasons

### FR-4.5 — Redirects (Cross-Agent Concept Discovery)

When an agent finds evidence of a concept outside its scope, it MUST emit a redirect record pointing to the correct owning agent. The orchestrator MAY re-dispatch the redirected concept if the correct agent was NOT in the initial dispatch set (requires a second pass with the newly-relevant agent).

### FR-4.7 — Dynamic Agent Selection

The classifier output drives agent selection:

```python
# Pseudocode
dispatch_set = {A-06, A-07}  # always-on: reliability + observability
for category in classification.primary + classification.secondary:
    dispatch_set.update(AGENT_MAP[category])
# If an agent fails and its concepts are critical, the merger may request a re-dispatch
```

Users can override via `config.yaml`:
```yaml
swarm:
  force_agents: [A-01, A-15]    # always include these
  skip_agents: [A-11]            # never include these
  mode: auto                     # auto (classifier) | all | manual
```

### FR-5 — Research Agent (Pre-Audit Intelligence)

Before the audit begins, a **Research Agent** gathers context about the project's domain:

**Phase 5a — Reference Discovery:**

The Research Agent uses web search to find:
1. **Similar open-source projects** on GitHub (same language + same domain)
2. **System design books/articles** relevant to the project's category
3. **Industry best-practice guides** for the detected technology stack
4. **Common architectural patterns** used in projects of this type

Search queries are generated from the classification output:

```
"{language} {category} best practices system design"
"{framework} production architecture patterns"
"top open source {category} projects {language}"
"{category} system design interview"
```

**Phase 5b — Comparative Analysis:**

If ≥ 3 similar projects are found:
1. The Research Agent fetches READMEs and architecture docs from the top results
2. It extracts system-design patterns used by those projects
3. It identifies patterns that the target project is MISSING compared to its peers
4. It produces a `research-report.md` with: "Projects like yours use X, Y, Z — your project uses only X"

**Phase 5c — Self-Improvement (no references found):**

If no similar projects or references are found:
1. The Research Agent recognizes this as a novel/emerging domain
2. It scrapes general system-design literature (books, blogs, academic papers) for relevant patterns
3. It builds a **custom knowledge base slice** for this project type
4. It writes a `research-self-improvement.md` explaining what it found and what gaps remain in its knowledge
5. The custom KB slice is saved to `.sdat-cache/research/` and offered as a candidate for the main KB (Phase 11)

**Phase 5d — Research Report:**

```
docs/audit/00-research-report.md
```

Contains:
- Project classification (primary + secondary categories)
- Detected languages and frameworks
- Similar projects found (with GitHub links)
- Patterns used by peers that this project is missing
- Books/articles consulted
- Self-improvement notes (if no references found)
- Recommended concepts to prioritize during audit

### FR-5.5 — Research Agent Security

The Research Agent runs **after** the classifier but **before** the swarm. It makes outbound web requests. See SECURITY.md §3.4 for the threat model.

### FR-6 — Four Report Types

| Report | File | Purpose |
|--------|------|---------|
| **Research Report** | `00-research-report.md` | Classification, peer comparison, best-practice references |
| **Swarm Report** | `01-swarm-report.md` | Which agents ran, what each found, redirects, coverage |
| **Inventory** | `02-inventory.md` | Implemented concepts with evidence |
| **Gaps** | `03-gaps.md` | Missing concepts, priority-ranked |
| **Misconfigurations** | `04-misconfigurations.md` | Fragile or broken implementations |

Each finding includes: concept name, category, owning agent ID, status, confidence, evidence, and recommendation.

### FR-7 — AI Provider Adapters (Pluggable)

Same adapter set as before. The Research Agent uses the same provider as the swarm agents (configurable independently).

### FR-8 — Deterministic Renderer

No LLM calls. Byte-identical output for identical input. Jinja2 templates. Renders five files: research, swarm, inventory, gaps, misconfigurations.

### FR-9 — Archify Integration

Same as before, now also diagrams the research findings (peer comparison architecture, gap analysis against reference projects).

---

## 5. Non-Functional Requirements

### NFR-1 — Performance

| Stage | Budget | Notes |
|-------|--------|-------|
| Lightweight classification scan | 15s for 100k LOC | Sampled scan, ~5% file coverage |
| Research Agent web searches | 30–120s | Depends on network; fails gracefully if offline |
| Full scanner invocation | 60s | Full scan after classification |
| Per-agent audit | 600s timeout, parallel up to `max_concurrent_agents` | |
| All agents complete | 600s typical, 1800s hard ceiling | |
| Merger + Rendering | <2s | |
| **Total** | **<15 minutes** | Includes research phase |

### NFR-2 through NFR-5

Same as v0.2.0 (Portability, Determinism, Safety, Extensibility).

### NFR-6 — Offline Graceful Degradation

If the Research Agent cannot reach the internet:
- Skip the research phase entirely
- Proceed directly to classification + audit
- Note in the swarm report: "Research skipped — no network connectivity"
- No hard failure

---

## 6. Success Metrics

| Metric | Target |
|--------|--------|
| Project categories recognized | All 24 categories with ≥ 80% accuracy |
| Languages supported | 14+ (added: Rust, C/C++, Swift, Dart/Flutter) |
| Classification accuracy | ≥ 85% (correct primary + secondary categories on test fixtures) |
| Research reference quality | ≥ 3 similar projects found for ≥ 70% of common project types |
| Self-improvement triggers | Correctly identifies novel domains and produces custom KB slices |
| Agent coverage | ≥ 95% of concepts assigned to exactly one agent |
| Swarm audit accuracy | ≥ 75% of agent decisions correct (manual review) |
| Audit duration | <15 minutes for 100k LOC (including research) |
| False positive rate | <15% on misconfigurations |
| Offline graceful | Research Agent never blocks the audit; degrades to classification-only |

---

## 7. Extended Language Support

| Language | Extensions | Scanner Module | Notes |
|----------|-----------|---------------|-------|
| Python | `.py` | `python_scanner.py` | FastAPI, Django, Flask, PyTorch, ML |
| TypeScript | `.ts`, `.tsx`, `.js`, `.jsx` | `typescript_scanner.py` | Express, NestJS, React, Next.js |
| Go | `.go` | `go_scanner.py` | Go kit, Chi, Echo, gRPC |
| **Rust** | `.rs` | `rust_scanner.py` | Tokio, Actix, Axum, Warp, embedded |
| **C / C++** | `.c`, `.cpp`, `.h`, `.hpp` | `c_cpp_scanner.py` | POSIX, kernel modules, embedded, firmware |
| PHP | `.php` | `php_scanner.py` | Laravel, Symfony |
| Java | `.java`, `.kt` | `java_scanner.py` | Spring Boot, Micronaut |
| Ruby | `.rb` | `ruby_scanner.py` | Rails |
| **Swift** | `.swift` | `swift_scanner.py` | iOS, macOS, SwiftUI, Vapor |
| **Dart / Flutter** | `.dart` | `dart_scanner.py` | Flutter widgets, platform channels, FFI |
| React | JSX/TSX | `react_scanner.py` | Frontend signals |
| Vue | `.vue` | `vue_scanner.py` | SFC patterns |
| Svelte | `.svelte` | `svelte_scanner.py` | Store patterns |
| Angular | `.ts` + templates | `angular_scanner.py` | DI, guards |

---

## 8. Glossary (Updated)

| Term | Definition |
|------|-----------|
| **SDAT** | System Design Audit Tool |
| **Classifier** | Module that identifies the project type(s) from a taxonomy of 24 categories |
| **Research Agent** | Module that searches the internet/books/GitHub for similar projects and best practices |
| **Signal** | Detected pattern in source code linking to a concept |
| **Decision** | AI-evaluated verdict: implemented, missing, misconfigured, unknown |
| **Concept** | System-design pattern defined in the knowledge base |
| **Scanner** | Language-specific module detecting signals |
| **Swarm** | Set of domain-specialized AI agents dispatched based on project classification |
| **Merger** | Deterministic module combining agent outputs, resolving conflicts and redirects |
| **Renderer** | Jinja2-based templating producing markdown reports |
| **Knowledge Base** | Curated collection of 120+ concept definitions in `concepts/` |