# Technical Requirements Document — System Design Audit Tool (SDAT)

**Status:** 🔵 Planned (Phase 0 / 1) — v0.2.0 architecture specification (Swarm Edition)
**Owner:** Subhadip Paul
**Last updated:** 2026-09-30

This document defines HOW SDAT achieves the requirements specified in `PRD.md`. It is normative — any code that deviates from it without a documented `PHASES.md` exception is a bug.

---

## 1. System Topology — Swarm Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                        Host Repository (target)                     │
│                                                                     │
│   ┌────────────────────────────────────────────────────────────┐    │
│   │                  .system-design-tool/  (submodule)         │    │
│   │                                                            │    │
│   │   ┌──────────────┐                                         │    │
│   │   │  Knowledge   │ ◄──── shared by all agents              │    │
│   │   │  Base (KB)   │                                         │    │
│   │   └──────▲───────┘                                         │    │
│   │          │                                                  │    │
│   │   ┌──────┴───────┐     ┌──────────────────────────┐       │    │
│   │   │  Scanners    │────►│  signals.json (shared)   │       │    │
│   │   └──────────────┘     └────────────┬─────────────┘       │    │
│   │                                     │                      │    │
│   │                            ┌────────▼─────────┐            │    │
│   │                            │   Orchestrator    │            │    │
│   │                            │   (fan-out/fan-in)│            │    │
│   │                            └────────┬─────────┘            │    │
│   │                                     │                      │    │
│   │          ┌──────────┬───────────┬───┴────┬──────────┐      │    │
│   │          ▼          ▼           ▼        ▼          ▼      │    │
│   │    ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────┐  │    │
│   │    │  API    │ │ Billing │ │  Auth   │ │ Data    │ │ ... │  │    │
│   │    │  Agent  │ │ Agent   │ │  Agent  │ │ Agent   │ │     │  │    │
│   │    └────┬────┘ └────┬────┘ └────┬────┘ └────┬────┘ └──┬──┘  │    │
│   │         │           │           │           │         │     │    │
│   │         ▼           ▼           ▼           ▼         ▼     │    │
│   │       decisions/<agent>.json  (one per agent, 10 agents)    │    │
│   │                                     │                      │    │
│   │                            ┌────────▼─────────┐            │    │
│   │                            │     Merger       │            │    │
│   │                            │ (dedupe + rank)  │            │    │
│   │                            └────────┬─────────┘            │    │
│   │                                     │                      │    │
│   │                            ┌────────▼─────────┐            │    │
│   │                            │ decisions.json   │            │    │
│   │                            │ + swarm-report   │            │    │
│   │                            └────────┬─────────┘            │    │
│   │                                     │                      │    │
│   │                            ┌────────▼─────────┐            │    │
│   │                            │    Renderer      │            │    │
│   │                            └────────┬─────────┘            │    │
│   │                                     │                      │    │
│   └─────────────────────────────────────┼──────────────────────┘    │
│                                         │                            │
│   ┌─────────────────────────────────────▼──────────────────────┐    │
│   │                    docs/audit/                              │    │
│   │   01-inventory.md   02-gaps.md   03-misconfigurations.md    │    │
│   │   00-swarm-report.md  (transparency: who did what)          │    │
│   └────────────────────────────────────────────────────────────┘    │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

**Key change from single-agent design:** the AI Auditor layer is replaced by a **swarm of domain-specialized agents** that run in parallel, each producing its own decision file. A deterministic merger combines them, and a transparency report lists which agents ran and what they produced.

---

## 2. The Swarm

### 2.1 Design Principle

**Domain decomposition, not random parallelism.** Each agent owns a *non-overlapping* slice of the system-design surface area. Two agents MUST NOT independently evaluate the same concept — that creates race conditions in priority assignment and makes findings non-deterministic.

The decomposition mirrors how a senior architect mentally audits a system: by *subsystem*, not by *concept*.

