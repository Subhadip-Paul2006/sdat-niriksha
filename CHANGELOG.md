# Changelog

All notable changes to **SDAT (System Design Audit Tool / NIRĪKṢĀ)** are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [1.2] - 2026-12-06

### AST Project Intelligence Engine & Release Preparation
- **AST Project Intelligence Engine (`sdat.intelligence`):**
  - Added canonical symbol, edge, and graph models (`sdat.intelligence.models`) and multi-language AST extractors for Python, TypeScript/JavaScript, and Go.
  - Added cross-language module and call resolution (`go_mod`, `module_resolver`, `call_resolver`), module dependency and call graphs, unified `ProjectKnowledgeGraph` index, semantic config/markdown correlation, and graph-backed context retrieval.
  - Integrated `ProjectKnowledgeGraph` call-chain tracing into `EvidenceAggregator` and Go module resolution into `sdat.orchestrator`.
- **Agent Inventory & Documentation Reconciliation:**
  - Reconciled `.sdat/agents/README.md`, `.sdat/agents/canonical-agent-inventory.md`, and `.sdat/report.md` with current runtime agent counts and intelligence capabilities.
- **Version `1.2` Packaging & Installation Documentation:**
  - Synchronized package version `1.2` across `pyproject.toml`, `sdat/__init__.py`, CLI version surfaces, documentation, and version tests.
  - Clarified first-time installation, exact version (`sdat-niriksha==1.2`), and explicit `--upgrade` commands.

## [1.0.1] - 2026-11-08

### Phase C — Performance & Concurrency Hardening
- **Safe Filesystem Traversal Optimization (`sdat.fs`):**
  - Centralized safe filesystem traversal (`safe_walk`, `safe_find_files`) with default directory pruning (`node_modules`, `.next`, `.git`, `.venv`, `venv`, `__pycache__`, `.pytest_cache`, `build`, `dist`, `vendor`).
  - Refactored `GeneralSystemDesignKnowledgePack` and scanner discovery to single-pass pruned traversal, preventing hangs on massive dependency trees with 20,000+ files while preserving legitimate nested source files.
- **Truthful Agent Timeout Accounting & Concurrency Isolation (`sdat.swarm.orchestrator`):**
  - Corrected execution timeout accounting in `SwarmOrchestrator` so queue wait time in worker pool is never deducted from an agent's execution budget.
  - Implemented `_DaemonThreadPoolExecutor` and worker thread queue cleanup so timed-out tasks or stuck worker threads cannot block process termination or hang the swarm runner.
  - Telemetry accurately reflects pending queue depth and isolates failed or timed-out agents with `DecisionStatus.UNKNOWN` without crashing the swarm.

### Phase D — Reporting, Version Integrity & Truthful AI Execution Modes
- **Single Authoritative Version Source (`1.0.1`):**
  - Synchronized package release version `1.0.1` across `pyproject.toml`, `sdat/__init__.py`, `sdat/ai/__init__.py`, `sdat/renderer/renderer.py`, CLI version commands, NIRĪKṢĀ brand banners, and report templates.
  - Removed stale `0.1.0` hardcoded version strings from report renderer, templates, and AI metadata.
- **Truthful AI Execution Mode Reporting:**
  - Implemented `execution_mode` on `AIEnrichmentResult` and updated orchestrator, reports, and CLI to accurately distinguish:
    1. `Deterministic Mode (AI Disabled)` when `--no-ai` is supplied.
    2. `Deterministic Fallback` when AI is enabled but credentials or providers are unavailable.
    3. `Offline Cached` when pre-computed cached analysis artifacts are utilized.
    4. `Live Inference` when verified live provider API inference successfully completes.
  - Eliminated false claims of live AI inference when running in offline or deterministic mode.
- **Centralized Terminal Presentation Layer (`sdat.ui.console`):**
  - Unified Rich console initialization across virtual environments and installed wheels.
  - Responsive banner and border width adaptation based on console width with cell-aware Unicode measurement for Sanskrit titles.

## [1.0.0] - 2026-11-05

### Production Hardening & PyPI V1.0.0 Release
Official V1.0.0 release of SDAT / NIRĪKṢĀ (`sdat-niriksha` on PyPI).

