# SDAT / NIRĪKṢĀ Documentation Hub

Welcome to the documentation suite for **SDAT (System Design Audit Tool / NIRĪKṢĀ)**.
SDAT is an open-source, deterministic, language-agnostic architecture auditor that evaluates software codebases for distributed systems best practices, resilience patterns, and scalability bottlenecks.

---

## 1. Documentation Index by Audience

### 🚀 Getting Started & New Users
* **[Root Overview](../README.md):** Project mission, core philosophy, and feature summary.
* **[Installation Guide](installation.md):** Install from source checkout, Git submodule, or PyPI (`sdat-niriksha` candidate).
* **[Quick-Start Guide](quickstart.md):** Run your first deterministic audit in under 5 minutes.
* **[CLI Reference](cli-reference.md):** Comprehensive flag, option, and command-line syntax guide for `sdat` and `niriksha`.
* **[Configuration Reference](configuration.md):** Schema guide for `sdat.config.yaml`, environment variables, and loading precedence.

### 🏛️ Architecture & Deep Internals
* **[Architecture & Internals](architecture.md):** Component design, AST scanners, CEM evidence model, multi-agent swarm, and decision engine.
* **[System Overview](architecture/system-overview.md):** High-level topology and component interactions.
* **[Evidence Model & Aggregator](architecture/evidence-model.md):** Common Evidence Model (CEM), `EvidenceFact`, and cross-file correlation.
* **[Swarm Execution Engine](architecture/swarm-execution.md):** Resilient multi-agent execution, timeouts, retries, and merging.
* **[AI Provider Gateway](architecture/ai-provider-gateway.md):** Multi-provider abstraction, token budgeting, and offline fail-open behavior.
* **[Visual Diagrams](diagrams/README.md):** Mermaid diagram catalog covering architecture, audit lifecycle, and release pipelines.

### 📊 Concept Coverage & Reports
* **[Concept Coverage & Taxonomy](concept-coverage.md):** Complete catalog of 124 canonical concepts, taxonomy categories, and evidence source types.
* **[Reports Reference](reports.md):** Detailed guide to generated markdown reports (`01-inventory.md`, `02-gaps.md`, `03-misconfigurations.md`, `04-remediation.md`) and HTML outputs.
* **[Troubleshooting & FAQ](troubleshooting.md):** Common errors, scanner issues, provider fallbacks, and diagnostics.

### 🔒 Security, Privacy & AI
* **[Security & Privacy](security-and-privacy.md):** Boundary defense, secret exclusion, local data isolation, and safety invariants.
* **[AI Providers Guide](ai-providers.md):** Setup and configuration for local Ollama, OpenRouter, Google GenAI, and Anthropic.
* **[Security Policy](../SECURITY.md):** Vulnerability reporting and responsible disclosure policy.

### 🛠️ Contributors & Maintainers
* **[Contributor Guidelines](../CONTRIBUTING.md):** Developer setup, workflow, and quality gates.
* **[Code of Conduct](../CODE_OF_CONDUCT.md):** Contributor covenant standards.
* **[Contributing Documentation](contributing-documentation.md):** Style guides and markdown rules.
* **[Documentation Maintenance](operations/documentation-maintenance.md):** Verification runbooks and link checking.
* **[Testing & Validation](operations/testing-and-validation.md):** 579-test regression suite execution and test fixtures.
* **[Development Guide](development.md):** Authoring new scanners, rules, agents, and KnowledgePacks.
* **[Release Engineering Guide](release.md):** Packaging standards, PyPI Trusted Publishing (OIDC), and version management.
* **[Release Checklist](release-checklist.md):** Step-by-step pre-flight verification checklist.
* **[Changelog](../CHANGELOG.md):** Version history and milestone logs.

---

## 2. High-Level System Architecture