### 2.2 Agent Roster (v0.1.0)

| ID | Name | Owns | Concept IDs (examples) |
|----|------|------|------------------------|
| A-01 | **API Surface Agent** | HTTP endpoints, REST/GraphQL contracts, versioning, pagination, idempotency | `api-design.*`, `reliability.idempotency`, `reliability.rate-limiting` |
| A-02 | **Authentication & Authorization Agent** | AuthN, AuthZ, sessions, JWT, OAuth, RBAC, CORS | `security.authentication`, `security.authorization`, `security.cors`, `security.csrf` |
| A-03 | **Billing & Tokenization Agent** | Pricing logic, quota enforcement, metered usage, token counting, invoice generation, payment webhooks | `billing.metering`, `billing.tokenization`, `billing.invoice-generation`, `billing.payment-webhook-idempotency` |
| A-04 | **Data Layer Agent** | Schemas, migrations, ORMs, connection pooling, transactions, query patterns, N+1 detection | `data-management.*`, `data.query-optimization`, `data.migrations` |
| A-05 | **Caching & Performance Agent** | Redis/Memcached, CDN, HTTP cache headers, ETag, in-memory caches, pagination cursors | `caching.*`, `performance.pagination` |
| A-06 | **Reliability Agent** | Retries, circuit breakers, bulkheads, graceful shutdown, health checks, chaos engineering | `reliability.*` |
| A-07 | **Observability Agent** | Structured logging, metrics, tracing, error tracking, audit logs | `observability.*` |
| A-08 | **Async & Messaging Agent** | Message queues, pub/sub, event buses, webhook handlers, background workers, schedulers | `messaging.*`, `async.*` |
| A-09 | **Infrastructure & Deployment Agent** | Dockerfiles, k8s manifests, CI/CD, secrets management, health/readiness probes, graceful k8s shutdown | `container-orchestration.*`, `ci-cd.*`, `infrastructure.secrets-management` |
| A-10 | **AI/LLM Integration Agent** | Prompt templates, model serving, embedding pipelines, RAG, vector DBs, token-budget enforcement, output validation | `nlp.*`, `transformers-ai.*`, `ml-infrastructure.*` |

**Why these ten?** They map cleanly to how production systems are sliced for incident response (the "on-call rotation" mental model). They also align with the most common system-design interview categories.

### 2.3 Agent Contract

Every agent is a small CLI invocation with a deterministic contract. Each agent receives:

```
inputs/<agent-id>/
├── signals.json          # full signal set (agent filters internally)
├── repo-summary.txt      # 1-2K token context built by orchestrator
├── kb-slice/             # only the concept files this agent owns
│   ├── <concept-id>.md
│   └── ...
├── scope.yaml            # agent's declared concepts + boundary rules
└── prompt-<agent-id>.md  # agent-specific prompt template
```

And produces:

```
outputs/<agent-id>/
├── decisions.json        # strict schema (see §4)
├── coverage.json         # which concepts it evaluated, with status
└── trace.log             # which files it read, which KB entries it consulted
```

The agent is **free to read any file in the target repo** (read-only), but **MUST only emit decisions for concepts listed in its `scope.yaml`**. If an agent finds evidence of an out-of-scope concept, it records a "redirect" in `coverage.json` for the orchestrator to re-dispatch.

### 2.4 Decision Schema (per agent)

