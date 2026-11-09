# SDAT Architecture & System Internals

This document provides a comprehensive technical overview of the **System Design Audit Tool (SDAT / NIRĪKṢĀ)** architecture. It details component boundaries, AST scanner implementations, the Common Evidence Model (CEM), two-tier multi-agent swarm orchestration, the deterministic decision engine, and report generation.

---

## 1. High-Level Subsystem Organization

Based on the Archify structural analysis (402 subsystems, 2,145 cross-subsystem flows, 5,202 code nodes), SDAT is partitioned into clean, decoupled layers:

```
┌────────────────────────────────────────────────────────────────────────┐
│ 1. CLI & Interactive Layer                                              │
│    sdat.cli, sdat.interactive (Rich/Inquirer CLI onboarding)           │
├────────────────────────────────────────────────────────────────────────┤
│ 2. Pipeline Orchestration & Telemetry                                  │
│    sdat.orchestrator, sdat.events, sdat.telemetry                      │
├────────────────────────────────────────────────────────────────────────┤
│ 3. Target Discovery & Safety Invariants                                │
│    sdat.discovery, sdat.orchestrator.is_secret_file                    │
├────────────────────────────────────────────────────────────────────────┤
│ 4. Multi-Language AST Scanners                                         │
│    sdat.scanners (Python, TypeScript, Go, Rust, C/C++, PHP, Java)      │
├────────────────────────────────────────────────────────────────────────┤
│ 5. Common Evidence Model (CEM) & Aggregator                            │
│    sdat.evidence.aggregator, sdat.models.EvidenceFact, SignalBridge    │
├────────────────────────────────────────────────────────────────────────┤
│ 6. Swarm Agent Runtime & KnowledgePacks                                │
│    sdat.agents.runtime_registry, sdat.swarm.orchestrator,              │
│    sdat.knowledge (124 Canonical Concepts, Taxonomy, Aliases)         │
├────────────────────────────────────────────────────────────────────────┤
│ 7. Canonical Signal Rules & Decision Engine                            │
│    sdat.rules.engine, sdat.knowledge.general_system_pack,              │
│    Static vs External Runtime Separation (Zero False-PASS)             │
├────────────────────────────────────────────────────────────────────────┤
│ 8. Optional AI Gateway (Offline / Fail-Open)                           │
│    sdat.ai.gateway, sdat.ai.enrichment, sdat.ai.providers             │
├────────────────────────────────────────────────────────────────────────┤
│ 9. Deterministic Report Generation                                     │
│    sdat.renderer.renderer, Jinja2 Markdown/HTML Templates              │
└────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Core Subsystems & Provenance

### 2.1 CLI & Onboarding (`sdat.cli`, `sdat.wizard`)
- **Location:** [`sdat/cli.py`](../sdat/cli.py), [`sdat/wizard.py`](../sdat/wizard.py)
- **Responsibilities:**
  - Provides dual console scripts: `sdat` and `niriksha`.
  - Implements subcommands: `audit`, `setup`, `config`, `version`, and `providers`.
  - Handles non-interactive CI execution and interactive terminal wizardry via `sdat.wizard.OnboardingWizard`.

### 2.2 Pipeline Orchestrator (`sdat.orchestrator`)
- **Location:** [`sdat/orchestrator.py`](../sdat/orchestrator.py)
- **Responsibilities:**
  - Validates target root safety (rejects drive roots like `C:\` or `/` to prevent catastrophic traversal).
  - Emits real-time lifecycle events (`TargetValidatedEvent`, `ScannerStartEvent`, `EvidenceAggregationEvent`, `AuditCompleteEvent`).
  - Coordinates thread pools with bounded concurrency (`max_workers=4` default).
  - Collects fine-grained execution metrics via `AuditTelemetry`.

### 2.3 Multi-Language Source Scanners (`sdat.scanners`)
- **Location:** [`sdat/scanners/`](../sdat/scanners/)
- **Supported Languages:**
  - **Python:** AST tree visitor parsing imports, class instantiations, decorators, function calls, and async keywords.
  - **TypeScript / JavaScript:** Babel/Regex token parser extracting imports, Axios/Fetch calls, Express/Fastify routes, and Redis/Postgres drivers.
  - **Go:** Go AST analyzer extracting imports, goroutines, channel operations, and HTTP middleware.
  - **Rust:** Cargo dependencies, `tokio`/`async-std` runtimes, and trait implementations.
  - **C / C++:** Preprocessor includes, pthread/thread concurrency, and POSIX socket calls.
  - **PHP:** Composer dependencies, PDO queries, and Laravel/Symfony service bindings.
  - **Java / Kotlin:** Package imports, Spring Boot annotations, and JDBC/JPA configurations.
- **Safety Invariant:** All scanners strictly honor `is_secret_file()`. Files such as `.env`, `.pem`, `id_rsa`, `.key`, and `.p12` are rejected before read operations.

### 2.4 Common Evidence Model (CEM) (`sdat.evidence`)
- **Location:** [`sdat/evidence/aggregator.py`](../sdat/evidence/aggregator.py), [`sdat/models.py`](../sdat/models.py)
- **Data Structure:** `EvidenceFact`
  - Strongly typed structural fact containing `kind` (import, call, instantiation, config_key), `subject`, `file_path`, `line_range`, `snippet`, `call_args_schema`, and `extraction_confidence`.
  - Normalized across all 7 programming languages into a unified taxonomy.
- **Signal Bridge:** Backward-compatible translation layer converting structural facts into string signals for legacy agent consumption while preserving full provenance.

### 2.5 Concept Registry & Alias Resolution (`sdat.knowledge`)
- **Location:** [`sdat/knowledge/registry.py`](../sdat/knowledge/registry.py)
- **Responsibilities:**
  - Manages the authoritative registry of **124 canonical system-design concepts**.
  - Provides bi-directional alias resolution (e.g. mapping legacy `foundation.caching` to canonical `core.caching`).
  - Validates registry integrity via `registry.validate_integrity()`, ensuring no phantom or unmapped concepts exist.

### 2.6 Two-Tier Swarm Orchestrator & Runtime Registry (`sdat.swarm`)
- **Location:** [`sdat/swarm/orchestrator.py`](../sdat/swarm/orchestrator.py), [`sdat/swarm/registry.py`](../sdat/swarm/registry.py)
- **Responsibilities:**
  - **Tier 1 (Foundation Agents):** F-01 through F-20 audit fundamental distributed systems patterns (caching, retries, circuit breakers, rate limiting, connection pooling, etc.).
  - **Tier 2 (Domain Agents):** D-01 through D-24 audit specialized domains (backend architecture, frontend UI, DevOps pipelines, Web3 smart contracts, ML/NLP architectures).
  - **Lifecycle Status Tracking:** Explicitly differentiates 7 lifecycle states: `CONFIGURED`, `AVAILABLE`, `PENDING_IMPLEMENTATION`, `UNSUPPORTED`, `DISPATCHED`, `EXECUTED`, and `FAILED`. Prevents silent skipping of configured agents and ensures failed agents are never falsely reported as executed.
  - **Resilience:** Bounded worker pool, per-agent timeouts (default 30s), and failure isolation. Agent failures do not abort the overall audit.
  - **Decision Merger:** Merges multi-agent decisions, resolving ownership ties using explicit domain ownership contracts.

### 2.7 Project Workload Classifier (`sdat.classifier`)
- **Location:** [`sdat/classifier/classifier.py`](../sdat/classifier/classifier.py), [`sdat/classifier/models.py`](../sdat/classifier/models.py), [`sdat/classifier/rules.py`](../sdat/classifier/rules.py)
- **Principles:**
  - **Language != Purpose:** Never infers project architecture from programming language alone.
  - **Multi-Source Evidence Scoring:** Analyzes package manifests (`package.json`, `pyproject.toml`, `requirements.txt`, `Cargo.toml`, `go.mod`), structural sentinels, AST frameworks/libraries, and entry points.
  - **User Override Strict Precedence:** Explicit CLI `--project-type` flags strictly override heuristic classification while preserving detected language/framework facts.
  - **Workload Categories:** Supports canonical categories including `frontend`, `backend`, `fullstack`, `cli-tool`, `gaming`, `data-engineering`, `ml-pipeline`, `library-sdk`, and safe fallback to `unknown`.
  - **Agent Applicability Routing:** Computes `ProjectProfile.applicable_agents` via `concepts/project-classifications.yaml`, preventing inappropriate domain agent dispatch (e.g. backend agents on frontend projects).

### 2.8 Decision Engine & Zero False-PASS Separation
- **Location:** [`sdat/rules/engine.py`](../sdat/rules/engine.py), [`sdat/knowledge/general_system_pack.py`](../sdat/knowledge/general_system_pack.py), [`sdat/evidence/aggregator.py`](../sdat/evidence/aggregator.py)
- **Crucial Rule:** **Names are clues; behavior is evidence.**
- **Static vs. Runtime Separation:** Concepts that require live runtime telemetry (e.g., P99 latency budgets, live connection pool exhaustion, hot partition imbalance) are classified as `REQUIRES_EXTERNAL_EVIDENCE` or `INSUFFICIENT_EVIDENCE`.
- SDAT **never** issues a false `IMPLEMENTED` decision based solely on a class name or import without verifiable behavioral execution.

### 2.8 Optional AI Gateway (`sdat.ai`)
- **Location:** [`sdat/ai/gateway.py`](../sdat/ai/gateway.py), [`sdat/ai/config.py`](../sdat/ai/config.py)
- **Responsibilities:**
  - Provider abstraction supporting local models (Ollama) and cloud APIs (OpenRouter, Google GenAI, Anthropic, OpenAI, Groq, Mistral, Cohere).
  - Strictly optional: The audit engine operates deterministically when `auditor.provider: none`.
  - Fail-Open Semantics: Network timeouts, malformed responses, or rate limits are logged and gracefully skipped without failing the audit.
  - Zero Evidence Leakage: Token budgets are strictly bounded (`context_budget_tokens: 4000`), and secret files are permanently excluded.

### 2.9 Report Renderer (`sdat.renderer`)
- **Location:** [`sdat/renderer/renderer.py`](../sdat/renderer/renderer.py), [`sdat/renderer/templates/`](../sdat/renderer/templates/)
- **Outputs:**
  - `01-inventory.md`: Structural inventory of discovered patterns and verified capabilities.
  - `02-gaps.md`: Missing architectural concepts categorized by severity (Critical, High, Medium, Low).
  - `03-misconfigurations.md`: Detailed anti-patterns, smelly configurations, and code snippets.
  - `04-remediation.md`: Actionable remediation guidance cards with copy-pasteable code examples.
  - `index.html`: Standalone, self-contained HTML dashboard with filtering, search, and charts.
  - `telemetry.json`: Machine-readable audit metrics, execution times, and cache hit ratios.

---

## 3. Audit Lifecycle Architecture

The Mermaid flowchart below illustrates the end-to-end execution flow of an SDAT audit, including target validation, multi-language scanning, evidence aggregation, swarm agent evaluation, decision resolution, error handling, and terminal outputs.

```mermaid
flowchart TD
    START([CLI Invocation: sdat audit]) --> VAL_TARGET{Validate Target Path}
    
    VAL_TARGET -- "Dangerous Path\n(e.g., C:\\, /)" --> ERR_PATH[Raise PermissionError / Abort]
    VAL_TARGET -- "Target Missing" --> ERR_NOTFOUND[Raise FileNotFoundError / Abort]
    VAL_TARGET -- "Valid Directory" --> LOAD_CFG[Load & Resolve Config\nsdat.config.yaml]
    
    LOAD_CFG --> DISCO[Target File Discovery\nFilter Secrets & Excludes]
    DISCO --> CACHE_CHK{Content Hash Cache\nHit?}
    
    CACHE_CHK -- "Cached" --> LOAD_CACHE[Load Cached Facts]
    CACHE_CHK -- "Uncached" --> RUN_SCANNERS[Execute Multi-Language Scanners\nPython, TS, Go, Rust, C++, PHP, Java]
    
    RUN_SCANNERS --> AGG_EVIDENCE[Aggregate Common Evidence Model\nsdat.evidence.aggregator]
    LOAD_CACHE --> AGG_EVIDENCE
    
    AGG_EVIDENCE --> SWARM_INIT[Initialize Swarm Orchestrator\nruntime_registry]
    
    SWARM_INIT --> SWARM_EXEC{Execute Two-Tier Swarm\nBounded Workers}
    
    subgraph S_SWARM["Swarm Agent Execution"]
        SWARM_EXEC --> TIER1["Tier 1: Foundation Agents (F-01..F-20)\nCaching, Retries, CB, Security"]
        SWARM_EXEC --> TIER2["Tier 2: Domain Agents (D-01..D-24)\nAPIs, DevOps, Web3, ML"]
        TIER1 & TIER2 --> AGENT_TIMEOUT{Agent Timeout\n(30s)?}
        AGENT_TIMEOUT -- Yes --> AGENT_CANCEL[Mark Agent Timeout / Degrade]
        AGENT_TIMEOUT -- No --> AGENT_DECISION[Emit Raw Decisions]
    end
    
    AGENT_CANCEL --> MERGE_DEC[Merge & Deduplicate Decisions\nsdat.swarm.merger]
    AGENT_DECISION --> MERGE_DEC
    
    MERGE_DEC --> EVAL_RULES[Zero False-PASS Evaluation\nsdat.knowledge.general_system_pack]
    
    EVAL_RULES --> EVIDENCE_BRANCH{Evidence Type\nClassification}
    EVIDENCE_BRANCH -- "Static AST Verified" --> DEC_IMPL[Decision: IMPLEMENTED]
    EVIDENCE_BRANCH -- "AST Pattern Deficient" --> DEC_MIS[Decision: MISCONFIGURED]
    EVIDENCE_BRANCH -- "No Evidence Found" --> DEC_MISS[Decision: MISSING]
    EVIDENCE_BRANCH -- "Requires Telemetry" --> DEC_EXT[Decision: REQUIRES_EXTERNAL_EVIDENCE]
    
    DEC_IMPL & DEC_MIS & DEC_MISS & DEC_EXT --> AI_CHECK{AI Provider\nEnabled?}
    
    AI_CHECK -- "none (Offline)" --> RENDER_REPORTS[Render Deterministic Reports\nJinja2 Engine]
    AI_CHECK -- "Enabled (Ollama, API)" --> AI_GATEWAY[AI Provider Gateway\nsdat.ai.gateway]
    
    AI_GATEWAY --> AI_SUCCESS{Gateway Call\nSuccessful?}
    AI_SUCCESS -- "Timeout / Error" --> AI_FALLBACK[Fail-Open: Fallback to Deterministic Cards]
    AI_SUCCESS -- "Success" --> AI_ENRICH[Enrich Remediation Cards]
    
    AI_FALLBACK --> RENDER_REPORTS
    AI_ENRICH --> RENDER_REPORTS
    
    RENDER_REPORTS --> WRITE_FILES[Write Output Artifacts\n01-inventory, 02-gaps, 03-misconfig, 04-remediation, HTML]
    WRITE_FILES --> TELEM[Record Telemetry & Timings\ntelemetry.json]
    TELEM --> FINISH([Exit Code 0 / Audit Complete])

    classDef success fill:#16a34a,stroke:#15803d,color:#ffffff;
    classDef warning fill:#ca8a04,stroke:#a16207,color:#ffffff;
    classDef danger fill:#dc2626,stroke:#b91c1c,color:#ffffff;
    classDef neutral fill:#3b82f6,stroke:#1d4ed8,color:#ffffff;

    class FINISH,DEC_IMPL success;
    class DEC_MIS,DEC_EXT,AI_FALLBACK warning;
    class ERR_PATH,ERR_NOTFOUND,AGENT_CANCEL danger;
    class START,LOAD_CFG,AGG_EVIDENCE,MERGE_DEC,RENDER_REPORTS neutral;
