# Implementation Roadmap — System Design Audit Tool (SDAT)

**Status:** 🔵 Planned — zero code on disk
**Owner:** Subhadip Paul
**Last updated:** 2026-09-30

This document defines the ordered sequence of implementation. Follow it strictly. See AI_INSTRUCTIONS.md RULE 19.

---

## Phase 0 — Scaffolding

**Definition of Done:**
- [ ] Repository structure exists with all directories (`concepts/`, `scanners/`, `auditor/`, `renderer/`, `.sdat-cache/`, `docs/audit/`)
- [ ] `config.yaml` checked in with sensible defaults
- [ ] `.gitignore` checked in (excludes `.sdat-cache/`, `.env`, `__pycache__`, `*.pyc`, `.sdat-cache/`)
- [ ] `pyproject.toml` with project metadata, Python >= 3.10, no mandatory external dependencies
- [ ] `Makefile` with: `audit`, `rebuild-kb-index`, `test-scanners`, `test-auditor`, `test-renderer`, `lint`, `format`
- [ ] `README.md`, `PRD.md`, `TRD.md`, `SETUP.md`, `SECURITY.md`, `PHASES.md`, `AI_INSTRUCTIONS.md` all checked in
- [ ] `git status` is clean; no secrets, no placeholder stubs
- [ ] GitHub repo created and pushed (operator action — AI must not push automatically per RULE 14)

**Exit condition:** A fresh clone builds the directory structure and can run `make audit TARGET=/tmp/test-repo` even if it produces no findings.

---

## Phase 1 — Knowledge Base Foundation

**Definition of Done:**
- [ ] `concepts/INDEX.yaml` exists with ≥ 30 concepts across ≥ 4 categories
- [ ] Each concept has a markdown file with the frontmatter schema defined in TRD §2.1
- [ ] `make rebuild-kb-index` regenerates `INDEX.yaml` from frontmatter without errors
- [ ] At least one concept per language family has language-specific signals

**Categories for v0.1 (minimum):**
1. Caching (Redis, CDN, application-level)
2. Reliability (circuit breaker, retries, bulkhead, graceful shutdown)
3. Data (connection pooling, query optimization, transactions)
4. Security (auth, input validation, secret management, CORS)
5. Observability (logging, metrics, tracing)
6. Performance (rate limiting, async patterns, pagination)
7. Scalability (sharding, partitioning, load balancing)

**Exit condition:** `make rebuild-kb-index` produces a valid `INDEX.yaml` with all entries parseable by the orchestrator.

---

## Phase 2 — Python Scanner

**Definition of Done:**
- [ ] `scanners/python_scanner.py` implements the `LanguageScanner` protocol
- [ ] Scans `.py` files using `tree-sitter-python` AST for signal detection
- [ ] Falls back to regex when AST traversal is too expensive
- [ ] Detects signals for ≥ 15 concepts
- [ ] `tests/scanners/test_python_scanner.py` has ≥ 15 passing tests
- [ ] Outputs valid `signals.json` conforming to the schema in TRD §2.2

**Exit condition:** Scanning a 500-line FastAPI project produces ≥ 15 signals, including at least 3 from the "presence" kind and 3 from the "absence" kind.

---

## Phase 3 — TypeScript / Node.js Scanner

**Definition of Done:**
- [ ] `scanners/typescript_scanner.py` implements the protocol
- [ ] Handles `.ts`, `.tsx`, `.js`, `.jsx` files
- [ ] React/Next.js heuristic signals (framework markers, API routes, server components)
- [ ] ≥ 15 concept signals detected
- [ ] `tests/scanners/test_typescript_scanner.py` has ≥ 15 passing tests

**Exit condition:** Scanning a 300-line Express + React project produces ≥ 12 signals.

---

## Phase 4 — Go, PHP, Java/Kotlin, Ruby Scanners

**Definition of Done:**
- [ ] `scanners/go_scanner.py` — ≥ 10 concept signals
- [ ] `scanners/php_scanner.py` — ≥ 10 concept signals (Laravel + Symfony aware)
- [ ] `scanners/java_scanner.py` — ≥ 10 concept signals
- [ ] `scanners/ruby_scanner.py` — ≥ 10 concept signals (Rails-aware)
- [ ] `tests/scanners/test_go_scanner.py`, `test_php_scanner.py`, `test_java_scanner.py`, `test_ruby_scanner.py` — each with ≥ 10 passing tests

**Exit condition:** Each scanner produces valid output when run against a representative 200-line sample.

---

## Phase 5 — Frontend Framework Scanners

**Definition of Done:**
- [ ] `scanners/react_scanner.py` — Vue, Svelte, Angular adapters as separate modules
- [ ] Frontend-specific signals (CSRF token handling, client-side routing security, asset loading, bundle size implications)
- [ ] `scanners/registry.yaml` correctly maps file extensions to scanners
- [ ] `tests/scanners/test_frontend_scanners.py` — ≥ 10 passing tests

**Exit condition:** Scanning a Next.js project with embedded API routes detects both backend and frontend signals.

---

## Phase 6 — Orchestrator & CLI

**Definition of Done:**
- [ ] `orchestrator.py` coordinates: config loading → scanner dispatch → signal collection → (optional) AI auditor → rendering
- [ ] `run.sh` handles CLI invocation, path validation, and report generation
- [ ] `Makefile` targets all functional (`audit`, `rebuild-kb-index`, etc.)
- [ ] Path validation rejects: drive roots, symlinks outside target, paths without `.git` or `package.json`/`pyproject.toml` (with `--force` override)
- [ ] `tests/orchestrator/test_orchestrator.py` — integration test with a fixture repo

**Exit condition:** `./run.sh audit ../test-fixture-repo` produces `docs/audit/01-inventory.md`, `02-gaps.md`, `03-misconfigurations.md` even with no AI auditor installed.