```json
{
  "agent_id": "A-03",
  "agent_name": "Billing & Tokenization Agent",
  "kb_version": "1.4.2",
  "scanned_at": "2026-09-30T14:22:01Z",
  "duration_seconds": 47.2,
  "decisions": [
    {
      "concept_id": "billing.metering",
      "status": "implemented",
      "priority": "n/a",
      "confidence": 0.94,
      "evidence": [
        {
          "file_path": "src/billing/meter.py",
          "line_range": [12, 28],
          "snippet": "class Meter:\n  def record(self, tenant_id, units):\n    self.redis.incrby(f'usage:{tenant_id}:{hour}', units)"
        }
      ],
      "recommendation": ""
    },
    {
      "concept_id": "billing.tokenization",
      "status": "missing",
      "priority": "high",
      "confidence": 0.91,
      "evidence": [],
      "recommendation": "Add a tokenization layer that maps raw card numbers to network tokens before persistence. Consider integrating with the payment processor's tokenization SDK (Stripe Elements, Braintree, Adyen) to avoid storing raw PAN data."
    },
    {
      "concept_id": "billing.payment-webhook-idempotency",
      "status": "misconfigured",
      "priority": "critical",
      "confidence": 0.97,
      "evidence": [
        {
          "file_path": "src/webhooks/stripe.py",
          "line_range": [33, 51],
          "snippet": "def handle(event):\n  db.events.insert(event)  # no event_id dedup\n  db.charges.update(...)"
        }
      ],
      "recommendation": "Webhook handlers must check event idempotency by storing Stripe's event.id and short-circuiting on duplicate delivery. Use a unique index on (event_id) and handle IntegrityError as a success."
    }
  ],
  "redirects": [
    {
      "to_agent": "A-02",
      "concept_id": "security.csrf",
      "reason": "CSRF token validation found in /api/billing/* endpoints but out of A-03 scope"
    }
  ],
  "agent_metadata": {
    "files_read": 17,
    "kb_concepts_consulted": 8,
    "out_of_scope_findings": 3
  }
}
```

### 2.5 Why "Redirects" Matter

When an agent finds evidence of a concept outside its scope, it does NOT silently ignore it or, worse, emit a decision for it. It records a redirect. The orchestrator then re-dispatches that concept to the correct agent — but only if the correct agent has spare capacity or in a second pass.

This prevents the worst failure mode of multi-agent systems: **silent scope creep**, where two agents both think they own a concept and emit conflicting priorities.

### 2.6 Concurrency Model

Agents run as **subprocess CLI invocations** orchestrated by a single Python process. Concurrency is controlled by:

```yaml
# config.yaml
swarm:
  max_concurrent_agents: 4        # bounded parallelism (don't melt the laptop)
  per_agent_timeout_seconds: 600   # hard wall-clock per agent
  total_timeout_seconds: 1800     # overall run budget
  dispatch_strategy: priority      # or: round-robin | concurrent-all
```

**Dispatch strategies:**
- `concurrent-all` (default): all agents start in parallel, bounded by `max_concurrent_agents`
- `priority`: agents with critical-scope concepts (e.g., Billing, Auth) start first
- `round-robin`: agents start in a fixed rotation (deterministic for testing)

### 2.7 The Transparency Report (`00-swarm-report.md`)

This is the user-facing document that answers "who did the work?". It is rendered before the three audit reports and is the file the user reads first to understand the run.

