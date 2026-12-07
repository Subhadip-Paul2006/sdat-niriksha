# SDAT / NIRĪKṢĀ System Architecture & Subsystem Boundaries

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **Codename** | NIRĪKṢĀ Phase 0 |
| **Purpose** | Provide a rigorous technical description of SDAT's end-to-end audit pipeline, subsystem boundaries, data contracts, and execution lifecycle. |
| **Single Responsibility** | Define the structural topology, 6-stage audit data flow, decoupled subsystem interfaces, and concurrency model. |
| **Intended Consumers** | Core maintainers, subsystem architects, autonomous agent orchestrators, and security auditors. |
| **Scope** | Complete codebase architecture across `sdat/`, including CLI, scanners, evidence aggregator, swarm runtime, AI gateway, and report renderers. |
| **Source References** | `TRD.md`, `docs/architecture.md`, `docs/diagrams/system-architecture.mmd`, `sdat/orchestrator.py`. |
| **Related Documents** | [`.sdat/context/evidence-model.md`](evidence-model.md), [`.sdat/context/scoring-model.md`](scoring-model.md), [`.sdat/swarm/coordination-protocol.md`](../swarm/coordination-protocol.md). |

---

## 1. Architectural Principles & Subsystem Partitioning

SDAT is architected as an event-driven, decoupled pipeline designed around five foundational invariants:
1. **Separation of Fact and Verdict:** Scanners observe code facts (`EvidenceFact`); specialist agents evaluate architectural verdicts (`Decision`). Scanners never make system-design judgments.
2. **Deterministic Offline Core:** The entire pipeline from AST scanning to Markdown reports operates with zero network access and zero AI dependencies.
3. **Language-Agnostic Common Evidence Model (CEM):** Structural code facts from Python, TypeScript, Go, Rust, C/C++, PHP, and Java are normalized into a single unified taxonomy.
4. **Strict Subsystem Isolation:** The AI Gateway, Research Agent, and Report Renderers communicate solely through immutable dataclasses and JSON artifacts.
5. **Absolute Read-Only Target Safety:** The target codebase is accessed strictly in read-only mode, protected by path validation and secret filtering.

---

## 2. The 6-Stage Audit Lifecycle & Data Flow

The audit pipeline proceeds through six sequential stages coordinated by `sdat.orchestrator.PipelineOrchestrator`:

```mermaid
flowchart TD
    subgraph S1["Stage 1: Target Discovery & Classification"]
        DIR["Target Directory (target_root)"] --> SAFE["Path Safety Check (is_safe_path)"]
        SAFE --> CLAS["Workload Classifier (sdat/classifier/)"]
        CLAS --> PROF["ProjectProfile (languages, frameworks, types)"]
    end

    subgraph S2["Stage 2: AST Scanning & Fact Extraction"]
        PROF --> SCAN["Multi-Language AST Scanners (sdat/scanners/)"]
        SCAN --> AGGR["Evidence Aggregator (sdat/evidence/aggregator.py)"]
        AGGR --> CEM["Common Evidence Model (CEM) EvidenceFacts"]
    end

    subgraph S3["Stage 3: Two-Tier Swarm Evaluation"]
        CEM --> BB["Immutable Blackboard Context"]
        BB --> TIER1["Tier 1: Foundation Agents (F-01..F-20, F-99)"]
        BB --> TIER2["Tier 2: Domain Agents (D-01..D-24)"]
    end

    subgraph S4["Stage 4: Merger & Conflict Resolution"]
        TIER1 --> MERGE["Swarm Merger (sdat/merger.py)"]
        TIER2 --> MERGE
        MERGE --> DEDUP["Ownership & Confidence Arbitration"]
        DEDUP --> UDEC["Canonical decisions.json"]
    end

    subgraph S5["Stage 5: 4-Tier Scoring & Health Computation"]
        UDEC --> SCORE["Universal Scoring Engine (sdat/knowledge/scoring.py)"]
        SCORE --> DIMS["Dimension & Domain Scores"]
        SCORE --> APPS["Composite Health Score (0-100)"]
    end

    subgraph S6["Stage 6: Report Generation & Archify Rendering"]
        UDEC --> GATE{"Optional AI Gateway (sdat/ai/gateway.py)"}
        GATE -->|Offline / none| DET["Deterministic Explanations"]
        GATE -->|Active Provider| ENR["AI Narrative Summaries & Cards"]
        DET --> REND["Report Renderer (sdat/renderers/)"]
        ENR --> REND
        REND --> ARCH["Archify Diagrams & Markdown Reports (docs/audit/)"]
    end
```

