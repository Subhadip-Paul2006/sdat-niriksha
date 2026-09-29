# Implementation Roadmap — System Design Audit Tool (SDAT)

**Status:** 🔵 Planned — zero code on disk
**Owner:** Subhadip Paul
**Last updated:** 2026-09-30

This document defines the ordered sequence of implementation. Follow it strictly. See AI_INSTRUCTIONS.md RULE 19.

The roadmap reflects the **v0.3.0 architecture** (Classifier + Research Agent + Swarm + 20 specialized agents + 14 language scanners).

---

## Phase 0 — Repository Scaffolding

**Definition of Done:**
- [ ] Repository structure exists: `concepts/`, `scanners/`, `classifier/`, `research/`, `swarm/`, `renderer/`, `.sdat-cache/`, `docs/audit/`
- [ ] `config.yaml` checked in with: `scanners`, `classifier`, `research`, `swarm`, `auditor`, `renderer` blocks
- [ ] `.gitignore` checked in
- [ ] `pyproject.toml` with project metadata, Python >= 3.10, no mandatory external dependencies
- [ ] `Makefile` with targets: `audit`, `scan`, `rebuild-kb-index`, `classify`, `research`, `test-scanners`, `test-agents`, `test-renderer`, `lint`, `format`
- [ ] All 7 docs checked in: `README.md`, `PRD.md`, `TRD.md`, `PHASES.md`, `SETUP.md`, `SECURITY.md`, `AI_INSTRUCTIONS.md`
- [ ] `git status` is clean

**Exit condition:** `make audit TARGET=/tmp/test-repo` runs without error.

---

## Phase 1 — Knowledge Base Foundation (with `owning_agent`)

**Definition of Done:**
- [ ] `concepts/INDEX.yaml` exists with ≥ 30 concepts across ≥ 4 categories
- [ ] Every concept frontmatter includes `owning_agent` field
- [ ] `make rebuild-kb-index` regenerates `INDEX.yaml` from frontmatter without errors
- [ ] All agent `scope.yaml` files are populated
- [ ] 24 project categories defined in `concepts/project-classifications.yaml`
- [ ] At least one concept per category has language-specific signals

**Exit condition:** `make rebuild-kb-index` produces valid `INDEX.yaml`.

---

## Phase 2 — Python Scanner

**Definition of Done:**
- [ ] `scanners/python_scanner.py` implements `LanguageScanner` protocol
- [ ] ≥ 15 concept signals detected
- [ ] `tests/scanners/test_python_scanner.py` — ≥ 15 passing tests

**Exit condition:** Scanning a 500-line FastAPI project produces ≥ 15 signals.

---

## Phase 3 — TypeScript / Node.js Scanner

**Definition of Done:**
- [ ] `scanners/typescript_scanner.py` implements the protocol
- [ ] Handles `.ts`, `.tsx`, `.js`, `.jsx`
- [ ] React/Next.js heuristic signals
- [ ] ≥ 15 concept signals detected
- [ ] ≥ 15 passing tests

---

## Phase 4 — Go, Rust, C/C++, PHP, Java/Kotlin, Ruby, Swift, Dart Scanners

**Definition of Done:**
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

**Definition of Done:**
- [ ] `react_scanner.py`, `vue_scanner.py`, `svelte_scanner.py`, `angular_scanner.py`
- [ ] `tests/scanners/test_frontend_scanners.py` — ≥ 10 passing tests

---

## Phase 6 — Classifier

**Definition of Done:**
- [ ] `classifier/classify.py` — entry point
- [ ] `manifest_parser.py` — reads all manifest files (package.json, Cargo.toml, Podfile, pubspec.yaml, etc.)
- [ ] `directory_analyzer.py` — walks directory structure
- [ ] `framework_detector.py` — regex/AST for framework markers
- [ ] `heuristics.yaml` — deterministic rule set for all 24 categories
- [ ] `classifier/agent_map.yaml` — category → agent mapping
- [ ] `tests/classifier/test_classifier.py` — ≥ 20 passing tests covering each category
- [ ] Classification output schema defined in TRD §2.4
- [ ] Dynamic agent selection logic in orchestrator reads classification output

**Exit condition:** Classifying a fixture repo for each of the 24 categories produces correct primary/secondary labels with ≥ 80% confidence.

---

## Phase 7 — Research Agent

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

## Phase 8 — General Agent (A-99: Stub Validator)

**Definition of Done:**
- [ ] `swarm/agents/general_agent/` — prompt, scope.yaml, adapter.py
- [ ] Full end-to-end test on a fixture repo: full audit produces ≥ 80% concept coverage

---

## Phase 9 — Swarm Agent Implementations (A-01 through A-20)

