# Changelog

All notable changes to **SDAT (System Design Audit Tool / NIRĪKṢĀ)** are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [1.0.0] - 2026-11-05

### Production Hardening & PyPI V1.0.0 Release
Official V1.0.0 release of SDAT / NIRĪKṢĀ (`sdat-niriksha` on PyPI).

### Added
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
