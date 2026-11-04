<<<<<<< HEAD
# SDAT — System Design Audit Tool (NIRĪKṢĀ)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python: 3.10+](https://img.shields.io/badge/Python-3.10%20%7C%203.11%20%7C%203.12%20%7C%203.13-brightgreen.svg)](pyproject.toml)
[![Architecture: Two-Tier Swarm](https://img.shields.io/badge/Architecture-Two--Tier%20Swarm-purple.svg)](docs/architecture.md)
[![Concept Invariant: Zero False-PASS](https://img.shields.io/badge/Concepts-124%20Canonical-orange.svg)](docs/concept-coverage.md)

**SDAT (System Design Audit Tool / NIRĪKṢĀ / तन्त्रविन्यास-निरीक्षा)** is an open-source, provider-agnostic, portable architecture auditor designed to bridge the chasm between high-level architectural theories and actual source-code implementation truth.

Repository: **[https://github.com/Subhadip-Paul2006/DEV-Week3](https://github.com/Subhadip-Paul2006/DEV-Week3)**

---

## 1. The Problem SDAT Solves

Software engineering teams often design robust architectures on whiteboards—specifying circuit breakers, exponential backoff with jitter, rate limiters, caching with TTL, and isolated connection pools. In practice, production outages frequently occur because:

1. **Dead or Decorative Imports:** A client library (e.g. `redis`, `pybreaker`, or `tenacity`) is imported, but actual network calls bypass it.
2. **Missing Invariants:** Caches are written without TTL; retries execute in tight loops without backoff or jitter, creating accidental self-inflicted denial-of-service (retry storm).
3. **Static Analysis Overreach:** Conventional linters flag cosmetic syntax errors but cannot evaluate distributed systems patterns; conversely, superficial tools emit false "PASS" results simply because a file or class contains the word "Cache".

**SDAT evaluates behavior, not symbol names:** *"Names are clues; behavior is evidence."* It extracts concrete AST evidence across multi-language codebases and audits them against canonical distributed systems rules.

---

## 2. Core Architectural Philosophy: AI is Optional

SDAT enforces strict offline determinism:

```
┌─────────────────────────────────────────────────────────────┐
│ SDAT WITHOUT AI = FULLY FUNCTIONAL DETERMINISTIC AUDITOR    │
│ SDAT WITH AI    = DETERMINISTIC AUDIT + ENRICHED EXPLAINERS │
└─────────────────────────────────────────────────────────────┘
```

- **Deterministic Core (Default):** Static AST scanners (Python, TypeScript, Go, Rust, C/C++, PHP, Java), Common Evidence Model (CEM), 124 canonical concepts, two-tier multi-agent swarm, and Jinja2 report renderers operate **100% offline with zero external network calls**.
- **Optional AI Enhancement:** An AI Gateway abstraction (`sdat.ai.gateway`) supports local models (**Ollama**) and cloud APIs (**OpenRouter**, **Google Gemini**, **Anthropic**, **OpenAI**). If an AI provider fails, times out, or is unconfigured, SDAT **fails open** and renders deterministic reports without aborting.

---

## 3. High-Level Architecture

```mermaid
flowchart TD
    subgraph S_DISCO["1. Discovery & Validation"]
        CLI["CLI Commands\n(sdat / niriksha)"] --> RESOLVE["Target Validator\n(Reject drive roots & secrets)"]
        RESOLVE --> CONFIG["Config Loader\n(sdat.config.yaml)"]
    end

    subgraph S_SCAN["2. Multi-Language AST Scanners"]
        CONFIG --> S_PY["Python AST"]
        CONFIG --> S_TS["TypeScript / JS"]
        CONFIG --> S_GO["Go AST"]
        CONFIG --> S_RS["Rust"]
        CONFIG --> S_CPP["C / C++"]
        CONFIG --> S_PHP["PHP"]
        CONFIG --> S_JV["Java / Kotlin"]
    end

    subgraph S_CEM["3. Common Evidence Model (CEM)"]
        S_PY & S_TS & S_GO & S_RS & S_CPP & S_PHP & S_JV --> AGG["Evidence Aggregator\n(sdat.evidence.aggregator)"]
        AGG --> FACTS["Correlated EvidenceFacts"]
    end

    subgraph S_SWARM["4. Two-Tier Swarm & Rules"]
        FACTS --> SWARM["Swarm Orchestrator\n(Bounded Workers + Timeouts)"]
        SWARM --> TIER1["Tier 1: Foundation Agents\n(Caching, Retries, CB, Auth, DB)"]
        SWARM --> TIER2["Tier 2: Domain Agents\n(APIs, DevOps, Web3, ML)"]
        TIER1 & TIER2 --> MERGER["Decision Merger"]
        MERGER --> RULES["Zero False-PASS Evaluator\n(Static vs Runtime Evidence Separation)"]
    end

    subgraph S_OUTPUT["5. Deterministic Reports"]
        RULES --> RENDER["Report Renderer (Jinja2)"]
        RENDER --> OUT1["01-inventory.md"]
        RENDER --> OUT2["02-gaps.md"]
        RENDER --> OUT3["03-misconfigurations.md"]
        RENDER --> OUT4["04-remediation.md"]
        RENDER --> OUT5["index.html Dashboard"]
        RENDER --> OUT6["telemetry.json"]
    end

    classDef blue fill:#2563eb,stroke:#1d4ed8,color:#ffffff;
    classDef green fill:#16a34a,stroke:#15803d,color:#ffffff;
    class CLI,RESOLVE,AGG,SWARM,RENDER blue;
    class OUT1,OUT2,OUT3,OUT4,OUT5,OUT6 green;
```

---

## 4. Supported Languages & Evidence Extraction

| Language | Extractor Engine | Verified Patterns & Frameworks |
|:---------|:-----------------|:-------------------------------|
| **Python** | Native `ast` module | FastAPI, Flask, Django, Celery, Redis, Tenacity, PyBreaker, SQLAlchemy, Structlog. |
| **TypeScript / JS** | Babel AST / Token Regex | Express, Fastify, NestJS, Axios, IORedis, BullMQ, Pino, Winston, Prisma. |
| **Go** | Go AST Parser / Regex | Gin, Echo, Fiber, Go-Redis, GoBreaker, Kafka-Go, Zap, GORM. |
| **Rust** | Syntax & Manifest Parser | Tokio, Actix, Reqwest, Tower, Redis-rs, SQLx. |
| **Java / Kotlin** | Structural AST Scanner | Spring Boot, Resilience4j, Spring Retry, Jedis, Hibernate. |
| **C / C++** | Macro & Include Scanner | POSIX sockets, Pthreads, Libcurl, OpenSSL. |
| **PHP** | Token & Include Scanner | PDO, Laravel Service Providers, Symfony HttpClient. |

---

## 5. Quick Start

### Installation

#### A. Source Checkout (Current Verified Method)
```bash
git clone https://github.com/Subhadip-Paul2006/DEV-Week3.git sdat
cd sdat
python -m venv .venv

# Windows PowerShell:
.venv\Scripts\Activate.ps1
# Linux / macOS:
source .venv/bin/activate

pip install -e .
```

#### B. Git Submodule (Embedded in Existing Project)
```bash
git submodule add https://github.com/Subhadip-Paul2006/DEV-Week3.git tools/sdat
python tools/sdat/sdat/cli.py audit .
```

#### C. PyPI Package Release (Candidate Distribution: `sdat-niriksha`)
> [!NOTE]
> *Pre-publication status: Once published to PyPI by the maintainer, installation will be:*
> ```bash
> pip install sdat-niriksha
> ```

---

## 6. Example Usage

### 1. Run a Deterministic Offline Audit
Scan a project repository and generate complete reports in `docs/audit`:
```bash
sdat audit /path/to/my-project
```

### 2. Specify Output Directory & Scanners
```bash
sdat audit /path/to/my-project --output-dir reports/arch --scanners python,typescript
```

### 3. Interactive CLI Configuration
Launch the interactive configuration wizard:
```bash
sdat setup
```

### 4. Enable Offline AI Remediation (Local Ollama)
```bash
export SDAT_AI_PROVIDER=ollama
export SDAT_AI_MODEL=qwen2.5-coder
sdat audit .
```

### 5. Check System Version & Registered Entry Points
```bash
sdat version
# or
niriksha version
=======
# SDAT — System Design Audit Tool

**Version:** 0.4.0 (Two-Tier Swarm + Research Edition + AI Gateway)
**Status:** 🔵 Active Development
**License:** MIT

An open-source, provider-agnostic, portable system-design auditor that rides along with any repository. SDAT scans codebases for distributed system patterns, evaluates architecture health across 28 domains, and produces evidence-grounded reports powered by **Archify**.

---

## The Core Philosophy: AI is Optional

SDAT is architected so that **auditing never requires an AI model**:

```
SDAT WITHOUT AI = FULLY FUNCTIONAL CORE AUDITING TOOL
SDAT WITH AI    = CORE AUDITING + AI-ENHANCED EXPERIENCE
```

- **Without AI:** Scanners perform deep AST and control-flow analysis, 44 specialist agents audit concepts, and the **Archify** reporting engine outputs structured markdown reports and architecture diagrams. 100% deterministic, private, and offline.
- **With AI:** An optional **AI Gateway** layer adds plain-language executive summaries, "Why This Matters" contextual analysis, an interactive conversational **Chatbot**, and multimodal architecture diagram understanding.

---

SDAT analyzes codebases across system-design concepts using a two-tier swarm of **44 specialist agents**:
- **Tier 1 (20 Foundation Agents — Always-On):** Caching, Circuit Breaker, Retries & Backoff, Connection Pooling, Message Queues, Rate Limiting, Idempotency, CAP Consistency, Database Scaling, Load Balancers, Proxies, Observability, Security Fundamentals, and more.
- **Tier 2 (24 Domain Agents — Classification-Driven):** Microservices, AI/LLM, RAG pipelines, Mobile, Web3/Blockchain, IoT/Sensors, Kernel/OS, DevOps, Game Dev, and more.

All reports are grounded in verified **`EvidenceFact`** citations (exact file paths, line ranges, and AST snippets).

---

## Core Architectural Principles

### 1. Language Describes How; Classification Describes What
> **Fundamental Principle:** *"A programming language describes how software is written; project classification describes what the software is doing."*

SDAT never assumes fixed mappings such as `Python = backend`, `Go = backend`, `Rust = systems`, `PHP = web`, or `Dart = mobile`. A single language can power diverse workloads:
- **Python** may be a FastAPI backend, a PyGame game engine, an automation script, a cybersecurity pentest tool, or a Web3 dApp client.
- **Go** may be an API microservice, a high-throughput network proxy, a CLI developer tool, or a blockchain node.
- **Rust** may be a systems driver, an embedded controller, an async web service, a P2P networking daemon, or a smart contract engine.

Scanners extract structural code evidence; project profiling determines which domain rules apply.

**Concrete Example 1 (Non-Web3 Workload Separation):**
Consider a Python repository using PyGame with a game loop, sprite rendering, input handling, and asset loading:
- The Python scanner extracts Python/PyGame structural `EvidenceFact`s.
- Project profiling classifies the codebase as a **Game Development** workload.
- SDAT evaluates **Game Development + Core System Design** rules.
- SDAT does **NOT** apply generic Python-backend rules (e.g. demanding REST API rate limiters or SQL connection pooling) merely because the repository is written in Python.
- Similarly, Go with sockets and epoll-like behavior indicates a **Networking / Systems** workload, whereas Go with RPC client calls, wallet signing, and consensus listeners indicates a **Web3 / Blockchain** workload. Same language; completely different system-design criteria.

**Concrete Example 2 (Multi-Domain Workloads):**
A repository can belong to multiple workloads simultaneously (e.g., Python + FastAPI + Redis + Web3 RPC client). SDAT assigns multiple applicable categories (`Backend / Web API` + `Web3`) and evaluates rule packs for Core System Design, Backend, Web3, and Resilience concurrently.

### 2. Names are Clues; Behavior is Evidence
- **Weak evidence:** Filenames (e.g., `polygonService.ts`), class names, function names, variable names, comments, and isolated keywords.
- **Authoritative evidence:** AST relationships, invocations, call graphs, control-flow paths, configuration declarations, concurrency primitives, and manifest dependencies.
- *Rule:* Isolated names, comments, or keywords must never independently establish architectural conclusions or activate domain auditors.

### 3. Canonical Knowledge Architecture
SDAT cleanly separates the architectural layers:
- **Language ("How is the software written?"):** Discovered via language scanners producing structural `EvidenceFact`s.
- **Domain ("What kind of software/system is being built?"):** Workload categories (e.g., frontend, backend, web3, ml) mapped to domain `KnowledgePack`s.
- **Capability ("What observable capability exists?"):** What appears to exist structurally without making a premature audit judgment.
- **Concept ("What architectural principle should be considered?"):** Clean hierarchy separating Core concepts (caching, retry, observability) from Domain concepts (frontend rendering, web3 rpc-retry).
- **Rule ("How should that concept be evaluated?"):** Evaluates concrete structural evidence against explicit criteria and severity weights.
- **Evidence ("What concrete repository/runtime observation supports evaluation?"):** Grounded, verifiable `EvidenceFact`s with AST/file/line/snippet backing.
- **Agent ("Which specialist execution context evaluates relevant concepts?"):** Executes KnowledgePacks and evaluates domain concepts.

Canonical Relationship:
```text
Language ──────► Evidence (structural EvidenceFacts)
Domain   ──────► KnowledgePack (concepts, capabilities, rules)
Concept  ──────► Rule (evaluation criteria)
Rule     ──────► Evidence (AST facts, configurations, calls)
Agent    ──────► KnowledgePack execution (specialist audit)
```

### 4. Layered Pipeline Architecture

```text
                       TARGET REPOSITORY
                              │
                              ▼
                     Repository Discovery
                              │
                              ▼
                Language / Ecosystem Profiling
                              │
                              ▼
                   Project / Workload Profile (ProjectProfile)
                              │
                 ┌────────────┴────────────┐
                 │                         │
                 ▼                         ▼
        Language / Structural       Domain Context
             Scanners              / Knowledge Packs
                 │                         │
                 └────────────┬────────────┘
                              ▼
                         EvidenceFact
                              │
                              ▼
                    Evidence Aggregator
                              │
                              ▼
                       EvidenceBundle
                              │
                              ▼
                  Deterministic Baseline
                         Audit
                              │
                 ┌────────────┴────────────┐
                 │                         │
              NO AI                      AI ON
                 │                         │
                 │                         ▼
                 │                Research / Context
                 │                         │
                 │                         ▼
                 │                Domain / Chain-Specific
                 │                    Analysis
                 │                         │
                 │                         ▼
                 │                   DesignDelta
                 │                         │
                 └────────────┬────────────┘
                              ▼
                       Final Audit / Plan
```

### 4. Two-Tiered Web3 Auditing
Web3 / Blockchain is an application architecture and workload category, **not a programming language**. It can be implemented across Solidity, Rust, Go, TypeScript, Python, C++, etc. Furthermore, Web3 detection is distinct from Chain identification ("unknown chain" is a valid, normal state).

Web3 auditing operates across two distinct tiers:
1. **Tier 1 — Chain-Neutral Baseline (Deterministic, Zero AI):**
   Evaluates universal blockchain client responsibilities without AI or external APIs:
   - Wallet lifecycle & key protection (zero secrets in code)
   - Transaction lifecycle (creation, signing, submission, confirmation)
   - RPC communication, timeout handling, retries, and idempotency
   - Nonce management & transaction sequencing
   - Event processing, listening, and indexing
   - On-chain vs. off-chain data boundaries
   - Reorganization (reorg) tolerance and finality handling
   - Background queues, rate limiting, and failure recovery
2. **Tier 2 — Chain-Specific AI Research (Optional Enhancement):**
   - If AI is active and a chain context is identified (e.g. **Polygon** or **Ethereum**), the research layer investigates network-specific constraints (e.g. Polygon gas spikes, reorg depth conventions, custom RPC endpoints, bridge dynamics).
   - **Research is never proof:** Research findings establish context, external constraints, and recommended practices; they NEVER count as proof that the target code implements them. Target code truth comes strictly from scanner `EvidenceFact`s.
   - **`DesignDelta`:** The AI compares chain-specific research against observed `EvidenceFact`s to generate a structured `DesignDelta` proposing concrete, grounded architectural improvements tailored to the target chain.

> **SDAT Architectural Axiom:**
> *"Language tells SDAT how the code is written.
> Project classification tells SDAT what the system is doing.
> Evidence tells SDAT what the repository actually implements.
> Knowledge packs tell SDAT what should be checked.
> AI research adds domain/chain-specific context.
> DesignDelta turns grounded findings into a proposed architecture improvement plan."*


---

## AI Gateway: Freedom of Choice (Local, Hosted, BYOK)

When AI enhancement is enabled, SDAT never locks you into a single vendor. Choose what fits your workflow:

1. **Local / Open-Source Models:** Run 100% locally on your machine via runtimes like **Ollama** or **llama.cpp**. Compatible with open model families such as **Qwen Coder**, **DeepSeek**, **GPT-OSS**, **Devstral**, **Gemma** (e.g. Gemma 4), **Phi**, and **GLM**.
2. **Hosted / Free-Access Providers:** Fast developer inference via endpoints like **Groq** or **NVIDIA**.
3. **Bring-Your-Own-Key (BYOK):** Direct commercial APIs including **Google Gemini**, **OpenAI**, **Anthropic**, **Kimi**, or any custom OpenAI-compatible endpoint.
4. **Continue Without AI:** Decline AI configuration with a single keystroke. Core auditing remains completely functional.

*(Note: Model families like Gemma or Qwen are supported options; no single model is ever mandatory.)*

---

## Interactive Capabilities (Optional AI Layer)

- **AI-Enhanced Archify Reports:** Executive summaries, simplified technical breakdowns, and risk prioritizations layered over deterministic findings.
- **SDAT Chatbot (`sdat chat`):** Ask grounded questions about your audit (*"Why did rate limiting fail?"*) or general architecture questions (*"Explain the circuit breaker pattern"*).
- **Multimodal Visual Inspection:** Upload system architecture diagrams or screenshots to compare your intended design against what SDAT discovered in code.
- **Guided Solution Phase (Coming in Final Stage):** Interactive, step-by-step proposals to resolve architectural smells with explicit human-in-the-loop approval.

---

## Quick Start

### 1. Add SDAT to your project:
```bash
git submodule add https://github.com/subhadip-paul/system-design-audit-tool .system-design-tool
cd .system-design-tool
```

### 2. Run the audit (Core Mode — Zero AI Required):
```bash
make audit TARGET=../
```

### 3. (Optional) Configure AI Enhancement:
```bash
sdat ai setup
# Choose: [1] Local, [2] Hosted/Free, [3] BYOK, or [4] Continue Without AI
```

Detailed installation, local model setup, and provider credential configuration are documented in [SETUP.md](file:///D:/system-design-tool/SETUP.md).

---

## Configuration

See `config/sdat.config.yaml`:

```yaml
# Which scanners to enable for your stack
scanners:
  enabled: [python, typescript, go, rust, c_cpp, php, java] # active; ruby, swift, dart in progress

# Classification
classifier:
  enabled: true
  use_llm_refinement: false

# Research Agent (requires network, optional)
research:
  enabled: true
  max_search_queries: 10
  max_peers_to_analyze: 5

# Swarm
swarm:
  always_on: [F-01, F-02, ..., F-20]   # all foundation agents
  force_agents: []                      # override: force specific agents
  skip_agents: []                       # override: skip specific agents
  max_concurrent_agents: 4

# Output
output:
  reports_dir: docs/audit/
  formats: [markdown, json]
>>>>>>> origin/main
```

---

<<<<<<< HEAD
## 7. Generated Reports Overview

Reports are output as clean, GitHub-renderable Markdown and a standalone HTML5 dashboard:

- **`01-inventory.md`:** Structural inventory of positively identified system design patterns.
- **`02-gaps.md`:** Missing architectural patterns categorized by severity (Critical, High, Medium, Low).
- **`03-misconfigurations.md`:** Fragile or anti-pattern implementations with exact file and line citations.
- **`04-remediation.md`:** Actionable fix cards with step-by-step instructions and code snippets.
- **`index.html`:** Interactive standalone dashboard with client-side search and filtering.
- **`telemetry.json`:** Machine-readable timings, cache hit rates, and agent execution metrics.

---

## 8. Privacy, Security & Safety Invariants

- **Read-Only Target Operation:** SDAT never mutates, cleans, or writes into the target codebase being audited.
- **Root Safety Guard:** Attempts to audit system drive roots (e.g. `C:\` or `/`) are rejected immediately.
- **Secret Hygiene:** Files matching `.env*`, `*.pem`, `*.key`, `id_rsa*`, and certificate stores are permanently excluded from scans.
- **Bounded AI Context:** AI enrichment passes receive only small, sanitized snippets within a strict token budget (`4,000 tokens`).

---

## 9. Comprehensive Documentation

Explore the detailed technical documentation:

- 📖 **[Documentation Hub](docs/README.md):** Complete navigation index.
- 🚀 **[Installation Guide](docs/installation.md):** Cloned checkout, submodule, and PyPI setup.
- ⚡ **[Quick-Start Tutorial](docs/quickstart.md):** Minimal reproducible audit workflow.
- 🖥️ **[CLI Reference](docs/cli-reference.md):** Flags, arguments, options, and shell syntax.
- ⚙️ **[Configuration Reference](docs/configuration.md):** YAML schema, environment variables, and loading order.
- 🏛️ **[Architecture & Internals](docs/architecture.md):** Component design and lifecycle diagrams.
- 📊 **[Concept Coverage](docs/concept-coverage.md):** 124 concepts, taxonomy, and evidence decision model.
- 🤖 **[AI Providers Guide](docs/ai-providers.md):** Ollama, OpenRouter, Google, and Anthropic setups.
- 🔒 **[Security & Privacy](docs/security-and-privacy.md):** Boundary protections and secret filtering.
- 📋 **[Reports Reference](docs/reports.md):** Guide to inventory, gap, and remediation outputs.
- 🔧 **[Troubleshooting & FAQ](docs/troubleshooting.md):** Diagnostic recipes for common errors.
- 🛠️ **[Developer Guide](docs/development.md):** Contributing AST extractors and signal rules.
- 📦 **[Release Engineering](docs/release.md):** Packaging standards and PyPI Trusted Publishing.
- ✅ **[Release Checklist](docs/release-checklist.md):** Pre-flight release verification gates.

---

## 10. License & Contributing

- **License:** [MIT License](LICENSE)
- **Contributing:** Please read [CONTRIBUTING.md](CONTRIBUTING.md) and [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
- **Security Inquiries:** See [SECURITY.md](SECURITY.md) for responsible disclosure.

*Developed by Subhadip Paul (`shubh06`) — तन्त्रविन्यास-निरीक्षा*
=======
## Output Reports

All reports are generated under `docs/audit/`:

```
docs/audit/
├── 00-research-report.md      # Peer comparison & literature context (optional AI/research)
├── 01-swarm-report.md         # Foundation & domain agent execution breakdown
├── 02-inventory.md            # Implemented concepts grounded in verified EvidenceFacts
├── 03-gaps.md                 # Missing concepts, priority-ranked with recommendations
└── 04-misconfigurations.md    # Fragile or broken implementations with remediation guidance
```

### Example gaps report excerpt:

```markdown
## 🚨 Critical Gaps

| Concept | Priority | Recommendation |
|---------|----------|----------------|
| Circuit Breaker (F-04) | CRITICAL | Add pybreaker or tenacity around all external HTTP calls. Set failure_threshold=5, recovery_timeout=30s. |
| Rate Limiting (F-13) | CRITICAL | No rate limiting on payment endpoints. Add token-bucket rate limiter (100 req/min per user). |
| Idempotency Keys (F-09) | HIGH | Payment webhook handler lacks idempotency. Add idempotency key header check to prevent double-charges. |
```

---

## Project Structure

```
sdav1/
├── PHASES.md              # Project rules (follow before any code)
├── README.md              # This file
├── PRD.md                 # Product Requirements
├── TRD.md                 # Technical Requirements (architecture)
├── AGENTS.md              # Agent contract (how agents work)
├── TODO.md                # Implementation checklist
├── CONTRIBUTING.md        # How to add concepts, scanners, agents
├── SECURITY.md            # Threat model, security rules
├── config/
│   ├── sdat.config.yaml   # User configuration
│   └── swarm_agent_map.yaml # Agent dispatch rules
├── concepts/              # Knowledge base (system-design concepts)
│   ├── foundation/        # 20 foundation concepts (Tier 1, always-on)
│   ├── backend-web/       # Domain concepts (Tier 2, classification-driven)
│   ├── ml/                # ML/AI domain concepts
│   └── ... (24 domains total)
├── scanners/              # Language-specific AST & static analyzers
├── evidence/              # Evidence Aggregator & bundle correlation
├── classifier/            # Project type classifier (28 categories)
├── research_agent/        # Peer analysis + literature research
├── swarm/                 # Two-tier agent swarm
│   ├── orchestrator.py    # Entry point: classify → research → dispatch → merge → render
│   ├── merger.py          # Deduplicate + resolve conflicts across agents
│   └── agents/            # 20 F-agents + 24 D-agents + F-99
└── renderer/              # Report generator
```

---

## Agent Architecture

### Tier 1 — Foundation Agents (20, always-on)

F-01 Caching, F-02 HLD, F-03 LLD, F-04 Circuit Breaker, F-05 Retries, F-06 Connection Pooling, F-07 Message Queues, F-08 Fault Tolerance, F-09 Idempotency, F-10 CAP Consistency, F-11 Database Scaling, F-12 Consistent Hashing, F-13 Rate Limiting, F-14 Load Balancers, F-15 Proxies, F-16 Protocols, F-17 Client-Server, F-18 Latency/Bandwidth, F-19 Observability, F-20 Security Fundamentals

### Tier 2 — Domain Agents (24, classification-driven)

D-01 API Design, D-02 Billing, D-03 Data Layer, D-04 AI/LLM, D-05 Computer Vision, D-06 GNN, D-07 Sequential Models, D-08 Mobile, D-09 Blockchain, D-10 Security/Pentest, D-11 OS/Embedded, D-12 Bots, D-13 Database Internals, D-14 Agentic Automation, D-15 DevOps, D-16 Game Dev, D-17 Sensor/IoT, D-18 Networking, D-19 Multi-Agent Orchestrator, D-20 Personal LLM, D-21 Frontend, D-22 Backend, D-23 Workflow Automation, D-24 Infrastructure

---

## Contributing

See `CONTRIBUTING.md`. We welcome:
- New system-design concepts (PRs to `concepts/`)
- New language scanners (PRs to `scanners/`)
- New domain agents (PRs to `swarm/agents/`)
- Bug reports and feature requests

---

## Why two tiers?

**Tier 1 (Foundation):** These 20 foundation agents audit the core architectural capabilities that apply to software systems regardless of domain. A FastAPI backend, a Flutter game, an OS kernel — all need resilience, all need security, all need observability. Running them always ensures baseline quality.

**Tier 2 (Domain):** Domain-specific concepts (e.g., reorg tolerance for Web3, ECS patterns for games, SCADA protocols for IoT) are only relevant when the project matches that domain. Dynamic dispatch driven by project profiling keeps audit time bounded.

---

*Built by Subhadip Paul. Designed for the system-design community.*
>>>>>>> origin/main
