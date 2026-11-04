<<<<<<< HEAD
# SDAT — System Design Audit Tool (NIRĪKṢĀ / तन्त्रविन्यास-निरीक्षा)
## Master Project Lifecycle & Engineering Execution Roadmap (`PHASES.md`)

> **Repository:** `Subhadip-Paul2006/DEV-Week3`  
> **Internal Codename:** NIRĪKṢĀ (*तन्त्रविन्यास-निरीक्षा* — "System Architecture Inspection")  
> **Author & Lead Architect:** Subhadip Paul (`shubh06`)  
> **Document Version:** `1.0.0` (Authoritative System Master Plan)  
> **Codebase State:** 512 Automated Tests Passing (Python 3.10–3.13), Ruff Lint Verified, Clean Tree  
> **Active Branch:** `feat/release-engineering-foundation`  
> **Published Date:** 2026-10-16  
> **Standard:** ISO/IEC/IEEE 24748 Software Lifecycle Governance & Architectural Contract

---

## Table of Contents

- [Section A — Document Governance & Lifecycle Strategy](#section-a--document-governance--lifecycle-strategy)
  - [A.1 Project Identification & Core Mission](#a1-project-identification--core-mission)
  - [A.2 Purpose & Scope of the Master Roadmap](#a2-purpose--scope-of-the-master-roadmap)
  - [A.3 Multi-Document Architecture & Division of Responsibility](#a3-multi-document-architecture--division-of-responsibility)
  - [A.4 Status Classifications & Definitive Operational Meanings](#a4-status-classifications--definitive-operational-meanings)
  - [A.5 Phase Acceptance & Progression Invariants](#a5-phase-acceptance--progression-invariants)
  - [A.6 Non-Destructive Plan Evolution & Historical Record Preservation](#a6-non-destructive-plan-evolution--historical-record-preservation)
  - [A.7 Version Namespace & Document Discrepancy Reconciliation](#a7-version-namespace--document-discrepancy-reconciliation)
- [Section B — Executive Project Overview & System Anatomy](#section-b--executive-project-overview--system-anatomy)
  - [B.1 System Purpose & The Polyglot Architecture Challenge](#b1-system-purpose--the-polyglot-architecture-challenge)
  - [B.2 Foundational Thesis: Names are Clues, Behavior is Evidence](#b2-foundational-thesis-names-are-clues-behavior-is-evidence)
  - [B.3 End-to-End Pipeline Workflow: The 6 Operational Stages](#b3-end-to-end-pipeline-workflow-the-6-operational-stages)
  - [B.4 Architectural Topology & Layered Responsibilities (L0.5 to L4.0)](#b4-architectural-topology--layered-responsibilities-l05-to-l40)
  - [B.5 Current Implemented Capabilities vs. Future Enhancements](#b5-current-implemented-capabilities-vs-future-enhancements)
  - [B.6 The Core Invariant: Deterministic Evidence is Authoritative & AI is Strictly Optional](#b6-the-core-invariant-deterministic-evidence-is-authoritative--ai-is-strictly-optional)
- [Section C — Progress Dashboards & Executive Tracking](#section-c--progress-dashboards--executive-tracking)
  - [C.1 Overall Phase Status Summary Matrix](#c1-overall-phase-status-summary-matrix)
  - [C.2 Verifiably Implemented Capabilities](#c2-verifiably-implemented-capabilities)
  - [C.3 Implemented Capabilities Requiring Verification](#c3-implemented-capabilities-requiring-verification)
  - [C.4 In-Progress & Planned Work Streams](#c4-in-progress--planned-work-streams)
  - [C.5 Public Software Release Readiness Scorecard](#c5-public-software-release-readiness-scorecard)
  - [C.6 Next Recommended Actions (Sequenced Priority Backlog)](#c6-next-recommended-actions-sequenced-priority-backlog)
- [Section D — Master Phase Index](#section-d--master-phase-index)
- [Section E — Dependency Graph & Critical-Path Analysis](#section-e--dependency-graph--critical-path-analysis)
  - [E.1 Architectural & Phase Dependency Graph](#e1-architectural--phase-dependency-graph)
  - [E.2 Critical Path to First Public Production PyPI Release](#e2-critical-path-to-first-public-production-pypi-release)
- [Section F — Detailed Phase & Subphase Specifications (Phases 0 to 16)](#section-f--detailed-phase--subphase-specifications-phases-0-to-16)
  - [Phase 0 — Project Foundation and Repository Setup](#phase-0--project-foundation-and-repository-setup)
  - [Phase 1 — Core Architecture and Shared Contracts](#phase-1--core-architecture-and-shared-contracts)
  - [Phase 2 — AST Scanner Framework and Language Coverage](#phase-2--ast-scanner-framework-and-language-coverage)
  - [Phase 3 — Common Evidence Model and Fact Correlation](#phase-3--common-evidence-model-and-fact-correlation)
  - [Phase 4 — Knowledge Base and System-Design Rule Packs](#phase-4--knowledge-base-and-system-design-rule-packs)
  - [Phase 5 — Rule Evaluation and Deterministic Analysis](#phase-5--rule-evaluation-and-deterministic-analysis)
  - [Phase 6 — Agent Swarm, Orchestration, and Result Merging](#phase-6--agent-swarm-orchestration-and-result-merging)
  - [Phase 7 — AI Provider Gateway and Grounded Enhancement](#phase-7--ai-provider-gateway-and-grounded-enhancement)
  - [Phase 8 — Reporting, CLI, and Telemetry](#phase-8--reporting-cli-and-telemetry)
  - [Phase 9 — Security, Reliability, and Performance Hardening](#phase-9--security-reliability-and-performance-hardening)
  - [Phase 10 — Testing, Integration, and Quality Gates](#phase-10--testing-integration-and-quality-gates)
  - [Phase 11 — Modular Documentation and Developer Experience](#phase-11--modular-documentation-and-developer-experience)
  - [Phase 12 — Packaging and Installation Readiness](#phase-12--packaging-and-installation-readiness)
  - [Phase 13 — License, Project Governance, and Repository Readiness](#phase-13--license-project-governance-and-repository-readiness)
  - [Phase 14 — Continuous Integration and Release Automation](#phase-14--continuous-integration-and-release-automation)
  - [Phase 15 — TestPyPI Validation and First Public Software Release](#phase-15--testpypi-validation-and-first-public-software-release)
  - [Phase 16 — Post-Release Maintenance and Ecosystem Growth](#phase-16--post-release-maintenance-and-ecosystem-growth)
- [Section G — Architectural Cross-References & Appendix](#section-g--architectural-cross-references--appendix)

---
## Section A — Document Governance & Lifecycle Strategy

### A.1 Project Identification & Core Mission
**SDAT (System Design Audit Tool)**, developed under the internal Sanskrit codename **NIRĪKṢĀ (*तन्त्रविन्यास-निरीक्षा*)**, is an open-source, provider-agnostic, portable architecture verification engine designed to bridge the chasm between high-level architectural theories and actual source-code implementation truth. The project resides in the canonical repository `Subhadip-Paul2006/DEV-Week3` under the primary authorship of Subhadip Paul (`shubh06`).

SDAT provides automated, reproducible, evidence-grounded system design audits across polyglot repositories. It discovers codebases, extracts deeply typed Abstract Syntax Tree (AST) and control-flow evidence across 7 core programming languages (Python, TypeScript/JavaScript, Go, Rust, C/C++, PHP, Java/Kotlin), normalizes these observations into a unified Common Evidence Model (`EvidenceFact`), evaluates system-design patterns via deterministic rule packs and multi-agent swarms, and compiles actionable architectural reports (`01-inventory.md`, `02-gaps.md`, `03-misconfigurations.md`, `04-remediation.md`, and `telemetry.json`).

### A.2 Purpose & Scope of the Master Roadmap
`PHASES.md` serves as the authoritative, permanent, repository-grounded engineering master roadmap for SDAT. While high-level documentation outlines functional aspirations, `PHASES.md` establishes an immutable operational contract defining:
1. **The System Lifecycle:** The exact chronological progression from project inception, architectural foundation, and analysis engine construction to multi-language AST scanning, knowledge pack modeling, agent swarm coordination, AI gateway enhancement, testing, security boundary hardening, packaging, CI/CD automation, PyPI release, and ongoing maintenance.
2. **Repository Reality vs. Aspiration:** A strict separation between what is verifiably implemented, what exists but requires integration/verification, what is currently in progress, and what remains purely planned for future releases.
3. **Traceable Subphase Architecture:** Every phase is broken into actionable, numbered subphases specifying concrete deliverables, real repository file paths, test commands, acceptance criteria, and exit conditions.
4. **Execution Blueprint:** A concrete guide enabling any engineer, contributor, or autonomous coding subagent to pick up any subphase and execute it to completion without ambiguity or requirement reinvention.

### A.3 Multi-Document Architecture & Division of Responsibility
To ensure complete repository hygiene and prevent documentation drift, SDAT enforces a strict division of responsibility across its governance documents. No document replaces or overwrites another; each fulfills a distinct functional role:

| Document | Primary Role & Scope | Authority Boundary | Update Frequency |
|---|---|---|---|
| [`PHASES.md`](file:///D:/SDAT/PHASES.md) | **Master Engineering Lifecycle & Execution Roadmap** | Defines system-wide phases (Phases 0–16), subphase specifications, dependencies, acceptance criteria, and release gates. | Milestone transitions & subphase completions |
| [`TODO.md`](file:///D:/SDAT/TODO.md) | **Tactical Implementation Checklist** | Granular, sprint-level task checklist tracking itemized deliverables and historical task completion across Phases 0–6. | Sprint-to-sprint task check-offs |
| [`LAUNCH.md`](file:///D:/SDAT/LAUNCH.md) | **Launch Milestones & Architecture Evolution** | 4-week delivery roadmap (Weeks 1–4), first-run user experience guidelines, and version evolution roadmap (v0.1.0 to v1.0.0). | Release milestones & launch sprints |
| [`PRD.md`](file:///D:/SDAT/PRD.md) | **Product Requirements Document** | Establishes user personas, product vision, core tenets, user journeys, functional requirements, and target capabilities. | Major feature additions or scope changes |
| [`TRD.md`](file:///D:/SDAT/TRD.md) | **Technical Requirements Document** | Normative technical architecture: layered topology (L0.5 to L4.0), data schemas, telemetry metrics, and scanner performance budgets. | Architectural revisions & schema upgrades |
| [`AGENTS.md`](file:///D:/SDAT/AGENTS.md) | **Swarm Agent Contract & Behavioral Invariants** | Formal interface for Foundation (`F-01..F-20`) and Domain (`D-01..D-24`) agents, JSON schemas, AI layer independence, and Graphify navigation. | Agent protocol revisions & swarm enhancements |
| [`SECURITY.md`](file:///D:/SDAT/SECURITY.md) | **Security Architecture & Threat Model** | Trust boundaries (T-1 to T-6), secret exclusion rules, subprocess sandboxing, and vulnerability disclosure policies. | Threat model adjustments & security hardening |
| [`docs/DOCUMENTATION_INDEX.md`](file:///D:/SDAT/docs/DOCUMENTATION_INDEX.md) | **Modular Documentation Pack Navigation** | Central index structuring architecture deep-dives, lifecycle workflows, operations runbooks, releases, and diagrams. | Continuous documentation expansion |

### A.4 Status Classifications & Definitive Operational Meanings
Every phase, subphase, and component in this roadmap is assigned an unambiguous status. Statuses are determined strictly by repository evidence (source files, test executions, and configuration contracts):

* **`COMPLETE — VERIFIED`**: The component or subphase is fully implemented in the codebase, integrated into the pipeline, and validated by passing automated tests (e.g. within the 482-test suite) or reproducible CLI execution.
* **`IMPLEMENTED — VERIFICATION REQUIRED`**: The implementation code exists in the repository, but lacks complete test fixture coverage, end-to-end integration validation, or live credential verification (e.g. cloud AI provider adapters tested only via mocks).
* **`PARTIAL`**: Essential architectural foundations or classes exist, but required subtasks or features within the acceptance criteria remain incomplete.
* **`IN PROGRESS`**: Active development is underway; branches, open PRs, or staged components exist with clear next actions.
* **`PLANNED`**: Fully specified in the roadmap or specifications, but implementation has not yet commenced.
* **`BLOCKED`**: Progress cannot proceed until an explicit upstream dependency, decision, or prerequisite is resolved.
* **`NOT APPLICABLE`**: Demonstrably outside the intended architectural scope or design invariants of SDAT.

### A.5 Phase Acceptance & Progression Invariants
A phase cannot be transitioned to `COMPLETE — VERIFIED` based on superficial indicators (such as existing documentation, stubbed classes, or single happy-path demonstrations). The following **Ten Invariants of Verification** are mandatory:
1. **Contract Fulfillment:** All data structures, interfaces, and protocol methods specified in the subphase must be completely implemented and statically typed.
2. **Deterministic Evidence:** Findings must cite verifiable AST structural facts (file paths, line numbers, code snippets) rather than identifier names or comments alone.
3. **Automated Test Validation:** Associated unit, integration, or fixture tests must execute and pass in the test suite without regression.
4. **Resilience & Failure Isolation:** Known edge cases, missing dependencies, parser exceptions, and malformed files must be handled gracefully without crashing the pipeline.
5. **Security Safeguards:** Secret-file exclusion patterns, path-traversal sanitization, and credential boundaries must be actively respected.
6. **Telemetry & Observability:** Operation timers, evidence counters, and error states must be registered in the structured telemetry subsystem.
7. **Cross-Platform Compatibility:** Paths and system calls must function reliably across POSIX and Windows operating systems.
8. **Documentation Fidelity:** Associated operational runbooks, architecture diagrams, and user guides must accurately describe the delivered implementation.
9. **Zero Dead Code:** New modules must be wired into the central orchestrator (`sdat/orchestrator.py`), registry (`sdat/scanners/registry.py`), or CLI (`sdat/cli.py`).
10. **Zero Release Blockers:** No unresolved blocker or critical defect may remain open against the subphase.

### A.6 Non-Destructive Plan Evolution & Historical Record Preservation
SDAT adheres to a strict protocol of non-destructive planning. As the codebase evolves:
- Historical milestones, earlier phase numbering (e.g., Phases 0–6 in `TODO.md` and Weeks 1–4 in `LAUNCH.md`), and archived reports (e.g., `docs/HACKATHON_STATUS_REPORT.md`) are permanently preserved.
- When expanding roadmap granularity from 7 initial sprint phases to the comprehensive 17-phase lifecycle (Phases 0–16), older milestones are mapped explicitly rather than deleted.
- Updates to `PHASES.md` must append progress and refine criteria without erasing historical rationale.

### A.7 Version Namespace & Document Discrepancy Reconciliation
An audit of existing repository documents reveals distinct historical version designations:
* `pyproject.toml` declares `version = "0.1.0"`: This represents the initial bootstrap packaging version for early wheel building and distribution testing.
* `README.md`, `PRD.md`, and `TRD.md` cite `Version: 0.4.0 (Two-Tier Swarm + Research Edition + AI Gateway)`: This represents the architectural engine milestone encompassing the Common Evidence Model, multi-language scanning, two-tier swarm, and AI gateway.
* `docs/releases/SDAT-DOCUMENTATION-CHANGELOG.md` states `Documentation Version: 1.0.0 (Aligning with SDAT Core v0.4.0)`: This tracks the modular documentation pack delivery.
* `TODO.md` tracks Phases 0–6; `LAUNCH.md` tracks Weeks 1–4 and architecture milestones v0.1.0–v1.0.0.

**Reconciliation Policy:**
This roadmap (`PHASES.md`) resolves these differences by establishing that `v0.4.0` is the active architectural engine milestone, `v0.1.0` is the initial package distribution tag to be reconciled in Phase 12/15, and the master lifecycle is indexed continuously across **Phases 0 through 16**.

---

## Section B — Executive Project Overview & System Anatomy

### B.1 System Purpose & The Polyglot Architecture Challenge
Modern software systems are polyglot, distributed, and complex. While linters check formatting and static application security testing (SAST) tools find known CVEs, there has been no automated, open-source tool capable of auditing higher-level **system design patterns** across an entire repository.

Developers frequently commit critical architectural oversights:
- Calling third-party APIs without timeouts, circuit breakers, or retry exponential backoff, risking upstream cascading failure.
- Interacting with datastores without connection pooling or query limits, risking socket exhaustion.
- Mutating financial or stateful transactions without idempotency keys, risking duplicate processing upon client retries.
- Implementing in-memory caching without time-to-live (TTL) expiration or invalidation logic, causing stale reads and memory leaks.
- Exposing microservices without structured JSON logging, distributed tracing, or rate limiting, severely impairing production observability and resilience.

**SDAT solves this problem.** It inspects polyglot repositories and objectively evaluates whether best-practice system-design patterns are implemented, missing, or misconfigured.

### B.2 Foundational Thesis: Names are Clues, Behavior is Evidence
SDAT operates on three non-negotiable architectural tenets:
1. **"A programming language describes how software is written; project classification describes what the software is doing."**
   SDAT never applies generic web backend rules to a Python repository merely because it is written in Python (it could be a PyGame engine, an embedded IoT agent, or a CLI script). Scanner extraction is decoupled from domain rule evaluation.
2. **"Names are clues; behavior is evidence."**
   Filenames (e.g. `cache_manager.py`), class names (`CircuitBreaker`), and code comments are treated as weak corroborating hints. Authoritative architectural verdicts require verifiable structural facts: imports, instantiations, call paths, parameters, control flow, and configuration declarations.
3. **"Research provides context, never target proof."**
   Model-prior knowledge, literature papers, or peer repository conventions establish expected architectural patterns and severity rationale, but can never be used to claim that the target codebase implements a pattern. Implementation truth is established strictly by scanner `EvidenceFact`s.

### B.3 End-to-End Pipeline Workflow: The 6 Operational Stages
When invoked via `sdat audit <target_path>`, the engine executes a deterministic 6-stage pipeline:

```
[1/6] Repository Discovery & Path Resolution
      │ Target directory resolved; path-traversal & root checks enforced
      │ Secrets excluded (.env, *.key, *.pem, id_rsa); ignores filtered
      ▼
[2/6] Multi-Language AST & Structural Scanning
      │ Registry discovers files across 7 active language scanners
      │ AST nodes, call sites, decorators, configs extracted
      │ SHA-256 content-hashed caching prevents redundant file rescans
      ▼
[3/6] Evidence Normalization & Fact Correlation
      │ Raw scanner outputs converted to canonical EvidenceFact objects
      │ EvidenceAggregator correlates cross-file calls, models, and configs
      │ EvidenceBundles assembled per concept with source line citations
      ▼
[4/6] Agent Swarm Orchestration & Finding Merger
      │ SwarmOrchestrator spawns bounded worker pool (ThreadPoolExecutor)
      │ FoundationAgent (F-01), BackendAgent (D-01), FrontendAgent (D-21),
      │ ML (D-22), and NLP (D-23) evaluate concepts against KnowledgePacks
      │ Per-agent timeout, retry with backoff, and failure isolation enforced
      │ Merger deduplicates findings; ownership & confidence tie-breaking applied
      ▼
[5/6] Optional AI Enhancement Layer (Fail-Open)
      │ If enabled (--no-ai inactive): AIGateway queries configured provider
      │ GroundedContext enforces token budgets & strict anti-hallucination bounds
      │ Generates executive summary, failure mode reasoning, and remediation cards
      │ If AI fails, times out, or is omitted: 100% deterministic fallback generated
      ▼
[6/6] Structured Reporting & Telemetry Finalization
      │ Archify-based markdown reports rendered via Jinja2 templates:
      │   • 01-inventory.md           (Implemented architecture catalog)
      │   • 02-gaps.md                (Missing architectural capabilities)
      │   • 03-misconfigurations.md   (Smells, antipatterns, risks)
      │   • 04-remediation.md         (Actionable step-by-step remediation plans)
      │ Structured metrics & timings persisted to telemetry.json
```

### B.4 Architectural Topology & Layered Responsibilities (L0.5 to L4.0)
The SDAT engine is structured into distinct, decoupled architectural layers:

```text
┌─────────────────────────────────────────────────────────────────────────────┐
│ LAYER L0.5: REPOSITORY PROFILER & DISCOVERY                                 │
│ File discovery, extension mapping, directory exclusions, secret filtering   │
│ Paths: sdat/orchestrator.py, sdat/scanners/registry.py                     │
└──────────────────────────────────────┬──────────────────────────────────────┘
                                       │
┌──────────────────────────────────────▼──────────────────────────────────────┐
│ LAYER L1.0: KNOWLEDGE BASE & DOMAIN KNOWLEDGE PACKS                         │
│ Concepts, smells, capabilities, rules, and scoring models                   │
│ Paths: concepts/, sdat/knowledge/, sdat/backend/, sdat/frontend/, sdat/ml/  │
└──────────────────────────────────────┬──────────────────────────────────────┘
                                       │
┌──────────────────────────────────────▼──────────────────────────────────────┐
│ LAYER L1.5: MULTI-LANGUAGE SCANNER FRAMEWORK                                │
│ AST & static pattern analyzers: Python, TS/JS, Go, Rust, C/C++, PHP, Java   │
│ Paths: sdat/scanners/*.py                                                   │
└──────────────────────────────────────┬──────────────────────────────────────┘
                                       │
┌──────────────────────────────────────▼──────────────────────────────────────┐
│ LAYER L1.8: COMMON EVIDENCE MODEL (CEM) & AGGREGATOR                        │
│ EvidenceFact, EvidenceKind, EvidenceBundle, SignalBridge, cross-file links  │
│ Paths: sdat/models.py, sdat/evidence/aggregator.py                          │
└──────────────────────────────────────┬──────────────────────────────────────┘
                                       │
┌──────────────────────────────────────▼──────────────────────────────────────┐
│ LAYER L3.0: AGENT SWARM ORCHESTRATION & MERGER                              │
│ SwarmOrchestrator, ThreadPoolExecutor, task caching, retry, merger dedup    │
│ Paths: sdat/swarm/orchestrator.py, sdat/swarm/merger.py, sdat/swarm/agents │
└──────────────────────────────────────┬──────────────────────────────────────┘
                                       │
┌──────────────────────────────────────▼──────────────────────────────────────┐
│ LAYER L3.5: AI PROVIDER GATEWAY & GROUNDED REASONING (OPTIONAL)             │
│ Multi-provider adapter (OpenRouter, Gemma, Ollama, OpenAI, Anthropic),      │
│ GroundedContext anti-hallucination engine, deterministic remediation        │
│ Paths: sdat/ai/gateway.py, sdat/ai/enrichment.py, sdat/ai/grounding.py      │
└──────────────────────────────────────┬──────────────────────────────────────┘
                                       │
┌──────────────────────────────────────▼──────────────────────────────────────┐
│ LAYER L4.0: REPORTING ENGINE, CLI INTERFACE & TELEMETRY                     │
│ Jinja2 renderers, Rich console UI, markdown report pack, telemetry.json     │
│ Paths: sdat/cli.py, sdat/renderer/renderer.py, sdat/telemetry/tracker.py    │
└─────────────────────────────────────────────────────────────────────────────┘
```

### B.5 Current Implemented Capabilities vs. Future Enhancements
To maintain clear visibility into the system's maturity, implemented capabilities are cleanly distinguished from future work:

| Capability Domain | Currently Implemented & Verifiable | Future Enhancements (Planned) |
|---|---|---|
| **Language Scanning** | 7 core languages fully implemented and tested: Python (AST), TypeScript/JS, Go, Rust, C/C++, PHP, Java/Kotlin. | Dedicated AST grammars for Ruby, Swift, Dart; framework deep-inspectors for React/Vue/Svelte ASTs. |
| **Evidence Processing** | Typed `EvidenceFact` model with 18 `EvidenceKind`s; `EvidenceAggregator` with correlation and bundling; `SignalBridge` backward compatibility. | Cross-repository dependency graph analysis; dynamic runtime tracing integration. |
| **Knowledge Base** | 109 cataloged concepts in `concepts/INDEX.yaml`; modular `KnowledgePack` architecture; full backend (`sdat/backend/`, 25 concepts) and frontend (`sdat/frontend/`, 16 concepts) packs; ML and NLP rule packs. | Full standalone rule packs for IoT, Game Dev, Embedded OS, and Web3/Blockchain. |
| **Agent Swarm** | `SwarmOrchestrator` with bounded concurrency (ThreadPoolExecutor), SHA-256 task caching, per-agent timeouts, failure isolation, retry backoff, confidence merger. Active: F-01, D-01, D-21, D-22, D-23. | Full decomposition into 44 independent standalone agent micro-modules (`F-01..F-20`, `D-01..D-24`). |
| **AI Integration** | `AIGateway` multi-provider abstraction supporting OpenRouter (Qwen3-Coder), Google GenAI/Gemma, Ollama, OpenAI, and Anthropic; fail-open deterministic fallback; offline cached reasoning artifacts. | Interactive conversational chatbot CLI (`sdat chat`); multimodal visual architecture diagram understanding. |
| **Reporting & Telemetry** | Rich interactive CLI with 6-stage progress bars; 4 structured markdown reports (`01-inventory.md`, `02-gaps.md`, `03-misconfigurations.md`, `04-remediation.md`); `telemetry.json` execution metrics. | HTML interactive dashboard; export to SARIF (Static Analysis Results Interchange Format) for GitHub Code Scanning. |
| **Release & Packaging** | Packaging metadata in `pyproject.toml` with console entrypoints (`sdat`, `niriksha`); full GitHub Actions CI matrix testing Python 3.10–3.13, Ruff linting, test suite, link checks, and build validation. | Automated PyPI/TestPyPI publishing workflows with OIDC Trusted Publishing; automated changelog generation; Homebrew formula. |

### B.6 The Core Invariant: Deterministic Evidence is Authoritative & AI is Strictly Optional
SDAT is built upon an unshakeable operational invariant:
> **The core audit suite MUST remain 100% operational, private, and deterministic without any AI model, network access, or API key configured.**

When run in No-AI mode (`sdat audit --no-ai` or when `auditor.provider: none`):
- All 7 language scanners extract deep structural facts.
- The evidence aggregator correlates cross-file calls and creates evidence bundles.
- Foundation and Domain agents evaluate system design concepts deterministically.
- Findings cite exact files, line numbers, and verbatim source snippets.
- Concrete, actionable remediation plans and trade-offs are generated from the built-in knowledge base.
- Archify markdown reports and telemetry metrics are produced in full fidelity.

AI is an additive, optional enhancement layer for plain-language translations and conversational Q&A. It is never a dependency of the core audit engine.

---

## Section C — Progress Dashboards & Executive Tracking

### C.1 Overall Phase Status Summary Matrix
The master lifecycle of SDAT is indexed continuously across 17 major phases. The status of each phase is determined by verifiable repository evidence:

| Phase ID | Phase Name | Primary Objective | Current Status | Key Blocker / Prerequisite | Next Immediate Action |
|---|---|---|---|---|---|
| **Phase 0** | Project Foundation & Repo Setup | Establish repository structure, git hygiene, basic tooling, and project boundaries | **COMPLETE — VERIFIED** | None | Maintain repository hygiene |
| **Phase 1** | Core Architecture & Shared Contracts | Formalize system topology, data models, error handling, and knowledge architecture | **COMPLETE — VERIFIED** | None | Maintain contract immutability |
| **Phase 2** | AST Scanner Framework & Multi-Language Coverage | Build multi-language AST/regex scanners for 7 core languages with content-hashed caching | **COMPLETE — VERIFIED** (7 core languages) / **PLANNED** (secondary languages) | Parser grammar for Ruby/Swift/Dart | Expand scanner AST depth & add Ruby/Swift/Dart |
| **Phase 3** | Common Evidence Model & Fact Correlation | Implement typed `EvidenceFact`s, correlation engine, and concept bundling | **COMPLETE — VERIFIED** | None | Add cross-module call-graph correlation |
| **Phase 4** | Knowledge Base & System-Design Rule Packs | Curate concept taxonomy (109 concepts) and domain rule packs (Backend, Frontend, ML, NLP) | **COMPLETE — VERIFIED** | None | Expand domain packs (Web3, IoT, GameDev) |
| **Phase 5** | Rule Evaluation & Deterministic Analysis | Evaluate evidence against signal rules to produce status, confidence, and priority | **COMPLETE — VERIFIED** | None | Tune heuristic weights & false-positive filters |
| **Phase 6** | Agent Swarm Orchestration & Finding Merger | Bounded multi-agent worker pool, per-agent timeouts, failure isolation, and deduplication merger | **COMPLETE — VERIFIED** | None | Decompose into 44 standalone agent submodules |
| **Phase 7** | AI Provider Gateway & Grounded Enhancement | Multi-provider AI abstraction, token budgeting, anti-hallucination grounding, and fallbacks | **COMPLETE — VERIFIED** | None | Optional live key integration testing |
| **Phase 8** | Reporting Engine, CLI Interface & Telemetry | Interactive Rich CLI, 4 markdown reports, and JSON telemetry emission | **COMPLETE — VERIFIED** | None | Add HTML report renderer and SARIF export |
| **Phase 9** | Security, Reliability & Performance Hardening | Secret-file filtering, path traversal defense, resource exhaustion prevention, and safe limits | **COMPLETE — VERIFIED** | None | Continuous fuzz testing with malformed syntax |
| **Phase 10** | Testing, Integration & Quality Gates | Comprehensive 482-test regression suite, dogfooding self-audit test, and linting | **COMPLETE — VERIFIED** | None | Expand test coverage to 500+ tests |
| **Phase 11** | Modular Documentation & Developer Experience | Modular doc pack (architecture, workflows, runbooks, diagrams, changelog) | **COMPLETE — VERIFIED** | None | Maintain documentation sync on feature additions |
| **Phase 12** | Packaging & Installation Readiness | Build backend configuration, wheel/sdist generation, and console script verification | **COMPLETE — VERIFIED** | None | Packaging data, wheel/sdist archives, clean venv installation verified (512 tests pass) |
| **Phase 13** | License, Project Governance & Repository Readiness | Open-source licensing, threat model, contributor guidelines, and issue templates | **COMPLETE — VERIFIED** (License/Docs) / **PARTIAL** (Templates) | Missing `.github/` issue & PR templates | Create GitHub issue and PR templates |
| **Phase 14** | Continuous Integration & Release Automation | Automated multi-version CI testing, linting, markdown link checking, and build validation | **IMPLEMENTED — VERIFICATION REQUIRED** | PyPI publishing workflow with OIDC | Add release workflow with TestPyPI/PyPI publishing |
| **Phase 15** | TestPyPI Validation & Public Production Release | End-to-end dry run on TestPyPI, clean-environment install verification, and production release | **PLANNED** | Package data fix (Phase 12) & OIDC setup (Phase 14) | Execute TestPyPI staging test |
| **Phase 16** | Post-Release Maintenance & Ecosystem Growth | Bug triage, dependency updates, new language scanners, and Guided Solution Phase | **PLANNED** | Production v0.4.0 release | Establish community issue triage SLA |

### C.2 Verifiably Implemented Capabilities
The following components are implemented, integrated, and verified by passing automated test suites or live CLI verification:

- **Multi-Language Scanners (7 Languages):** Fully implemented in [`sdat/scanners/`](file:///D:/SDAT/sdat/scanners/) for Python (AST-backed in `python.py` / `python_scanner.py`), TypeScript/JavaScript (`typescript.py`), Go (`go.py`), Rust (`rust.py`), C/C++ (`c_cpp.py`), PHP (`php.py`), and Java/Kotlin (`java.py`). Validated by 253 scanner tests across multilingual fixtures in `tests/fixtures/`.
- **Common Evidence Model (CEM):** Typed data contracts defined in [`sdat/models.py`](file:///D:/SDAT/sdat/models.py) (`EvidenceFact`, `EvidenceKind`, `FileEvidence`, `EvidenceBundle`, `SignalBridge`). Verified by unit tests in `tests/evidence/test_evidence_models.py` and `tests/evidence/test_signal_bridge.py`.
- **Evidence Aggregator & Cross-File Correlation:** Fully implemented in [`sdat/evidence/aggregator.py`](file:///D:/SDAT/sdat/evidence/aggregator.py). Aggregates facts, correlates cross-file calls and data models, and constructs concept bundles. Verified in `tests/evidence/test_aggregator.py`.
- **Knowledge Base & Rule Packs:** 109 cataloged concepts in [`concepts/INDEX.yaml`](file:///D:/SDAT/concepts/INDEX.yaml) and 114 concept files in [`concepts/`](file:///D:/SDAT/concepts/). Canonical knowledge architecture in [`sdat/knowledge/`](file:///D:/SDAT/sdat/knowledge/) (`models.py`, `registry.py`, `scoring.py`). Dedicated Backend Domain KnowledgePack ([`sdat/backend/`](file:///D:/SDAT/sdat/backend/), 25 concepts), Frontend KnowledgePack ([`sdat/frontend/`](file:///D:/SDAT/sdat/frontend/), 16 concepts), ML KnowledgePack ([`sdat/ml/knowledge_pack.py`](file:///D:/SDAT/sdat/ml/knowledge_pack.py)), and NLP KnowledgePack ([`sdat/nlp/knowledge_pack.py`](file:///D:/SDAT/sdat/nlp/knowledge_pack.py)).
- **Resilient Swarm Orchestrator:** Implemented in [`sdat/swarm/orchestrator.py`](file:///D:/SDAT/sdat/swarm/orchestrator.py) (`SwarmOrchestrator`). Features bounded concurrency via `ThreadPoolExecutor`, SHA-256 task caching via [`sdat/cache/store.py`](file:///D:/SDAT/sdat/cache/store.py), per-agent timeouts (default: 30s), failure isolation, and retry backoff. Merging and deduplication implemented in [`sdat/swarm/merger.py`](file:///D:/SDAT/sdat/swarm/merger.py).
- **Active Swarm Agent Dispatch:** `FoundationAgent` (`F-01`), `BackendAgent` (`D-01`), `FrontendAgent` (`D-21`), `MLKnowledgePackAgent` (`D-22`), and `NLPKnowledgePackAgent` (`D-23`) are fully wired and dispatched dynamically in [`sdat/orchestrator.py`](file:///D:/SDAT/sdat/orchestrator.py).
- **AI Provider Gateway & Grounded Enhancement (Phase 7):** Fully implemented in [`sdat/ai/`](file:///D:/SDAT/sdat/ai/) (`gateway.py`, `grounding.py`, `research.py`, `explanation.py`, `enrichment.py`, `adapters/gemma.py`). Verified by 23 comprehensive unit and integration tests in `tests/ai/test_ai_layer.py` covering all provider adapters (Anthropic, OpenRouter, Google GenAI, Ollama, OpenAI-compatible, Gemma, NoneProvider), retry backoff, telemetry error recording, token budget trimming, research prior context, and fail-open non-blocking audit execution without API keys.
- **Developer CLI & Telemetry:** Production-grade CLI in [`sdat/cli.py`](file:///D:/SDAT/sdat/cli.py) with Rich styling, 6-stage operational progress bars, severity summaries, and risk cards. Structured telemetry tracker in [`sdat/telemetry/tracker.py`](file:///D:/SDAT/sdat/telemetry/tracker.py) outputting to `telemetry.json`.
- **Deterministic Archify Reporting:** Jinja2-powered report generators in [`sdat/renderer/renderer.py`](file:///D:/SDAT/sdat/renderer/renderer.py) rendering `01-inventory.md`, `02-gaps.md`, `03-misconfigurations.md`, and `04-remediation.md`.
- **Security Boundary Defense:** Secret exclusion (`is_secret_file()` rejects `.env*`, `*.key`, `*.pem`, `id_rsa`), path traversal defense (`_resolve_target()` rejects drive roots), file size caps (5MB), and maximum file limits (50,000 files) enforced in `sdat/orchestrator.py`.
- **Automated Regression Suite:** 512 passing unit and integration tests executed in ~240s via `pytest`. Verified zero regressions.
- **Modular Documentation Pack:** Comprehensive documentation suite in [`docs/`](file:///D:/SDAT/docs/) with master index ([`DOCUMENTATION_INDEX.md`](file:///D:/SDAT/docs/DOCUMENTATION_INDEX.md)), architecture guides, workflow specifications, operations runbooks, release changelogs, and raw Mermaid diagram sources.
- **Packaging & Installation Readiness (Phase 12):** Standalone wheel (`.whl`) and source distribution (`.tar.gz`) builds verified via `python -m build`. Non-code assets (`sdat/resources/` including `sdat.config.yaml`, `swarm_agent_map.yaml`, 46 signal rules, and Jinja2 report templates) bundled and verified. Clean isolated virtual environment installation and live CLI execution (`sdat`, `niriksha`) validated with zero reliance on checkout files (512 passing tests).

### C.3 Implemented Capabilities Requiring Verification
The following components are implemented in the source code but require further live verification:

- **CI Build & Twine Verification (Phase 14):** [`.github/workflows/ci.yml`](file:///D:/SDAT/.github/workflows/ci.yml) has been configured with build steps (`python -m build`, `twine check --strict dist/*`), but running this within GitHub Actions requires verification on the remote CI runner.

### C.4 In-Progress & Planned Work Streams
- **PyPI Release Engineering (Phases 12, 14, 15):** Finalize packaging data, configure GitHub Actions release workflow with OIDC Trusted Publishing, conduct dry-run on TestPyPI, and publish `v0.4.0`.
- **Secondary Language Scanners (Phase 2):** Expand scanner registry to include full AST implementations for Ruby, Swift, and Dart (currently registered as stubs).
- **Domain Agent Modularization (Phase 6):** Expand the current unified agent mapping (`swarm_agent_map.yaml`) into individual standalone submodules for all 44 agents (`F-01..F-20`, `D-01..D-24`).
- **Guided Solution Phase (Phase 16 / v1.0.0):** Interactive human-in-the-loop remediation CLI offering automated code modification proposals with mandatory user consent.

### C.5 Public Software Release Readiness Scorecard
The following checklist tracks readiness for the first public production release on PyPI:

- [x] **Core Audit Engine Independence:** Core auditing functions 100% deterministically without AI or network connectivity.
- [x] **Test Suite Health:** 482 tests passing across Python 3.10, 3.11, 3.12, and 3.13.
- [x] **Linting & Code Quality:** Ruff linting passing with 0 errors across `sdat/` and `tests/`.
- [x] **Documentation Integrity:** All relative markdown links in `docs/` resolve without error.
- [x] **Security Invariants:** Secret files and credentials excluded from scanning and reporting.
- [x] **License Authority:** Root `LICENSE` file confirmed as MIT License (Copyright 2026 Subhadip Paul).
- [ ] **Packaging Data Inclusion:** `concepts/`, `config/`, and Jinja2 templates explicitly declared in `pyproject.toml` package data.
- [ ] **Package Name Reservation:** Verify `sdat` availability on PyPI or reserve official distribution namespace (e.g. `sdat-audit` or `sdat`).
- [ ] **Release Version Alignment:** Reconcile `version = "0.1.0"` in `pyproject.toml` with `v0.4.0` in documentation.
- [ ] **CI Publishing Workflow:** GitHub Actions release workflow configured with PyPI OIDC Trusted Publishing.
- [ ] **TestPyPI Dry Run:** Successful publication, installation, and smoke test in a clean virtual environment from TestPyPI.

### C.6 Next Recommended Actions (Sequenced Priority Backlog)
To progress systematically from the current implementation to the public production release, execute these actions in exact sequence:

1. **Step 1 (Packaging Fix):** Update [`pyproject.toml`](file:///D:/SDAT/pyproject.toml) to include non-code package data (`concepts/**`, `config/**`, `sdat/renderer/templates/**`) so wheel distributions contain all necessary rule packs and templates.
2. **Step 2 (Build & Install Smoke Test):** Build wheel and source distributions locally (`python -m build`), create a clean virtual environment, install the built wheel (`pip install dist/*.whl`), and execute `sdat audit` against sample fixtures to verify zero missing resource errors.
3. **Step 3 (GitHub Community Governance):** Create issue templates (`bug_report.md`, `feature_request.md`, `concept_proposal.md`) and a pull request template in `.github/`.
4. **Step 4 (Automated Release Workflow):** Create `.github/workflows/release.yml` with PyPI OIDC Trusted Publishing triggered on semver release tags (`v*`).
5. **Step 5 (TestPyPI Validation):** Publish release candidate to TestPyPI, verify clean installation via `pip install --index-url https://test.pypi.org/simple/`, and run full audit validation.
6. **Step 6 (Production Release & Announcement):** Tag `v0.4.0`, trigger production PyPI deployment, and publish release notes.

---

## Section D — Master Phase Index

The following master index defines all 17 phases of the SDAT engineering lifecycle:

| Phase ID | Phase Name | Primary Objective | Status | Key Topics | Dependencies | Main Deliverables | Acceptance Criteria |
|---|---|---|---|---|---|---|---|
| **Phase 0** | Project Foundation & Repo Setup | Establish repository structure, git hygiene, basic tooling, and project boundaries | COMPLETE — VERIFIED | Project scope, package layout, environment, dev tooling, git hygiene | None | Repository scaffolding, `pyproject.toml`, `Makefile`, `run.sh`, `config/` | Repo initializes cleanly; virtualenv installs; core files exist |
| **Phase 1** | Core Architecture & Shared Contracts | Formalize system topology, data models, error handling, and knowledge architecture | COMPLETE — VERIFIED | System topology, data models (`Decision`, `Signal`), config schema, interfaces | Phase 0 | `sdat/models.py`, `sdat/config.py`, `sdat/knowledge/models.py` | Models are frozen & typed; configuration loads and validates |
| **Phase 2** | AST Scanner Framework & Multi-Language Coverage | Build multi-language AST/regex scanners for 7 core languages with content-hashed caching | COMPLETE — VERIFIED (7 languages) / PLANNED (secondary) | Scanner registry, file discovery, AST parsing, content hashing, language coverage | Phase 1 | `sdat/scanners/*.py`, `sdat/cache/store.py`, `tests/scanners/` | 7 language scanners extract facts; caching prevents rescans; 253 tests pass |
| **Phase 3** | Common Evidence Model & Fact Correlation | Implement typed `EvidenceFact`s, correlation engine, and concept bundling | COMPLETE — VERIFIED | Typed evidence, EvidenceKind (18 kinds), fact correlation, bundling, legacy bridge | Phase 2 | `EvidenceFact`, `EvidenceBundle`, `SignalBridge`, `sdat/evidence/aggregator.py` | AST facts normalized; cross-file links correlated; bundles formed |
| **Phase 4** | Knowledge Base & System-Design Rule Packs | Curate concept taxonomy (109 concepts) and domain rule packs (Backend, Frontend, ML, NLP) | COMPLETE — VERIFIED | Concept taxonomy, YAML frontmatter, smells, recommendations, KnowledgePacks | Phase 1 | `concepts/` (114 files), `sdat/backend/`, `sdat/frontend/`, `sdat/ml/`, `sdat/nlp/` | 109 concepts cataloged in `INDEX.yaml`; domain packs load & score |
| **Phase 5** | Rule Evaluation & Deterministic Analysis | Evaluate evidence against signal rules to produce status, confidence, and priority | COMPLETE — VERIFIED | Rule engine, signal matching, absence detection, priority scoring, confidence | Phase 3, Phase 4 | `sdat/rules/engine.py`, 36 YAML signal rules, scoring modules | Deterministic verdicts generated; confidence scores computed |
| **Phase 6** | Agent Swarm Orchestration & Finding Merger | Bounded multi-agent worker pool, per-agent timeouts, failure isolation, and deduplication merger | COMPLETE — VERIFIED | Swarm orchestrator, worker pool, task caching, retry backoff, merger deduplication | Phase 5 | `sdat/swarm/orchestrator.py`, `sdat/swarm/merger.py`, active agents | Concurrent agents execute with timeout & retry; findings merged without conflict |
| **Phase 7** | AI Provider Gateway & Grounded Enhancement | Multi-provider AI abstraction, token budgeting, anti-hallucination grounding, and fallbacks | COMPLETE — VERIFIED | AI Gateway, provider adapters (OpenRouter, Gemma, Ollama, OpenAI, Claude), fallbacks | Phase 6 | `sdat/ai/gateway.py`, `sdat/ai/enrichment.py`, `sdat/ai/grounding.py` | Multi-provider abstraction works; fail-open fallback guaranteed; verified by 23 tests |
| **Phase 8** | Reporting Engine, CLI Interface & Telemetry | Interactive Rich CLI, 4 markdown reports, and JSON telemetry emission | COMPLETE — VERIFIED | CLI entry point, 6-stage progress, Jinja2 reports (`01..04.md`), `telemetry.json` | Phase 6, Phase 7 | `sdat/cli.py`, `sdat/renderer/renderer.py`, `sdat/telemetry/tracker.py` | CLI executes smoothly; 4 reports generated; telemetry records timers |
| **Phase 9** | Security, Reliability & Performance Hardening | Secret-file filtering, path traversal defense, resource exhaustion prevention, and safe limits | COMPLETE — VERIFIED | Secret exclusions, path sanitization, size limits, memory limits, threat model | Phase 8 | `is_secret_file()`, `_resolve_target()`, `SECURITY.md` | Secrets (.env, *.key) never read; dangerous paths rejected; fuzzing safe |
| **Phase 10** | Testing, Integration & Quality Gates | Comprehensive 482-test regression suite, dogfooding self-audit test, and linting | COMPLETE — VERIFIED | Unit tests, fixture tests, end-to-end self-audit, Ruff linting, regression coverage | All previous | `tests/`, 482 passing tests, dogfooding fixture, CI test runner | 100% test pass rate in <90s; Ruff clean; zero broken doc links |
| **Phase 11** | Modular Documentation & Developer Experience | Modular doc pack (architecture, workflows, runbooks, diagrams, changelog) | COMPLETE — VERIFIED | Documentation architecture, runbooks, changelog, editable Mermaid diagrams | Phase 10 | `docs/` modular pack, `DOCUMENTATION_INDEX.md`, `.mmd` diagrams | Full navigation tree; zero dead links; diagrams render cleanly |
| **Phase 12** | Packaging & Installation Readiness | Build backend configuration, wheel/sdist generation, and console script verification | COMPLETE — VERIFIED | `pyproject.toml`, console scripts, package data inclusion, wheel generation | Phase 10 | Valid wheel and sdist distributions, entrypoints `sdat` and `niriksha` | Clean virtualenv installs wheel; CLI runs without missing resource errors |
| **Phase 13** | License, Project Governance & Repository Readiness | Open-source licensing, threat model, contributor guidelines, and issue templates | COMPLETE — VERIFIED (License/Docs) / PARTIAL (Templates) | MIT license, governance, issue templates, PR templates, code of conduct | Phase 11 | `LICENSE`, `SECURITY.md`, `SETUP.md`, `.github/ISSUE_TEMPLATE/` | License legally unambiguous; contributor guides complete |
| **Phase 14** | Continuous Integration & Release Automation | Automated multi-version CI testing, linting, markdown link checking, and build validation | IMPLEMENTED — VERIFICATION REQUIRED | GitHub Actions, matrix (3.10-3.13), Ruff, pytest, build validation, OIDC | Phase 12, Phase 13 | `.github/workflows/ci.yml`, `.github/workflows/release.yml` | CI runs on PR and push; matrix passes; build artifacts verified |
| **Phase 15** | TestPyPI Validation & Public Production Release | End-to-end dry run on TestPyPI, clean-environment install verification, and production release | PLANNED | TestPyPI release, clean installation smoke test, production PyPI deployment | Phase 14 | Published package on PyPI, release tag `v0.4.0`, release notes | `pip install sdat` succeeds; audit runs against real repositories |
| **Phase 16** | Post-Release Maintenance & Ecosystem Growth | Bug triage, dependency updates, new language scanners, and Guided Solution Phase | PLANNED | Maintenance triage, scanner enhancements, community concepts, Solution Phase | Phase 15 | Regular patch releases, community contributions, interactive solution phase | Community issues triaged; scanner accuracy improved; v1.0.0 achieved |

---

## Section E — Dependency Graph & Critical-Path Analysis

### E.1 Architectural & Phase Dependency Graph
The following Mermaid dependency graph illustrates the structural relationships, implementation flow, and critical milestones across all 17 phases of SDAT:

```mermaid
flowchart TD
    classDef complete fill:#1b4332,stroke:#40916c,stroke-width:2px,color:#d8f3dc;
    classDef partial fill:#7f4f24,stroke:#a68a64,stroke-width:2px,color:#ede0d4;
    classDef planned fill:#1f2937,stroke:#4b5563,stroke-width:2px,color:#9ca3af;
    classDef critical fill:#5c1d1d,stroke:#b91c1c,stroke-width:2px,color:#fecaca;

    P00["Phase 0: Project Foundation & Repo Setup<br/>(COMPLETE — VERIFIED)"]:::complete
    P01["Phase 1: Core Architecture & Contracts<br/>(COMPLETE — VERIFIED)"]:::complete
    P02["Phase 2: Multi-Language AST Scanners<br/>(COMPLETE — VERIFIED)"]:::complete
    P03["Phase 3: Common Evidence Model (CEM)<br/>(COMPLETE — VERIFIED)"]:::complete
    P04["Phase 4: Knowledge Base & Rule Packs<br/>(COMPLETE — VERIFIED)"]:::complete
    P05["Phase 5: Deterministic Rule Engine<br/>(COMPLETE — VERIFIED)"]:::complete
    P06["Phase 6: Swarm Orchestration & Merger<br/>(COMPLETE — VERIFIED)"]:::complete
    P07["Phase 7: AI Provider Gateway<br/>(COMPLETE — VERIFIED)"]:::complete
    P08["Phase 8: Reporting, CLI & Telemetry<br/>(COMPLETE — VERIFIED)"]:::complete
    P09["Phase 9: Security, Boundaries & Hardening<br/>(COMPLETE — VERIFIED)"]:::complete
    P10["Phase 10: Testing, Fixtures & Quality Gates<br/>(COMPLETE — VERIFIED)"]:::complete
    P11["Phase 11: Modular Documentation & DX<br/>(COMPLETE — VERIFIED)"]:::complete
    P12["Phase 12: Packaging & Distribution Readiness<br/>(COMPLETE — VERIFIED)"]:::complete
    P13["Phase 13: License, Governance & Readiness<br/>(PARTIAL)"]:::partial
    P14["Phase 14: CI & Release Automation<br/>(VERIFICATION REQUIRED)"]:::partial
    P15["Phase 15: TestPyPI Validation & Public Release<br/>(PLANNED)"]:::critical
    P16["Phase 16: Post-Release Evolution & Maintenance<br/>(PLANNED)"]:::planned

    %% Architectural Flow
    P00 --> P01
    P01 --> P02
    P01 --> P04
    P02 --> P03
    P03 --> P05
    P04 --> P05
    P05 --> P06
    P06 --> P07
    P06 --> P08
    P07 -. Optional Enhancement .-> P08
    P02 --> P09
    P06 --> P09
    P08 --> P10
    P09 --> P10
    P10 --> P11
    P10 --> P12
    P11 --> P13
    P12 --> P14
    P13 --> P14
    P14 --> P15
    P15 --> P16

    %% Subgraphs for Parallelization
    subgraph CoreAnalysis ["Analysis & Extraction Foundation"]
        P02
        P03
        P04
        P05
    end

    subgraph EvaluationSwarm ["Evaluation, AI & Reporting"]
        P06
        P07
        P08
    end

    subgraph ReleasePipeline ["Release Engineering & Distribution"]
        P12
        P13
        P14
        P15
    end
```

### E.2 Critical Path to First Public Production PyPI Release
The critical path represents the minimum sequence of unresolved dependencies that must be executed to ship SDAT as a publicly distributable package on PyPI:

```
[Phase 10: 482 Tests Pass] ──► [Phase 12: Fix Package Data in pyproject.toml]
                                              │
                                              ▼
[Phase 13: Add GitHub Templates] ──► [Phase 14: Configure PyPI OIDC Release Workflow]
                                              │
                                              ▼
                                 [Phase 15: TestPyPI Dry Run & Verification]
                                              │
                                              ▼
                                 [Phase 15: Tag v0.4.0 & Publish to Production PyPI]
```

#### Detailed Critical Path Item Evaluation:
1. **Software Version & Tag Convention Alignment:** Reconcile package version (`pyproject.toml: 0.1.0` vs documentation `v0.4.0`). Align the canonical software release tag to `v0.4.0`.
2. **Distribution Name Verification:** Confirm PyPI availability of `sdat` or register `sdat-audit` to prevent naming collision at publication time.
3. **Package Data Declarations:** Modify `pyproject.toml` to explicitly include non-Python asset trees: `concepts/**`, `config/**`, and `sdat/renderer/templates/**`. Without this, installed wheels will fail when loading YAML rules or Jinja templates.
4. **Clean Virtual Environment Verification:** Build wheel artifact (`python -m build`), install in a fresh virtualenv (`python -m venv test_env`), and execute `sdat audit` against sample fixtures to prove zero missing resource bugs.
5. **Issue & PR Governance Templates:** Populate `.github/ISSUE_TEMPLATE/` (`bug_report.md`, `feature_request.md`) and `.github/PULL_REQUEST_TEMPLATE.md` to ensure standardized community contributions upon public launch.
6. **Continuous Integration Matrix:** Ensure `.github/workflows/ci.yml` runs automatically on pull requests and commits to `main`, validating Python 3.10 through 3.13.
7. **Secure Publishing Automation:** Implement `.github/workflows/release.yml` utilizing OpenID Connect (OIDC) Trusted Publishing for PyPI, eliminating hardcoded API secrets.
8. **TestPyPI Validation Dry Run:** Upload release candidate wheel to TestPyPI; install via `pip install --index-url https://test.pypi.org/simple/ sdat`; run full smoke audit.
9. **Production PyPI Release:** Trigger release workflow via git tag `v0.4.0`; verify package availability on `https://pypi.org/project/sdat/`.
10. **Post-Release Sanity Audit:** Run `pip install sdat` on external clean machines and perform an architecture audit on an external public repository.

---

## Section F — Detailed Phase & Subphase Specifications (Phases 0 to 16)

---

### Phase 0 — Project Foundation and Repository Setup

#### Executive Summary
Phase 0 establishes the engineering bedrock of SDAT: repository layout, module boundaries, Python runtime support (>=3.10), virtual environment tooling, configuration file conventions, git workflow, and base specifications.

**Phase Status:** `COMPLETE — VERIFIED`

---

#### P00.1 — Repository Scaffolding and Directory Layout
* **Objective:** Establish clean package boundaries, source-tree layout, and essential development files.
* **Status:** `COMPLETE — VERIFIED`
* **Current Implementation:**
  - Package tree initialized under [`sdat/`](file:///D:/SDAT/sdat/): `ai/`, `auditor/`, `backend/`, `cache/`, `concepts/`, `evidence/`, `frontend/`, `knowledge/`, `ml/`, `nlp/`, `renderer/`, `rules/`, `scanners/`, `swarm/`, `telemetry/`.
  - Configuration directory under [`config/`](file:///D:/SDAT/config/): `sdat.config.yaml`, `swarm_agent_map.yaml`, `rules/signals/`.
  - Concept directory under [`concepts/`](file:///D:/SDAT/concepts/): 114 files cataloged in `INDEX.yaml`.
  - Root configuration: `pyproject.toml`, `Makefile`, `run.sh`, `.gitignore`.
* **Remaining Topics and Subtasks:**
  - [x] Establish root project directory layout matching PRD §5.
  - [x] Configure `.gitignore` to exclude `.sdat_cache`, `dist/`, `build/`, `*.egg-info/`, `.pytest_cache/`, `.ruff_cache/`.
  - [x] Establish console entrypoint script definitions in `pyproject.toml`.
  - [ ] Add `.gitattributes` to enforce LF line endings across all OS environments.
* **Dependencies:** None.
* **Deliverables:** Valid directory structure, `pyproject.toml`, `.gitignore`, `Makefile`.
* **Testing and Verification:** `git status` verifies tracked layout; `python -c "import sdat"` resolves.
* **Acceptance Criteria:** Package imports cleanly; virtual environment recognizes `sdat` root.
* **Exit Criteria:** Core directory structure committed and clean.
* **Risks and Limitations:** Windows vs Linux path separator differences handled via `pathlib.Path`.

---

#### P00.2 — Python Tooling & Dependency Management
* **Objective:** Define runtime requirements (Python >=3.10), development tooling (Ruff, Pytest), and external dependencies.
* **Status:** `COMPLETE — VERIFIED`
* **Current Implementation:**
  - [`pyproject.toml`](file:///D:/SDAT/pyproject.toml): Declares Python `>=3.10`, core dependencies (`pyyaml>=6.0`, `jinja2>=3.1`, `pydantic>=2.0`), dev dependencies (`pytest>=7.0`, `pytest-cov>=4.0`, `ruff>=0.1`).
  - Target versions: Python 3.10, 3.11, 3.12, 3.13 tested in CI.
* **Remaining Topics and Subtasks:**
  - [x] Pin minimal version constraints for core dependencies in `pyproject.toml`.
  - [x] Configure Ruff linter rules in `pyproject.toml` (`line-length = 100`, select `E`, `F`, `I`).
  - [x] Configure pytest settings in `pyproject.toml` (`testpaths = ["tests"]`).
  - [ ] Add dependency vulnerability scanner step (`pip-audit`) to dev tooling.
* **Dependencies:** P00.1.
* **Deliverables:** `pyproject.toml` dependency specifications.
* **Testing and Verification:** `pip install -e ".[dev]"` installs without conflict; `ruff check sdat/ tests/` passes.
* **Acceptance Criteria:** Clean editable installation; zero dependency resolution conflicts.
* **Exit Criteria:** Linter and test runner execute without environment warnings.
* **Risks and Limitations:** Avoid heavy framework dependencies (FastAPI, PyTorch) in core audit path.

---

#### P00.3 — Foundational Specifications & Architecture Contracts
* **Objective:** Draft authoritative specifications defining product goals, technical design, agent contracts, and security boundaries.
* **Status:** `COMPLETE — VERIFIED`
* **Current Implementation:**
  - [`PRD.md`](file:///D:/SDAT/PRD.md): Product vision, user personas, core tenets, user journeys.
  - [`TRD.md`](file:///D:/SDAT/TRD.md): Technical requirements, layered topology (L0.5–L4.0), AST/scanner contracts.
  - [`AGENTS.md`](file:///D:/SDAT/AGENTS.md): Swarm agent contract, JSON schemas, AI layer independence.
  - [`SECURITY.md`](file:///D:/SDAT/SECURITY.md): Threat model (T-1 to T-6), secret exclusion rules.
  - [`SETUP.md`](file:///D:/SDAT/SETUP.md): Local environment setup, dependencies, runtime verification.
* **Remaining Topics and Subtasks:**
  - [x] Formulate PRD defining the "AI is Strictly Optional" thesis.
  - [x] Formulate TRD establishing the Common Evidence Model and layered architecture.
  - [x] Formulate AGENTS.md defining the 44-agent swarm contract.
  - [x] Formulate SECURITY.md defining secret filtering invariants.
  - [x] Ensure all root specifications remain preserved under non-destructive protocols.
* **Dependencies:** P00.1, P00.2.
* **Deliverables:** `PRD.md`, `TRD.md`, `AGENTS.md`, `SECURITY.md`, `SETUP.md`.
* **Testing and Verification:** Manual cross-review of specification invariants and schema definitions.
* **Acceptance Criteria:** Specifications are mutually consistent and provide unambiguous developer contracts.
* **Exit Criteria:** Core architecture contracts accepted and preserved.
* **Risks and Limitations:** Maintaining sync between specifications and evolving code.

---

### Phase 1 — Core Architecture and Shared Contracts

#### Executive Summary
Phase 1 implements the core data structures, shared models, error-handling conventions, configuration loaders, and knowledge pack abstractions that govern all subsequent modules.

**Phase Status:** `COMPLETE — VERIFIED`

---

#### P01.1 — Core Data Models and Verdict Contracts
* **Objective:** Implement frozen, strongly-typed domain models for signals, decisions, evidence citations, and audit manifests.
* **Status:** `COMPLETE — VERIFIED`
* **Current Implementation:**
  - [`sdat/models.py`](file:///D:/SDAT/sdat/models.py): Implements `SignalKind`, `DecisionStatus` (`IMPLEMENTED`, `MISSING`, `MISCONFIGURED`, `UNKNOWN`), `Priority` (`CRITICAL`, `HIGH`, `MEDIUM`, `LOW`, `INFO`, `N_A`), `Signal`, `Evidence`, `Decision`, `FileSignals`, `AuditManifest`.
* **Remaining Topics and Subtasks:**
  - [x] Implement frozen `Decision` dataclass with status, confidence, priority, evidence, gaps, recommendation.
  - [x] Implement `Evidence` citation model capturing `file`, `line`, `snippet`, and contextual `note`.
  - [x] Implement `AuditManifest` tracking run ID, timestamps, scanner invocations, and git HEAD.
  - [ ] Add serialization benchmarks for large decision sets (>10,000 decisions).
* **Dependencies:** Phase 0.
* **Deliverables:** `sdat/models.py`, unit tests in `tests/backend/test_models.py`.
* **Testing and Verification:** `pytest tests/backend/test_models.py` verifies model immutability and serialization.
* **Acceptance Criteria:** Dataclasses are immutable (`frozen=True`); types strictly enforced.
* **Exit Criteria:** All core models pass serialization and immutability tests.
* **Risks and Limitations:** Modifying `Decision` fields requires backward-compatible defaults.

---

#### P01.2 — Configuration Loader and Precedence Resolution
* **Objective:** Implement unified configuration management supporting YAML config files, environment variable overrides, and CLI arguments.
* **Status:** `COMPLETE — VERIFIED`
* **Current Implementation:**
  - [`sdat/config.py`](file:///D:/SDAT/sdat/config.py): Implements `SDATConfig` loading from `config/sdat.config.yaml` with schema validation, scanner enablement, exclusions, and worker bounds.
  - [`config/sdat.config.yaml`](file:///D:/SDAT/config/sdat.config.yaml): Declarative configuration defining scanners, agent maps, paths, and timeouts.
* **Remaining Topics and Subtasks:**
  - [x] Implement YAML parsing with graceful fallback for missing files.
  - [x] Implement environment variable overrides (`SDAT_PROJECT_TYPE`, `SDAT_AI_PROVIDER`).
  - [x] Implement configuration validation checking positive worker counts and file size limits.
  - [ ] Add strict schema validation using Pydantic models for `sdat.config.yaml`.
* **Dependencies:** P01.1.
* **Deliverables:** `sdat/config.py`, `config/sdat.config.yaml`.
* **Testing and Verification:** `pytest tests/test_phase03_integration.py` verifies config parsing.
* **Acceptance Criteria:** Configuration resolves with correct precedence: CLI args > Env vars > Config file > Defaults.
* **Exit Criteria:** Configuration loading handles malformed YAML with structured user error messages.
* **Risks and Limitations:** Path resolution must correctly resolve relative paths regardless of execution CWD.

---

#### P01.3 — Canonical Knowledge Architecture Contracts
* **Objective:** Define formal interfaces for domain KnowledgePacks, rule evaluation, and concept scoring.
* **Status:** `COMPLETE — VERIFIED`
* **Current Implementation:**
  - [`sdat/knowledge/models.py`](file:///D:/SDAT/sdat/knowledge/models.py): Canonical models for `ConceptDefinition`, `CapabilityDefinition`, `KnowledgePack`, `EvaluationRule`.
  - [`sdat/knowledge/registry.py`](file:///D:/SDAT/sdat/knowledge/registry.py): `KnowledgeRegistry` indexing and cross-validating knowledge packs.
  - [`sdat/knowledge/scoring.py`](file:///D:/SDAT/sdat/knowledge/scoring.py): Explainable scoring algorithms computing architectural completeness.
* **Remaining Topics and Subtasks:**
  - [x] Decouple language extraction facts from domain knowledge evaluation.
  - [x] Implement `KnowledgePack` contract with `evaluate_concept()` and `capabilities`.
  - [x] Implement registry integrity validator verifying concept references and IDs.
  - [ ] Implement dynamic knowledge pack loader from external YAML plugins.
* **Dependencies:** P01.1.
* **Deliverables:** `sdat/knowledge/models.py`, `sdat/knowledge/registry.py`, `sdat/knowledge/scoring.py`.
* **Testing and Verification:** `pytest tests/knowledge/test_knowledge_architecture.py` passes (18 tests).
* **Acceptance Criteria:** Separation of concerns: Language -> Evidence -> Domain -> Concept -> Rule -> Agent.
* **Exit Criteria:** Canonical registry compiles without missing reference warnings.
* **Risks and Limitations:** Maintaining bidirectional compatibility between legacy signals and knowledge packs.

---

### Phase 2 — AST Scanner Framework and Language Coverage

#### Executive Summary
Phase 2 builds the multi-language static analysis scanner engine. It extracts AST and structural facts across 7 core programming languages (Python, TypeScript/JS, Go, Rust, C/C++, PHP, Java/Kotlin) and implements content-hashed caching to ensure sub-second re-audits.

**Phase Status:** `COMPLETE — VERIFIED` (7 Core Languages) / `PLANNED` (Secondary Languages)

---

#### P02.1 — Scanner Registry, Discovery & Content Caching
* **Objective:** Implement scanner registry, recursive file discovery, secret filtering, and SHA-256 content caching.
* **Status:** `COMPLETE — VERIFIED`
* **Current Implementation:**
  - [`sdat/scanners/registry.py`](file:///D:/SDAT/sdat/scanners/registry.py): Maps file extensions to scanner classes (`REGISTRY`).
  - [`sdat/cache/store.py`](file:///D:/SDAT/sdat/cache/store.py): Implements `ContentCache` using SHA-256 file and content digests.
  - [`sdat/orchestrator.py`](file:///D:/SDAT/sdat/orchestrator.py): `discover_files()` filters ignored directories and excludes secrets via `is_secret_file()`.
* **Remaining Topics and Subtasks:**
  - [x] Implement extensible `LanguageScanner` base protocol.
  - [x] Implement directory traversal with default exclusions (`node_modules`, `.git`, `venv`, `dist`).
  - [x] Implement SHA-256 content hash cache key generation (`scan_{lang}_{hash}`).
  - [x] Implement cache hit/miss telemetry recording.
  - [ ] Implement cache eviction policy (LRU / max cache size cap).
* **Dependencies:** Phase 1.
* **Deliverables:** `sdat/scanners/registry.py`, `sdat/cache/store.py`, tests in `tests/cache/test_cache.py`.
* **Testing and Verification:** `pytest tests/cache/test_cache.py` verifies cache hits, invalidation, and persistence.
* **Acceptance Criteria:** Unchanged files are served from cache in <1ms; changed files trigger full rescan.
* **Exit Criteria:** Zero false cache hits on modified files; cache recovers from disk corruption.
* **Risks and Limitations:** File modification timestamps are insufficient; full content hashing is required.

---

#### P02.2 — Python AST Scanner (Authoritative Implementation)
* **Objective:** Deep AST analysis of Python source code to extract imports, decorators, instantiations, calls, and configs.
* **Status:** `COMPLETE — VERIFIED`
* **Current Implementation:**
  - [`sdat/scanners/python.py`](file:///D:/SDAT/sdat/scanners/python.py) and [`sdat/scanners/python_scanner.py`](file:///D:/SDAT/sdat/scanners/python_scanner.py): Full Python `ast` module parsing.
  - Detects: Redis, Memcached, PyBreaker, Tenacity, SQLAlchemy, Celery, Prometheus, OpenTelemetry, Pydantic, Structlog, FastAPI/Flask route decorators.
  - Produces typed `EvidenceFact`s with line ranges, snippets, scopes, and extraction confidence.
* **Remaining Topics and Subtasks:**
  - [x] Implement AST Visitor extracting imports (`Import`, `ImportFrom`).
  - [x] Implement call extraction (`Call`) with argument inspection (TTL, retry counts, timeouts).
  - [x] Implement decorator extraction (`FunctionDef.decorator_list`).
  - [x] Implement exception handling inspection (`Try`, `ExceptHandler`).
  - [ ] Add AST-based dataflow analysis for tracking variables passed to connection pool constructors.
* **Dependencies:** P02.1.
* **Deliverables:** `sdat/scanners/python.py`, `tests/scanners/test_python_scanner.py` (41 passing tests).
* **Testing and Verification:** `pytest tests/scanners/test_python_scanner.py` passes with 100% assertion success.
* **Acceptance Criteria:** Extracts exact file, line number (1-indexed), snippet, and attributes without crashing on syntax errors.
* **Exit Criteria:** All Python fixtures in `tests/fixtures/fastapi_project` correctly parsed.
* **Risks and Limitations:** Dynamically constructed imports (`importlib.import_module`) cannot be statically resolved.

---

#### P02.3 — TypeScript & JavaScript Scanner
* **Objective:** Scan TypeScript (`.ts`, `.tsx`) and JavaScript (`.js`, `.jsx`) source code for Node/frontend patterns.
* **Status:** `COMPLETE — VERIFIED`
* **Current Implementation:**
  - [`sdat/scanners/typescript.py`](file:///D:/SDAT/sdat/scanners/typescript.py) & [`sdat/scanners/typescript_scanner.py`](file:///D:/SDAT/sdat/scanners/typescript_scanner.py):
  - Detects: React components, hooks, Next.js routing, Express/Fastify routes, Prisma/TypeORM/Mongoose, Redis/ioredis, Axios/Fetch timeouts, Winston/Pino logging.
* **Remaining Topics and Subtasks:**
  - [x] Parse ESM (`import`) and CommonJS (`require`) module declarations.
  - [x] Detect React hooks (`useEffect`, `useState`, `useCallback`) and lifecycle methods.
  - [x] Extract Prisma/TypeORM database client calls and connection pools.
  - [x] Extract Axios and Fetch API timeout and retry configurations.
  - [ ] Upgrade from regex/pattern scanner to Tree-sitter AST parser for TS/JS.
* **Dependencies:** P02.1.
* **Deliverables:** `sdat/scanners/typescript.py`, `tests/scanners/test_typescript_scanner.py` (98 passing tests).
* **Testing and Verification:** `pytest tests/scanners/test_typescript_scanner.py` passes.
* **Acceptance Criteria:** Correctly parses TSX/JSX syntax and extracts framework evidence.
* **Exit Criteria:** `tests/fixtures/node_ts_project` audited with accurate evidence citations.
* **Risks and Limitations:** Minified or bundled JS files must be excluded to prevent memory spikes.

---

#### P02.4 — Go Scanner
* **Objective:** Scan Go (`.go`) source code for concurrency, networking, microservice, and database patterns.
* **Status:** `COMPLETE — VERIFIED`
* **Current Implementation:**
  - [`sdat/scanners/go.py`](file:///D:/SDAT/sdat/scanners/go.py) & [`sdat/scanners/go_scanner.py`](file:///D:/SDAT/sdat/scanners/go_scanner.py):
  - Detects: `net/http`, Gin, Echo, Chi, `database/sql`, GORM, `go-redis`, sync primitives (`sync.Mutex`, `sync.WaitGroup`, channels, goroutines), context timeouts (`context.WithTimeout`).
* **Remaining Topics and Subtasks:**
  - [x] Detect Go package imports and standard library usage.
  - [x] Detect goroutine spawns (`go func()`) and channel interactions.
  - [x] Detect SQL connection pool configuration (`SetMaxOpenConns`, `SetMaxIdleConns`).
  - [x] Detect context propagation and cancellation patterns.
  - [ ] Add Go AST parser integration using native Go toolchain or Tree-sitter.
* **Dependencies:** P02.1.
* **Deliverables:** `sdat/scanners/go.py`, `tests/scanners/test_go_scanner.py` (33 passing tests).
* **Testing and Verification:** `pytest tests/scanners/test_go_scanner.py` passes.
* **Acceptance Criteria:** Identifies goroutines, channels, and HTTP server timeouts.
* **Exit Criteria:** `tests/fixtures/go_project` passes all detection assertions.
* **Risks and Limitations:** Discerning between bounded worker pools and unbounded goroutine spawning.

---

#### P02.5 — Rust Scanner
* **Objective:** Scan Rust (`.rs`) source code for async runtime, systems, networking, and safety patterns.
* **Status:** `COMPLETE — VERIFIED`
* **Current Implementation:**
  - [`sdat/scanners/rust.py`](file:///D:/SDAT/sdat/scanners/rust.py) & [`sdat/scanners/rust_scanner.py`](file:///D:/SDAT/sdat/scanners/rust_scanner.py):
  - Detects: Tokio runtime, Actix-web, Axum, SQLx, Diesel, Redis-rs, Arc/Mutex concurrency, channel communication (`tokio::sync::mpsc`).
* **Remaining Topics and Subtasks:**
  - [x] Detect `use` crate imports and cargo dependency markers.
  - [x] Detect `tokio::spawn`, `async move`, and async task boundaries.
  - [x] Detect connection pool sizing (`PoolOptions::new().max_connections`).
  - [x] Detect retry and backoff crates (`tokio-retry`, `backoff`).
  - [ ] Integrate Tree-sitter Rust grammar for macro-heavy codebases.
* **Dependencies:** P02.1.
* **Deliverables:** `sdat/scanners/rust.py`, `tests/scanners/test_rust_scanner.py` (30 passing tests).
* **Testing and Verification:** `pytest tests/scanners/test_rust_scanner.py` passes.
* **Acceptance Criteria:** Detects async runtimes and concurrency primitives accurately.
* **Exit Criteria:** `tests/fixtures/rust_project` audits cleanly.
* **Risks and Limitations:** Rust macro expansions (`macro_rules!`) can obscure direct call syntax.

---

#### P02.6 — C and C++ Scanner
* **Objective:** Scan C and C++ (`.c`, `.h`, `.cpp`, `.hpp`, `.cc`) source files for low-level systems, IPC, and threading.
* **Status:** `COMPLETE — VERIFIED`
* **Current Implementation:**
  - [`sdat/scanners/c_cpp.py`](file:///D:/SDAT/sdat/scanners/c_cpp.py) & [`sdat/scanners/c_cpp_scanner.py`](file:///D:/SDAT/sdat/scanners/c_cpp_scanner.py):
  - Detects: POSIX threads (`pthread_create`, `pthread_mutex`), socket networking (`socket`, `bind`, `epoll`), shared memory (`shmget`, `mmap`), message queues (`mq_open`).
* **Remaining Topics and Subtasks:**
  - [x] Detect header inclusions (`#include <pthread.h>`, `#include <sys/socket.h>`).
  - [x] Detect thread pool implementations and mutex lock/unlock patterns.
  - [x] Detect socket timeout options (`SO_RCVTIMEO`, `SO_SNDTIMEO`).
  - [x] Extract buffer allocation patterns and memory management calls.
  - [ ] Add Clang AST LibTooling export parser for complex C++ template metaprogramming.
* **Dependencies:** P02.1.
* **Deliverables:** `sdat/scanners/c_cpp.py`, `tests/scanners/test_c_cpp_scanner.py` (31 passing tests).
* **Testing and Verification:** `pytest tests/scanners/test_c_cpp_scanner.py` passes.
* **Acceptance Criteria:** Successfully extracts POSIX threading and socket system call evidence.
* **Exit Criteria:** `tests/fixtures/c_cpp_project` generates verified systems evidence.
* **Risks and Limitations:** Preprocessor directives (`#ifdef`) can conditionally exclude code paths.

---

#### P02.7 — PHP Scanner
* **Objective:** Scan PHP (`.php`) source code for web frameworks, database access, queues, and caching.
* **Status:** `COMPLETE — VERIFIED`
* **Current Implementation:**
  - [`sdat/scanners/php.py`](file:///D:/SDAT/sdat/scanners/php.py) & [`sdat/scanners/php_scanner.py`](file:///D:/SDAT/sdat/scanners/php_scanner.py):
  - Detects: Laravel, Symfony, PDO database transactions, Redis/Predis, Horizon job queues, Guzzle HTTP client timeouts.
* **Remaining Topics and Subtasks:**
  - [x] Parse PHP namespace imports and class declarations.
  - [x] Detect database transactions (`DB::beginTransaction`, `PDO::beginTransaction`).
  - [x] Detect queue dispatching (`dispatch()`, `ShouldQueue`).
  - [x] Detect cache tags and expiration intervals (`Cache::remember`).
  - [ ] Support PHP 8+ attributes and reflection annotations.
* **Dependencies:** P02.1.
* **Deliverables:** `sdat/scanners/php.py`, `tests/scanners/test_php_scanner.py` (28 passing tests).
* **Testing and Verification:** `pytest tests/scanners/test_php_scanner.py` passes.
* **Acceptance Criteria:** Identifies framework controllers, queues, and database pooling.
* **Exit Criteria:** `tests/fixtures/php_project` audits with complete evidence facts.
* **Risks and Limitations:** Dynamic method invocations in PHP frameworks.

---

#### P02.8 — Java and Kotlin Scanner
* **Objective:** Scan Java (`.java`) and Kotlin (`.kt`) source files for Spring Boot, microservice, and enterprise patterns.
* **Status:** `COMPLETE — VERIFIED`
* **Current Implementation:**
  - [`sdat/scanners/java.py`](file:///D:/SDAT/sdat/scanners/java.py) & [`sdat/scanners/java_scanner.py`](file:///D:/SDAT/sdat/scanners/java_scanner.py):
  - Detects: Spring Boot annotations (`@RestController`, `@Service`, `@Transactional`, `@Async`), Resilience4j (`@CircuitBreaker`, `@Retry`), HikariCP connection pooling, Kafka/JMS listeners.
* **Remaining Topics and Subtasks:**
  - [x] Detect Java/Kotlin package imports and annotations.
  - [x] Detect Spring `@Transactional` boundaries and isolation levels.
  - [x] Detect Resilience4j circuit breaker and rate limiter configurations.
  - [x] Extract HikariCP connection pool settings.
  - [ ] Add Spoon or JavaParser AST analysis for complex generic class hierarchies.
* **Dependencies:** P02.1.
* **Deliverables:** `sdat/scanners/java.py`, `tests/scanners/test_java_scanner.py` (29 passing tests).
* **Testing and Verification:** `pytest tests/scanners/test_java_scanner.py` passes.
* **Acceptance Criteria:** Identifies enterprise annotations and resilience wrappers.
* **Exit Criteria:** `tests/fixtures/java_project` produces validated facts.
* **Risks and Limitations:** Annotation-driven runtime configuration externalized in `application.yml`.

---

#### P02.9 — Secondary Language Stubs (Ruby, Swift, Dart)
* **Objective:** Register stubs for secondary languages to provide clear extension points for future contributors.
* **Status:** `PLANNED`
* **Current Implementation:**
  - [`sdat/scanners/registry.py`](file:///D:/SDAT/sdat/scanners/registry.py): `ruby` registered with `enabled: False`.
  - Phase 0 stubs created for `ruby_scanner.py`, `react_scanner.py`, `vue_scanner.py`, `svelte_scanner.py`, `angular_scanner.py`.
* **Remaining Topics and Subtasks:**
  - [ ] Implement full Ruby AST scanner (Rails, Sidekiq, ActiveRecord).
  - [ ] Implement Swift scanner (Vapor, async/await, URLSession).
  - [ ] Implement Dart scanner (Flutter state management, Dio HTTP).
  - [ ] Enable secondary scanners in `sdat/scanners/registry.py` upon test completion.
* **Dependencies:** P02.1.
* **Deliverables:** Production scanners for Ruby, Swift, and Dart with dedicated test fixtures.
* **Testing and Verification:** Dedicated fixture test suites achieving >25 tests per language.
* **Acceptance Criteria:** Seamless integration into `REGISTRY` without pipeline slowdown.
* **Exit Criteria:** All 3 secondary languages enabled and verified.
* **Risks and Limitations:** Maintaining diverse language parser dependencies in Python.

---

### Phase 3 — Common Evidence Model and Fact Correlation

#### Executive Summary
Phase 3 implements the language-agnostic Common Evidence Model (CEM). It transforms raw language-specific scanner observations into typed `EvidenceFact` objects, correlates cross-file calls and data models via the `EvidenceAggregator`, and creates concept-focused `EvidenceBundle`s.

**Phase Status:** `COMPLETE — VERIFIED`

---

#### P03.1 — Canonical Evidence Fact Architecture
* **Objective:** Implement typed, concept-agnostic `EvidenceFact` data model capturing structural facts without premature architectural verdicts.
* **Status:** `COMPLETE — VERIFIED`
* **Current Implementation:**
  - [`sdat/models.py`](file:///D:/SDAT/sdat/models.py): Implements `EvidenceKind` with 18 distinct kinds:
    - *Structural:* `IMPORT`, `CALL`, `DECORATOR`, `INHERITANCE`, `INSTANTIATION`, `ANNOTATION`
    - *Behavioral:* `CONTROL_FLOW`, `ASYNC_PATTERN`, `CONCURRENCY`
    - *Configuration:* `CONFIG_KEY`, `ENV_VAR`
    - *Data & Storage:* `DB_QUERY`, `SCHEMA_DEF`, `MIGRATION`
    - *Architecture:* `DEPENDENCY`, `FRAMEWORK_MARKER`, `ARCHITECTURE_PATTERN`
    - *Absence:* `ABSENT_PATTERN`, `LEGACY_SIGNAL`
  - `EvidenceFact` dataclass: `kind`, `subject`, `language`, `file_path`, `line_range`, `snippet` (<=200 chars), `extraction_confidence` (0.0..1.0), and semantic attributes (`ttl_observed`, `retry_count_observed`, `timeout_observed`).
* **Remaining Topics and Subtasks:**
  - [x] Implement frozen, validated `EvidenceFact` dataclass.
  - [x] Enforce snippet character limit (<= 200 chars) to prevent context blowout.
  - [x] Implement dictionary serialization (`to_dict()`) and deserialization (`from_dict()`).
  - [ ] Add source-file checksum verification to evidence provenance.
* **Dependencies:** Phase 1, Phase 2.
* **Deliverables:** `EvidenceFact` model in `sdat/models.py`, `tests/evidence/test_evidence_models.py` (11 passing tests).
* **Testing and Verification:** `pytest tests/evidence/test_evidence_models.py` passes.
* **Acceptance Criteria:** Immutability enforced; extraction confidence validated in range `[0.0, 1.0]`.
* **Exit Criteria:** All 18 `EvidenceKind` variants pass round-trip serialization tests.
* **Risks and Limitations:** Facts must never contain concept IDs or architectural judgments.

---

#### P03.2 — Evidence Aggregator & Cross-File Correlation
* **Objective:** Aggregate multi-language facts, correlate symbols across files, and assemble per-concept evidence bundles.
* **Status:** `COMPLETE — VERIFIED`
* **Current Implementation:**
  - [`sdat/evidence/aggregator.py`](file:///D:/SDAT/sdat/evidence/aggregator.py): Implements `EvidenceAggregator`.
  - Correlates imported symbols with downstream call sites and configuration keys across files.
  - Emits `EvidenceBundle` containing concept ID, correlated facts, peer patterns, and literature findings.
* **Remaining Topics and Subtasks:**
  - [x] Implement `aggregate()` to group facts by concept subject.
  - [x] Implement `correlate()` to link imports to usages across separate files.
  - [x] Implement evidence deduplication based on file path, line range, and kind.
  - [ ] Implement cross-language correlation (e.g., Python backend calling Go microservice via gRPC proto).
* **Dependencies:** P03.1.
* **Deliverables:** `sdat/evidence/aggregator.py`, `tests/evidence/test_aggregator.py` (9 passing tests).
* **Testing and Verification:** `pytest tests/evidence/test_aggregator.py` passes.
* **Acceptance Criteria:** Cross-file correlation correctly resolves imported clients to their method calls.
* **Exit Criteria:** Correlated facts contain rich contextual notes without redundant duplicates.
* **Risks and Limitations:** Quadratic complexity on very large repositories (>100,000 facts) mitigated by indexing.

---

#### P03.3 — Signal Bridge & Backward Compatibility
* **Objective:** Ensure seamless bidirectional compatibility between legacy `Signal` objects and new `EvidenceFact` objects.
* **Status:** `COMPLETE — VERIFIED`
* **Current Implementation:**
  - [`sdat/models.py`](file:///D:/SDAT/sdat/models.py): Implements `SignalBridge` with `to_evidence_fact()` and `to_legacy_signal()`.
  - Preserves metadata, identifier hints, and observed attributes during conversion.
* **Remaining Topics and Subtasks:**
  - [x] Implement loss-aware conversion from `Signal` to `EvidenceFact`.
  - [x] Implement legacy projection from `EvidenceFact` to `Signal`.
  - [x] Wire `SignalBridge` into orchestrator for backward-compatible agent inputs.
  - [ ] Deprecate legacy `Signal` model completely in v1.0.0.
* **Dependencies:** P03.1.
* **Deliverables:** `SignalBridge` class, `tests/evidence/test_signal_bridge.py` (5 passing tests).
* **Testing and Verification:** `pytest tests/evidence/test_signal_bridge.py` passes.
* **Acceptance Criteria:** Round-trip conversion preserves essential file and line citation data.
* **Exit Criteria:** All legacy rules execute transparently over converted evidence facts.
* **Risks and Limitations:** Legacy signals lack deep typed attributes (e.g. `ttl_observed`).

---

### Phase 4 — Knowledge Base and System-Design Rule Packs

#### Executive Summary
Phase 4 defines the comprehensive architectural knowledge base of SDAT: 109 cataloged concepts across Foundation and Domain categories, YAML frontmatter schemas, smell antipatterns, and specialized KnowledgePacks for Backend, Frontend, ML, and NLP.

**Phase Status:** `COMPLETE — VERIFIED`

---

#### P04.1 — Concept Taxonomy & Catalog Architecture
* **Objective:** Maintain single source of truth for all system-design concepts evaluated by SDAT.
* **Status:** `COMPLETE — VERIFIED`
* **Current Implementation:**
  - [`concepts/INDEX.yaml`](file:///D:/SDAT/concepts/INDEX.yaml): Master catalog of 109 concepts across 10 domains (core, backend, frontend, database, devops, ml, networking, nlp, web3, cross-domain).
  - 114 concept markdown/YAML files in [`concepts/`](file:///D:/SDAT/concepts/).
  - [`sdat/concepts/__init__.py`](file:///D:/SDAT/sdat/concepts/__init__.py): Typed Python catalog (`CONCEPTS`, `CONCEPTS_BY_ID`, `Priority`, `Category`).
* **Remaining Topics and Subtasks:**
  - [x] Define concept schema with `id`, `name`, `category`, `priority`, `question`, `tags`.
  - [x] Categorize concepts into Core System Design vs Specialized Domain rules.
  - [x] Implement concept lookup indexes by ID, tag, and domain.
  - [ ] Add automated schema linter validating all YAML frontmatter files in CI.
* **Dependencies:** Phase 1.
* **Deliverables:** `concepts/INDEX.yaml`, `concepts/**`, `sdat/concepts/__init__.py`.
* **Testing and Verification:** `pytest tests/knowledge/test_knowledge_architecture.py` verifies catalog integrity.
* **Acceptance Criteria:** Every concept has unique stable ID, priority rank, and clear evaluation question.
* **Exit Criteria:** Catalog loads without missing concept ID references.
* **Risks and Limitations:** Concept ID changes break backward compatibility; IDs must remain immutable.

---

#### P04.2 — Reference Domain Module: Backend Architecture (`sdat/backend/`)
* **Objective:** Implement dedicated, language-neutral Backend Domain KnowledgePack auditing 25 core backend patterns.
* **Status:** `COMPLETE — VERIFIED`
* **Current Implementation:**
  - [`sdat/backend/`](file:///D:/SDAT/sdat/backend/): `knowledge_pack.py` (`BackendKnowledgePack`), `agent.py` (`BackendAgent` / `D-01`), `scoring.py`, `models.py`.
  - Audits 25 concepts: API architecture, request lifecycle, service boundaries, auth, input validation, timeouts, retries with jitter, idempotency, rate limiting, caching, async tasks, connection pooling, transactions, observability, resilience, and scalability.
* **Remaining Topics and Subtasks:**
  - [x] Implement `BackendKnowledgePack` registering 25 concept definitions.
  - [x] Implement multi-language rule evaluations (Python, Go, TS, Java, Rust, PHP).
  - [x] Implement `BackendAgent` (`D-01`) evaluating backend evidence bundles.
  - [x] Implement explainable backend scoring engine.
  - [ ] Expand rule coverage for GraphQL and gRPC microservice patterns.
* **Dependencies:** P04.1, Phase 3.
* **Deliverables:** `sdat/backend/` module, `tests/backend/` (32 passing tests).
* **Testing and Verification:** `pytest tests/backend/` passes all tests.
* **Acceptance Criteria:** Correctly audits backend projects across multiple languages; enforces negative verification rules.
* **Exit Criteria:** `tests/fixtures/fastapi_project` and `tests/fixtures/go_project` produce verified backend decisions.
* **Risks and Limitations:** Ensuring consistent evaluation thresholds across dynamic vs statically typed languages.

---

#### P04.3 — Reference Domain Module: Frontend Architecture (`sdat/frontend/`)
* **Objective:** Implement framework-agnostic Frontend Domain KnowledgePack auditing client-side architecture and performance.
* **Status:** `COMPLETE — VERIFIED`
* **Current Implementation:**
  - [`sdat/frontend/`](file:///D:/SDAT/sdat/frontend/): `knowledge_pack.py` (`FrontendKnowledgePack`), `agent.py` (`FrontendAgent` / `D-21`), `page_analyzer.py`, `scoring.py`.
  - Audits 16 concepts: Client rendering, routing, loading strategies, runtime performance, component architecture, responsive design, assets, state management, data fetching, caching, error boundaries, accessibility, security (XSS/CORS), network API, perceived latency, Web3 wallets.
* **Remaining Topics and Subtasks:**
  - [x] Implement `FrontendKnowledgePack` with 16 concept definitions.
  - [x] Implement `PageAnalyzer` detecting component depth and rendering patterns.
  - [x] Implement `FrontendAgent` (`D-21`) triggered on frontend workloads or framework markers.
  - [x] Implement explainable frontend performance scoring.
  - [ ] Add browser runtime trace log ingestion for live performance auditing.
* **Dependencies:** P04.1, Phase 3.
* **Deliverables:** `sdat/frontend/` module, `tests/frontend/` (32 passing tests).
* **Testing and Verification:** `pytest tests/frontend/` passes all tests.
* **Acceptance Criteria:** Accurately evaluates React, Next.js, Vue, and vanilla frontend architectures.
* **Exit Criteria:** Frontend projects receive actionable accessibility and rendering verdicts.
* **Risks and Limitations:** Differentiating between server-rendered and client-rendered components statically.

---

#### P04.4 — Specialized Rule Packs: ML & NLP (`sdat/ml/`, `sdat/nlp/`)
* **Objective:** Implement specialized domain knowledge packs for Machine Learning and Natural Language Processing systems.
* **Status:** `COMPLETE — VERIFIED`
* **Current Implementation:**
  - [`sdat/ml/knowledge_pack.py`](file:///D:/SDAT/sdat/ml/knowledge_pack.py): Audits mathematical correctness, optimization hygiene, and model serialization safety (pickle hazards).
  - [`sdat/nlp/knowledge_pack.py`](file:///D:/SDAT/sdat/nlp/knowledge_pack.py): Audits tensor contracts, attention masking, tokenization pipelines, and sequence budget management.
* **Remaining Topics and Subtasks:**
  - [x] Implement `MLKnowledgePack` with concrete static verification rules.
  - [x] Implement `NLPKnowledgePack` with tensor contract verification rules.
  - [x] Prevent shallow fake rules; enforce strict behavioral evidence.
  - [x] Wire into orchestrator via `KnowledgePackAgent` (`D-22` and `D-23`).
  - [ ] Add rule coverage for distributed model training (PyTorch DDP, DeepSpeed).
* **Dependencies:** P04.1, Phase 3.
* **Deliverables:** `sdat/ml/` and `sdat/nlp/` modules, `tests/ml/` (28 tests), `tests/nlp/` (28 tests).
* **Testing and Verification:** `pytest tests/ml/ tests/nlp/` passes (56 passing tests).
* **Acceptance Criteria:** Detects insecure pickle serialization and unmasked attention tensors.
* **Exit Criteria:** ML and NLP projects receive domain-grounded verdicts.
* **Risks and Limitations:** Static analysis cannot inspect runtime tensor dimension mismatches.

---

#### P04.5 — General System Design, Distributed Systems & Infrastructure Knowledge Expansion (`sdat/knowledge/general_system_pack.py`)
* **Objective:** Expand SDAT from project-specific concepts to general-purpose system-design across 24 standard architectural domains (algorithmic complexity, load balancing algorithms, CAP/PACELC, socket timeouts, consistent hashing, outbox/sagas, backpressure/load shedding, concurrency/deadlocks, container non-root hardening, Kubernetes resource limits, multi-tenancy, cost optimization, protocol evolution, ML serving infrastructure).
* **Status:** `COMPLETE — VERIFIED`
* **Current Implementation:**
  - [`sdat/concepts/__init__.py`](file:///D:/SDAT/sdat/concepts/__init__.py): Added `Category.CONCURRENCY` and 16 canonical general systems concepts.
  - [`sdat/knowledge/general_system_pack.py`](file:///D:/SDAT/sdat/knowledge/general_system_pack.py): Implemented `GeneralSystemDesignKnowledgePack` (`kp.general-system-design`) with 11 Stage-1 deterministic evaluation rules (`SYS-ALGO-01`, `SYS-LB-01`, `SYS-NET-01`, `SYS-HASH-01`, `SYS-OUTBOX-01`, `SYS-SHED-01`, `SYS-CONC-01`, `SYS-DOCKER-01`, `SYS-K8S-01`, `SYS-TENANT-01`, `SYS-MLSERV-01`).
  - [`sdat/knowledge/registry.py`](file:///D:/SDAT/sdat/knowledge/registry.py): Registered the new concepts, capabilities, and rules in the canonical KnowledgeRegistry.
  - [`sdat/evidence/aggregator.py`](file:///D:/SDAT/sdat/evidence/aggregator.py): Indexed keywords for new concepts into `CONCEPT_KEYWORDS`.
  - [`config/rules/signals/`](file:///D:/SDAT/config/rules/signals/): Added 10 signal YAML rules for general concepts.
  - [`sdat/orchestrator.py`](file:///D:/SDAT/sdat/orchestrator.py): Integrated `KnowledgePackAgent` (`F-10` / `general_system_design_agent`) into the Swarm Orchestrator.
  - [`docs/architecture/general-systems-concept-coverage.md`](file:///D:/SDAT/docs/architecture/general-systems-concept-coverage.md): Exhaustive 24-domain coverage matrix classifying all topics across the 4 detection layers.
* **Remaining Topics and Subtasks:**
  - [x] Implement Stage-1 static evaluation rules for general system design.
  - [x] Implement non-root container and Kubernetes resource limit checks.
  - [x] Implement AST nested loop and lock acquisition timeout analysis.
  - [x] Wire F-10 agent into the swarm execution pipeline.
  - [x] Add comprehensive positive and negative fixture test suite.
  - [ ] Expand Batch 2 & 3 rules for Terraform IaC, distributed consensus (Raft/Paxos), and runtime telemetry ingestion.
* **Dependencies:** P04.1, Phase 3, Phase 6.
* **Deliverables:** `sdat/knowledge/general_system_pack.py`, `docs/architecture/general-systems-concept-coverage.md`, `tests/knowledge/test_general_systems_expansion.py` (18 passing tests).
* **Testing and Verification:** `pytest tests/knowledge/test_general_systems_expansion.py` (18 passing tests) and `pytest` (500 passing tests across repository).
* **Acceptance Criteria:** Zero regressions on existing 482 tests; clean registry integrity validation; 11 operational rules evaluated through the real pipeline.
* **Exit Criteria:** General-purpose projects (APIs, containers, distributed services) receive grounded general architecture findings.
* **Risks and Limitations:** Static source analysis cannot derive actual runtime latency percentiles (p99) or live bandwidth without external telemetry.

---

### Phase 5 — Rule Evaluation and Deterministic Analysis

#### Executive Summary
Phase 5 implements the deterministic rule engine. It evaluates collected evidence facts against signal rules, computes confidence scores, assigns severity priorities (`CRITICAL` to `INFO`), detects architectural smells, and identifies missing system safeguards.

**Phase Status:** `COMPLETE — VERIFIED`

---

#### P05.1 — Signal Rule Engine & Evidence Evaluation
* **Objective:** Implement declarative, deterministic rule evaluation matching evidence facts to concept criteria.
* **Status:** `COMPLETE — VERIFIED`
* **Current Implementation:**
  - [`sdat/rules/engine.py`](file:///D:/SDAT/sdat/rules/engine.py): Core rule engine evaluating 36 YAML rules in [`config/rules/signals/`](file:///D:/SDAT/config/rules/signals/).
  - Evaluates positive signals (presence), negative signals (absence), and smell patterns (misconfiguration).
  - Produces structured `Decision` verdicts: `IMPLEMENTED`, `MISSING`, `MISCONFIGURED`, `UNKNOWN`.
* **Remaining Topics and Subtasks:**
  - [x] Implement YAML rule loader supporting path resolution across platforms.
  - [x] Implement pattern matching engine with regex and structural constraint filters.
  - [x] Implement explicit absence detection (verifying when an expected safeguard is missing).
  - [x] Implement misconfiguration detection based on smell criteria (e.g. cache without TTL).
  - [ ] Support composite multi-signal logical operators (`AND`, `OR`, `NOT`, `MIN_OCCURRENCES`).
* **Dependencies:** Phase 3, Phase 4.
* **Deliverables:** `sdat/rules/engine.py`, `config/rules/signals/*.yaml`, tests in `tests/test_phase03_integration.py`.
* **Testing and Verification:** `pytest tests/test_phase03_integration.py` verifies deterministic rule evaluation.
* **Acceptance Criteria:** Rules evaluate deterministically; identical inputs yield byte-identical outputs.
* **Exit Criteria:** All 36 YAML rules evaluate without syntax or missing concept errors.
* **Risks and Limitations:** Path-dependency bugs when invoked from arbitrary directories resolved by absolute path resolution.

---

#### P05.2 — Confidence Scoring & Severity Prioritization
* **Objective:** Implement rigorous confidence scoring and severity prioritization for all architectural decisions.
* **Status:** `COMPLETE — VERIFIED`
* **Current Implementation:**
  - Strict distinction: Scanner `extraction_confidence` (certainty of AST fact extraction) vs Agent `confidence` (architectural verdict certainty).
  - Priority assignment based on concept criticality: `CRITICAL` (data loss/crash), `HIGH` (reliability risk), `MEDIUM` (technical debt), `LOW` (optimization), `INFO` (informational).
* **Remaining Topics and Subtasks:**
  - [x] Implement confidence calculation weighting multiple corroborating facts.
  - [x] Enforce priority assignment based on `Priority` enum in `sdat/models.py`.
  - [x] Penalize confidence when only weak identifier hints or comments are present.
  - [ ] Add calibrated machine-learning confidence scorer as optional plugin.
* **Dependencies:** P05.1.
* **Deliverables:** Scoring algorithms in `sdat/knowledge/scoring.py` and `sdat/backend/scoring.py`.
* **Testing and Verification:** `pytest tests/backend/test_scoring.py tests/frontend/test_scoring.py` passes.
* **Acceptance Criteria:** `implemented` status requires at least one concrete structural fact; confidence >0.8 requires AST execution proof.
* **Exit Criteria:** Zero false-positive high-confidence claims based on identifier names alone.
* **Risks and Limitations:** Heuristic weights require periodic calibration across varied codebases.

---

### Phase 6 — Agent Swarm, Orchestration, and Result Merging

#### Executive Summary
Phase 6 implements the multi-agent swarm architecture. It provides bounded concurrency (`ThreadPoolExecutor`), SHA-256 content-hashed task caching, per-agent execution timeouts, complete failure isolation, transient error retry with backoff, and deterministic finding merging.

**Phase Status:** `COMPLETE — VERIFIED`

---

#### P06.1 — Resilient Swarm Orchestrator & Worker Pool
* **Objective:** Coordinate concurrent agent execution with bounded concurrency, failure isolation, and timeouts.
* **Status:** `COMPLETE — VERIFIED`
* **Current Implementation:**
  - [`sdat/swarm/orchestrator.py`](file:///D:/SDAT/sdat/swarm/orchestrator.py): Implements `SwarmOrchestrator`.
  - Concurrency control: `ThreadPoolExecutor(max_workers=max_workers)` (default: 4 workers).
  - Timeout enforcement: `concurrent.futures.wait(timeout=agent_timeout_seconds)` (default: 30s per agent).
  - Failure isolation: Single agent crashes or timeouts are caught and recorded in telemetry without terminating the swarm.
  - Retry logic: Transient errors retried up to `max_retries` with exponential backoff and randomized jitter. Non-retryable errors fail fast.
* **Remaining Topics and Subtasks:**
  - [x] Implement bounded thread pool execution.
  - [x] Implement deterministic task cache key generation (`agent_task_{hash}`).
  - [x] Implement failure classification (`NON_RETRYABLE_EXCEPTIONS` fail fast).
  - [x] Implement retry with backoff (`backoff_base_seconds * (2 ** attempt) + jitter`).
  - [ ] Add process-pool executor mode for CPU-bound static analysis workloads.
* **Dependencies:** Phase 5.
* **Deliverables:** `sdat/swarm/orchestrator.py`, `tests/swarm/test_swarm_orchestrator.py` (11 passing tests).
* **Testing and Verification:** `pytest tests/swarm/test_swarm_orchestrator.py` verifies concurrency, timeouts, and retries.
* **Acceptance Criteria:** Swarm completes even if individual agents raise unhandled exceptions or timeout.
* **Exit Criteria:** All agent tasks tracked in telemetry; task cache prevents redundant evaluation.
* **Risks and Limitations:** ThreadPoolExecutor is memory-shared; agents must not mutate shared context dictionaries.

---

#### P06.2 — Finding Merger & Conflict Resolution
* **Objective:** Merge multi-agent decision streams, deduplicate findings, and deterministically resolve concept ownership conflicts.
* **Status:** `COMPLETE — VERIFIED`
* **Current Implementation:**
  - [`sdat/swarm/merger.py`](file:///D:/SDAT/sdat/swarm/merger.py): Implements `merge_decisions()`.
  - Conflict Resolution Rules:
    1. If two agents evaluate the same concept, prefer the agent that owns the concept per `owning_agent` in `concepts/INDEX.yaml`.
    2. If ownership is tied: prefer the decision with higher confidence score.
    3. Retain complete evidence trail and log warning for telemetry review.
* **Remaining Topics and Subtasks:**
  - [x] Implement deterministic sorting of merged decisions by `concept_id`.
  - [x] Implement confidence-based conflict resolution and replacement.
  - [x] Implement warning logging for overridden decisions.
  - [ ] Add interactive review mode in CLI for flagged decision ties.
* **Dependencies:** P06.1.
* **Deliverables:** `sdat/swarm/merger.py`, tests in `tests/swarm/test_swarm_orchestrator.py`.
* **Testing and Verification:** `pytest tests/swarm/test_swarm_orchestrator.py` verifies deduplication logic.
* **Acceptance Criteria:** Output decision list has zero duplicate `concept_id` entries; sorting is stable and deterministic.
* **Exit Criteria:** Merger handles conflicting statuses (`implemented` vs `missing`) deterministically.
* **Risks and Limitations:** Ambiguous ownership if concept YAML omits `owning_agent`.

---

#### P06.3 — Swarm Agent Deployment & Dispatch Logic
* **Objective:** Dynamically dispatch Foundation and Domain agents based on repository profile and workload classification.
* **Status:** `COMPLETE — VERIFIED`
* **Current Implementation:**
  - [`sdat/orchestrator.py`](file:///D:/SDAT/sdat/orchestrator.py):
    - `FoundationAgent` (`F-01`): Always-on foundation rules auditor.
    - `BackendAgent` (`D-01`): Dispatched on backend workloads (`backend`, `api`, `full-stack`).
    - `FrontendAgent` (`D-21`): Dispatched on frontend workloads or when frontend framework markers are detected.
    - `KnowledgePackAgent` (`D-22` ML, `D-23` NLP): Dispatched on ML/NLP workloads.
  - [`config/swarm_agent_map.yaml`](file:///D:/SDAT/config/swarm_agent_map.yaml): Complete mapping for all 20 Foundation and 24 Domain agents.
* **Remaining Topics and Subtasks:**
  - [x] Wire `BackendAgent` (`D-01`) into orchestrator dispatch pipeline.
  - [x] Wire `FrontendAgent` (`D-21`) with framework marker auto-detection.
  - [x] Wire ML and NLP KnowledgePack agents.
  - [ ] Decompose unified foundation agent into 20 standalone agent submodules (`f01_caching_agent` through `f20_security_fundamentals_agent`).
  - [ ] Implement user overrides (`force_agents`, `skip_agents`) in `sdat.config.yaml`.
* **Dependencies:** P06.1, P06.2.
* **Deliverables:** Agent dispatch logic in `sdat/orchestrator.py`, `config/swarm_agent_map.yaml`.
* **Testing and Verification:** `pytest tests/orchestrator/test_orchestrator.py` passes (9 tests).
* **Acceptance Criteria:** Agents are dispatched based on detected workload; unconfigured agents are skipped with warnings.
* **Exit Criteria:** Swarm dispatches all active agents concurrently and aggregates decisions cleanly.
* **Risks and Limitations:** Over-dispatching domain agents on monolithic repositories mitigated by workload profiling.

---

### Phase 7 — AI Provider Gateway and Grounded Enhancement

#### Executive Summary
Phase 7 implements the multi-provider AI Gateway abstraction layer. It decouples SDAT from any single AI vendor, enforces token budgeting, prevents hallucinations via strict context grounding, provides fail-open fallbacks, and supports offline reasoning caches.

**Phase Status:** `COMPLETE — VERIFIED`

---

#### P07.1 — AI Provider Gateway Abstraction & Fail-Open Resilience
* **Objective:** Implement unified AI provider abstraction supporting interchangeable local and commercial models with fail-open safety.
* **Status:** `COMPLETE — VERIFIED`
* **Current Implementation:**
  - [`sdat/ai/gateway.py`](file:///D:/SDAT/sdat/ai/gateway.py): Implements `AIGateway` and `AIProvider` base contract.
  - Concrete Provider Adapters:
    - `OpenRouterProvider`: Supports Qwen3-Coder 480B A35B and open-weight models via OpenRouter API.
    - `GoogleGenAIProvider`: Supports Gemma 4 and Gemini models via `google-genai` SDK.
    - `OllamaProvider`: Local inference via Ollama HTTP API (`localhost:11434`) for Qwen, DeepSeek, Gemma, Phi.
    - `OpenAICompatibleProvider`: Generic OpenAI REST API (OpenAI, Groq, Mistral, vLLM).
    - `AnthropicProvider`: Anthropic Claude Messages API.
    - `NoneProvider`: Null provider returning empty string (used in No-AI mode).
  - Fail-Open Semantics: If an AI request fails, times out, or encounters missing credentials, telemetry records the error and the gateway falls back immediately to high-fidelity deterministic text.
* **Remaining Topics and Subtasks:**
  - [x] Implement `AIGateway` routing and provider instantiation.
  - [x] Implement retry logic with exponential backoff inside the gateway.
  - [x] Implement telemetry failure recording (`telemetry.record_ai_failure()`).
  - [x] Support offline cached enrichment files (`cached_qwen_enrichment.json`, `cached_gemma_enrichment.json`).
  - [x] Execute adapter unit and integration test suite across all cloud/local providers (Anthropic, OpenRouter, Google GenAI, Ollama, OpenAI-compatible, Gemma, NoneProvider) verifying exact headers, endpoints, payloads, error handling, and fail-open fallbacks.
* **Dependencies:** Phase 1, Phase 6.
* **Deliverables:** `sdat/ai/gateway.py`, `sdat/ai/config.py`, `tests/ai/test_ai_layer.py` (23 passing tests).
* **Testing and Verification:** `pytest tests/ai/test_ai_layer.py` passes all 23 tests verifying multi-provider dispatch, error resilience, telemetry recording, and offline cached enrichment.
* **Acceptance Criteria:** System never crashes when AI is unavailable, unconfigured, or returns HTTP 500.
* **Exit Criteria:** Core audit output is identical whether AI succeeds, fails, or is disabled via `--no-ai`.
* **Risks and Limitations:** API rate limits on free-tier providers mitigated by fallback to deterministic mode.

---

#### P07.2 — Context Grounding & Anti-Hallucination Controls
* **Objective:** Prevent AI hallucinations by feeding strictly bounded, verified deterministic findings into model prompts.
* **Status:** `COMPLETE — VERIFIED`
* **Current Implementation:**
  - [`sdat/ai/grounding.py`](file:///D:/SDAT/sdat/ai/grounding.py): Implements `GroundedContext` and `GroundedFinding`.
  - Sorts findings by severity (`CRITICAL` first) and filters by decision status.
  - Enforces character/token budgets (default: 16,000 characters) to avoid context blowout.
  - System Prompt Invariants: Models are strictly instructed that they provide architectural reasoning *about* deterministic findings and must NEVER invent file paths, functions, or evidence citations.
* **Remaining Topics and Subtasks:**
  - [x] Implement `GroundedFinding` extracting verified citations (`file:line -> snippet`).
  - [x] Implement token budget trimming algorithm.
  - [x] Formulate anti-hallucination system instructions.
  - [ ] Implement post-generation citation verifier checking that mentioned files exist in `target_root`.
* **Dependencies:** P07.1.
* **Deliverables:** `sdat/ai/grounding.py`, unit tests in `tests/ai/test_ai_layer.py`.
* **Testing and Verification:** Prompt generation tests verify character budget bounds and citation grounding.
* **Acceptance Criteria:** Model prompts contain only factual scanner findings; zero hallucinated files admitted.
* **Exit Criteria:** Grounded context builds within token budget across large codebases (>500 findings).
* **Risks and Limitations:** Very large finding sets require prioritization trimming (implemented via severity weighting).

---

#### P07.3 — AI Reasoning, Remediation Engine & Fallbacks
* **Objective:** Produce executive architectural summaries, failure mode analyses, and step-by-step remediation plans.
* **Status:** `COMPLETE — VERIFIED`
* **Current Implementation:**
  - [`sdat/ai/enrichment.py`](file:///D:/SDAT/sdat/ai/enrichment.py): Implements `enrich_findings()`.
  - Combines deterministic verdicts with model reasoning to generate `RemediationItem`s.
  - Deterministic Fallback Generator: When AI is disabled (`--no-ai`) or fails, high-fidelity built-in remediation knowledge is rendered automatically (`_build_deterministic_remediation()`).
  - Output Rendering: `render_remediation_markdown()` compiles [`docs/audit/04-remediation.md`](file:///D:/SDAT/docs/audit/04-remediation.md).
* **Remaining Topics and Subtasks:**
  - [x] Implement executive summary prompt generation and parsing.
  - [x] Implement remediation item generation with "Why It Matters" and implementation steps.
  - [x] Implement high-fidelity deterministic fallback library for all core concepts.
  - [x] Render actionable `04-remediation.md` with step-by-step guidance and validation criteria.
  - [ ] Add Mermaid before/after architecture diagram generation to remediation cards.
* **Dependencies:** P07.1, P07.2.
* **Deliverables:** `sdat/ai/enrichment.py`, `docs/audit/04-remediation.md`.
* **Testing and Verification:** `pytest tests/ai/test_ai_layer.py` verifies both live/mocked and deterministic fallback paths.
* **Acceptance Criteria:** Remediation cards contain concrete implementation steps and validation tests.
* **Exit Criteria:** `04-remediation.md` generated cleanly in both AI and No-AI modes.
* **Risks and Limitations:** Maintaining quality and specificity in deterministic fallback explanations.

---

#### P07.4 — Research Agent & Model-Prior Context
* **Objective:** Provide architectural context and peer patterns without claiming live internet proof.
* **Status:** `COMPLETE — VERIFIED`
* **Current Implementation:**
  - [`sdat/ai/research.py`](file:///D:/SDAT/sdat/ai/research.py): Implements `ResearchAgent`.
  - Implements AGENTS.md §6: Model-prior knowledge provides expected architectural patterns and severity rationale, but is NEVER proof that the target repository implements them.
  - Fails open gracefully if disabled (`config.research_enabled: false`).
* **Remaining Topics and Subtasks:**
  - [x] Implement conceptual context builder based on model prior knowledge.
  - [x] Enforce explicit disclaimer: "Context provider; no external research performed."
  - [x] Restrict context generation to top missing and misconfigured concepts.
  - [ ] Implement live peer repository search via GitHub API with domain allowlist (per SECURITY.md Boundary T-5).
* **Dependencies:** P07.1.
* **Deliverables:** `sdat/ai/research.py`, unit tests in `tests/ai/test_ai_layer.py`.
* **Testing and Verification:** Tests verify context generation and graceful degradation when disabled.
* **Acceptance Criteria:** Peer context clearly marked as external context, never target implementation evidence.
* **Exit Criteria:** Research context integrates cleanly into `AuditResult`.
* **Risks and Limitations:** Live web searching introduces external network dependencies and rate limits.

---

### Phase 8 — Reporting, CLI, and Telemetry

#### Executive Summary
Phase 8 implements the user-facing CLI interface and reporting engine. It provides an interactive terminal UI with Rich styling, multi-stage progress indicators, severity breakdown summaries, top architectural risk cards, 4 structured markdown reports, and comprehensive telemetry metrics.

**Phase Status:** `COMPLETE — VERIFIED`

---

#### P08.1 — Interactive CLI Interface & Progress Reporting
* **Objective:** Build an intuitive, production-grade CLI entrypoint with Rich terminal styling and clear progress stages.
* **Status:** `COMPLETE — VERIFIED`
* **Current Implementation:**
  - [`sdat/cli.py`](file:///D:/SDAT/sdat/cli.py): Console entrypoints `sdat` and `niriksha`.
  - Commands: `sdat audit <target>` with flags:
    - `--config`: Custom config YAML path (default: `config/sdat.config.yaml`).
    - `--output-dir`: Report directory (default: `docs/audit`).
    - `--no-ai`: Force pure deterministic audit without AI reasoning.
    - `--model`: AI model identifier override (e.g. `qwen/qwen3-coder:free`, `gemma-2-9b-it`).
    - `--project-type`: Explicit workload override (`backend`, `frontend`, `ml`, `nlp`).
  - Terminal Output: Rich panel brand banner, 6-stage operational progress logs, summary table (concepts evaluated, implemented, gaps, misconfigurations, severity counts), and top architectural risk card.
  - Graceful plain-text fallback when Rich console is unavailable.
* **Remaining Topics and Subtasks:**
  - [x] Implement argument parsing with `argparse`.
  - [x] Implement multi-stage execution logging (`[1/6]` to `[6/6]`).
  - [x] Implement Rich summary table and risk card rendering.
  - [x] Implement exit codes: `0` (success), `1` (target/execution error), `2` (invalid config).
  - [ ] Add `sdat explain <concept_id>` command for quick terminal concept lookups.
  - [ ] Add `sdat init` interactive wizard command (per LAUNCH.md §1).
* **Dependencies:** Phase 6, Phase 7.
* **Deliverables:** `sdat/cli.py`, executable via `sdat` and `niriksha`.
* **Testing and Verification:** CLI smoke tests in `tests/orchestrator/test_pipeline_e2e.py`.
* **Acceptance Criteria:** CLI executes cleanly, displays progress, and handles errors with clear messages.
* **Exit Criteria:** All CLI flags function as specified; returns standard UNIX exit codes.
* **Risks and Limitations:** Windows console encoding issues resolved via `sys.stdout.reconfigure(encoding="utf-8")`.

---

#### P08.2 — Archify Markdown Reporting Architecture
* **Objective:** Generate 4 structured, evidence-cited markdown reports based on the Archify reporting foundation.
* **Status:** `COMPLETE — VERIFIED`
* **Current Implementation:**
  - [`sdat/renderer/renderer.py`](file:///D:/SDAT/sdat/renderer/renderer.py) using Jinja2 templates:
    - `01-inventory.md`: Complete catalog of implemented system-design patterns with file citations, line ranges, and telemetry summary.
    - `02-gaps.md`: Identified architectural gaps (missing patterns) prioritized by severity with rationale.
    - `03-misconfigurations.md`: Antipatterns, architectural smells, and risky configurations with evidence.
    - `04-remediation.md`: Concrete, actionable remediation action plans with implementation steps and validation criteria.
* **Remaining Topics and Subtasks:**
  - [x] Implement Jinja2 rendering pipeline with robust fallback template strings.
  - [x] Format evidence citations with file links, line ranges, and code snippets.
  - [x] Embed AI executive summary banner into `01-inventory.md` when AI is active.
  - [x] Ensure report filenames and directory structures remain stable.
  - [ ] Add HTML report generation with interactive filtering and searchable tables.
* **Dependencies:** P08.1.
* **Deliverables:** `sdat/renderer/renderer.py`, `docs/audit/01-inventory.md`, `02-gaps.md`, `03-misconfigurations.md`, `04-remediation.md`.
* **Testing and Verification:** E2E audit tests verify file creation and markdown structure.
* **Acceptance Criteria:** All reports render valid GitHub Flavored Markdown; evidence citations match target repository files.
* **Exit Criteria:** Generated reports pass markdown syntax validation without broken tables or unclosed tags.
* **Risks and Limitations:** Special characters in source code snippets properly escaped to prevent markdown corruption.

---

#### P08.3 — Structured Telemetry & Execution Observability
* **Objective:** Capture comprehensive operational telemetry to measure execution duration, evidence counts, scanner timings, and cache efficiency.
* **Status:** `COMPLETE — VERIFIED`
* **Current Implementation:**
  - [`sdat/telemetry/tracker.py`](file:///D:/SDAT/sdat/telemetry/tracker.py): Implements `AuditTelemetry`.
  - Captures: `audit_duration_ms`, per-scanner timers (`scanner_duration_ms`), evidence counts (raw, correlated, bundles), agent execution outcomes (`active_agents`, `failed_agents`), and cache performance (`cache_hits`, `cache_misses`).
  - Output: Persists structured JSON to [`docs/audit/telemetry.json`](file:///D:/SDAT/docs/audit/telemetry.json) and formats markdown table embedded into `01-inventory.md`.
* **Remaining Topics and Subtasks:**
  - [x] Implement context managers for precise operation timing (`time_scanner()`, `time_operation()`).
  - [x] Implement cache hit/miss tracking.
  - [x] Implement JSON export (`telemetry.to_dict()`) and markdown table rendering.
  - [ ] Add peak memory tracking via `tracemalloc` across scanner phases.
* **Dependencies:** P08.1.
* **Deliverables:** `sdat/telemetry/tracker.py`, `docs/audit/telemetry.json`, `tests/telemetry/test_telemetry.py` (3 passing tests).
* **Testing and Verification:** `pytest tests/telemetry/test_telemetry.py` passes.
* **Acceptance Criteria:** Telemetry records all phases accurately; JSON serialization is non-blocking.
* **Exit Criteria:** Telemetry file is written reliably on every audit run.
* **Risks and Limitations:** Telemetry serialization errors must be caught to prevent audit pipeline aborts (implemented).

---

### Phase 9 — Security, Reliability, and Performance Hardening

#### Executive Summary
Phase 9 hardens SDAT against untrusted host codebases and unexpected runtime inputs. It implements secret exclusion, path-traversal sanitization, file-size caps, timeout boundaries, memory limits, and defensive failure isolation conforming to the threat model in `SECURITY.md`.

**Phase Status:** `COMPLETE — VERIFIED`

---

#### P09.1 — Secret-File Filtering & Credential Defense (Boundary T-4)
* **Objective:** Prevent accidental exposure, scanning, or artifact leakage of sensitive credentials, tokens, and private keys.
* **Status:** `COMPLETE — VERIFIED`
* **Current Implementation:**
  - [`sdat/orchestrator.py`](file:///D:/SDAT/sdat/orchestrator.py): Implements `is_secret_file()` and checks all discovered paths.
  - Secret Filename Blacklist: `.env`, `.env.local`, `.env.production`, `.env.staging`, `.env.test`, `id_rsa`, `id_ed25519`, `id_ecdsa`, `id_dsa`, and any file beginning with `.env`.
  - Secret Extension Blacklist: `.key`, `.pem`, `.p12`, `.pfx`, `.pkcs12`, `.keystore`, `.jks`.
  - Invariant: Secret files are skipped before reading; no file contents or file names matching secret patterns are emitted into `EvidenceFact`s or reports.
* **Remaining Topics and Subtasks:**
  - [x] Implement path-level secret check in file discovery.
  - [x] Implement secondary check before individual file scanner invocation.
  - [x] Ensure secret exclusion runs before cache key generation.
  - [ ] Add entropy-based inline secret detection to scan code snippets for leaked high-entropy API tokens.
* **Dependencies:** Phase 2, Phase 8.
* **Deliverables:** `is_secret_file()` in `sdat/orchestrator.py`, test coverage in `tests/test_phase03_integration.py`.
* **Testing and Verification:** Unit tests verify secret files in fixtures are omitted from evidence facts.
* **Acceptance Criteria:** Zero `.env` or credential files scanned or cited in generated reports.
* **Exit Criteria:** Secret exclusion verified across both POSIX and Windows path structures.
* **Risks and Limitations:** Non-standard secret filenames (e.g. `secret_credentials.txt`) require pattern updates.

---

#### P09.2 — Path Traversal Sanitization & Filesystem Safety (Boundary T-1)
* **Objective:** Protect against malicious symlinks, path traversal attempts, and unintentional scanning of root drives.
* **Status:** `COMPLETE — VERIFIED`
* **Current Implementation:**
  - [`sdat/orchestrator.py`](file:///D:/SDAT/sdat/orchestrator.py): `_resolve_target()` converts target paths to absolute `Path` objects.
  - Rejects drive roots (`C:\`, `/`, `\`) as too broad and unsafe, raising `PermissionError`.
  - Output directories are constrained to user-specified paths with safe parent directory creation.
* **Remaining Topics and Subtasks:**
  - [x] Enforce target path resolution and canonicalization.
  - [x] Reject system drive roots.
  - [x] Restrict file reads strictly within `target_root` boundary.
  - [ ] Add explicit symlink loop detection during directory traversal.
* **Dependencies:** Phase 1.
* **Deliverables:** `_resolve_target()` in `sdat/orchestrator.py`.
* **Testing and Verification:** Tests verify drive roots raise `PermissionError` and safe relative paths resolve.
* **Acceptance Criteria:** Malicious relative paths (e.g. `../../../../etc`) cannot escape audit boundaries.
* **Exit Criteria:** Path traversal defenses verified against directory traversal edge cases.
* **Risks and Limitations:** Operating across different filesystem types (NTFS, ext4, APFS).

---

#### P09.3 — Resource Exhaustion Defenses & Large Repo Hardening
* **Objective:** Prevent CPU, memory, and disk exhaustion when auditing massive or hostile codebases.
* **Status:** `COMPLETE — VERIFIED`
* **Current Implementation:**
  - File Size Limit: Individual files exceeding `config.file_size_limit_mb` (default: 5MB) are skipped without parsing.
  - Maximum Files Limit: Repository traversal is capped at `config.max_files_per_scan` (default: 50,000 files).
  - Parser Error Isolation: Syntax errors, tokenization failures, and malformed files are caught with `try/except Exception` in scanner loops and recorded in telemetry without aborting the audit.
  - Agent Concurrency Limit: Thread pool is strictly bounded by `max_workers` (default: 4).
* **Remaining Topics and Subtasks:**
  - [x] Implement file size checking prior to scanner loading.
  - [x] Implement maximum file count cap.
  - [x] Implement per-file parser exception recovery.
  - [ ] Add execution timeout per individual file scan (e.g. 5s per file).
* **Dependencies:** Phase 2, Phase 6.
* **Deliverables:** Hardened scanner loops in `sdat/orchestrator.py` and `sdat/scanners/base.py`.
* **Testing and Verification:** Fuzzing tests with oversized files and malformed syntax.
* **Acceptance Criteria:** Auditing a directory with corrupted files completes cleanly with telemetry warnings.
* **Exit Criteria:** Repository scan of 10,000+ files executes in <15s with content caching.
* **Risks and Limitations:** Very large single-file codebases (e.g. 100,000 lines generated code) skipped if >5MB.

---

### Phase 10 — Testing, Integration, and Quality Gates

#### Executive Summary
Phase 10 establishes the automated testing infrastructure. It maintains a 482-test regression suite covering all scanners, models, knowledge packs, rule engines, AI gateway adapters, and orchestrators, culminating in a self-auditing dogfooding test.

**Phase Status:** `COMPLETE — VERIFIED`

---

#### P10.1 — Unit & Fixture Regression Test Suite
* **Objective:** Ensure all individual components operate with high correctness and zero regressions across Python 3.10–3.13.
* **Status:** `COMPLETE — VERIFIED`
* **Current Implementation:**
  - 482 passing automated tests in [`tests/`](file:///D:/SDAT/tests/) executed via `pytest`:
    - Scanner tests: 253 tests covering Python (41), TypeScript (98), Go (33), Rust (30), C/C++ (31), PHP (28), Java (29).
    - Evidence tests: 25 tests in `tests/evidence/` (models, aggregator, signal bridge, name independence).
    - Knowledge tests: 82 tests in `tests/knowledge/`, `tests/backend/`, `tests/frontend/`, `tests/ml/`, `tests/nlp/`.
    - Swarm & Orchestrator tests: 20 tests in `tests/swarm/` and `tests/orchestrator/`.
    - AI layer tests: 23 tests in `tests/ai/` (gateway, grounding, research, adapters, enrichment fallbacks, pipeline integration).
    - Telemetry & Cache tests: 9 tests in `tests/telemetry/` and `tests/cache/`.
    - Multilingual fixtures in `tests/fixtures/` for Go, Python/FastAPI, Node/TS, Java, PHP, C/C++, Rust.
* **Remaining Topics and Subtasks:**
  - [x] Build comprehensive fixture repos for each supported language.
  - [x] Implement negative assertion tests (verifying absence of false positives on non-matching code).
  - [x] Maintain sub-90s full suite execution time.
  - [ ] Add automated code coverage reporting (`pytest-cov`) targeting >85% branch coverage.
* **Dependencies:** Phases 1–8.
* **Deliverables:** 482 automated tests in `tests/`, passing with exit code 0.
* **Testing and Verification:** `pytest` command executes 482 items in ~79.4s on Python 3.13.
* **Acceptance Criteria:** 100% test pass rate; zero skipped tests; zero flaky tests.
* **Exit Criteria:** All PRs must pass the complete test suite before merging.
* **Risks and Limitations:** Maintaining realistic fixture codebases as frameworks evolve.

---

#### P10.2 — End-to-End Pipeline & Dogfooding Self-Audit Test
* **Objective:** Prove system robustness by running SDAT on its own codebase (dogfooding meta-audit).
* **Status:** `COMPLETE — VERIFIED`
* **Current Implementation:**
  - [`tests/orchestrator/test_pipeline_e2e.py`](file:///D:/SDAT/tests/orchestrator/test_pipeline_e2e.py):
    - `test_pipeline_execution_on_fixture`: Audits `tests/fixtures/go_project`, verifies decisions, reports, and telemetry.
    - `test_sdat_self_audit_dogfooding`: SDAT runs a complete audit against its own repository (`target_root="."`), scanning Python core, test files, configs, and multi-language fixtures, executing the agent swarm, and generating reports without error.
* **Remaining Topics and Subtasks:**
  - [x] Implement E2E fixture audit validation.
  - [x] Implement self-auditing dogfooding test.
  - [x] Verify report generation and JSON telemetry persistence in temporary directories.
  - [ ] Add snapshot testing to verify byte-identical report outputs across identical git revisions.
* **Dependencies:** P10.1.
* **Deliverables:** `tests/orchestrator/test_pipeline_e2e.py`.
* **Testing and Verification:** `pytest tests/orchestrator/test_pipeline_e2e.py` passes all assertions.
* **Acceptance Criteria:** Self-audit completes with zero exceptions and produces valid report outputs.
* **Exit Criteria:** SDAT successfully dogfoods itself on every test run.
* **Risks and Limitations:** Self-audit duration is relatively long (~30-40s) due to scanning the full repository.

---

#### P10.3 — Static Analysis, Linting & Documentation Quality Gates
* **Objective:** Enforce zero lint errors, code formatting standards, and zero broken documentation links.
* **Status:** `COMPLETE — VERIFIED`
* **Current Implementation:**
  - Code Linter: Ruff configured in `pyproject.toml` (`line-length = 100`, rules `E`, `F`, `I`).
  - Markdown Link Checker: Automated Python script in `.github/workflows/ci.yml` scanning all `.md` files in `docs/` and resolving relative links.
* **Remaining Topics and Subtasks:**
  - [x] Run `ruff check sdat/ tests/` ensuring 0 errors.
  - [x] Validate all relative markdown links in `docs/`.
  - [x] Verify no syntax errors across Python 3.10 through 3.13.
  - [ ] Add `mypy` strict type checking to CI quality gates.
* **Dependencies:** Phase 0.
* **Deliverables:** Ruff configuration in `pyproject.toml`, link checker in `.github/workflows/ci.yml`.
* **Testing and Verification:** `ruff check sdat/ tests/` reports "All checks passed!"; link validator reports "All documentation relative links successfully resolved."
* **Acceptance Criteria:** Zero lint warnings or errors; zero broken links.
* **Exit Criteria:** CI quality gate blocks any commit that violates linting or link integrity.
* **Risks and Limitations:** Maintaining strict type annotations across complex AST visitor trees.

---

### Phase 11 — Modular Documentation and Developer Experience

#### Executive Summary
Phase 11 delivers a comprehensive, non-destructive modular documentation pack. Organized under `docs/`, it provides navigation indexes, deep-dive architecture specs, lifecycle runbooks, operational guides, changelogs, and raw editable Mermaid diagrams.

**Phase Status:** `COMPLETE — VERIFIED`

---

#### P11.1 — Modular Documentation Architecture & Indexing
* **Objective:** Structure technical documentation into distinct, discoverable areas of concern while preserving historical specifications.
* **Status:** `COMPLETE — VERIFIED`
* **Current Implementation:**
  - [`docs/DOCUMENTATION_INDEX.md`](file:///D:/SDAT/docs/DOCUMENTATION_INDEX.md): Central navigation map indexing all documentation areas.
  - [`docs/contributing-documentation.md`](file:///D:/SDAT/docs/contributing-documentation.md): Style guide, non-destructive guidelines, and review safeguards.
  - Preserved Root Docs: `README.md`, `PRD.md`, `TRD.md`, `AGENTS.md`, `SECURITY.md`, `SETUP.md`, `TODO.md`, `LAUNCH.md`.
  - Preserved Historical Reports: `docs/HACKATHON_STATUS_REPORT.md` and `docs/audit/*`.
* **Remaining Topics and Subtasks:**
  - [x] Create modular `docs/` directory layout.
  - [x] Build master index linking all architecture, workflow, operations, and release guides.
  - [x] Enforce non-destructive preservation of existing root specs.
  - [ ] Add automated documentation website generation (e.g. MkDocs Material or Sphinx).
* **Dependencies:** Phases 1–10.
* **Deliverables:** `docs/DOCUMENTATION_INDEX.md`, `docs/contributing-documentation.md`.
* **Testing and Verification:** Markdown link verification script verifies zero broken links across `docs/`.
* **Acceptance Criteria:** All files follow consistent markdown hierarchy; every document is reachable from the index.
* **Exit Criteria:** Documentation pack complete, indexed, and committed.
* **Risks and Limitations:** Ensuring future code updates update corresponding documentation.

---

#### P11.2 — Architecture & Workflow Specifications
* **Objective:** Provide deep-dive technical guides covering system design, evidence models, swarm execution, AI gateways, and audit lifecycles.
* **Status:** `COMPLETE — VERIFIED`
* **Current Implementation:**
  - Architecture Deep-Dives in [`docs/architecture/`](file:///D:/SDAT/docs/architecture/):
    - `system-overview.md`: Subsystems, pipeline stages, scanner ecosystem.
    - `evidence-model.md`: Detailed Common Evidence Model specifications, fact types, and extraction confidence.
    - `swarm-execution.md`: Thread pool concurrency, per-agent timeouts, task caching, and merger logic.
    - `ai-provider-gateway.md`: Gateway architecture, multi-provider abstraction, fail-open fallbacks, and secret hygiene.
  - Lifecycle Workflows in [`docs/workflows/`](file:///D:/SDAT/docs/workflows/):
    - `audit-lifecycle.md`: End-to-end walk-through of the 6 audit execution stages.
    - `report-lifecycle.md`: Detailed breakdown of generated reports, traceability, and reproducibility.
* **Remaining Topics and Subtasks:**
  - [x] Author technical architecture guides with code symbol links.
  - [x] Author operational workflow walk-throughs.
  - [x] Document the "AI is Strictly Optional" design invariant.
  - [ ] Add interactive CLI sequence diagrams.
* **Dependencies:** P11.1.
* **Deliverables:** 4 architecture guides, 2 workflow guides in `docs/`.
* **Testing and Verification:** Technical peer review against source code implementations.
* **Acceptance Criteria:** Documentation accurately reflects actual classes, methods, and configurations.
* **Exit Criteria:** All architecture guides reviewed and verified against codebase.
* **Risks and Limitations:** Maintaining alignment between documentation and code refactorings.

---

#### P11.3 — Operations Runbooks & Editable Mermaid Diagrams
* **Objective:** Provide operational runbooks for testing and maintenance, accompanied by editable architectural diagrams.
* **Status:** `COMPLETE — VERIFIED`
* **Current Implementation:**
  - Operations Runbooks in [`docs/operations/`](file:///D:/SDAT/docs/operations/):
    - `testing-and-validation.md`: Comprehensive test execution runbook for the 482-test suite.
    - `documentation-maintenance.md`: Enforced non-destructive documentation update protocol.
  - Editable Mermaid Diagrams in [`docs/diagrams/`](file:///D:/SDAT/docs/diagrams/):
    - `README.md`: Diagram catalog and viewing instructions.
    - `system-architecture.mmd`: Complete subsystem layout.
    - `audit-workflow.mmd`: Pipeline sequence from discovery to reporting.
    - `swarm-execution.mmd`: Concurrent worker pool dispatch and conflict resolution.
    - `ai-provider-flow.mmd`: AI Gateway provider fallback and grounding engine.
* **Remaining Topics and Subtasks:**
  - [x] Create test and operations runbooks.
  - [x] Create standalone `.mmd` raw diagram files.
  - [x] Document non-destructive maintenance rules.
  - [ ] Add automated Mermaid syntax validation to CI pipeline.
* **Dependencies:** P11.1.
* **Deliverables:** `docs/operations/*.md`, `docs/diagrams/*.mmd`.
* **Testing and Verification:** Diagrams render cleanly in GitHub markdown viewers and Mermaid CLI.
* **Acceptance Criteria:** Diagrams accurately reflect system flows; runbooks provide reproducible commands.
* **Exit Criteria:** Operations runbooks validated against live CLI and test executions.
* **Risks and Limitations:** Complex diagrams must avoid unsupported syntax in standard GitHub renderers.

---

### Phase 12 — Packaging and Installation Readiness

#### Executive Summary
Phase 12 prepares SDAT for public distribution as a standard Python package. It audits package metadata in `pyproject.toml`, ensures non-Python asset trees (`concepts/`, `config/`, templates) are packaged into distributions, tests wheel builds, and verifies clean-environment installation.

**Phase Status:** `COMPLETE — VERIFIED`

---

#### P12.1 — Package Metadata & Dependency Declaration
* **Objective:** Audit and finalize package metadata in `pyproject.toml` for PyPI compliance.
* **Status:** `COMPLETE — VERIFIED`
* **Current Implementation:**
  - [`pyproject.toml`](file:///D:/SDAT/pyproject.toml):
    - Build system: `requires = ["setuptools>=68", "wheel"]`, `build-backend = "setuptools.build_meta"`.
    - Project metadata: `name = "sdat"`, `description = "System Design Audit Tool..."`, `requires-python = ">=3.10"`, `license = { text = "MIT" }`, authors, keywords, classifiers (Python 3.10–3.13).
    - Dependencies: `pyyaml>=6.0`, `jinja2>=3.1`, `pydantic>=2.0`.
    - Console Scripts: `sdat = "sdat.cli:main"`, `niriksha = "sdat.cli:main"`.
* **Subtasks and Completion:**
  - [x] Define console scripts `sdat` and `niriksha`.
  - [x] Specify minimum runtime dependencies without bloating.
  - [x] Add classifier for Python 3.13 (`Programming Language :: Python :: 3.13`).
  - [ ] Update project URLs (`Homepage`, `Documentation`, `Repository`, `Changelog`) [Release boundary topic].
  - [ ] Reconcile version string between `pyproject.toml` (`0.1.0`) and core release milestone (`0.4.0`) [Release boundary topic].
* **Dependencies:** Phase 0.
* **Deliverables:** `pyproject.toml` package metadata.
* **Testing and Verification:** `python -m build` parses metadata cleanly without warnings.
* **Acceptance Criteria:** Metadata adheres strictly to PEP 517 / PEP 621 specifications.
* **Exit Criteria:** `pyproject.toml` valid and ready for distribution building.
* **Risks and Limitations:** Modifying console script names requires updating CLI documentation.

---

#### P12.2 — Package Data & Non-Code Asset Inclusion
* **Objective:** Ensure all concept definitions, YAML signal rules, and Jinja2 templates are bundled into wheels and source distributions.
* **Status:** `COMPLETE — VERIFIED`
* **Current Implementation:**
  - [`pyproject.toml`](file:///D:/SDAT/pyproject.toml): Configured `[tool.setuptools.package-data]` for `"sdat.renderer" = ["templates/*.j2"]` and `"sdat.resources" = ["config/*.yaml", "rules/signals/*.yaml", "concepts/*.yaml", "concepts/VERSION"]`.
  - [`MANIFEST.in`](file:///D:/SDAT/MANIFEST.in): Created with recursive inclusion for `config/`, `concepts/`, and `sdat/` templates/configs, excluding caches and compiled artifacts.
  - [`sdat/resources/`](file:///D:/SDAT/sdat/resources/): Dedicated packaged resources directory with `resolver.py` (runtime precedence: explicit path > source checkout > bundled package fallback) and `sync.py` (synchronization utility).
  - Synchronized and verified 46 signal rules, 2 configs (`sdat.config.yaml`, `swarm_agent_map.yaml`), and 3 concept metadata files (`INDEX.yaml`, `VERSION`, `project-classifications.yaml`).
* **Subtasks and Completion:**
  - [x] Add `[tool.setuptools.package-data]` and `MANIFEST.in` to include:
    - `concepts/**` (concept catalog and markdown files in sdist; catalog and version in wheel)
    - `config/**` (default configuration and signal rules in sdist; bundled in wheel)
    - `sdat/renderer/templates/**` (Jinja2 report templates in both wheel and sdist)
  - [x] Implement runtime resource resolver using `sdat.resources.resolver` locating bundled files when installed in `site-packages`.
  - [x] Build wheel and inspect archive contents confirming presence of all 4 templates, 46 signal rules, 2 configs, and entry points.
  - [x] Add 12 regression tests in `tests/test_packaging_resources.py` enforcing source-of-truth parity and archive completeness.
* **Dependencies:** P12.1.
* **Deliverables:** Updated `pyproject.toml`, `MANIFEST.in`, `sdat/resources/` resolver, and package regression tests.
* **Testing and Verification:** `pytest tests/test_packaging_resources.py -v` (12/12 passed); programmatic inspection of `.whl` and `.tar.gz`.
* **Acceptance Criteria:** Installed package can access concept YAMLs, configs, rules, and templates from any working directory.
* **Exit Criteria:** Distribution packages contain all assets necessary for standalone execution.
* **Risks and Limitations:** Rule files updated in canonical `config/` must be mirrored into `sdat/resources/` (enforced by `test_bundled_resources_match_canonical_source`).

---

#### P12.3 — Clean Virtual Environment Installation Smoke Test
* **Objective:** Verify that SDAT installs and executes seamlessly in a completely fresh virtual environment from built distribution artifacts.
* **Status:** `COMPLETE — VERIFIED`
* **Current Implementation:**
  - Wheel (`sdat-0.1.0-py3-none-any.whl`) and sdist (`sdat-0.1.0.tar.gz`) generated in `dist/`.
  - Isolated clean virtual environment created outside repo (`$env:TEMP\sdat_pkg_test_env`).
  - Wheel installed via `pip install dist/sdat-0.1.0-py3-none-any.whl`.
  - Verified `python -m pip check` passed with zero broken requirements.
  - Verified `sdat --help`, `sdat audit --help`, and `niriksha --help` console commands work globally.
  - Executed full deterministic audit (`sdat audit`) against standalone target project outside repository without relying on source checkout.
  - Generated all 5 audit reports (`01-inventory.md`, `02-gaps.md`, `03-misconfigurations.md`, `04-remediation.md`, `telemetry.json`).
  - Verified explicit external configuration loading and nonexistent configuration error handling (exit code 2).
* **Subtasks and Completion:**
  - [x] Run `python -m build` to generate `.whl` and `.tar.gz` in `dist/`.
  - [x] Create an isolated clean virtual environment outside the repository.
  - [x] Install built wheel: `pip install dist/sdat-*.whl`.
  - [x] Execute `sdat --help` and verify CLI help text displays correctly.
  - [x] Execute `sdat audit <fixture_path>` from an external directory and verify report generation.
  - [x] Verify `niriksha` alias, `pip check`, and error reporting for invalid configs.
* **Dependencies:** P12.2.
* **Deliverables:** Validated wheel distribution archive in `dist/`, clean environment test execution record.
* **Testing and Verification:** Complete clean virtualenv smoke test passing all CLI and report generation checks.
* **Acceptance Criteria:** Zero missing module errors; CLI commands `sdat` and `niriksha` operate globally.
* **Exit Criteria:** Wheel passes all installation smoke tests without requiring repo source tree.
* **Risks and Limitations:** Remote CI runner automation deferred to Phase 14.

---

### Phase 13 — License, Project Governance, and Repository Readiness

#### Executive Summary
Phase 13 establishes the open-source governance and legal foundation of SDAT. It confirms the MIT License, reviews third-party dependencies, defines issue/PR contribution workflows, and prepares the repository for public open-source community engagement.

**Phase Status:** `COMPLETE — VERIFIED` (License & Core Docs) / `PARTIAL` (GitHub Templates)

---

#### P13.1 — Open-Source License & Legal Invariants
* **Objective:** Ensure unambiguous legal licensing for the codebase, models, concept taxonomy, and third-party dependencies.
* **Status:** `COMPLETE — VERIFIED`
* **Current Implementation:**
  - Root [`LICENSE`](file:///D:/SDAT/LICENSE): Official MIT License, Copyright (c) 2026 Subhadip Paul.
  - License declared consistently in [`pyproject.toml`](file:///D:/SDAT/pyproject.toml) (`license = { text = "MIT" }`, classifier `License :: OSI Approved :: MIT License`).
  - Permissive Dependencies: Core dependencies (`pyyaml` - MIT, `jinja2` - BSD-3-Clause, `pydantic` - MIT) are fully compatible with commercial and open-source distribution.
* **Remaining Topics and Subtasks:**
  - [x] Establish root `LICENSE` file.
  - [x] Reconcile license declarations across `pyproject.toml`, `README.md`, and source headers.
  - [x] Audit dependency licenses to ensure zero GPL/copyleft infection of core audit engine.
  - [ ] Add SPDX license headers to all individual source code files.
* **Dependencies:** Phase 0.
* **Deliverables:** `LICENSE` file at repository root.
* **Testing and Verification:** License compatibility scan confirms zero licensing conflicts.
* **Acceptance Criteria:** License is OSI-approved MIT; third-party licenses permit redistribution.
* **Exit Criteria:** Legal invariants verified and confirmed by repository owner.
* **Risks and Limitations:** Future external scanner grammar plugins must maintain permissive licensing.

---

#### P13.2 — Community Governance & GitHub Workflows
* **Objective:** Establish standardized contribution workflows, issue templates, pull request templates, and code of conduct.
* **Status:** `PARTIAL`
* **Current Implementation:**
  - Contribution guidelines authored in [`docs/contributing-documentation.md`](file:///D:/SDAT/docs/contributing-documentation.md) and [`concepts/CONTRIBUTING.md`](file:///D:/SDAT/concepts/CONTRIBUTING.md).
  - Security disclosure policy defined in [`SECURITY.md`](file:///D:/SDAT/SECURITY.md) §8.
  - Setup instructions in [`SETUP.md`](file:///D:/SDAT/SETUP.md).
* **Remaining Topics and Subtasks:**
  - [ ] Create `.github/ISSUE_TEMPLATE/bug_report.md` with repro steps and OS info.
  - [ ] Create `.github/ISSUE_TEMPLATE/feature_request.md` with architectural justification.
  - [ ] Create `.github/ISSUE_TEMPLATE/concept_proposal.md` for submitting new system-design concepts.
  - [ ] Create `.github/PULL_REQUEST_TEMPLATE.md` with checklist (tests pass, ruff clean, non-destructive docs).
  - [ ] Add `CODE_OF_CONDUCT.md` (Contributor Covenant v2.1).
* **Dependencies:** Phase 11.
* **Deliverables:** `.github/ISSUE_TEMPLATE/*.md`, `.github/PULL_REQUEST_TEMPLATE.md`, `CODE_OF_CONDUCT.md`.
* **Testing and Verification:** Test GitHub UI rendering of issue forms and PR templates.
* **Acceptance Criteria:** Clear, structured templates for bug reports, features, and new concept contributions.
* **Exit Criteria:** All community templates committed under `.github/`.
* **Risks and Limitations:** Maintaining contributor responsiveness once repository is publicized.

---

### Phase 14 — Continuous Integration and Release Automation

#### Executive Summary
Phase 14 establishes automated continuous integration and release engineering. It implements GitHub Actions workflows for multi-version testing (Python 3.10–3.13), Ruff linting, markdown link validation, package build checks, and automated PyPI publication via OpenID Connect (OIDC).

**Phase Status:** `IMPLEMENTED — VERIFICATION REQUIRED`

---

#### P14.1 — Multi-Version Continuous Integration Pipeline
* **Objective:** Automatically validate all pull requests and commits across supported Python versions on Ubuntu runners.
* **Status:** `COMPLETE — VERIFIED` (Workflow Implemented & Tested Locally)
* **Current Implementation:**
  - [`.github/workflows/ci.yml`](file:///D:/SDAT/.github/workflows/ci.yml):
    - Triggers: `push` and `pull_request` on branch `main`.
    - Permissions: Minimal `contents: read`.
    - Concurrency: Auto-cancel in-progress PR runs.
    - Matrix Job `lint-and-test`: Runs on `ubuntu-latest` across Python versions `["3.10", "3.11", "3.12", "3.13"]`.
      - Installs dev dependencies (`pip install -e ".[dev]"`).
      - Executes Ruff linter (`ruff check sdat/ tests/`).
      - Executes full test suite (`pytest --durations=10`).
    - Job `doc-validation`: Python 3.11 script scans all `.md` files in `docs/` and verifies relative links.
    - Job `build-validation`: Installs `build` and `twine`, compiles sdist and wheel (`python -m build`), verifies distributions (`twine check --strict dist/*`), and uploads artifacts for 7-day retention.
* **Remaining Topics and Subtasks:**
  - [x] Configure matrix CI across Python 3.10 through 3.13.
  - [x] Integrate Ruff lint check into CI.
  - [x] Integrate automated markdown link check into CI.
  - [x] Integrate package build and twine check into CI.
  - [ ] Add Windows and macOS test runners to CI matrix for cross-platform OS validation.
* **Dependencies:** Phase 10, Phase 12.
* **Deliverables:** `.github/workflows/ci.yml`.
* **Testing and Verification:** Simulated local run of all CI steps passes cleanly without errors.
* **Acceptance Criteria:** CI runs all 482 tests, lints code, validates links, and verifies build artifacts.
* **Exit Criteria:** Remote GitHub Actions workflow green across all matrix combinations.
* **Risks and Limitations:** Remote runner network timeouts or pip download transient failures.

---

#### P14.2 — Automated PyPI Release Pipeline with OIDC Trusted Publishing
* **Objective:** Implement secure, credential-less automated publishing to PyPI triggered by semver git tags.
* **Status:** `PLANNED`
* **Current Implementation:**
  - Manual build steps configured in `ci.yml`. Dedicated publishing workflow not yet created.
* **Remaining Topics and Subtasks:**
  - [ ] Create `.github/workflows/release.yml` triggered on git tag push (`v*.*.*`).
  - [ ] Configure GitHub Environment `pypi` with manual deployment approval rules.
  - [ ] Configure OpenID Connect (OIDC) Trusted Publishing on PyPI for repository `Subhadip-Paul2006/DEV-Week3`.
  - [ ] Add `pypa/gh-action-pypi-publish@release/v1` action step using OIDC tokens (zero stored API secrets).
  - [ ] Add automatic GitHub Release drafting with compiled distribution assets and changelog notes.
* **Dependencies:** P14.1, Phase 12.
* **Deliverables:** `.github/workflows/release.yml`.
* **Testing and Verification:** Test dry-run publishing against TestPyPI before production PyPI.
* **Acceptance Criteria:** Zero hardcoded API tokens; releases triggered strictly by signed git tags.
* **Exit Criteria:** Automated workflow successfully publishes packages to PyPI upon tag push.
* **Risks and Limitations:** Malicious tag pushes prevented by branch protection and maintainer approvals.

---

### Phase 15 — TestPyPI Validation and First Public Software Release

#### Executive Summary
Phase 15 executes the public launch of SDAT. It conducts release-scope review, resolves version string discrepancies, stages the package on TestPyPI, verifies clean virtual environment installation, executes smoke audits against sample projects, and publishes the official `v0.4.0` release to production PyPI.

**Phase Status:** `PLANNED`

---

#### P15.1 — Release Version Reconciliation & Distribution Verification
* **Objective:** Align package versioning, verify namespace availability, and validate release artifacts.
* **Status:** `PLANNED`
* **Current Implementation:**
  - Package version declared as `0.1.0` in `pyproject.toml`.
  - Codebase architecture operating at `v0.4.0` capability level.
* **Remaining Topics and Subtasks:**
  - [ ] Confirm PyPI package name availability for `sdat` (or reserve `sdat-audit` if `sdat` is claimed).
  - [ ] Align version string across `pyproject.toml`, `sdat/__init__.py`, and documentation to `0.4.0`.
  - [ ] Generate fresh distribution archives (`python -m build`) and verify with `twine check --strict`.
  - [ ] Verify non-Python package data inclusion (`concepts/`, `config/`, templates) in `.whl`.
* **Dependencies:** Phase 12, Phase 14.
* **Deliverables:** Verified release-ready distribution artifacts in `dist/`.
* **Testing and Verification:** `twine check --strict dist/*` passes with zero packaging warnings.
* **Acceptance Criteria:** Package name confirmed; version consistent across all repository files.
* **Exit Criteria:** Clean distribution archives ready for upload.
* **Risks and Limitations:** Name collision on PyPI namespace requires maintainer decision.

---

#### P15.2 — TestPyPI Dry Run & Clean-Environment Smoke Testing
* **Objective:** Upload release candidate to TestPyPI and verify installation and execution from scratch.
* **Status:** `PLANNED`
* **Current Implementation:**
  - Not yet executed.
* **Remaining Topics and Subtasks:**
  - [ ] Upload distribution artifacts to TestPyPI using twine or GitHub Actions.
  - [ ] Create isolated clean virtual environment outside the repository.
  - [ ] Install package: `pip install --index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ sdat`.
  - [ ] Execute `sdat --help` and verify CLI help screen.
  - [ ] Execute `sdat audit <fixture_path>` on sample fixture and verify report outputs.
  - [ ] Confirm zero `FileNotFoundError` exceptions when locating rules or templates.
* **Dependencies:** P15.1.
* **Deliverables:** Verified TestPyPI package and documented smoke test transcript.
* **Testing and Verification:** Clean environment test log confirming full audit execution.
* **Acceptance Criteria:** Installed package functions 100% identically to source repository execution.
* **Exit Criteria:** TestPyPI staging test passes with zero defects.
* **Risks and Limitations:** TestPyPI missing dependency mirrors requiring `--extra-index-url`.

---

#### P15.3 — Production PyPI Release & GitHub Release Announcement
* **Objective:** Publish official `v0.4.0` package to production PyPI, tag git release, and publish release notes.
* **Status:** `PLANNED`
* **Current Implementation:**
  - Not yet executed.
* **Remaining Topics and Subtasks:**
  - [ ] Create and push signed git tag: `git tag -s v0.4.0 -m "SDAT v0.4.0: Polyglot Swarm & AI Gateway"`.
  - [ ] Trigger production PyPI publication via GitHub Actions release workflow.
  - [ ] Verify package listing on `https://pypi.org/project/sdat/`.
  - [ ] Create official GitHub Release with release notes, binary attachments, and demo commands.
  - [ ] Verify installation on public internet: `pip install sdat`.
* **Dependencies:** P15.2.
* **Deliverables:** Live PyPI package, tagged GitHub release, public release notes.
* **Testing and Verification:** `pip install sdat` executed on external machine; audit runs against real open-source repos.
* **Acceptance Criteria:** Package is publicly installable and operational worldwide.
* **Exit Criteria:** Official release declared complete.
* **Risks and Limitations:** Immediate post-release defect reports require rapid hotfix response.

---

### Phase 16 — Post-Release Maintenance and Ecosystem Growth

#### Executive Summary
Phase 16 establishes the permanent, rolling maintenance and enhancement lifecycle for SDAT. It covers defect triage, scanner accuracy improvements, new language onboarding, community concept contributions, and the final Guided Solution Phase (v1.0.0).

**Phase Status:** `PLANNED` (Rolling Lifecycle)

---

#### P16.1 — Maintenance Cadence & Defect Triage
* **Objective:** Maintain high repository reliability, triage community issue reports, and deliver regular patch releases.
* **Status:** `PLANNED` (Rolling Lifecycle)
* **Current Implementation:**
  - Ongoing project maintenance plan.
* **Remaining Topics and Subtasks:**
  - [ ] Establish issue triage SLA (<48 hours for initial response).
  - [ ] Monthly dependency update cadence (Dependabot or Renovate bot).
  - [ ] Bi-weekly false-positive tuning against 10+ public open-source repositories.
  - [ ] Automated security vulnerability patch releases.
* **Dependencies:** Phase 15.
* **Deliverables:** Regular semver patch releases (`v0.4.1`, `v0.4.2`, etc.).
* **Testing and Verification:** Regression test suite executed before every patch release.
* **Acceptance Criteria:** Zero unresolved critical defects in published stable releases.
* **Exit Criteria:** Ongoing permanent engineering maintenance.
* **Risks and Limitations:** Volunteer maintainer time constraints.

---

#### P16.2 — Scanner Accuracy Tuning & New Language Onboarding
* **Objective:** Continually improve AST parsing precision, reduce false positives, and onboard new language ecosystems.
* **Status:** `PLANNED`
* **Current Implementation:**
  - 7 core languages implemented; secondary language stubs registered.
* **Remaining Topics and Subtasks:**
  - [ ] Transition pattern/regex scanners (TS, Go, Rust) to native Tree-sitter AST parsers.
  - [ ] Implement production scanners for Ruby, Swift, and Dart.
  - [ ] Support monorepo multi-package scanning (Nx, Turborepo, Cargo workspaces, Go multi-module).
  - [ ] Expand framework-specific inspectors (Django, NestJS, Spring WebFlux, Axum).
* **Dependencies:** Phase 15.
* **Deliverables:** Upgraded language scanners, new scanner modules in `sdat/scanners/`.
* **Testing and Verification:** Scanner fixture tests expanding to >500 tests.
* **Acceptance Criteria:** False-positive rate <5% across diverse open-source benchmark repos.
* **Exit Criteria:** Continuous expansion of language coverage.
* **Risks and Limitations:** Tree-sitter binary wheel dependencies across platforms.

---

#### P16.3 — Community Concept Contributions & Taxonomy Evolution
* **Objective:** Expand system-design concept library toward 100% coverage of modern distributed systems patterns.
* **Status:** `PLANNED`
* **Current Implementation:**
  - 109 concepts cataloged in `concepts/INDEX.yaml`.
* **Remaining Topics and Subtasks:**
  - [ ] Add dedicated domain rule packs: Web3 / Blockchain (`d09_blockchain_agent`), IoT / Sensor (`d17_sensor_iot_agent`), Game Development (`d16_game_dev_agent`), Embedded OS (`d11_os_embedded_agent`).
  - [ ] Implement community concept review pipeline using GitHub concept proposal issue forms.
  - [ ] Add concept evolution version tracking (`v1`, `v2`) to capture changing best practices.
* **Dependencies:** Phase 15.
* **Deliverables:** Expanded concept catalog reaching >150 cataloged concepts.
* **Testing and Verification:** Canonical registry integrity validation passes on all additions.
* **Acceptance Criteria:** New concepts adhere strictly to definition, signals, smells, and recommendation schema.
* **Exit Criteria:** Community-driven system-design taxonomy growth.
* **Risks and Limitations:** Maintaining high quality and evidence grounding in third-party contributions.

---

#### P16.4 — Final Guided Solution Phase (v1.0.0 Milestone)
* **Objective:** Implement interactive, human-in-the-loop automated remediation proposals requiring explicit user consent.
* **Status:** `PLANNED`
* **Current Implementation:**
  - Remediation plans currently rendered as markdown cards in `04-remediation.md`.
  - Invariant defined in AGENTS.md §11.6: Interactive remediation is strictly reserved as the final phase after all audit engines are solid.
* **Remaining Topics and Subtasks:**
  - [ ] Implement interactive CLI remediation workflow: `sdat fix <target>`.
  - [ ] Generate targeted code modification diffs for detected misconfigurations (e.g. adding TTL to Redis set call, wrapping HTTP call in Tenacity retry).
  - [ ] Implement mandatory human confirmation prompt before touching user source files.
  - [ ] Support dry-run diff inspection (`--dry-run`).
  - [ ] Tag official `v1.0.0` milestone upon completion.
* **Dependencies:** Phase 15, P16.1.
* **Deliverables:** `sdat fix` CLI command, interactive proposal engine.
* **Testing and Verification:** Automated diff validation against fixture projects with git commit rollback tests.
* **Acceptance Criteria:** Never modifies user code without explicit, interactive human confirmation.
* **Exit Criteria:** SDAT v1.0.0 shipped with interactive remediation capabilities.
* **Risks and Limitations:** Automated code modifications must preserve surrounding code formatting and comments.

---

## Section G — Architectural Cross-References & Appendix

### G.1 Root Document Cross-References
* [`README.md`](file:///D:/SDAT/README.md): Project summary, core philosophy ("AI is Strictly Optional"), quickstart.
* [`PRD.md`](file:///D:/SDAT/PRD.md): Product vision, target personas, universal capabilities, system boundaries.
* [`TRD.md`](file:///D:/SDAT/TRD.md): Normative technical specifications, layered topology (L0.5–L4.0), schemas.
* [`AGENTS.md`](file:///D:/SDAT/AGENTS.md): Swarm agent contract, 44-agent taxonomy, AI Gateway invariants.
* [`SECURITY.md`](file:///D:/SDAT/SECURITY.md): Threat model, trust boundaries (T-1 to T-6), secret exclusion rules.
* [`SETUP.md`](file:///D:/SDAT/SETUP.md): Local developer environment setup, runtime checks, troubleshooting.
* [`TODO.md`](file:///D:/SDAT/TODO.md): Tactical sprint-level task checklist tracking historical progress.
* [`LAUNCH.md`](file:///D:/SDAT/LAUNCH.md): 4-week launch milestone plan and architectural evolution roadmap.
* [`pyproject.toml`](file:///D:/SDAT/pyproject.toml): Packaging metadata, console scripts, test and linter settings.
* [`LICENSE`](file:///D:/SDAT/LICENSE): MIT License declaration.

### G.2 Modular Documentation Map (`docs/`)
* [`docs/DOCUMENTATION_INDEX.md`](file:///D:/SDAT/docs/DOCUMENTATION_INDEX.md): Central documentation navigation index.
* [`docs/contributing-documentation.md`](file:///D:/SDAT/docs/contributing-documentation.md): Documentation contribution standards.
* Architecture Guides:
  - [`docs/architecture/system-overview.md`](file:///D:/SDAT/docs/architecture/system-overview.md): High-level system overview.
  - [`docs/architecture/evidence-model.md`](file:///D:/SDAT/docs/architecture/evidence-model.md): Common Evidence Model specifications.
  - [`docs/architecture/swarm-execution.md`](file:///D:/SDAT/docs/architecture/swarm-execution.md): Swarm orchestrator, worker pools, caching.
  - [`docs/architecture/ai-provider-gateway.md`](file:///D:/SDAT/docs/architecture/ai-provider-gateway.md): AI Gateway provider abstraction.
* Workflow Runbooks:
  - [`docs/workflows/audit-lifecycle.md`](file:///D:/SDAT/docs/workflows/audit-lifecycle.md): 6-stage audit execution walk-through.
  - [`docs/workflows/report-lifecycle.md`](file:///D:/SDAT/docs/workflows/report-lifecycle.md): Report generation and artifact lifecycles.
* Operations Runbooks:
  - [`docs/operations/testing-and-validation.md`](file:///D:/SDAT/docs/operations/testing-and-validation.md): Test suite execution runbook.
  - [`docs/operations/documentation-maintenance.md`](file:///D:/SDAT/docs/operations/documentation-maintenance.md): Non-destructive update protocol.
* Releases & Governance:
  - [`docs/releases/SDAT-DOCUMENTATION-CHANGELOG.md`](file:///D:/SDAT/docs/releases/SDAT-DOCUMENTATION-CHANGELOG.md): Documentation release changelog.
  - [`docs/releases/documentation-release-process.md`](file:///D:/SDAT/docs/releases/documentation-release-process.md): Release process and tagging.
* Architectural Diagrams (`docs/diagrams/`):
  - `system-architecture.mmd`: Subsystem layout diagram.
  - `audit-workflow.mmd`: Pipeline sequence diagram.
  - `swarm-execution.mmd`: Concurrency and conflict resolution diagram.
  - `ai-provider-flow.mmd`: AI Gateway fallback flow diagram.
* Historical Artifacts:
  - [`docs/HACKATHON_STATUS_REPORT.md`](file:///D:/SDAT/docs/HACKATHON_STATUS_REPORT.md): Baseline hackathon milestone audit.
  - [`docs/audit/`](file:///D:/SDAT/docs/audit/): Reference baseline reports (`01-inventory.md`, `02-gaps.md`, `03-misconfigurations.md`, `04-remediation.md`, `telemetry.json`).

### G.3 Acronym & Terminology Glossary
* **AST:** Abstract Syntax Tree — structural representation of source code produced by parsers.
* **BYOK:** Bring Your Own Key — user-configured commercial API keys (OpenAI, Anthropic, Gemini).
* **CEM:** Common Evidence Model — language-agnostic, typed representation of structural code observations (`EvidenceFact`).
* **CI/CD:** Continuous Integration and Continuous Delivery.
* **E2E:** End-to-End testing.
* **HLD / LLD:** High-Level Design / Low-Level Design.
* **OIDC:** OpenID Connect — secretless authentication protocol for PyPI trusted publishing.
* **SAST:** Static Application Security Testing.
* **TTL:** Time-To-Live — cache entry expiration duration.
* **NIRĪKṢĀ:** *तन्त्रविन्यास-निरीक्षा* — Sanskrit internal codename for SDAT ("System Architecture Inspection").
=======
# Implementation Roadmap — System Design Audit Tool (SDAT)

**Status:** 🟡 In Progress — Core Engine, KB Foundation, Scanners & Renderer Active
**Owner:** Subhadip Paul
**Last updated:** 2026-10-01
**Overall Completion:** ~38% (Phase 0 & 1 Complete; Phase 2, 9, 10, 11, 12, 14 In Progress / Partial)

This document defines the ordered sequence of implementation. Follow it strictly. See [AI_INSTRUCTIONS.md](file:///d:/system-design-tool/AI_INSTRUCTIONS.md) RULE 19.

The roadmap reflects the **v0.3.0 architecture** (Classifier + Research Agent + Swarm + 20 Foundation + 24 Domain agents + Multi-language scanners).

---

## Phase 0 — Repository Scaffolding

**Status:** ✅ Complete (100%)
**Completed on:** 2026-09-30

**Definition of Done:**
- [x] Repository structure exists: `concepts/`, `sdat/scanners/`, `classifier/` (mapped in `concepts/`), `research/`, `sdat/swarm/`, `sdat/renderer/`, `.sdat-cache/`, `docs/audit/`
- [x] `config/sdat.config.yaml` checked in with: `scanners`, `classifier`, `research`, `swarm`, `auditor`, `renderer` blocks
- [x] `.gitignore` checked in
- [x] `pyproject.toml` with project metadata, Python >= 3.10, no mandatory external dependencies
- [x] `Makefile` with targets: `audit`, `scan`, `rebuild-kb-index`, `test`, `lint`, `format`, `clean`
- [x] All core docs checked in: `README.md`, `PRD.md`, `TRD.md`, `PHASES.md`, `SETUP.md`, `SECURITY.md`, `AI_INSTRUCTIONS.md`, `AGENTS.md`, `TODO.md`, `LAUNCH.md`
- [x] `git status` is clean

**Exit condition:** `make audit TARGET=...` / CLI runs and outputs reports into `docs/audit/`.

---

## Phase 1 — Knowledge Base Foundation (with `owning_agent`)

**Status:** ✅ Complete (100%)
**Completed on:** 2026-09-30 (Commit `b949975`)

**Definition of Done:**
- [x] `concepts/INDEX.yaml` exists with 61 concepts across 11 categories (foundation, security, data, observability, resilience, deployment, performance, streaming, ml-ai, networking, compliance) — exceeds ≥ 30 concepts / ≥ 4 categories
- [x] Every concept frontmatter includes `owning_agent` field (61/61 valid)
- [x] `make rebuild-kb-index` regenerates `INDEX.yaml` from frontmatter cleanly without errors
- [x] All 44 agent `scope.yaml` files populated in `config/agents/` (F-01..F-09, D-10..D-13, O-14..O-16, R-17..R-20, D-21..D-25, P-26..P-29, S-30..S-34, M-35..M-38, N-39..N-42, C-43..C-44)
- [x] 27 project categories defined in `concepts/project-classifications.yaml` (exceeds ≥ 24)
- [x] At least one concept per category has language-specific signals (defined in markdown and 36 YAML rule files in `config/rules/signals/`)

**Exit condition:** `make rebuild-kb-index` produces valid `INDEX.yaml` (verified: 61 concepts across 11 categories).

---

## Phase 1.5 — Canonical Concept & Domain Knowledge Foundation

**Status:** ✅ Complete (100%)
**Completed on:** 2026-10-02

**Definition of Done:**
- [x] Canonical separation established:
  - Language: "How is software written?" (scanners -> structural `EvidenceFact`s)
  - Domain: "What kind of system is being built?" (`KnowledgePack`s)
  - Capability: "What observable capability exists?"
  - Concept: "What architectural principle should be considered?"
  - Rule: "How should that concept be evaluated?"
  - Evidence: "What concrete repository/runtime observation supports evaluation?"
  - Agent: "Which specialist execution context evaluates the relevant concepts?"
- [x] Canonical Concept Hierarchy established under `concepts/`:
  - `concepts/core/` (universal system-design concepts: architecture, caching, concurrency, idempotency, observability, performance, reliability, resilience, scalability, security)
  - `concepts/domains/` (domain-specific: frontend, database, devops, networking, nlp [spec-only], web3 [spec-only])
  - `concepts/cross-domain/` (messaging, compliance)
  - `concepts/INDEX.yaml` updated and validated with 78 concepts across categories and domains
- [x] Universal concepts live strictly in `concepts/core/`; domain concepts specialize them (no duplicate universal concepts across domains)
- [x] Canonical contracts implemented in `sdat/knowledge/models.py`: `KnowledgePack`, `Concept`, `Rule`, `Capability`, `EvidenceRequirement`, `DimensionScore`, `DomainScore`, `AuditScoringSummary`
- [x] Knowledge Registry & Invariant Engine implemented in `sdat/knowledge/registry.py` with multi-domain composition and negative verification (names/comments are clues, not evidence)
- [x] 4-Tier Scoring Engine implemented in `sdat/knowledge/scoring.py` (Rule results -> Dimension scores -> Domain scores -> Application summary)
- [x] Frontend migrated as first reference domain without regressions
- [x] ML, NLP, and Web3 prepared as specs (`status: spec_only`) without shallow fake rules
- [x] 18 knowledge architecture unit and negative tests in `tests/knowledge/test_knowledge_architecture.py` passing (364 tests total)
- [x] Full test suite and Ruff clean

**Exit condition:** Canonical Knowledge Registry passes schema validation, negative verification, domain composition, and deterministic index rebuild.

---

## Phase 2 — Python Scanner

**Status:** ✅ Complete (100%)
**Completed on:** 2026-10-01

**Definition of Done:**
- [x] `sdat/scanners/python.py` implements comprehensive AST and regex pattern detection conforming to `LanguageScanner` protocol
- [x] ≥ 15 concept signals detected (33 unique concepts and 108 presence signals detected on realistic code)
- [x] Connected `sdat/scanners/python.py` directly to the `PythonScanner` protocol in `sdat/scanners/python_scanner.py` and `registry.py`
- [x] `tests/scanners/test_python_scanner.py` — expanded to 41 passing tests covering all required concept categories, protocol conformance, registry lookups, and edge cases

**Exit condition:** Scanning a 500-line FastAPI project produces ≥ 15 signals (verified: 538 LOC fixture produces 33 concepts and 108 presence signals).


---

## Phase 3 — TypeScript / Node.js Scanner

**Status:** ✅ Complete (100%)
**Completed on:** 2026-10-01

**Definition of Done:**
- [x] `sdat/scanners/typescript.py` implements comprehensive AST and regex pattern detection conforming to `LanguageScanner` protocol
- [x] Handles `.ts`, `.tsx`, `.js`, `.jsx`
- [x] React/Next.js heuristic signals and framework metadata tags
- [x] ≥ 15 concept signals detected (24 unique concepts and 100 presence signals detected on realistic code)
- [x] Connected `sdat/scanners/typescript.py` directly to `TypeScriptScanner` in `sdat/scanners/typescript_scanner.py` and `registry.py` (`enabled: True`)
- [x] `tests/scanners/test_typescript_scanner.py` — 61 passing tests covering all required concept categories, protocol conformance, registry lookups, negative cases, and edge cases

**Exit condition:** Scanning a representative ~500-line Node.js / TypeScript project produces ≥ 15 signals (verified: 550 LOC fixture `tests/fixtures/node_ts_project` produces 24 unique concepts and 100 presence signals).

---

## Phase 2.5 — Common Evidence Model & Evidence Aggregator

**Status:** ✅ Complete (100%)

**Definition of Done:**
- [x] Core Evidence Data Models in `sdat/models.py`:
  - `EvidenceKind` enum (17 typed structural, behavioral, config, and dependency kinds)
  - `EvidenceFact` dataclass (concept-agnostic typed fact with extraction confidence and metadata)
  - `FileEvidence` dataclass (facts per file)
  - `EvidenceBundle` dataclass (pre-correlated facts grouped per concept)
  - `SignalBridge` utility (bi-directional compatibility between legacy `Signal` and `EvidenceFact`)
- [x] Scanner Protocol Evolution in `sdat/scanners/base.py`:
  - `LanguageScanner` declares `extract_evidence(files: list[Path]) -> list[EvidenceFact]`
  - `scan_file_evidence()` returns `list[EvidenceFact]`
  - `scan_project_evidence()` returns `list[FileEvidence]`
  - `extract_signals()`, `scan_file()`, `scan_project()` preserved for backward-compatibility
- [x] Evidence Aggregator in `sdat/evidence/aggregator.py`:
  - Correlates cross-file facts (imports -> instantiations -> calls -> configs)
  - Indexes facts to concepts using KB rules and heuristics
  - Synthesizes explicit absence facts where expected patterns are missing
  - Produces `EvidenceBundle`s ready for agent ingestion
- [x] Scanner Upgrades:
  - `sdat/scanners/python.py` emits native `EvidenceFact`s via `extract_evidence()`
  - `sdat/scanners/typescript.py` emits native `EvidenceFact`s via `extract_evidence()`
  - All existing unit tests (41 Python, 61 TypeScript) continue to pass
- [x] Test Suite:
  - `tests/evidence/test_evidence_models.py` (model validation, immutability, serialization)
  - `tests/evidence/test_signal_bridge.py` (seamless round-trip and conversion)
  - `tests/evidence/test_aggregator.py` (cross-file correlation and bundle creation)
  - `tests/evidence/test_name_independence.py` (structural proof independent of symbol naming)
  - `tests/evidence/test_fixture_validation.py` (FastAPI and Node/TS end-to-end execution)

**Exit condition:** Running scan on test fixtures produces structured `EvidenceBundle`s with zero dependency on keyword/filename heuristics. (Verified on `fastapi_project` and `node_ts_project`).

---

## Phase 4 — Go, Rust, C/C++, PHP, Java/Kotlin, Ruby, Swift, Dart Scanners

**Status:** 🟡 In Progress (~65%)

**Definition of Done:**
- [x] Phase 4A: Go Scanner (`sdat/scanners/go.py`, `go_scanner.py`, fixture, 28 tests passing)
- [x] Phase 4B: Rust Scanner (`sdat/scanners/rust.py`, `rust_scanner.py`, fixture, 25 tests passing)
- [x] Phase 4C: C/C++ Scanner (`sdat/scanners/c_cpp.py`, `c_cpp_scanner.py`, fixture, 26 tests passing)
- [x] Phase 4D: PHP Scanner (`sdat/scanners/php.py`, `php_scanner.py`, fixture, 23 tests passing)
- [x] Phase 4E: Java/Kotlin Scanner (`sdat/scanners/java.py`, `java_scanner.py`, fixture, 23 tests passing)
- [ ] Phase 4F: Ruby Scanner (`sdat/scanners/ruby_scanner.py` — ≥ 10 signals, test fixture, ≥ 10 tests)
- [ ] Phase 4G: Swift Scanner (`sdat/scanners/swift_scanner.py` — iOS/macOS, SwiftUI, Vapor, ≥ 10 tests)
- [ ] Phase 4H: Dart / Flutter Scanner (`sdat/scanners/dart_scanner.py` — widgets, channels, ≥ 10 tests)

*Architecture Note:* Scanners act strictly as **capability extractors** emitting `EvidenceFact`s. They never enforce workload assumptions (e.g. Go is not assumed to be a server; Rust is not assumed to be systems).

**Exit condition:** All 8 language scanners produce valid `EvidenceFact`s on representative fixture projects. (Currently 5 of 8 completed and verified).

---

## Phase 5 — Frontend System-Design Auditing Architecture

**Status:** 🟢 Completed (100% Core Architecture & Agent Evaluation)

**Core Principle:**
"Frontend auditing is system-design auditing, not visual inspection or language syntax checks. Do not ask only whether the UI exists; ask how the UI is rendered, loaded, navigated, updated, fetched, cached, structured, degraded, and measured."

**Definition of Done:**
- [x] **Framework-Agnostic Workload Model**: Audits frontend architecture across HTML/CSS/JS, React, Next.js, Vue, Svelte, Astro, Bootstrap, heavy visual/3D pipelines (Three.js/Canvas), and Web3 frontends.
- [x] **Frontend KnowledgePack (`sdat/frontend/knowledge_pack.py`)**: 15 system-design rule categories:
  - A. Rendering Architecture (SSR, SSG, CSR, Hydration, Streaming, Boundaries)
  - B. Page / Route Architecture (SPA vs MPA, dynamic routes, 404 fallbacks)
  - C. Loading Strategy (Dynamic imports, lazy loading, Suspense, progressive sections)
  - D. Runtime Performance (Memoization, list virtualization, DOM depth)
  - E. DOM / Component Architecture (Component boundaries, hooks count, nesting)
  - F. Responsive Design Architecture (Breakpoints, viewport meta, fluid styling)
  - G. Asset Architecture (Next/Image optimization, native lazy loading, modern formats)
  - H. State Management (Local vs shared vs global state architecture)
  - I. Data Fetching (REST, GraphQL, WebSocket, SSE, request waterfalls)
  - J. Caching & Client Storage (Query caching, stale-while-revalidate, localStorage hygiene)
  - K. Error Handling & Loading UX (Error boundaries, fallbacks, skeletons)
  - L. Accessibility Architecture (Semantic HTML5, ARIA labels, alt tags)
  - M. Frontend Security (XSS prevention, raw HTML sanitization, client secret shielding)
  - N. Network / API Interaction (Request timeouts, AbortController cancellation)
  - O. UX / Perceived Latency (Progressive loading, perceived vs runtime separation)
  - *Plus*: Web3 Frontend intersection (wallet connection UX, transaction states, provider fallbacks).
- [x] **Page & Route Analyzer (`sdat/frontend/page_analyzer.py`)**: Discovers pages, routes, rendering models, complexity metrics, and asset behaviors.
- [x] **Explainable Scoring Engine (`sdat/frontend/scoring.py`)**: Calculates transparent dimension scores (0–100) and application frontend score grounded in rule evaluations; explicitly marks insufficient evidence without guessing.
- [x] **Runtime Performance Layer (`sdat/frontend/runtime.py`)**: Clear separation between static potential hazards and actual runtime metrics; offline runs mark runtime metrics as unmeasured without fabricating data.
- [x] **D-21 Frontend Agent (`sdat/frontend/agent.py`)**: Conforms strictly to `AGENTS.md` Swarm contract.
- [x] **Full Test Coverage (`tests/frontend/`)**: 32 unit tests verifying multi-framework behavior, scoring, page analysis, and runtime separation; full repository regression passes (323 tests total).

---

## Phase 6 — Profiler & Project Classifier

**Status:** 🟡 Partial (~25%)

**Definition of Done:**
- [x] 28 project classifications defined in `concepts/project-classifications.yaml`
- [x] Category to agent mapping defined in `config/swarm_agent_map.yaml`
- [ ] Layered profiling architecture:
  - Strict separation: Language discovery ("how written") vs. Project classification ("what it is doing")
  - Multi-workload classification: support repositories matching multiple simultaneous domains (e.g. `backend-web` + `blockchain-web3`)
  - Web3 detection separated from Chain identification ("unknown chain" supported)
- [ ] `ProjectProfile` synthesis module (languages, frameworks, ecosystems, project_types, capabilities, deployment_model, data_stores, communication_patterns, blockchain context, applicable_rule_packs)
- [ ] `classifier/classify.py` — entry point
- [ ] `manifest_parser.py` — reads all manifest files (package.json, Cargo.toml, Podfile, pubspec.yaml, etc.)
- [ ] `directory_analyzer.py` — walks directory structure
- [ ] `framework_detector.py` — regex/AST for framework markers
- [ ] `heuristics.yaml` — deterministic rule set for all 28 categories
- [ ] `tests/classifier/test_classifier.py` — ≥ 20 passing tests covering each category
- [ ] Classification output schema defined in TRD §2.4 (including `ProjectProfile`)
- [ ] Dynamic agent and rule-pack selection logic in orchestrator reads `ProjectProfile`

**Exit condition:** Classifying a fixture repo for each category produces correct multi-label `ProjectProfile` with ≥ 80% confidence.

---

## Phase 7 — Research Agent (Peer & Chain-Specific Research)

**Status:** 🔵 Planned (0%)

**Definition of Done:**
- [ ] `research/research_agent.py` — entry point
- [ ] `web_search.py` — search with query generation from classification
- [ ] `github_search.py` — GitHub API (public, unauthenticated)
- [ ] `reference_filter.py` — allowlisted domain filtering
- [ ] `peer_analyzer.py` — extracts patterns from peer READMEs
- [ ] `literature_search.py` — arxiv, book catalogs
- [ ] Chain-Specific AI Research sub-module:
  - Conducts deep dive on identified network constraints (e.g. Polygon gas volatility, reorg depth, bridge latency)
  - Strict integrity requirement: research findings provide external context and operational recommendations, NEVER target code proof
- [ ] `custom_kb_builder.py` — synthesizes concept files from literature
- [ ] Self-improvement mode: detects when < 3 peers found and triggers custom KB generation
- [ ] `research/config.yaml` — provider, timeouts, allowed domains
- [ ] `tests/research/test_research_agent.py` — mock web responses, validate report structure
- [ ] Research output schema defined in TRD §3.5

**Exit condition:** Running research on a well-known project type (e.g., Python RAG) finds ≥ 5 similar projects and produces a valid `00-research-report.md`. Offline mode degrades gracefully.

---

## Phase 8 — General Agent (A-99 / F-99: Stub Validator)

**Status:** 🔵 Planned (0%)

**Definition of Done:**
- [ ] `swarm/agents/general_agent/` (or `sdat/auditor/adapters/`) — prompt, scope.yaml, adapter.py
- [ ] Fallback validation for unassigned concepts
- [ ] Full end-to-end test on a fixture repo: full audit produces ≥ 80% concept coverage

---

## Phase 9 — Swarm Agent Implementations (F-01..F-20, D-01..D-24)

**Status:** 🟡 In Progress (~35%)

**Definition of Done:**
- [x] 44 agent `scope.yaml` files generated in `config/agents/`
- [x] `sdat/swarm/merger.py` implements deduplication and confidence-based conflict resolution
- [x] Rule evaluation engine in `sdat/rules/engine.py` and `sdat/rules/architecture.py` maps signals to decisions
- [ ] Domain Knowledge Packs (`KnowledgePack` abstraction): modular domain rules decoupled from generic system design
- [ ] Tier 1 Chain-Neutral Web3 Baseline Audit (Zero AI, deterministic evaluation of 11 universal blockchain client responsibilities)
- [ ] Individual agent prompt templates (`agent.md`) and adapters for all 44 agents
- [ ] Dynamic agent dispatch set built by orchestrator from classification
- [ ] `tests/swarm/test_orchestrator.py` — validates dynamic dispatch from mock classification
- [ ] `tests/swarm/test_merger.py` — merger is deterministic
- [ ] `tests/swarm/test_redirects.py` — validates redirect discovery

**Exit condition:** Running audit on a multi-domain fixture (backend + AI + frontend) produces valid dispatch set of agents, with `00-research-report.md`, `01-swarm-report.md`, and the content reports.

---

## Phase 10 — Renderer with Research + Swarm Reports (Archify Foundation)

**Status:** 🟡 In Progress (~60%)

**Definition of Done:**
- [x] `sdat/renderer/renderer.py` implemented
- [x] Report templates implemented in `sdat/renderer/templates/`:
  - [x] `inventory.md.j2` → `01-inventory.md`
  - [x] `gaps.md.j2` → `02-gaps.md`
  - [x] `misconfigurations.md.j2` → `03-misconfigurations.md`
  - [x] `report.html.j2` (HTML report with Mermaid diagrams and stats)
- [ ] Archify report-generation & visualization foundation:
  - Structured audit findings mapped to Archify presentation IR
  - Deterministic generation of clean, traceable markdown & interactive diagrams
  - Reports remain 100% complete and readable without any AI
- [ ] `renderer/render_research_report.py` + `research_report.md.j2` (`00-research-report.md`)
- [ ] `renderer/render_swarm_report.py` + `swarm_report.md.j2` (`01-swarm-report.md`)
- [x] All reports byte-identical for identical inputs
- [ ] `tests/renderer/` — snapshot tests for all report files

**Exit condition:** Running renderer produces byte-identical Archify-compatible reports across 5 consecutive runs.

---

## Phase 11 — Integration, Packaging, GitHub Release

**Status:** 🟡 Partial (~25%)

**Definition of Done:**
- [x] `pyproject.toml` with console script entry-point `sdat = "sdat.cli:main"`
- [x] `run.sh` runner script
- [x] End-to-end local audit working: `python -m sdat.cli audit .` generates audit docs
- [ ] Multi-language fixture end-to-end integration tests (≥ 5k LOC)
- [ ] `Dockerfile` for Ollama-based local audit
- [ ] GitHub Release v0.1.0
- [ ] `CHANGELOG.md` started
- [ ] Sample reports committed to `docs/audit/`
- [ ] `SECURITY.md` §7 checklist completed

**Exit condition:** A user can clone, install, run `make audit TARGET=../my-project`, and read reports.

---

## Phase 12 — Community Knowledge Base

**Status:** 🟡 Partial (~50%)

**Definition of Done:**
- [x] `concepts/CONTRIBUTING.md` — concept file schema, agent ownership rules, review criteria
- [x] `concepts/FOUNDATION_CONCEPT_PROMPT.md` documentation
- [ ] CI validates concept files against schema on PR
- [ ] Community can submit agents (D-25+)

**Exit condition:** External contributor adds a new concept + agent registration, PR merged, appears in next run.

---

## Phase 13 — Diff-Against-Prior & CI Integration

**Status:** 🔵 Planned (0%)

**Definition of Done:**
- [ ] Historical runs stored in `docs/audit/runs/<timestamp>/`
- [ ] `make audit-diff` produces diff report
- [ ] GitHub Actions workflow runs on PRs
- [ ] CI comments findings on the PR

---

## Phase 14 — Additional Agent Specializations & Domain Expansion

**Status:** 🟡 In Progress (~30%)

**Definition of Done:**
- [x] 44 agents cataloged across 11 categories with scopes in `config/agents/`
- [x] `config/swarm_agent_map.yaml` with extended agent mappings
- [ ] `swarm/agents/MANIFEST.yaml` listing all available agents
- [ ] `config.yaml` can opt-in to extra agents without code changes
- [ ] Community can add agents at `swarm/agents/<custom-agent>/` with standard structure
- [ ] Research Agent recognizes new categories from KB and suggests new agents

**Exit condition:** A user enables a custom agent in config and it participates without touching Python code.

---

# Part II — AI Layer & Enhanced Experience (Phases 15–24)

> **Architectural Law:** The Core Auditing Engine (Phases 0–14) is completely self-contained and deterministic. Part II introduces an **optional AI enhancement layer** accessed through an AI Gateway. SDAT remains 100% operational without any AI configured.

---

## Phase 15 — AI Provider Abstraction & AI Gateway

**Status:** 🔵 Planned (0%)

**Definition of Done:**
- [ ] Core Gateway interface in `sdat/ai/gateway.py`
- [ ] Provider abstraction base classes (`AIProvider`, `AIModelAdapter`)
- [ ] Generic execution interface supporting text generation, structured outputs, streaming, and tool calls
- [ ] Model Capability discovery flags (`text`, `reasoning`, `coding`, `structured_output`, `tool_calling`, `vision`, `long_context`, `streaming`)
- [ ] Abstract configuration block in `sdat.config.yaml` (`ai.enabled`, `ai.provider`, `ai.model`, `ai.runtime`)
- [ ] Core audit code remains 100% free of vendor-specific dependencies

**Exit condition:** Gateway executes dummy prompt across mock local and mock hosted adapters.

---

## Phase 16 — Local / Open-Source Model Support

**Status:** 🔵 Planned (0%)

**Definition of Done:**
- [ ] Local runtime adapters in `sdat/ai/adapters/local/`:
  - `OllamaAdapter` (Ollama REST API)
  - `LlamaCppAdapter` (llama.cpp server)
  - `LocalOpenAICompatibleAdapter` (vLLM, LocalAI, LM Studio)
- [ ] Support and verified configurations for open model families:
  - Qwen Coder, DeepSeek, GPT-OSS, Devstral, Gemma (e.g. Gemma 4), Phi, GLM
- [ ] Clear architectural separation between Model Family (e.g. Gemma) and Runtime (e.g. Ollama)
- [ ] Health check and reachability verification for localhost endpoints

**Exit condition:** SDAT AI Gateway successfully connects to a local Ollama instance and streams completions.

---

## Phase 17 — Hosted & BYOK Provider Integration

**Status:** 🔵 Planned (0%)

**Definition of Done:**
- [ ] Hosted / Free-access provider adapters in `sdat/ai/adapters/hosted/`:
  - `GroqAdapter`
  - `NvidiaAdapter`
- [ ] Bring-Your-Own-Key (BYOK) paid provider adapters in `sdat/ai/adapters/byok/`:
  - `GeminiAdapter` (Google Gemini)
  - `OpenAIAdapter` (OpenAI API)
  - `AnthropicAdapter` (Claude API)
  - `KimiAdapter` (Moonshot Kimi)
  - `CustomEndpointAdapter` (Generic OpenAI-compatible endpoints)
- [ ] Secure credential management: keys loaded strictly via environment variables or secure stores (never committed)
- [ ] Graceful error handling for rate limits, network timeouts, and quota exhaustion

**Exit condition:** Gateway completes requests using environment variable credentials without leaking keys to logs or artifacts.

---

## Phase 18 — First-Run AI Setup Wizard & Model Capability Discovery

**Status:** 🔵 Planned (0%)

**Definition of Done:**
- [ ] Interactive CLI onboarding wizard (`sdat ai setup` or first-run prompt):
  - `[1] Local / Open-Source Models`
  - `[2] Hosted / Free-access AI Providers`
  - `[3] Use My Own API Key / BYOK`
  - `[4] Continue Without AI` (first-class option)
- [ ] Local runtime existence detection & model presence detection
- [ ] Missing runtime/model guidance with actionable installation help (referencing `SETUP.md`)
- [ ] Dynamic capability discovery probing supported features (vision, tools, streaming)
- [ ] Non-blocking fallback: if AI is unavailable or declined, user seamlessly continues in No-AI mode

**Exit condition:** A user with no local runtime installed is cleanly guided to setup or can choose option 4 to run immediately.

---

## Phase 19 — Archify Report Pipeline Integration & AI Report Enhancer

**Status:** 🔵 Planned (0%)

**Definition of Done:**
- [ ] Deep integration with Archify as the report-generation and visualization engine
- [ ] Deterministic baseline: Archify generates complete, traceable markdown reports and diagrams with zero AI
- [ ] Optional `ReportEnhancer` tool in `sdat/ai/tools/report_enhancer.py`:
  - Generates executive summaries of audit findings
  - Adds "Why This Matters" practical impact context to technical issues
  - Provides simplified explanations of complex distributed system patterns
  - Factual findings, file citations, and line numbers remain 100% untouched and traceable
- [ ] `DesignDelta` Generator:
  - Reconciles deterministic baseline audit findings with chain-specific / domain-specific AI research
  - Generates actionable, grounded architecture modification plans
- [ ] Distinct visual styling for AI commentary vs. deterministic evidence

**Exit condition:** Running with AI generates an Archify report with an executive summary; running without AI generates the exact same factual report minus the summary.

---

## Phase 20 — Focused Explanation Tools & Productivity Features

**Status:** 🔵 Planned (0%)

**Definition of Done:**
- [ ] Discrete single-responsibility AI tools in `sdat/ai/tools/`:
  - `FindingExplainer`: deep-dive explanation of a specific finding
  - `ReportSimplifier`: beginner-friendly translation of technical concepts
  - `ArchitectureExplainer`: high-level system walkthrough
  - `RiskSummaryGenerator`: prioritized risk synthesis
  - `RecommendationExplainer`: clear guidance on proposed remediations
- [ ] Practical productivity features:
  - "Explain Simply" action on findings
  - "Summarize Report" action
  - Finding search and category filters
  - Quick navigation links to affected source files
  - Export-friendly summary formats

**Exit condition:** User can run `sdat explain <finding-id>` and receive an isolated, focused plain-language breakdown.

---

## Phase 21 — SDAT Conversational Assistant (Chatbot)

**Status:** 🔵 Planned (0%)

**Definition of Done:**
- [ ] Interactive CLI and terminal chat interface (`sdat chat`)
- [ ] Available strictly when an AI model is configured and reachable
- [ ] Two distinct question-handling paths:
  1. **SDAT-Aware Questions:** Grounded strictly in current audit findings, file paths, and evidence facts; hallucinating nonexistent findings is prevented
  2. **General Conceptual Questions:** Grounded in SDAT Knowledge Base definitions (e.g. "What is idempotency?", "Explain CAP theorem")
- [ ] Tool/function calling integration allowing the assistant to query audit data on demand

**Exit condition:** User asks "Why did caching fail?" and receives an answer citing `app/cache.py` line 8 with zero hallucinations.

---

## Phase 22 — Multimodal Architecture & Visual Inspection

**Status:** 🔵 Planned (0%)

**Definition of Done:**
- [ ] Gated by model `vision` capability; gracefully disabled with explanation if unsupported
- [ ] Feature 1: **Architecture Diagram Understanding**:
  - User supplies an architecture image or diagram
  - Assistant analyzes diagram components and cross-references them with SDAT audit findings
- [ ] Feature 2: **Technical Visual & Screenshot Explanation**:
  - User supplies a screenshot (dashboard, infrastructure chart, error visual)
  - Assistant explains the visual in the context of detected system design smells

**Exit condition:** User uploads a system architecture PNG; assistant explains how it compares to the audited codebase components.

---

## Phase 23 — AI Grounding, Evaluation & Reliability Benchmarks

**Status:** 🔵 Planned (0%)

**Definition of Done:**
- [ ] Ground truth benchmark evaluation suite in `tests/ai/`:
  - Factual consistency tests (AI output must not contradict deterministic findings)
  - Zero-hallucination verification tests
  - Provider swap invariance tests (verifying consistency across Ollama, Groq, Gemini, OpenAI)
- [ ] Timeout, latency, and resource budgeting tests
- [ ] Complete offline graceful degradation test suite

**Exit condition:** Evaluation benchmark achieves ≥95% factual adherence across all supported model families.

---

## Phase 24 — FINAL Solution Phase / Guided Remediation

**Status:** 🔵 Planned (0%) — STRICTLY THE FINAL IMPLEMENTATION PHASE

**Definition of Done:**
- [ ] Interactive step-by-step remediation guide:
  - `Finding` → `Understand Problem` → `Why It Matters` → `Proposed Solution` → `Step 1` → `Validate` → `Step 2` → `Final Verification`
- [ ] Strict human-in-the-loop requirement:
  - Interactive proposal workflow only
  - Zero automatic or silent modifications to user source code
  - Explicit confirmation requested before generating or applying patch suggestions
- [ ] Verification step: re-scans modified file to verify that the smell is resolved

**Exit condition:** A user interactively follows a 3-step proposal to fix a missing circuit breaker, validating each step before completion.

---

## Phase Summary Table

| Phase | Name | Layer | Status | Completion | Hard Dependencies |
|-------|------|-------|--------|------------|-------------------|
| 0 | Repository Scaffolding | Core | ✅ Complete | 100% | — |
| 1 | KB Foundation (61 concepts, 44 agents, 28 categories) | Core | ✅ Complete | 100% | Phase 0 |
| 2 | Python Scanner | Core | ✅ Complete | 100% | Phase 1 |
| 3 | TS/Node Scanner | Core | ✅ Complete | 100% | Phase 1 |
| 2.5 | Common Evidence Model & Aggregator | Core | ✅ Complete | 100% | Phase 2, 3 |
| 4 | Go/Rust/C/C++/PHP/Java/Ruby/Swift/Dart Scanners | Core | 🟡 In Progress (4A-4E Done) | ~65% | Phase 2.5 |
| 5 | Frontend Framework Scanners | Core | 🔵 Planned (Stubs) | ~5% | Phase 1 |
| 6 | Profiler & Project Classifier | Core | 🟡 Partial | ~25% | Phase 2-5 |
| 7 | Research Agent (Peer & Chain Research) | Core | 🔵 Planned | 0% | Phase 6 |
| 8 | General Agent A-99 / F-99 | Core | 🔵 Planned | 0% | Phase 1 |
| 9 | Swarm Agents & Dispatch (44 agents + Web3 Baseline)| Core | 🟡 In Progress | ~35% | Phase 6, 8 |
| 10 | Renderer & Archify Foundation | Core | 🟡 In Progress | ~60% | Phase 1, 6, 9 |
| 11 | Integration & Release | Core | 🟡 Partial | ~25% | Phase 6-10 |
| 12 | Community Knowledge Base | Core | 🟡 Partial | ~50% | Phase 11 |
| 13 | Diff & CI Integration | Core | 🔵 Planned | 0% | Phase 10 |
| 14 | Agent & Domain Expansion | Core | 🟡 In Progress | ~30% | Phase 9, 12 |
| 15 | AI Provider Abstraction & AI Gateway | AI Layer | 🔵 Planned | 0% | Phase 0, 10 |
| 16 | Local / Open-Source Model Support | AI Layer | 🔵 Planned | 0% | Phase 15 |
| 17 | Hosted & BYOK Provider Integration | AI Layer | 🔵 Planned | 0% | Phase 15 |
| 18 | AI Setup Wizard & Model Discovery | AI Layer | 🔵 Planned | 0% | Phase 16, 17 |
| 19 | Archify Report Pipeline, AI Enhancer & DesignDelta | AI Layer | 🔵 Planned | 0% | Phase 10, 15 |
| 20 | Focused Explanation Tools & UX | AI Layer | 🔵 Planned | 0% | Phase 19 |
| 21 | SDAT Chatbot (Grounded Assistant) | AI Layer | 🔵 Planned | 0% | Phase 18, 20 |
| 22 | Multimodal Features (Diagrams & Visuals)| AI Layer | 🔵 Planned | 0% | Phase 18, 21 |
| 23 | AI Grounding, Evaluation & Benchmarks | AI Layer | 🔵 Planned | 0% | Phase 21, 22 |
| 24 | FINAL Solution Phase (Guided Remediation)| AI Layer | 🔵 Planned | 0% | Phase 15–23 |

**Core SDAT Engine Completion:** **~52%**  
**AI Layer Completion:** **0% (Planning & Architecture Phase Complete)**
>>>>>>> origin/main