---

## Phase 7 — AI Auditor (Claude Code Default)

**Definition of Done:**
- [ ] `auditor/prompts/00-context-builder.md` — builds a 1-2K token repo summary
- [ ] `auditor/prompts/01-inventory.md` — audit prompt
- [ ] `auditor/prompts/02-gaps.md` — audit prompt
- [ ] `auditor/prompts/03-misconfigurations.md` — audit prompt
- [ ] `auditor/prompts/schema-decision.json` — strict JSON schema
- [ ] `auditor/adapters/claude_code.py` — adapter
- [ ] `auditor/adapters/none.py` — stub (always returns `unknown`)
- [ ] Output validation enforces the schema; rejects non-conforming LLM output
- [ ] `tests/auditor/test_orchestrator.py` — mocks Claude Code CLI, validates JSON output

**Exit condition:** Running the full audit on a test fixture produces a `decisions.json` with ≥ 80% of concepts producing a decision (implemented, missing, or misconfigured).

---

## Phase 8 — Anti-Gravity & Cursor Adapters

**Definition of Done:**
- [ ] `auditor/adapters/antigravity.py` — adapter with verified CLI invocation
- [ ] `auditor/adapters/cursor.py` — adapter with verified CLI invocation
- [ ] `auditor/adapters/ollama.py` — adapter for local inference (default model: `:7b`)
- [ ] `config.yaml` allows `auditor.provider` to be any of the above
- [ ] `tests/auditor/test_adapter_contract.py` — all adapters pass the same interface test

**Exit condition:** Switching `auditor.provider: none` to `auditor.provider: antigravity` (or any other) produces a valid audit with no code changes beyond `config.yaml`.

---

## Phase 9 — Renderer

**Definition of Done:**
- [ ] `renderer/render_inventory.py`, `render_gaps.py`, `render_misconfigurations.py`
- [ ] Jinja2 templates in `renderer/templates/`
- [ ] Reports grouped by category, then by priority within category
- [ ] Every finding includes evidence block (file path, line range, code snippet, recommendation)
- [ ] Byte-identical output for identical `decisions.json` input (determinism test)
- [ ] `tests/renderer/test_renderer.py` — snapshot test of rendered output

**Exit condition:** Running the renderer on a known `decisions.json` produces byte-identical output across 5 consecutive runs.

---

## Phase 10 — Integration, Packaging, GitHub Release

**Definition of Done:**
- [ ] End-to-end test: full audit on a realistic fixture repo (≥ 5k LOC, mixed Python + TypeScript)
- [ ] `pyproject.toml` includes entry-points so the tool is installable via `pip install sdat`
- [ ] `Dockerfile` for the Ollama-based local auditor
- [ ] GitHub Release with v0.1.0 tag, release notes, and a usage GIF
- [ ] `.gitignore` contains `.sdat-cache/`, `.env*`, `__pycache__`, `*.pyc`, `dist/`, `build/`
- [ ] `CHANGELOG.md` started

**Exit condition:** A user can clone the repo, run `pip install . && make audit TARGET=../my-project`, and read three reports.

---

## Phase 11 — Community Knowledge Base

**Definition of Done:**
- [ ] `concepts/` split into a separate repo (`system-design-tool/knowledge-base`)
- [ ] SDAT ships as a submodule that includes the knowledge base submodule
- [ ] Contribution guide: `concepts/CONTRIBUTING.md` explaining the concept file schema, PR process, review criteria
- [ ] Automated CI on the knowledge-base repo that validates all concept files against the schema
- [ ] Version sync: `sdat` reads `concepts/VERSION` and refuses to run if the KB version is incompatible

**Exit condition:** An external contributor can submit a PR adding a new concept without modifying any Python code, and the concept appears in the next audit run after merge.

---

## Phase 12 — Diff-Against-Prior & CI Integration

**Definition of Done:**
- [ ] `docs/audit/` stores historical runs as `docs/audit/runs/2026-09-30-143022/`
- [ ] `make audit-diff <run-id-a> <run-id-b>` produces a diff report (new findings, resolved findings, changed priorities)
- [ ] GitHub Actions workflow: `.github/workflows/system-design-audit.yml` that runs on PRs, comments findings on the PR
- [ ] Opt-in via `.sdat/config.yaml` in the host repo: `ci: {enabled: true, fail_on: critical}`
- [ ] `README.md` documents the CI integration

**Exit condition:** A PR that introduces a `critical` misconfiguration fails CI with a comment listing the finding.

---

## Phase Summary Table

| Phase | Name | Status | Hard Dependencies |
|-------|------|--------|-------------------|
| 0 | Scaffolding | 🔵 Planned | — |
| 1 | KB Foundation | 🔵 Planned | Phase 0 |
| 2 | Python Scanner | 🔵 Planned | Phase 1 |
| 3 | TS/Node Scanner | 🔵 Planned | Phase 1 |
| 4 | Go/PHP/Java/Ruby | 🔵 Planned | Phase 1 |
| 5 | Frontend Scanners | 🔵 Planned | Phase 1 |
| 6 | Orchestrator & CLI | 🔵 Planned | Phase 2–5 |
| 7 | AI Auditor (CC) | 🔵 Planned | Phase 1, 6 |
| 8 | AGY / Cursor / Ollama | 🔵 Planned | Phase 7 |
| 9 | Renderer | 🔵 Planned | Phase 1, 6 |
| 10 | Packaging & Release | 🔵 Planned | Phase 6–9 |
| 11 | Community KB | 🟡 Partial (concept taxonomy in PRD done) | Phase 10 |
| 12 | Diff & CI Integration | 🔵 Planned | Phase 6, 9, 10 |