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

## Phase 2 — Python Scanner

**Status:** 🟡 In Progress (~70%)

**Definition of Done:**
- [x] `sdat/scanners/python.py` implements comprehensive AST and regex pattern detection (608 lines covering 11+ categories)
- [x] ≥ 15 concept signals detected (30+ signals implemented: config, logging, caching, error-handling, circuit-breaker, retries, dead-letter, timeouts, metrics, tracing, orm, migrations, indexing, backup, ci-cd, containers, iaac, healthchecks, orchestration, async, connection-pool, cdn, pagination, websockets, message-broker, https, headers, sanitization, secrets-management, cors, dependency-scan)
- [ ] Connect `sdat/scanners/python.py` directly to the `PythonScanner` protocol in `sdat/scanners/python_scanner.py` and `registry.py`
- [ ] `tests/scanners/test_python_scanner.py` — expand from 5 stub tests to ≥ 15 passing tests on real code snippets

**Exit condition:** Scanning a 500-line FastAPI project produces ≥ 15 signals.

---

## Phase 3 — TypeScript / Node.js Scanner

**Status:** 🔵 Planned / Stub only (~10%)

**Definition of Done:**
- [x] `sdat/scanners/typescript_scanner.py` stub created
- [ ] Implements the `LanguageScanner` protocol with real AST/regex detection
- [ ] Handles `.ts`, `.tsx`, `.js`, `.jsx`
- [ ] React/Next.js heuristic signals
- [ ] ≥ 15 concept signals detected
- [ ] ≥ 15 passing tests

---

## Phase 4 — Go, Rust, C/C++, PHP, Java/Kotlin, Ruby, Swift, Dart Scanners

**Status:** 🔵 Planned / Stubs only (~5%)

**Definition of Done:**
- [x] Stubs created: `go_scanner.py`, `java_scanner.py`, `php_scanner.py`, `ruby_scanner.py`
- [ ] Complete signal extractors:
  - [ ] `go_scanner.py` — ≥ 10 signals
  - [ ] `rust_scanner.py` — ≥ 10 signals (Tokio, Actix, Axum, Warp, embedded)
  - [ ] `c_cpp_scanner.py` — ≥ 10 signals (POSIX, kernel modules, embedded, firmware)
  - [ ] `php_scanner.py` — ≥ 10 signals
  - [ ] `java_scanner.py` — ≥ 10 signals
  - [ ] `ruby_scanner.py` — ≥ 10 signals
  - [ ] `swift_scanner.py` — ≥ 10 signals (iOS, macOS, SwiftUI, Vapor)
  - [ ] `dart_scanner.py` — ≥ 10 signals (Flutter widgets, platform channels, FFI)
- [ ] Each has ≥ 10 passing tests

**Exit condition:** Each scanner produces valid output on a 200-line representative sample.

---

## Phase 5 — Frontend Framework Scanners

**Status:** 🔵 Planned / Stubs only (~5%)

**Definition of Done:**
- [x] Stubs created: `react_scanner.py`, `vue_scanner.py`, `svelte_scanner.py`, `angular_scanner.py`
- [ ] Full component & architecture pattern detection implemented
- [ ] `tests/scanners/test_frontend_scanners.py` — ≥ 10 passing tests

---

## Phase 6 — Classifier

**Status:** 🟡 Partial (~25%)

**Definition of Done:**
- [x] 27 project classifications defined in `concepts/project-classifications.yaml`
- [x] Category to agent mapping defined in `config/swarm_agent_map.yaml`
- [ ] `classifier/classify.py` — entry point
- [ ] `manifest_parser.py` — reads all manifest files (package.json, Cargo.toml, Podfile, pubspec.yaml, etc.)
- [ ] `directory_analyzer.py` — walks directory structure
- [ ] `framework_detector.py` — regex/AST for framework markers
- [ ] `heuristics.yaml` — deterministic rule set for all 27 categories
- [ ] `tests/classifier/test_classifier.py` — ≥ 20 passing tests covering each category
- [ ] Classification output schema defined in TRD §2.4
- [ ] Dynamic agent selection logic in orchestrator reads classification output