```

---

## 4. Audit Execution Sequence

The Mermaid sequence diagram below shows the detailed control flow and asynchronous message passing between CLI, Orchestrator, Scanners, Swarm Agents, Decision Engine, and the Report Renderer during a typical audit.

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant CLI as sdat.cli
    participant Orch as sdat.orchestrator
    participant Disc as sdat.discovery
    participant Scanners as sdat.scanners
    participant Agg as sdat.evidence.aggregator
    participant Swarm as sdat.swarm.orchestrator
    participant Agents as Swarm Agents (F-01..F-20, D-01..D-24)
    participant Engine as Decision Engine
    participant Gateway as sdat.ai.gateway
    participant Renderer as sdat.renderer

    User->>CLI: sdat audit /path/to/project
    CLI->>Orch: run_audit_pipeline(target_root, config)
    Orch->>Disc: discover_files(target_root)
    Disc-->>Orch: filtered_source_files (secrets excluded)
    
    Orch->>Scanners: scan_files(filtered_source_files)
    activate Scanners
    par Python AST
        Scanners->>Scanners: parse_python_ast()
    and TypeScript / JS
        Scanners->>Scanners: parse_ts_tokens()
    and Go / Rust / Others
        Scanners->>Scanners: parse_language_structures()
    end
    Scanners-->>Orch: raw_evidence_facts
    deactivate Scanners
    
    Orch->>Agg: aggregate_evidence(raw_evidence_facts)
    Agg-->>Orch: correlated_evidence_bundle
    
    Orch->>Swarm: dispatch(bundle, project_profile)
    activate Swarm
    Swarm->>Agents: evaluate_concepts(parallel, max_workers=4)
    activate Agents
    Agents-->>Swarm: individual_agent_decisions
    deactivate Agents
    Swarm->>Swarm: merge_and_deduplicate()
    Swarm-->>Orch: merged_decisions
    deactivate Swarm
    
    Orch->>Engine: evaluate_zero_false_pass(merged_decisions)
    Engine-->>Orch: verified_decisions (Static vs Runtime separated)
    
    opt AI Provider Enabled & Configured
        Orch->>Gateway: enrich_remediation(verified_decisions)
        activate Gateway
        Gateway-->>Orch: enriched_plain_language_cards
        deactivate Gateway
    end
    
    Orch->>Renderer: render_all_reports(verified_decisions, output_dir)
    activate Renderer
    Renderer->>Renderer: render_inventory()
    Renderer->>Renderer: render_gaps()
    Renderer->>Renderer: render_misconfigurations()
    Renderer->>Renderer: render_remediation()
    Renderer->>Renderer: render_html_dashboard()
    Renderer-->>Orch: report_file_paths
    deactivate Renderer
    
    Orch->>Orch: write_telemetry(telemetry.json)
    Orch-->>CLI: AuditResult (summary counts, paths)
    CLI-->>User: Console Summary Table & Exit Code 0
```
