# Implementation Roadmap — System Design Audit Tool (SDAT)

**Status:** 🔵 Planned — zero code on disk
**Owner:** Subhadip Paul
**Last updated:** 2026-09-30

This document defines the ordered sequence of implementation. Follow it strictly. See AI_INSTRUCTIONS.md RULE 19.

The roadmap reflects the **swarm architecture** (TRD §2.3). Phases 0-6 build the foundation (KB, scanners, CLI). Phase 7 builds a single general-purpose agent for early validation. Phases 8-10 introduce the swarm (specialized agents, merger, renderer with swarm report). Phases 11-12 add community and CI.

---

## Phase 0 — Repository Scaffolding

**Definition of Done:**
- [ ] Repository structure exists: `concepts/`, `scanners/`, `swarm/`, `auditor/`, `renderer/`, `.sdat-cache/`, `docs/audit/`
- [ ] `config.yaml` checked in with sensible defaults (includes `swarm:` block)
- [ ] `.gitignore` checked in (excludes `.sdat-cache/`, `.env`, `__pycache__`, `*.pyc`, `node_modules/`, `dist/`, `build/`)
- [ ] `pyproject.toml` with project metadata, Python >= 3.10, no mandatory external dependencies
- [ ] `Makefile` with targets: `audit`, `scan`, `rebuild-kb-index`, `test-scanners`, `test-agents`, `test-renderer`, `lint`, `format`
- [ ] All 7 docs checked in: `README.md`, `PRD.md`, `TRD.md`, `PHASES.md`, `SETUP.md`, `SECURITY.md`, `AI_INSTRUCTIONS.md`
- [ ] `git status` is clean; no secrets, no placeholder stubs

**Exit condition:** `make audit TARGET=/tmp/test-repo` runs without error even if it produces only zeroes (no concepts, no signals, no decisions).

---

## Phase 1 — Knowledge Base Foundation (with `owning_agent`)

**Definition of Done:**
- [ ] `concepts/INDEX.yaml` exists with ≥ 30 concepts across ≥ 4 categories
- [ ] Every concept frontmatter includes `owning_agent` field (A-01 through A-10, or `A-99: General` for uncategorized)
- [ ] `make rebuild-kb-index` regenerates `INDEX.yaml` from frontmatter without errors
- [ ] All 10 agent `scope.yaml` files are populated from KB frontmatter
- [ ] At least one concept per category has language-specific signals

**Categories for v0.1 (minimum):**
1. Caching (`A-05`)
2. Reliability (`A-06`)
3. Data Management (`A-04`)
4. Security — AuthN/AuthZ (`A-02`)
5. Security — CORS/CSRF (`A-02`)
6. Observability (`A-07`)
7. Performance — Rate Limiting (`A-01`)
8. API Design (`A-01`)
9. Infrastructure & Deployment (`A-09`)
10. AI/LLM Integration (`A-10`)

**Exit condition:** `make rebuild-kb-index` produces valid `INDEX.yaml`; all agents show non-empty `concepts_owned` in their `scope.yaml`.

---

## Phase 2 — Python Scanner

**Definition of Done:**
- [ ] `scanners/python_scanner.py` implements `LanguageScanner` protocol
- [ ] Scans `.py` files using `tree-sitter-python` AST + stdlib `ast` module
- [ ] Detects ≥ 15 concept signals
- [ ] `tests/scanners/test_python_scanner.py` — ≥ 15 passing tests
- [ ] Outputs valid `signals.json` conforming to TRD §4.2 schema

**Exit condition:** Scanning a 500-line FastAPI project produces ≥ 15 signals (≥ 3 `presence`, ≥ 3 `absence`).

---

## Phase 3 — TypeScript / Node.js Scanner

**Definition of Done:**
- [ ] `scanners/typescript_scanner.py` implements the protocol
- [ ] Handles `.ts`, `.tsx`, `.js`, `.jsx`
- [ ] React/Next.js heuristic signals (framework markers, API routes, server components)
- [ ] ≥ 15 concept signals detected
- [ ] `tests/scanners/test_typescript_scanner.py` — ≥ 15 passing tests

**Exit condition:** Scanning a 300-line Express + React project produces ≥ 12 signals.

---

## Phase 4 — Go, PHP, Java/Kotlin, Ruby Scanners