### Added
- **Intelligent Project Workload Classifier (`sdat.classifier` / SDAT-DEF-05):**
  - Multi-source heuristic classifier analyzing package manifests (`package.json`, `pyproject.toml`, `requirements.txt`, `Cargo.toml`, `go.mod`), structural sentinels, AST frameworks, and entry points.
  - Rejection of language=purpose assumptions (Python codebases are not assumed to be backend services; CLI, gaming, and data engineering projects are accurately categorized).
  - Explicit user overrides (`--project-type`) take strict precedence over automatic heuristics while preserving extracted language and framework evidence facts.
  - Safe, explainable fallback to `unknown` for ambiguous projects without defaulting to backend.
  - Full integration of `concepts/project-classifications.yaml` with cached loader (`sdat.classifier.loader`) for dynamic agent applicability routing.
- **Agent Configuration Integrity & Lifecycle Management (`sdat.swarm.registry` / SDAT-DEF-04):**
  - Complete reconciliation of all 20 Foundation agents (`F-01` through `F-20`) and domain agents (`D-01`, `D-10`..`D-13`, `D-21`..`D-25`, `D-41`, `M-35`, `M-36`) from filesystem definitions, agent map, and built-in factories with zero silent omissions.
  - Explicit 7-stage lifecycle tracking: `CONFIGURED`, `AVAILABLE`, `PENDING_IMPLEMENTATION`, `UNSUPPORTED`, `DISPATCHED`, `EXECUTED`, and `FAILED`.
  - Execution outcome finalization (`finalize_execution`) guaranteeing that failed worker agents are marked `FAILED` and never falsely reported as `EXECUTED`.
  - Duplicate registration prevention across descriptor discovery and factory mappings.
- **Production Package Distribution (`sdat-niriksha`):**
  - First production-stable release on PyPI with dual CLI commands (`sdat` and `niriksha`).
  - Bundled package resources (`sdat/resources/`) ensuring full offline functionality outside source repository checkouts.
  - PEP 561 `py.typed` marker enabling downstream static typing support.
- **Strict Multi-Tier CI Pipeline:**
  - Full test matrix across Python 3.10, 3.11, 3.12, and 3.13.
  - Dedicated code quality gate enforcing Ruff linting and Mypy static type checking.
  - Automated documentation and Mermaid diagram validation.
  - Decoupled package build job generating verified wheel (.whl) and source distribution (.tar.gz) artifacts.
  - Clean virtual environment installation and CLI execution verification against test fixtures.
  - Release gate preventing release publish if any mandatory verification job fails.
- **Telemetry Evidence Separation Regression Coverage:**
  - Direct assertions proving tail latency (`performance.latency-budget`, `foundation.latency-bandwidth`) and connection pool exhaustion strictly require runtime telemetry.
  - Positive regression verifying `DecisionStatus.IMPLEMENTED` when runtime telemetry facts are provided.
  - Negative regression proving missing or unsupported rules never silently emit false PASS results.

### Fixed
- **Type Safety & Mypy Diagnostics:** Resolved 18 type annotations and assignment mismatches across 11 modules (`sdat.ai.gateway`, `sdat.ai.research`, `sdat.ai.enrichment`, `sdat.ai.adapters.openrouter`, `sdat.knowledge.registry`, `sdat.backend.knowledge_pack`, `sdat.frontend.agent`, `sdat.swarm.orchestrator`, `sdat.scanners.registry`, `sdat.kb`).
- **Unified Priority Enum:** Harmonized `Priority` between `sdat.concepts` and `sdat.models`, removing duplicate enum definitions.
- **Documentation Link Resolution:** Fixed 113 broken relative links in `docs/architecture.md` and `docs/audit/concept-coverage-audit.md`.
- **Cross-Platform Path Validation:** Updated link verification to prevent `ValueError` on Python 3.12+ relative paths.
- **Git Merge Hygiene:** Removed all residual merge conflict markers across tracked files and added automated regression check `tests/test_find_conflicts.py`.

---

## [0.1.0] - 2026-10-18

