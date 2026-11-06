# SDAT — System Design Audit Tool (NIRĪKṢĀ)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python: 3.10+](https://img.shields.io/badge/Python-3.10%20%7C%203.11%20%7C%203.12%20%7C%203.13-brightgreen.svg)](pyproject.toml)
[![Architecture: Two-Tier Swarm](https://img.shields.io/badge/Architecture-Two--Tier%20Swarm-purple.svg)](docs/architecture.md)
[![Concept Invariant: Zero False-PASS](https://img.shields.io/badge/Concepts-124%20Canonical-orange.svg)](docs/concept-coverage.md)

**SDAT (System Design Audit Tool / NIRĪKṢĀ / तन्त्रविन्यास-निरीक्षा)** is an open-source, provider-agnostic, portable architecture auditor designed to bridge the chasm between high-level architectural theories and actual source-code implementation truth.

Repository: **[https://github.com/Subhadip-Paul2006/SD-tool](https://github.com/Subhadip-Paul2006/SD-tool)**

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

#### A. Standard PyPI Installation
```bash
pip install sdat-niriksha
```

#### B. Source Checkout (Developer Setup)
```bash
git clone https://github.com/Subhadip-Paul2006/SD-tool.git sdat
cd sdat
python -m venv .venv

# Windows PowerShell:
.venv\Scripts\Activate.ps1
# Linux / macOS:
source .venv/bin/activate

pip install -e ".[dev]"
```

#### C. Git Submodule (Embedded in Existing Project)
```bash
git submodule add https://github.com/Subhadip-Paul2006/SD-tool.git tools/sdat
pip install -e tools/sdat
```

---

## 6. Example Usage

### 1. Run a Deterministic Offline Audit
Scan a project repository and generate complete reports in `docs/audit`:
```bash
sdat audit /path/to/my-project
```

### 2. Specify Output Directory & Workload Type
```bash
sdat audit /path/to/my-project --output-dir reports/arch --project-type backend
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
```

---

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

## 10. License, Support & Contributing

- **License:** [MIT License](LICENSE) (see also [NOTICE](NOTICE))
- **Contributing:** Please read [CONTRIBUTING.md](CONTRIBUTING.md) and [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
- **Support:** See [SUPPORT.md](SUPPORT.md) for bug reports, discussions, and guidance.
- **Security Inquiries:** See [SECURITY.md](SECURITY.md) for responsible disclosure.
- **Citation:** See [CITATION.cff](CITATION.cff) for academic and technical citation metadata.

*Developed by Subhadip Paul (`shubh06`) — तन्त्रविन्यास-निरीक्षा*