```mermaid
flowchart TD
    subgraph S_INPUT["Input & Discovery"]
        CLI["CLI Commands\n(sdat / niriksha)"] --> DISCO["Target Discovery\n& Secret Filter"]
        DISCO --> CONF["Config Loader\n(sdat.config.yaml)"]
    end

    subgraph S_SCAN["Multi-Language Scanners"]
        CONF --> SC_PY["Python AST"]
        CONF --> SC_TS["TypeScript / JS"]
        CONF --> SC_GO["Go AST"]
        CONF --> SC_RS["Rust"]
        CONF --> SC_JV["Java / Kotlin"]
        CONF --> SC_CPP["C / C++"]
        CONF --> SC_PHP["PHP"]
    end

    subgraph S_CEM["Common Evidence Model (CEM)"]
        SC_PY & SC_TS & SC_GO & SC_RS & SC_JV & SC_CPP & SC_PHP --> AGG["Evidence Aggregator\n(sdat/evidence/)"]
        AGG --> FACTS["Correlated EvidenceFacts\n& Concept Bundles"]
    end

    subgraph S_SWARM["Two-Tier Multi-Agent Swarm"]
        FACTS --> ORCH["Swarm Orchestrator\n(Bounded Workers + Timeouts)"]
        ORCH --> TIER1["Tier 1: Foundation Agents\n(Caching, Retries, Auth, DB)"]
        ORCH --> TIER2["Tier 2: Domain Agents\n(Backend, Frontend, DevOps, ML, Web3)"]
        TIER1 & TIER2 --> MERGER["Decision Merger\n(Conflict Resolution)"]
    end

    subgraph S_DECISION["Evidence Decision Engine"]
        MERGER --> RULES["Canonical Signal Rules\n(47 Rule Packs)"]
        RULES --> EVAL["Zero False-PASS Evaluator\n(Static vs Runtime Separation)"]
    end

    subgraph S_AI["Optional AI Enhancement Layer"]
        EVAL -. Optional .-> GATEWAY["AI Provider Gateway\n(Ollama, OpenRouter, Google, Anthropic)"]
        GATEWAY -. Fail-Open .-> REMEDIATION["Plain-Language\nRemediation & Summary"]
    end

    subgraph S_OUTPUT["Deterministic Reports"]
        EVAL --> RENDERER["Archify Report Renderer\n(Jinja2 Engine)"]
        REMEDIATION -. Enriched .-> RENDERER
        RENDERER --> REP_INV["01-inventory.md"]
        RENDERER --> REP_GAP["02-gaps.md"]
        RENDERER --> REP_MIS["03-misconfigurations.md"]
        RENDERER --> REP_REM["04-remediation.md"]
        RENDERER --> REP_HTML["Standalone HTML Report"]
        RENDERER --> TELEMETRY["telemetry.json"]
    end

    classDef primary fill:#2563eb,stroke:#1d4ed8,color:#ffffff,stroke-width:2px;
    classDef engine fill:#0f172a,stroke:#38bdf8,color:#f8fafc,stroke-width:2px;
    classDef output fill:#047857,stroke:#059669,color:#ffffff,stroke-width:2px;
    classDef opt fill:#475569,stroke:#94a3b8,color:#ffffff,stroke-width:1px,stroke-dasharray: 5 5;

    class CLI,DISCO primary;
    class SC_PY,SC_TS,SC_GO,AGG,ORCH,MERGER,RULES,EVAL engine;
    class REP_INV,REP_GAP,REP_MIS,REP_REM,REP_HTML,TELEMETRY output;
    class GATEWAY,REMEDIATION opt;
```

---

## 3. Core Philosophy: AI is Strictly Optional

```text
SDAT WITHOUT AI = 100% Deterministic, Offline, Zero-Cost System-Design Audit
SDAT WITH AI    = Core Audit + Grounded Plain-Language Summaries & Explanations
```

SDAT's deterministic core engine requires **no network connection, no cloud accounts, and no LLM API tokens**. Scanners, AST parsers, swarm agents, signal rules, and markdown report generators operate entirely on local disk.