**Definition of Done:**
- [ ] `scanners/go_scanner.py` — ≥ 10 signals
- [ ] `scanners/php_scanner.py` — ≥ 10 signals (Laravel + Symfony aware)
- [ ] `scanners/java_scanner.py` — ≥ 10 signals
- [ ] `scanners/ruby_scanner.py` — ≥ 10 signals (Rails-aware)
- [ ] `tests/scanners/test_go_scanner.py`, `test_php_scanner.py`, `test_java_scanner.py`, `test_ruby_scanner.py` — each ≥ 10 passing tests

**Exit condition:** Each scanner produces valid output on a 200-line representative sample.

---

## Phase 5 — Frontend Framework Scanners

**Definition of Done:**
- [ ] `scanners/react_scanner.py`, `scanners/vue_scanner.py`, `scanners/svelte_scanner.py`, `scanners/angular_scanner.py`
- [ ] Frontend-specific signals (CSRF token handling, client-side routing security, asset loading, bundle size)
- [ ] `scanners/registry.yaml` correctly maps all extensions to scanners
- [ ] `tests/scanners/test_frontend_scanners.py` — ≥ 10 passing tests

**Exit condition:** Scanning a Next.js project with embedded API routes detects both backend and frontend signals.

---

## Phase 6 — Orchestrator & CLI (Single-Agent Stub Mode)

**Definition of Done:**
- [ ] `orchestrator.py` coordinates: config loading → scanner dispatch → signal collection → agent dispatch (stub) → rendering
- [ ] `run.sh` handles CLI invocation, path validation, report generation
- [ ] `Makefile` targets all functional (`audit`, `scan`, `rebuild-kb-index`, etc.)
- [ ] Path validation rejects: drive roots, symlinks outside target
- [ ] `--mode single` flag: runs A-99: General agent only (single-process, no swarm)
- [ ] `tests/orchestrator/test_orchestrator.py` — integration test with fixture repo

**Exit condition:** `./run.sh audit ../test-fixture-repo --mode single` produces three reports plus a stub swarm report.

---

## Phase 7 — General Agent (A-99: Stub Validator)

**Definition of Done:**
- [ ] `swarm/agents/general_agent/prompt.md` — single prompt template for all concepts
- [ ] `swarm/agents/general_agent/adapter.py` — CLI invocation shim (Claude Code, Ollama)
- [ ] `swarm/agents/general_agent/scope.yaml` — owns all concepts (A-99)
- [ ] Output validated against `schema-decision.json`
- [ ] `tests/agents/test_general_agent.py` — mocks CLI, validates JSON output
- [ ] Full end-to-end test on a fixture repo: full audit produces ≥ 80% concept coverage

**Purpose:** Validate the single-agent path before introducing the swarm. Ensures the prompt, schema, and renderer all work end-to-end.

**Exit condition:** Running full audit on a 500-LOC test fixture with A-99 agent produces valid `decisions.json` with ≥ 80% coverage.

---

## Phase 8 — Swarm Agent Implementations (A-01 through A-10)

**Definition of Done:**
- [ ] Each of the 10 agents has: `prompt.md`, `scope.yaml`, `adapter.py`
- [ ] Each agent prompt is specialized for its domain (e.g., A-03 knows billing patterns, token counts, invoice flows)
- [ ] `swarm/orchestrator.py` implements fan-out with bounded concurrency
- [ ] All 10 dispatch strategies work: `concurrent-all`, `priority`, `round-robin`
- [ ] `swarm/merger.py` implements: deduplication, confidence-based conflict resolution, redirect handling
- [ ] `tests/swarm/test_merger.py` — merger is deterministic for same inputs across 5 runs
- [ ] `tests/swarm/test_orchestrator.py` — mocks subprocess dispatch, validates agent lifecycle
- [ ] `tests/swarm/test_redirects.py` — validates redirect discovery and re-routing

**Exit condition:** Running `make audit TARGET=../test-fixture` with all 10 agents enabled produces a valid `decisions.json` with ≥ 70% concept coverage and a valid `00-swarm-report.md`.

---

## Phase 9 — Renderer with Swarm Report

**Definition of Done:**
- [ ] `renderer/render_swarm_report.py` + `swarm_report.md.j2`
- [ ] Swarm report includes: agent table, findings per agent, redirects, coverage map, errors/warnings
- [ ] Agent order in swarm report is deterministic (sorted by agent_id)
- [ ] Byte-identical output for identical `decisions.json` + agent outputs
- [ ] `tests/renderer/test_renderer.py` — snapshot test of all 4 report files (including swarm report)
- [ ] `tests/renderer/test_swarm_report.py` — validates agent table formatting, coverage map rendering