**Exit condition:** Classifying a fixture repo for each of the categories produces correct primary/secondary labels with ≥ 80% confidence.

---

## Phase 7 — Research Agent

**Status:** 🔵 Planned (0%)

**Definition of Done:**
- [ ] `research/research_agent.py` — entry point
- [ ] `web_search.py` — search with query generation from classification
- [ ] `github_search.py` — GitHub API (public, unauthenticated)
- [ ] `reference_filter.py` — allowlisted domain filtering
- [ ] `peer_analyzer.py` — extracts patterns from peer READMEs
- [ ] `literature_search.py` — arxiv, book catalogs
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
- [ ] Individual agent prompt templates (`agent.md`) and adapters for all 44 agents
- [ ] Dynamic agent dispatch set built by orchestrator from classification
- [ ] `tests/swarm/test_orchestrator.py` — validates dynamic dispatch from mock classification
- [ ] `tests/swarm/test_merger.py` — merger is deterministic
- [ ] `tests/swarm/test_redirects.py` — validates redirect discovery

**Exit condition:** Running audit on a multi-domain fixture (backend + AI + frontend) produces valid dispatch set of agents, with `00-research-report.md`, `01-swarm-report.md`, and the content reports.

---

## Phase 10 — Renderer with Research + Swarm Reports

**Status:** 🟡 In Progress (~60%)

**Definition of Done:**
- [x] `sdat/renderer/renderer.py` implemented
- [x] Report templates implemented in `sdat/renderer/templates/`:
  - [x] `inventory.md.j2` → `01-inventory.md`
  - [x] `gaps.md.j2` → `02-gaps.md`
  - [x] `misconfigurations.md.j2` → `03-misconfigurations.md`
  - [x] `report.html.j2` (HTML report with Mermaid diagrams and stats)
- [ ] `renderer/render_research_report.py` + `research_report.md.j2` (`00-research-report.md`)
- [ ] `renderer/render_swarm_report.py` + `swarm_report.md.j2` (`01-swarm-report.md`)
- [x] All reports byte-identical for identical inputs
- [ ] `tests/renderer/` — snapshot tests for all report files

**Exit condition:** Running renderer produces byte-identical reports across 5 consecutive runs.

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

## Phase Summary Table

| Phase | Name | Status | Completion | Hard Dependencies |
|-------|------|--------|------------|-------------------|
| 0 | Repository Scaffolding | ✅ Complete | 100% | — |
| 1 | KB Foundation (61 concepts, 44 agents, 27 categories) | ✅ Complete | 100% | Phase 0 |
| 2 | Python Scanner | 🟡 In Progress | ~70% | Phase 1 |
| 3 | TS/Node Scanner | 🔵 Planned (Stub) | ~10% | Phase 1 |
| 4 | Go/Rust/C/C++/PHP/Java/Ruby/Swift/Dart Scanners | 🔵 Planned (Stubs) | ~5% | Phase 1 |
| 5 | Frontend Framework Scanners | 🔵 Planned (Stubs) | ~5% | Phase 1 |
| 6 | Classifier | 🟡 Partial | ~25% | Phase 2-5 |
| 7 | Research Agent | 🔵 Planned | 0% | Phase 6 |
| 8 | General Agent A-99 / F-99 | 🔵 Planned | 0% | Phase 1 |
| 9 | Swarm Agents & Dispatch (44 agents) | 🟡 In Progress | ~35% | Phase 6, 8 |
| 10 | Renderer (3 of 5 reports + HTML) | 🟡 In Progress | ~60% | Phase 1, 6, 9 |
| 11 | Integration & Release | 🟡 Partial | ~25% | Phase 6-10 |
| 12 | Community Knowledge Base | 🟡 Partial | ~50% | Phase 11 |
| 13 | Diff & CI Integration | 🔵 Planned | 0% | Phase 10 |
| 14 | Agent & Domain Expansion | 🟡 In Progress | ~30% | Phase 9, 12 |

**Overall SDAT Completion:** **~38%**