# Product Requirements Document — System Design Audit Tool (SDAT)

**Status:** Active — v0.4.0 specification (Two-Tier Swarm + Research Edition)
**Owner:** Subhadip Paul
**Last updated:** 2026-09-30

SDAT is a portable, submodule-deployable system-design auditor. It **classifies** the project type across 24+ categories, **researches similar projects** on the internet, then dispatches a **two-tier swarm**: 20 always-on foundation agents (caching, circuit breaker, connection pooling, message queues, fault tolerance, idempotency, CAP theorem, consistent hashing, rate limiting, load balancers, proxies, protocols, client-server, latency, HLD/LLD, and more) plus up to 24 domain-specific agents selected by classification. Produces five reports: research, swarm transparency, inventory, gaps, misconfigurations.

SDAT pairs with **[Archify](https://github.com/tt-a1i/archify)** for interactive diagram generation from audit findings.

---

## 1. Product Vision

SDAT bridges the gap between *theoretical* system design knowledge and *practical* codebase analysis. It answers:

1. **What kind of project is this?** (Classifier — 24+ categories, combo-capable)
2. **What do similar projects do well?** (Research Agent — internet, books, GitHub)
3. **What foundation concepts are implemented?** (Tier 1 — 20 always-on agents)
4. **What domain-specific concepts exist?** (Tier 2 — classification-driven agents)
5. **What's missing or broken?** (Gaps + Misconfigurations)

**Non-negotiable:** The foundation concepts (caching, HLD/LLD, circuit breaker, retries, connection pooling, message queues, fault tolerance, idempotency, CAP theorem, database scaling, consistent hashing, rate limiting, load balancers, forward/reverse proxies, protocols, client-server model, latency/timeout/bandwidth) run on EVERY project. They are not optional. They are the bedrock that all domain agents build on.

The tool is designed to be:
- **Universal** — supports 14+ languages, 5+ frontend frameworks, 24+ project categories
- **Foundational** — 20 always-on agents ensure core system-design concepts are never skipped
- **Intelligent** — classifies the project, researches peers, then audits
- **Portable** — drop into any repo as a submodule
- **AI-enhanced but deterministic** — scanner and renderer are pure logic
- **Offline-capable** — knowledge base ships in-repo; research is optional

---

## 2. User Personas

### 2.1 Open-Source Contributor

**Goal:** Understand a new project's architecture and identify risk areas.
**Scenario:** Subhadip joins a Rust project. SDAT classifies it, researches similar Rust projects, then runs all 20 foundation agents + relevant domain agents.

### 2.2 Hackathon Team

**Goal:** Assess a forked starter and identify what needs building.
**Scenario:** Team forks a Flutter + FastAPI + Web3 starter. SDAT detects 4 project types, runs foundation agents + matching domain agents, produces combined audit.

### 2.3 Engineering Auditor

**Goal:** Review a project with evidence-based suggestions.
**Scenario:** An engineer runs SDAT on a Go + Kubernetes + ML project. Foundation agents catch universal issues; domain agents catch ML-specific patterns.

### 2.4 System Design Learner

**Goal:** See how textbook concepts map onto real code.
**Scenario:** A student audits projects in different domains. Foundation agents give consistent coverage; domain agents show specialization.

### 2.5 Niche Domain Engineer

**Goal:** Audit projects in blockchain, IoT, OS dev, game dev, agentic automation.
**Scenario:** A blockchain engineer runs SDAT on a Solidity project. Foundation agents run (auth, rate limiting, observability, etc.) plus D-09 (Blockchain/Web3) for smart-contract-specific patterns.

### 2.6 OS / Systems Engineer

**Goal:** Audit C/Rust projects for kernel-level, embedded, or OS-level design patterns.
**Scenario:** An engineer building a kernel module runs SDAT. Foundation agents catch general issues; D-11 (OS/Embedded) catches memory safety and driver patterns.

### 2.7 Research Scientist

**Goal:** Audit ML/NLP/AI projects for research-grade vs. production-grade design.
**Scenario:** A researcher runs SDAT on a PyTorch + RAG + agent project. Foundation agents catch general reliability; D-04 (AI/LLM) catches RAG-specific patterns.

---

## 3. Project Classification Taxonomy

SDAT classifies the target repository against 24+ project types. A project can match **one or more** types (multi-label classification).

| # | Category | Detection Signals |
|---|----------|-------------------|
| 1 | **Networking** | Socket code, TCP/UDP servers, packet handling, network protocols, DNS |
| 2 | **Cybersecurity** | Encryption, auth flows, pentest tools, WAF, SIEM, zero-trust configs |
| 3 | **Blockchain / Web3** | Smart contracts, Solidity/Vyper, wallet integration, consensus code, Merkle trees |
| 4 | **Hardware / IoT** | Embedded C, microcontrollers, sensor drivers, firmware, GPIO, MQTT, LoRa |
| 5 | **Sensor Projects** | Sensor data collection, telemetry, time-series ingestion, industrial IoT, SCADA |
| 6 | **Machine Learning** | Training loops, model weights, PyTorch/TensorFlow, feature pipelines, GPU code |
| 7 | **NLP** | Tokenization, embeddings, transformer models, text classification, spaCy/HuggingFace |
| 8 | **Computer Vision** | CNN, R-CNN, YOLO, image pipelines, OpenCV, object detection |
| 9 | **Graph Neural Networks** | PyG/DGL, graph datasets, node/edge features, GAT/GCN layers |
| 10 | **Sequential Models** | RNN, LSTM, GRU, time-series forecasting, sequence-to-sequence |
| 11 | **Transformers** | Attention layers, HuggingFace models, tokenizers, LLM serving, vLLM/Triton |
| 12 | **Frontend (Web)** | React, Vue, Svelte, Angular, Next.js, SPA patterns, routing |
| 13 | **Backend (Web)** | REST/GraphQL/gRPC APIs, server frameworks, middleware, ORMs |
| 14 | **RAG / LangChain** | Retrieval pipelines, vector DBs, chunking, embedding stores, agent chains |
| 15 | **CLI Tools** | Click/Typer/Clap, terminal UI, stdin/stdout processing, shell completions |
| 16 | **Workflow / Automation** | CI/CD pipelines, Airflow, Prefect, job schedulers, DAGs |
| 17 | **Plugins** | Plugin architectures, hook systems, extension points, plugin loaders |
| 18 | **Packages / Libraries** | Published packages, SDKs, public APIs, library documentation |
| 19 | **Personal LLM / Fine-tuning** | LoRA/PEFT, GGUF quantization, Ollama models, local inference |
| 20 | **Multi-Agent Orchestration** | Agent frameworks, task delegation, A2A protocols, agent swarms |
| 21 | **Bots (Telegram/Discord/Slack)** | Bot APIs, webhook handlers, message handlers, slash commands |
| 22 | **Security / Hacking Tools** | Pentest frameworks, exploit modules, fuzzers, scanners |
| 23 | **Mobile (Android / iOS)** | Swift/Kotlin, Flutter/Dart, mobile SDKs, app bundles, platform-specific APIs |
| 24 | **Database Projects** | Query engines, ORMs, migration tools, connection pooling, replication |
| 25 | **Agentic Automation** | Browser automation, RPA, tool-use agents, task automation |
| 26 | **DevOps** | IaC, Terraform, Ansible, monitoring stacks, deployment pipelines, infrastructure automation |
| 27 | **Game Development** | Game engines (Unity/Unreal/Godot), ECS, physics, rendering, game networking, input handling |
| 28 | **OS Building** | Kernel modules, bootloaders, system calls, memory management, process scheduling |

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
  "recommended_domain_agents": ["D-01", "D-02", "D-04"],
  "skipped_domain_agents": ["D-16", "D-17"],
  "reasoning": "FastAPI backend with LangChain RAG pipeline"
}
```

---

## 4. Functional Requirements

### FR-1 — Submodule Deployment

SDAT deploys as a Git submodule inside the target repository at `.system-design-tool/`.

### FR-2 — Scanner Layer

14 language scanners + 4 frontend framework scanners. Full list in TRD §4.2.

### FR-3 — Project Classifier

Before the audit begins, SDAT classifies the target project against 24+ categories using manifest analysis, directory structure, framework detection, and sampled file content. Output drives Tier 2 agent selection.

### FR-4 — Two-Tier Swarm Architecture

**Tier 1 — Foundation Agents (20, always-on):**

F-01 Caching, F-02 HLD, F-03 LLD, F-04 Circuit Breaker & Fault Tolerance, F-05 Retries & Backoff, F-06 Connection Pooling, F-07 Message Queues & Event Streaming, F-08 Fault Tolerance & Reliability, F-09 Idempotency, F-10 CAP Theorem & Consistency, F-11 Database Scaling, F-12 Consistent Hashing, F-13 Rate Limiting, F-14 Load Balancers, F-15 Proxies, F-16 Protocols, F-17 Client-Server Model, F-18 Latency/Timeout/Bandwidth, F-19 Observability, F-20 Security Fundamentals.

These run on EVERY project. They are not optional. They are the foundation.

**Tier 2 — Domain Agents (24, classification-driven):**

D-01 API Design, D-02 Billing & Tokenization, D-03 Data Layer, D-04 AI/LLM Integration, D-05 Computer Vision, D-06 GNN/Graph, D-07 Sequential Models, D-08 Mobile Development, D-09 Blockchain/Web3, D-10 Security/Pentest, D-11 OS/Embedded, D-12 Bot/Integration, D-13 Database Internals, D-14 Agentic Automation, D-15 DevOps/CI-CD, D-16 Game Development, D-17 Sensor/IoT, D-18 Networking, D-19 Multi-Agent Orchestration, D-20 Personal LLM/Fine-tuning, D-21 Frontend, D-22 Backend, D-23 Workflow/Automation, D-24 Infrastructure & Deployment.

These run based on classifier output.

**Total: 40 agents. 20 always-on + up to 24 domain-specific.**

Each concept in the knowledge base MUST declare its `owning_agent` in frontmatter. Foundation concepts get `F-01` through `F-20`. Domain concepts get `D-01` through `D-24`.

### FR-4.5 — Redirects

When an agent finds evidence of a concept outside its scope, it MUST emit a redirect record pointing to the correct owning agent.

### FR-5 — Research Agent (Pre-Audit Intelligence)

Before the audit, the Research Agent searches the internet for similar projects, compares peer architectures, extracts patterns, and produces a research report. If no peers found, it enters self-improvement mode and synthesizes a custom knowledge base slice from literature.

### FR-5.5 — Research Agent Security

The Research Agent only makes outbound requests to a configured allowlist of trusted domains. It never sends host-repo source code in queries. All responses are schema-validated before LLM ingestion.

### FR-6 — Five Report Types

| Report | File | Purpose |
|--------|------|---------|
| **Research Report** | `00-research-report.md` | Classification, peer comparison, best-practice references |
| **Swarm Report** | `01-swarm-report.md` | Foundation agents (all 20), domain agents (dispatched), redirects, coverage |
| **Inventory** | `02-inventory.md` | Implemented concepts with evidence |
| **Gaps** | `03-gaps.md` | Missing concepts, priority-ranked |
| **Misconfigurations** | `04-misconfigurations.md` | Fragile or broken implementations |

### FR-7 — AI Provider Adapters

Same adapter set: Claude Code, Cursor, Anti-Gravity, Ollama, None.

### FR-8 — Deterministic Renderer

No LLM calls. Byte-identical output for identical input.

### FR-9 — Archify Integration

Reports feed into Archify for interactive diagram generation.

---

## 5. Non-Functional Requirements

### NFR-1 — Performance

| Stage | Budget | Notes |
|-------|--------|-------|
| Lightweight classification scan | 15s | ~5% file sample |
| Research Agent web searches | 30–120s | Network-bound; fails gracefully |
| Full scanner invocation | 60s | |
| 20 foundation agents (parallel) | ~180s typical | With max_concurrent=4, ~5 batches × ~36s avg |
| Domain agents (0–24 additional) | ~0–90s | Only if classification triggers them |
| Merger + Rendering | <2s | |
| **Total (with research)** | **<15 minutes** | |
| **Total (without research)** | **<8 minutes** | |

### NFR-2 through NFR-6

Portability, Determinism, Safety, Extensibility, Offline Graceful Degradation.

### NFR-6 — Foundation Agent Guarantee

A user MUST be able to trust that the 20 foundation agents always run. This is a product guarantee. Skipping them requires explicit user action with a clear warning.

---

## 6. Success Metrics

| Metric | Target |
|--------|--------|
| Foundation agent coverage | 100% — all 20 agents run on every audit by default |
| Project categories recognized | 28+ categories with ≥ 85% accuracy |
| Languages supported | 14+ (Python, TS, Go, Rust, C/C++, PHP, Java, Ruby, Swift, Dart) |
| Scanner accuracy | ≥85% concept detection rate |
| Classification accuracy | ≥85% on test fixtures |
| Research reference quality | ≥3 similar projects found for ≥70% of common project types |
| Self-improvement triggers | Correctly identifies novel domains |
| Audit duration | <15 min for 100k LOC (with research) |
| False positive rate | <15% on misconfigurations |
| Offline graceful | Research Agent never blocks the audit |
| KB concept count | 150+ across all categories (foundation + domain) |

---

## 7. Extended Language Support

| Language | Extensions | Scanner |
|----------|-----------|---------|
| Python | `.py` | `python_scanner.py` |
| TypeScript | `.ts`, `.tsx`, `.js`, `.jsx` | `typescript_scanner.py` |
| Go | `.go` | `go_scanner.py` |
| Rust | `.rs` | `rust_scanner.py` |
| C / C++ | `.c`, `.cpp`, `.h`, `.hpp` | `c_cpp_scanner.py` |
| PHP | `.php` | `php_scanner.py` |
| Java | `.java`, `.kt` | `java_scanner.py` |
| Ruby | `.rb` | `ruby_scanner.py` |
| Swift | `.swift` | `swift_scanner.py` |
| Dart / Flutter | `.dart` | `dart_scanner.py` |
| React | `.jsx`, `.tsx` | `react_scanner.py` |
| Vue | `.vue` | `vue_scanner.py` |
| Svelte | `.svelte` | `svelte_scanner.py` |
| Angular | `.ts` + templates | `angular_scanner.py` |

---

## 8. Glossary

| Term | Definition |
|------|-----------|
| **Foundation Agent** | Tier 1 agent (F-01 through F-20) — always-on, covers universal system-design concepts |
| **Domain Agent** | Tier 2 agent (D-01 through D-24) — classification-driven, covers project-specific concepts |
| **Classifier** | Module that identifies the project type(s) from 24+ categories |
| **Research Agent** | Module that searches the internet/books/GitHub for similar projects |
| **Two-Tier Swarm** | Foundation agents (always-on) + Domain agents (classification-driven) |
| **Signal** | Detected pattern in source code linking to a concept |
| **Decision** | AI-evaluated verdict: implemented, missing, misconfigured, unknown |
| **Concept** | System-design pattern defined in the knowledge base |