**Exit condition:** Running renderer on a known state produces byte-identical `00-swarm-report.md` across 5 consecutive runs.

---

## Phase 10 — Integration, Packaging, GitHub Release

**Definition of Done:**
- [ ] End-to-end test: full swarm audit on a realistic fixture repo (≥ 5k LOC, mixed Python + TypeScript)
- [ ] `pyproject.toml` with entry-points: `pip install sdat` works
- [ ] `Dockerfile` for Ollama-based local audit
- [ ] GitHub Release v0.1.0 with release notes and a usage GIF
- [ ] `.gitignore` updated: `.sdat-cache/`, `.env*`, `__pycache__`, `*.pyc`, `dist/`, `build/`, `*.swp`
- [ ] `CHANGELOG.md` started
- [ ] `docs/audit/` sample reports committed to the repo as examples
- [ ] `SECURITY.md` §7 checklist completed for all implemented phases

**Exit condition:** A user can clone the repo, run `pip install . && make audit TARGET=../my-project`, and read four reports in `docs/audit/`.

---

## Phase 11 — Community Knowledge Base

**Definition of Done:**
- [ ] `concepts/` split into a separate repo (or stays as a subdirectory with CONTRIBUTING.md)
- [ ] `concepts/CONTRIBUTING.md` explains: concept file schema, agent ownership rules, review criteria
- [ ] CI validates all concept files against schema on PR
- [ ] `make rebuild-kb-index` auto-assigns `A-99: General` if `owning_agent` is missing (soft migration)
- [ ] Version sync: SDAT reads `concepts/VERSION` and warns if incompatible

**Exit condition:** An external contributor adds a new concept file with `owning_agent: A-03`, PR is merged, concept appears in the next A-03 agent run.

---

## Phase 12 — Diff-Against-Prior & CI Integration

**Definition of Done:**
- [ ] `docs/audit/runs/<timestamp>/` stores historical runs (including per-agent outputs)
- [ ] `make audit-diff <run-a> <run-b>` produces diff report (new findings, resolved, priority changes, agent-level diff)
- [ ] GitHub Actions: `.github/workflows/system-design-audit.yml` runs on PRs
- [ ] CI comments findings on the PR via swarm report summary
- [ ] Opt-in via `.sdat/config.yaml` in host repo: `ci: {enabled: true, fail_on: critical}`
- [ ] CI clearly shows which agent produced each finding

**Exit condition:** A PR introducing a `critical` misconfiguration fails CI with a comment: "A-03 (Billing & Tokenization) found 1 critical misconfiguration in `src/webhooks/stripe.py:33-51`."

---

## Phase 13 — Additional Agent Specializations (Expansion)

**Definition of Done:**
- [ ] Community-contributed agents beyond the core 10 (e.g., `A-11: GraphQL Agent`, `A-12: WebSocket Agent`, `A-13: Search Agent`)
- [ ] Agent manifest: `swarm/agents/MANIFEST.yaml` listing all available agents
- [ ] `config.yaml` can opt-in to extra agents without code changes
- [ ] Tests pass for all contributed agents

**Exit condition:** A user enables A-11 in `config.yaml` and the agent participates in the next audit without touching any Python code.

---

## Phase Summary Table

| Phase | Name | Status | Hard Dependencies |
|-------|------|--------|-------------------|
| 0 | Repository Scaffolding | 🔵 Planned | — |
| 1 | KB Foundation | 🔵 Planned | Phase 0 |
| 2 | Python Scanner | 🔵 Planned | Phase 1 |
| 3 | TS/Node Scanner | 🔵 Planned | Phase 1 |
| 4 | Go/PHP/Java/Ruby Scanners | 🔵 Planned | Phase 1 |
| 5 | Frontend Scanners | 🔵 Planned | Phase 1 |
| 6 | Orchestrator & CLI (stub mode) | 🔵 Planned | Phase 2-5 |
| 7 | General Agent A-99 (validator) | 🔵 Planned | Phase 1, 6 |
| 8 | Swarm Agents A-01 through A-10 | 🔵 Planned | Phase 7 |
| 9 | Renderer + Swarm Report | 🔵 Planned | Phase 1, 6, 8 |
| 10 | Integration, Packaging & Release | 🔵 Planned | Phase 6-9 |
| 11 | Community Knowledge Base | 🟡 Partial (taxonomy done) | Phase 10 |
| 12 | Diff-Against-Prior & CI | 🔵 Planned | Phase 6, 9, 10 |
| 13 | Additional Agent Specializations | 🔵 Planned | Phase 8, 11 |