```markdown
# System Design Audit — Swarm Report

**Run ID:** 2026-09-30T14:22:01Z
**SDAT Version:** 0.1.0
**Knowledge Base Version:** 1.4.2
**Target:** `/abs/path/to/target`
**Git HEAD:** `abc1234`
**Auditor Provider:** claude-code (model: sonnet-4.5)
**Total Duration:** 187.3s

---

## Agents That Ran

| Agent | Name | Concepts Owned | Concepts Evaluated | Decisions | Duration |
|-------|------|----------------|--------------------|-----------|----------|
| A-01 | API Surface | 12 | 11 | 11 | 14.2s |
| A-02 | AuthN & AuthZ | 9 | 9 | 9 | 11.8s |
| A-03 | Billing & Tokenization | 8 | 7 | 7 | 18.5s |
| ... | ... | ... | ... | ... | ... |

**Total agents:** 10
**Total concepts evaluated:** 87 / 127
**Concepts skipped:** 40 (no relevant signals — see Coverage Map)

---

## Findings Per Agent

### A-01 — API Surface Agent
- Implemented: 4
- Missing: 5
- Misconfigured: 2
- [View findings in 01-inventory.md, 02-gaps.md, 03-misconfigurations.md]

### A-02 — AuthN & AuthZ Agent
- Implemented: 3
- Missing: 4
- Misconfigured: 2
- ...

### A-03 — Billing & Tokenization Agent ⚠️
- Implemented: 1
- Missing: 3
- Misconfigured: 3 (1 critical)
- **This agent produced 1 critical misconfiguration. Review `03-misconfigurations.md` first.**

---

## Redirects (Out-of-Scope Findings)

3 concepts were found by the wrong agent and re-dispatched:

| From | To | Concept | Reason |
|------|-----|---------|--------|
| A-03 | A-02 | security.csrf | Found in billing endpoints, owned by Auth |
| A-04 | A-09 | infrastructure.secrets-management | DB credentials in env file |
| A-06 | A-04 | data.connection-pooling | Pool exhaustion found in async paths |

---

## Coverage Map

127 concepts in the knowledge base. 87 were evaluated. 40 had no relevant signals:

```
✓ Evaluated        ████████████████████████████████░░░░░░░  87 / 127  (68%)
✗ Skipped (none)   ░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░  40 / 127  (32%)
```

To enable evaluation of skipped concepts, add scanners or signals in `scanners/`.

---

## Errors & Warnings

- A-07 (Observability): 2 files skipped due to parse error — see `.sdat-cache/2026-09-30T14:22:01Z/agents/A-07/trace.log`
- A-10 (AI/LLM): No AI integration found in target — agent reported 0 decisions and was effectively a no-op
```

---

## 3. Component Architecture

### 3.1 Layer 1 — Knowledge Base (unchanged)

`concepts/` ships as plain markdown with frontmatter, versioned in `concepts/VERSION`. `INDEX.yaml` is regenerated via `make rebuild-kb-index`.

The agent-aware addition: every concept file MUST declare its `owning_agent` in frontmatter:

```yaml
---
id: billing.tokenization
category: billing
owning_agent: A-03          # NEW: which agent owns this concept
maturity: stable
languages: [python, typescript, go, php, java]
---
```

The orchestrator uses `owning_agent` to build the per-agent `kb-slice/`.

### 3.2 Layer 2 — Language Scanners (unchanged)

`scanners/` continues to produce a single `signals.json` consumed by all agents. Agents filter signals to their scope.

### 3.3 Layer 3 — The Swarm (NEW)

**Location:** `swarm/` directory.

```
swarm/
├── orchestrator.py                 # fan-out/fan-in coordinator
├── merger.py                       # deterministic dedupe + priority resolution
├── agents/
│   ├── api_surface_agent/
│   │   ├── prompt.md
│   │   ├── scope.yaml              # declared concepts
│   │   └── adapter.py              # CLI invocation shim
│   ├── billing_tokenization_agent/
│   │   ├── prompt.md
│   │   ├── scope.yaml
│   │   └── adapter.py
│   └── ... (10 agents total)
└── swarm_report_renderer.py
```

**Orchestrator responsibilities:**
1. Validate config + workspace boundaries
2. Build the per-agent `inputs/<agent-id>/` package
3. Dispatch agents per `dispatch_strategy`, bounded by `max_concurrent_agents`
4. Collect `decisions.json` from each agent on completion
5. Validate each agent's output against the schema (retry on malformed, fail on second)
6. Run the **merger** to produce the unified `decisions.json`
7. Hand off to the renderer
8. Render the **swarm transparency report**

