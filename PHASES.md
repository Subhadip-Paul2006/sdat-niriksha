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