### Stage 1: Target Discovery & Classification
- **Modules:** `sdat.orchestrator`, `sdat.discovery`, `sdat.classifier.workload_classifier`.
- **Process:** Validates that `target_root` is an accessible directory and not a drive root (`C:\`, `/`). Scans package manifests (`package.json`, `pyproject.toml`, `go.mod`, `Cargo.toml`) and framework markers to generate an immutable `ProjectProfile` classifying primary and secondary workloads.

### Stage 2: AST Scanning & Fact Extraction (CEM)
- **Modules:** `sdat.scanners.*`, `sdat.evidence.aggregator`.
- **Process:** Invokes language-specific AST scanners concurrently. Scanners parse files, extract structural invocations (imports, calls, decorators, config keys), enforce secret exclusions (`.env`, `*.key`), clamp snippet lengths to 200 characters, and aggregate observations into `EvidenceFact` collections.

### Stage 3: Two-Tier Swarm Evaluation
- **Modules:** `sdat.swarm.orchestrator`, `sdat.knowledge.models`, `sdat.agents.runtime_registry`.
- **Process:** Specialist agents execute against an immutable project context bundle:
  - **Foundation Tier (F-01..F-20):** Evaluates universal resilience concepts (caching, retries, circuit breakers, rate limiting).
  - **Domain Tier (D-01..D-24):** Evaluates domain-specific patterns matching the detected `ProjectProfile`.
  - Agents produce strongly-typed `Decision` objects citing file, line, snippet, and confidence.

### Stage 4: Merger & Conflict Resolution
- **Modules:** `sdat.merger`.
- **Process:** Resolves overlapping decisions. Where multiple agents evaluate the same concept, the merger prefers the designated concept owner; ties are broken by higher architectural confidence. Outputs the canonical, validated `decisions.json`.

### Stage 5: 4-Tier Scoring & Health Computation
- **Modules:** `sdat.knowledge.scoring.UniversalScoringEngine`.
- **Process:** Maps rule evaluation statuses to dimensional scores, aggregates dimensional scores into domain scores, and computes the composite application health score (0–100) with calibrated critical/high defect deductions.

### Stage 6: Report Generation & Archify Rendering
- **Modules:** `sdat.ai.gateway`, `sdat.renderers.renderer`.
- **Process:** In offline mode (`provider: none`), generates deterministic Jinja2-templated Markdown and JSON reports. When an AI provider is configured, the AI Gateway enriches findings with plain-language explanations. Generates visualization inputs for Archify.

---

## 3. Subsystem Boundaries & Decoupling

| Subsystem | Upstream Input | Downstream Output | Network / AI Dependency |
| :--- | :--- | :--- | :--- |
| **CLI & Dispatch** | Shell args, env vars | `SDATConfig`, run parameters | None |
| **AST Scanners** | Target repository files | `tuple[EvidenceFact, ...]` | Zero (100% offline AST) |
| **Swarm Runtime** | `ProjectContext`, `EvidenceFact`s | Raw agent `Decision` lists | Zero (deterministic rules) |
| **Merger** | Raw agent decisions | Canonical `decisions.json` | None |
| **Scoring Engine** | Canonical `decisions.json` | `AuditScoringSummary` (0-100) | None |
| **AI Gateway** | Canonical decisions + CEM facts | Enriched finding narratives | Optional (fail-open) |
| **Renderers** | Decisions + Scoring + Telemetry | Markdown reports, Archify specs | None |

---

## 4. Concurrency & Execution Model

- **Thread Pool Orchestration:** The `PipelineOrchestrator` uses `concurrent.futures.ThreadPoolExecutor` bounded by `config.max_workers` (default 4) for scanner and agent concurrency.
- **Thread Safety:** All inter-agent communication flows through frozen dataclasses (`EvidenceFact`, `Decision`, `ProjectProfile`). Mutable shared memory is strictly prohibited.
- **Execution Timeouts:** Per-agent execution is bounded by `agent_timeout_seconds` (default 30.0s). If an agent exceeds its budget, it is cancelled and its concepts emit `status: unknown`.
