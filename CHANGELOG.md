# Changelog

All notable changes to **SDAT (System Design Audit Tool / NIRĪKṢĀ)** are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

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