**Definition of Done:**
- [ ] Each of the 20 agents has: `prompt.md`, `scope.yaml`, `adapter.py`
- [ ] Each prompt is specialized for its domain
- [ ] `swarm/orchestrator.py` reads `classification.json` to build dispatch set
- [ ] Merger implements: deduplication, confidence-based conflict resolution, redirect handling
- [ ] `tests/swarm/test_orchestrator.py` — validates dynamic dispatch from mock classification
- [ ] `tests/swarm/test_merger.py` — merger is deterministic
- [ ] `tests/swarm/test_redirects.py` — validates redirect discovery

**Exit condition:** Running audit on a multi-domain fixture (backend + AI + frontend) produces valid dispatch set of 5-7 agents, with `00-research-report.md`, `01-swarm-report.md`, and the three content reports.

---

## Phase 10 — Renderer with Research + Swarm Reports

**Definition of Done:**
- [ ] `renderer/render_research_report.py` + `research_report.md.j2`
- [ ] `renderer/render_swarm_report.py` + `swarm_report.md.j2`
- [ ] `renderer/render_inventory.py`, `render_gaps.py`, `render_misconfigurations.py`
- [ ] Swarm report includes: dispatched agents, skipped agents with reasons, redirects, coverage map
- [ ] Research report includes: classification, peer projects, patterns, self-improvement notes
- [ ] All reports byte-identical for identical inputs
- [ ] `tests/renderer/` — snapshot tests for all 5 report files

**Exit condition:** Running renderer produces byte-identical reports across 5 consecutive runs.

---

## Phase 11 — Integration, Packaging, GitHub Release

**Definition of Done:**
- [ ] End-to-end test: full swarm audit on a realistic fixture repo (≥ 5k LOC, multi-language)
- [ ] `pyproject.toml` with entry-points
- [ ] `Dockerfile` for Ollama-based local audit
- [ ] GitHub Release v0.1.0
- [ ] `CHANGELOG.md` started
- [ ] Sample reports committed
- [ ] `SECURITY.md` §7 checklist completed

**Exit condition:** A user can clone, install, run `make audit TARGET=../my-project`, and read 5 reports.

---

## Phase 12 — Community Knowledge Base

**Definition of Done:**
- [ ] `concepts/CONTRIBUTING.md` — concept file schema, agent ownership rules, review criteria
- [ ] CI validates concept files against schema on PR
- [ ] Community can submit agents (A-21+)

**Exit condition:** External contributor adds a new concept + agent registration, PR merged, appears in next run.

---

## Phase 13 — Diff-Against-Prior & CI Integration

**Definition of Done:**
- [ ] Historical runs stored in `docs/audit/runs/<timestamp>/`
- [ ] `make audit-diff` produces diff report
- [ ] GitHub Actions workflow runs on PRs
- [ ] CI comments findings on the PR

---

## Phase 14 — Additional Agent Specializations & Domain Expansion

**Definition of Done:**
- [ ] `swarm/agents/MANIFEST.yaml` listing all 20+ available agents
- [ ] `config.yaml` can opt-in to extra agents without code changes
- [ ] Community can add agents at `swarm/agents/<custom-agent>/` with standard structure
- [ ] Research Agent recognizes new categories from KB and suggests new agents

**Exit condition:** A user enables A-21 (custom) in config and it participates without touching Python code.

---

## Phase Summary Table

| Phase | Name | Status | Hard Dependencies |
|-------|------|--------|-------------------|
| 0 | Repository Scaffolding | 🔵 Planned | — |
| 1 | KB Foundation (24 categories, owning_agent) | 🔵 Planned | Phase 0 |
| 2 | Python Scanner | 🔵 Planned | Phase 1 |
| 3 | TS/Node Scanner | 🔵 Planned | Phase 1 |
| 4 | Go/Rust/C/C++/PHP/Java/Ruby/Swift/Dart Scanners | 🔵 Planned | Phase 1 |
| 5 | Frontend Framework Scanners | 🔵 Planned | Phase 1 |
| 6 | Classifier | 🔵 Planned | Phase 2-5 |
| 7 | Research Agent | 🔵 Planned | Phase 6 |
| 8 | General Agent A-99 | 🔵 Planned | Phase 1 |
| 9 | Swarm Agents A-01 through A-20 | 🔵 Planned | Phase 6, 8 |
| 10 | Renderer (5 reports) | 🔵 Planned | Phase 1, 6, 9 |
| 11 | Integration & Release | 🔵 Planned | Phase 6-10 |
| 12 | Community Knowledge Base | 🟡 Partial | Phase 11 |
| 13 | Diff & CI Integration | 🔵 Planned | Phase 10 |
| 14 | Agent & Domain Expansion | 🔵 Planned | Phase 9, 12 |