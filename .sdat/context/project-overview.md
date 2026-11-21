# SDAT / NIRĪKṢĀ Project Overview & Architectural Mission

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **Codename** | NIRĪKṢĀ (*तन्त्रविन्यास-निरीक्षा* — System Design Inspection) |
| **Purpose** | Provide an authoritative executive overview of SDAT / NIRĪKṢĀ, detailing the problem statement, system design analysis gap, core architecture, and key differentiators. |
| **Single Responsibility** | Establish the high-level mission, architectural philosophy, and problem-space positioning of the System Design Audit Tool. |
| **Intended Consumers** | Engineering leaders, system architects, open-source contributors, autonomous agents, and end users. |
| **Scope** | Complete SDAT system, capabilities, design philosophy, and ecosystem positioning. |
| **Source References** | `README.md`, `PRD.md`, `TRD.md` (§1), `docs/DOCUMENTATION_INDEX.md`. |
| **Related Documents** | [`.sdat/context/system-architecture.md`](system-architecture.md), [`.sdat/context/concept-taxonomy.md`](concept-taxonomy.md), [`.sdat/context/evidence-model.md`](evidence-model.md). |

---

## 1. Executive Summary & The System Design Gap

Modern software engineering possesses mature, battle-tested static analysis tools for syntax, code formatting, and local security vulnerabilities:
- Linters (e.g. ESLint, Ruff, Clippy) detect style inconsistencies and syntactic errors.
- SAST scanners (e.g. SonarQube, Semgrep, Snyk) detect local injection flaws (SQLi, XSS, path traversal).
- Type checkers (e.g. Mypy, TypeScript compiler) enforce type invariants.

However, a massive architectural gap exists between local syntax checking and distributed system design:

```
┌────────────────────────────────────────────────────────────────────────┐
│                      THE STATIC ANALYSIS GAP                           │
│                                                                        │
│ Syntax / Linters  SAST / Security           SYSTEM DESIGN AUDITING    │
│ (Ruff, ESLint)    (Semgrep, Snyk)                 (SDAT / NIRĪKṢĀ)     │
│ ────────────────  ───────────────────       ────────────────────────   │
│ • Unused import   • SQL Injection           • Cache without TTL        │
│ • Missing comma   • Hardcoded secret        • Unbounded retry storm    │
│ • Indentation     • Cross-Site Scripting    • Missing circuit breaker  │
│ • Variable naming • Path traversal          • Unauthenticated endpoint │
│                                             • Missing rate limiter     │
└────────────────────────────────────────────────────────────────────────┘
```

When systems fail in production, outages are rarely caused by a missing semicolon or formatting flaw. They fail because:
- Caches are populated on read but never invalidated or given a TTL, leading to silent data corruption.
- Downstream HTTP calls retry with fixed 1-second delays without exponential backoff or jitter, causing thundering-herd self-inflicted denial-of-service.
- Microservices invoke external third-party dependencies without circuit breakers, cascading single-node latency across the entire cluster.
- Public APIs lack rate limiting or authentication at service boundaries.

The **System Design Audit Tool (SDAT / NIRĪKṢĀ)** was engineered specifically to bridge this gap, providing automated, deterministic, multi-language architectural auditing.

---

## 2. The NIRĪKṢĀ Philosophy: "Names Are Clues. Behavior Is Evidence."

SDAT rejects the superficial naming conventions common in shallow static analyzers:

1. **Language Describes Syntax, Not Architecture:**  
   A programming language explains how code is written, never what a system does. SDAT never assumes a repository is a web backend simply because it uses Python, nor does it evaluate REST API rules against a CLI tool written in TypeScript.
2. **Behavior Is Evidence:**  
   A file named `cache.py` or a class named `PaymentCircuitBreaker` does not prove an architectural safeguard exists. Proof requires verifiable, structural AST facts: qualified function calls, parameter validation (e.g., explicit TTL `ex=` values), control flow branches, and exception handlers.
3. **The Zero False-PASS Guarantee:**  
   Static source analysis cannot measure runtime properties like live P99 latency percentiles, database connection pool exhaustion under load, or distributed cache hit ratios. When an architectural invariant requires live telemetry, SDAT reports `requires_external_evidence` rather than fabricating an ungrounded `implemented` verdict.

---

## 3. Core Architectural Subsystems

SDAT operates as an integrated 6-stage pipeline:

```mermaid
flowchart LR
    S1["1. Discovery &<br/>Classification"] --> S2["2. AST Scanning<br/>(CEM Facts)"]
    S2 --> S3["3. Swarm Evaluation<br/>(58 Agents)"]
    S3 --> S4["4. Merger & Conflict<br/>Resolution"]
    S4 --> S5["5. 4-Tier Scoring<br/>Engine"]
    S5 --> S6["6. Renderers &<br/>Archify Reports"]
```

1. **Discovery & Workload Classifier (`sdat/classifier/`):** Rapidly scans repository structure, package manifests, and framework markers to identify primary/secondary workloads (backend web, frontend, distributed, ML, etc.).
2. **Multi-Language AST Scanners (`sdat/scanners/`):** Employs tree-sitter and AST parsers across 7 languages (Python, TypeScript, Go, Rust, C/C++, PHP, Java) to extract concept-agnostic, typed `EvidenceFact`s into the **Canonical Evidence Model (CEM)**.
3. **Two-Tier Swarm Evaluator (`sdat/swarm/`):** Coordinates 58 specialist agents:
   - **Tier 1 (Foundation Agents F-01..F-20, F-99):** Always-on bedrock system design auditors (caching, retries, circuit breakers, rate limiting, logging, auth).
   - **Tier 2 (Domain Agents D-01..D-24):** Workload-specific auditors activated based on repository classification.
4. **Merger & Conflict Resolution (`sdat/merger.py`):** Consolidates overlapping agent evaluations using strict concept ownership rules and confidence scoring, outputting a unified `decisions.json`.
5. **Universal 4-Tier Scoring Engine (`sdat/knowledge/scoring.py`):** Computes explainable, mathematically sound health scores (0–100) aggregating from rules to dimensions, domains, and application-level summaries.
6. **Report Renderers & Archify Integration (`sdat/renderers/`):** Produces human-readable Markdown reports, structured JSON artifacts, and visual diagrams via [Archify](https://github.com/tt-a1i/archify).

---

## 4. Key Differentiators

| Feature | Conventional Linters / SAST | SDAT / NIRĪKṢĀ |
| :--- | :--- | :--- |
| **Audit Focus** | Syntax style, security vulnerabilities | System design patterns, resilience, scalability |
| **AI Dependency** | None or Mandatory Cloud | **Mandatory AI Optionality:** 100% functional offline; AI is purely additive |
| **Evidence Basis** | AST token regex or rule matching | **Canonical Evidence Model (CEM):** Typed AST facts + call graph + parameter inspection |
| **Agent Architecture** | Monolithic rule pass | **Two-Tier Swarm:** 58 decoupled specialist agents with ownership contracts |
| **Runtime Grounding** | Guesses or passes silently | **Zero False-PASS:** Distinguishes static code from runtime telemetry needs |
| **Target Safety** | Varies | **Absolute Read-Only Target Safety:** Never writes or executes host code |