### Initial Public Package Release Preparation
First public packaging release milestone for SDAT / NIRĪKṢĀ (`sdat-niriksha` candidate distribution).

### Added
- **Multi-Language AST & Signal Scanners:**
  - 7 core languages supported: Python (AST-backed), TypeScript / JavaScript, Go, Rust, Java / Kotlin, C / C++, and PHP.
  - Common Evidence Model (CEM): Strongly typed `EvidenceFact`, `FileEvidence`, and `EvidenceBundle` contracts.
  - Secret file filtering rejecting `.env*`, `*.key`, `*.pem`, and SSH keys.
- **System Design Knowledge Architecture:**
  - Canonical taxonomy of 124 deduplicated system-design concepts across 15 categories (Caching, Resilience, Observability, Concurrency, Scalability, Security, DevOps, etc.).
  - 47 signal rule packs in `config/rules/signals/` evaluating presence, absence, and architectural smells.
  - Dedicated domain KnowledgePacks for Backend (`sdat/backend/`), Frontend (`sdat/frontend/`), ML (`sdat/ml/`), NLP (`sdat/nlp/`), and General Systems (`sdat/knowledge/general_system_pack.py`).
- **Resilient Multi-Agent Swarm Orchestrator:**
  - `SwarmOrchestrator` featuring bounded worker concurrency (`ThreadPoolExecutor`), per-agent timeouts (default 30s), exponential retry backoff with jitter, and failure isolation.
  - Explicit `AgentRegistry` tracking 47 configured agents across Foundation, Database, DevOps, Frontend, ML, and Web3 domains with zero silent skips.
  - Deterministic conflict resolution and decision merger (`sdat/swarm/merger.py`).
- **Evidence Source Separation (Zero False-PASS):**
  - Distinction between `STATIC_CODE`, `CONFIGURATION`, `DECLARED_ARCHITECTURE`, and `RUNTIME_TELEMETRY`.
  - Concepts requiring live operational confirmation (connection pool exhaustion, P99 latency SLA, hot-partition balance, backpressure shedding) strictly yield `DecisionStatus.REQUIRES_EXTERNAL_EVIDENCE` in the absence of telemetry.
- **Reporting Engine:**
  - 4 deterministic Archify markdown reports: `01-inventory.md`, `02-gaps.md`, `03-misconfigurations.md`, and `04-remediation.md`.
  - Standalone HTML report generation and structured telemetry emission (`telemetry.json`).
- **AI Enhancement Gateway (Optional Layer):**
  - Provider-agnostic gateway supporting Anthropic, Google GenAI, OpenRouter, Ollama, and OpenAI-compatible endpoints with token budgeting and fail-open offline operation.
- **CLI & Console Entry Points:**
  - Rich interactive terminal UI with 6-stage operational progress bars (`sdat` and `niriksha` console commands).
  - Non-interactive / headless CI audit mode (`sdat audit <target>`).
- **Packaging & CI/CD Infrastructure:**
  - Self-contained package bundling (`sdat/resources/`) including fallback signal rules, configs, and Jinja2 templates.
  - GitHub Actions CI workflow testing Python 3.10–3.13 on Ubuntu.
  - GitHub Actions PyPI release workflow using Trusted Publishing (OIDC).
  - GitHub issue forms (`bug_report.yml`, `feature_request.yml`) and pull request template.

---

## [0.1.0-dev] - 2026-10-15

### Architectural Hardening & Bug Fixes
- Fixed Concept ID Mismatches: established bidirectional alias resolution between legacy `foundation.*` IDs and canonical concept IDs in `sdat/concepts/__init__.py`.
- Fixed Skipped-Agent Problem: added explicit runtime registry and production evaluation logic for Database (D-10 to D-13), DevOps (D-22 to D-25), and Web3 (D-41) agents.
- Fixed Phantom Registered Concepts: enhanced `KnowledgeRegistry.validate_integrity()` to flag un-evaluated active concepts and truthfully declared specification-only statuses (`SPEC_ONLY`).
- Fixed Static vs Runtime Evidence Separation: prevented false `IMPLEMENTED` passes for connection pooling and distributed hashing without live telemetry.
- Achieved 563 passing unit and integration tests across all subsystems.