**Merger logic** (`merger.py`):
1. Load all agent `decisions.json` files
2. For each concept_id, check if exactly one agent emitted a decision. If so, use it.
3. If two agents emitted for the same concept (shouldn't happen with redirects, but defend anyway): take the higher-confidence one. Log a warning to `.sdat-cache/.../merger-warnings.log`.
4. Resolve redirects: after all agents complete, re-dispatch redirected concepts to the correct agent if budget allows. Otherwise surface them in the swarm report as "un-evaluated redirects."
5. Apply priority overrides from config (`config.yaml > priority_overrides > <concept_id>: critical`).
6. Sort decisions: critical → high → medium → low → n/a.
7. Emit unified `decisions.json`.

**Failure modes:**

| Failure | Behavior |
|---------|----------|
| Agent subprocess crashes | Mark all its concepts as `unknown`, continue with others, surface in swarm report |
| Agent times out | Same as crash, but `coverage.json` shows `timed_out: true` |
| Agent returns malformed JSON | Retry once with stricter prompt. On second failure, mark `unknown`. |
| Agent emits decisions for concepts not in its scope | Reject, log warning, route to `redirects[]` |
| All agents fail | Fail the audit with clear message and partial results |
| Network/CLI not available | Fail fast before dispatch |

### 3.4 Layer 4 — Renderer (extended)

The renderer now also produces the swarm report.

```
renderer/
├── render_inventory.py
├── render_gaps.py
├── render_misconfigurations.py
├── render_swarm_report.py          # NEW
└── templates/
    ├── inventory.md.j2
    ├── gaps.md.j2
    ├── misconfigurations.md.j2
    └── swarm_report.md.j2          # NEW
```

### 3.5 Provider Adapters (extended for parallel dispatch)

The swarm adapter layer is essentially the same as the single-agent adapter, but it manages a process pool instead of a single subprocess.

| Provider | Per-Agent Invocation |
|----------|----------------------|
| Claude Code | `claude -p --bare --allowedTools "Read,Glob,Grep" --output-format stream-json` |
| Cursor | `agent -p --output-format json --force` |
| Anti-gravity | `agy --prompt-file <path> --settings ~/.gemini/antigravity-cli/settings.json` |
| Ollama | HTTP POST to `http://127.0.0.1:11434/api/generate` (per-agent model slot) |
| None | Stub — emits `unknown` for every decision |

For local Ollama with multiple agents running concurrently, the orchestrator MUST bound concurrency so the local model isn't asked to serve 10 parallel requests it can't handle.

---

## 4. Data Models

### 4.1 Per-Agent Decision (same as before, scoped)

```python
@dataclass(frozen=True)
class AgentDecision:
    concept_id: str
    status: Literal["implemented", "missing", "misconfigured", "unknown"]
    confidence: float
    evidence: list[Evidence]
    recommendation: str
    priority: Literal["critical", "high", "medium", "low", "n/a"]
```

### 4.2 Unified Decision (output of merger)

Same shape as `AgentDecision`, but annotated with `emitted_by: <agent-id>`.

### 4.3 Coverage Entry

```python
@dataclass(frozen=True)
class CoverageEntry:
    concept_id: str
    owning_agent: str
    evaluated_by: str | None        # agent_id if dispatched, else None
    status: Literal["evaluated", "skipped_no_signals", "skipped_budget", "unknown", "redirected"]
    reason: str | None
```

### 4.4 Swarm Manifest (per-run)

```json
{
  "run_id": "2026-09-30T14:22:01Z",
  "sdat_version": "0.1.0",
  "kb_version": "1.4.2",
  "auditor_provider": "claude-code",
  "agents_dispatched": 10,
  "agents_succeeded": 9,
  "agents_failed": 1,
  "concepts_evaluated": 87,
  "concepts_skipped": 40,
  "concepts_total": 127,
  "findings_implemented": 28,
  "findings_missing": 41,
  "findings_misconfigured": 18,
  "redirects_total": 3,
  "redirects_rerouted": 3,
  "redirects_dropped": 0,
  "duration_seconds": 187.3,
  "dispatch_strategy": "concurrent-all",
  "max_concurrent": 4
}
```

---

## 5. Storage & State

| Artifact | Location | Lifecycle |
|----------|----------|-----------|
| Knowledge base | `concepts/` (in repo) | Versioned via Git |
| Signals | `.sdat-cache/run-<ts>/signals.json` | Per-run, retained |
| Per-agent inputs | `.sdat-cache/run-<ts>/agents/<id>/inputs/` | Per-run, retained for debugging |
| Per-agent outputs | `.sdat-cache/run-<ts>/agents/<id>/decisions.json` | Per-run, retained |
| Per-agent traces | `.sdat-cache/run-<ts>/agents/<id>/trace.log` | Per-run, retained |
| Unified decisions | `.sdat-cache/run-<ts>/decisions.json` | Per-run, retained |
| Reports | `docs/audit/*.md` | Per-run, overwritten |
| Manifest | `.sdat-cache/run-<ts>/manifest.json` | Per-run, retained |
| Swarm report | `docs/audit/00-swarm-report.md` | Per-run, overwritten |
| KB index | `concepts/INDEX.yaml` | Regenerated via `make rebuild-kb-index` |

---

## 6. Configuration (extended)

```yaml
scanners:
  enabled: [python, typescript, go, php, java, ruby, react, vue, svelte, angular]
  max_files_per_scan: 50000
  file_size_limit_mb: 5
  exclude_paths:
    - node_modules
    - .git
    - dist
    - build
    - __pycache__
    - vendor
    - .next
    - .sdat-cache

swarm:                           # NEW
  enabled: true
  agents:
    - id: A-01
      name: "API Surface Agent"
      enabled: true
    - id: A-02
      name: "Authentication & Authorization Agent"
      enabled: true
    - id: A-03
      name: "Billing & Tokenization Agent"
      enabled: true
    - id: A-04
      name: "Data Layer Agent"
      enabled: true
    - id: A-05
      name: "Caching & Performance Agent"
      enabled: true
    - id: A-06
      name: "Reliability Agent"
      enabled: true
    - id: A-07
      name: "Observability Agent"
      enabled: true
    - id: A-08
      name: "Async & Messaging Agent"
      enabled: true
    - id: A-09
      name: "Infrastructure & Deployment Agent"
      enabled: true
    - id: A-10
      name: "AI/LLM Integration Agent"
      enabled: true
  max_concurrent_agents: 4
  per_agent_timeout_seconds: 600
  total_timeout_seconds: 1800
  dispatch_strategy: concurrent-all    # priority | round-robin
  reroute_redirects: true              # re-dispatch out-of-scope findings

auditor:
  provider: claude-code
  timeout_seconds: 600
  context_budget_tokens: 10000
  retry_on_malformed: true
  max_retries: 1

renderer:
  output_dir: docs/audit
  group_by: category
  snippet_max_lines: 8
  emit_swarm_report: true              # NEW

priority_overrides:                    # NEW
  billing.payment-webhook-idempotency: critical
  security.authentication: critical
  data.connection-pooling: high
```

---

## 7. Error Handling

| Failure | Behavior |
|---------|----------|
| Scanner crashes on a file | Log warning, skip file, continue |
| Agent subprocess crashes | Mark its concepts `unknown`, surface in swarm report |
| Agent times out | Mark `unknown`, surface in swarm report |
| Agent returns malformed JSON | Retry once with stricter prompt; on second failure, mark `unknown` |
| Agent emits decisions for out-of-scope concepts | Reject, log warning, route to `redirects[]` |
| Two agents emit decisions for the same concept | Higher-confidence wins, log warning |
| Redirect cannot be re-routed (budget exhausted) | Surface in swarm report as `redirects_dropped` |
| All agents fail | Fail the audit with clear message |
| Renderer template missing | Fail the audit |

---

## 8. Performance Budget

| Stage | Budget | Notes |
|-------|--------|-------|
| Scanner invocation | 60s for 100k LOC | Single-threaded parse |
| Per-agent context build | <2s each, parallelizable | Grep + excerpt selection |
| Per-agent invocation | 600s timeout, parallel up to `max_concurrent_agents` | Wall clock |
| All agents complete | 600s typical, 1800s hard ceiling | With `max_concurrent_agents=4` |
| Merger | <1s | Pure JSON |
| Renderer | <1s | Jinja2 templating |
| **Total** | **<10 minutes** | Honors PRD NFR-1 |

For a 100k-LOC repo with `max_concurrent_agents=4` and ~45s average per agent:
- 10 agents / 4 concurrent ≈ 3 batches × 45s ≈ 135s agent time
- Plus scanner (60s) + merger + render (2s) ≈ 200s total

This is well within budget.

---

## 9. API Surface

### 9.1 Python API

```python
from sdat.orchestrator import SwarmOrchestrator
from sdat.config import Config

config = Config.from_file(".system-design-tool/config.yaml")
orchestrator = SwarmOrchestrator(config)

manifest = orchestrator.run_audit(target_root=Path("../"))

print(manifest.agents_succeeded, "/", manifest.agents_dispatched)
print(manifest.findings_misconfigured, "misconfigurations")
```

### 9.2 CLI API

```bash
# Full swarm audit
make audit TARGET=../

# Only specific agents
make audit TARGET=../ AGENTS="A-03,A-09"   # billing + infra only

# Scan only (no AI)
make scan TARGET=../

# Specific provider
make audit TARGET=../ AUDITOR_PROVIDER=ollama

# Sequential mode (max_concurrent_agents=1) for resource-constrained environments
make audit TARGET=../ SEQUENTIAL=true

# Re-run a single agent from a prior cache
make audit-rerun-agent TARGET=../ AGENT=A-03
```

---

## 10. Architectural Decisions Log

| ADR | Decision | Reason |
|-----|----------|--------|
| ADR-001 to ADR-014 | (see prior versions) | Unchanged |
| ADR-015 | **Domain-decomposed swarm** instead of single agent | Per-concept audit is shallow; per-subsystem audit catches more |
| ADR-016 | **Redirects as first-class concept** | Prevents silent scope creep; makes out-of-scope findings visible |
| ADR-017 | **Bounded concurrency** (`max_concurrent_agents=4`) | Protects local Ollama; prevents OOM on laptops |
| ADR-018 | **Swarm transparency report** is the first report rendered | Users need to know *who* audited *what* before reading findings |
| ADR-019 | **Higher-confidence wins on conflict** | Deterministic merger; no LLM in merger |
| ADR-020 | **`owning_agent` declared in KB frontmatter** | Single source of truth for concept ownership |
| ADR-021 | **Merger is pure deterministic Python** | No LLM in merger; reproducible across providers |
| ADR-022 | **Per-agent `inputs/` and `outputs/` packages** | Makes agents debuggable in isolation |
| ADR-023 | **No inter-agent communication** | Simpler mental model; no deadlock risk; deterministic |
| ADR-024 | **Concepts without signals are skipped, not failed** | Honest coverage reporting; users see what wasn't even evaluated |

---

## 11. Migration from Single-Agent Design

The single-agent design (`v0.1.0-original`) and the swarm design (`v0.2.0`) differ only in Layer 3 (the auditor). All other layers are unchanged.

To migrate an existing single-agent `config.yaml` to swarm:
1. The `auditor.provider` field stays the same.
2. Add a `swarm:` block (defaults are sensible).
3. Add `owning_agent` to each concept's frontmatter (handled by `make rebuild-kb-index` if missing → assigns to `A-99: General` by default).
4. Re-run `make audit` — first run will be slower due to context building for 10 agents.

Backward compat: a single-agent mode (only A-99: General enabled, max_concurrent=1) is supported via `--mode single` for users who don't want the swarm.