# SDAT — System Design Audit Tool

**Version:** 0.4.0 (Two-Tier Swarm + Research Edition)
**Status:** 🔵 Planned
**License:** MIT

A portable, language-agnostic system-design auditor that rides along with any repo you fork. Run it via your AI coding assistant (Claude Code, Anti-gravity, etc.) and get three structured reports: what's implemented, what's missing, and what's misconfigured.

---

## What it does

You fork a project. You drop SDAT in as a submodule. You ask your AI coding assistant to run the audit.

SDAT:
- **Classifies** the project type (backend, ML, mobile, blockchain, IoT, etc.) — 28 categories
- **Researches** peer projects (when online) to learn best-in-class patterns
- **Scans** the codebase with language-specific static analysis
- **Runs 20 foundation agents** (always-on) + 24 domain agents (classification-driven) = **44 agents total** in a two-tier swarm
- **Produces three reports:**
  1. **Inventory** — system-design concepts already implemented
  2. **Gaps** — concepts that should be there but aren't
  3. **Misconfigurations** — concepts that exist but are broken or fragile

---

## Installation

```bash
git submodule add https://github.com/subhadip-paul/system-design-audit-tool .system-design-tool
cd .system-design-tool
pip install -r requirements.txt   # Python 3.10+
# or use any language runner that can execute the orchestrator
```

---

## Usage

### Quick start (with Claude Code / Anti-gravity):

```
Run the system-design audit in `.system-design-tool/` against this repo
and produce the three reports under `docs/audit/`.
```

### CLI:

```bash
# Basic audit (foundation agents only, no research):
python sdav1/swarm/orchestrator.py --target /path/to/project --mode basic

# Full audit with research + all agents:
python sdav1/swarm/orchestrator.py --target /path/to/project --mode full

# With specific agents forced:
python sdav1/swarm/orchestrator.py --target /path/to/project --force-agents F-13,F-19

# Skip agents:
python sdav1/swarm/orchestrator.py --target /path/to/project --skip-agents D-16,D-17

# With config file:
python sdav1/swarm/orchestrator.py --target /path/to/project --config sdat.config.yaml
```

### Makefile shortcut:

```bash
make audit              # basic mode
make audit-full         # full mode with research
make audit REPORT_MODE=full FORCE_AGENTS=F-13,F-19
```

---

## Configuration

See `config/sdat.config.yaml`:

```yaml
# Which scanner to enable for your stack
scanners:
  enabled: [python, typescript, rust, go, c_cpp, swift, dart]

# Classification
classifier:
  enabled: true
  use_llm_refinement: false

# Research Agent (requires network)
research:
  enabled: true
  max_search_queries: 10
  max_peers_to_analyze: 5

# Swarm
swarm:
  always_on: [F-01, F-02, ..., F-20]   # all foundation agents
  force_agents: []                      # override: force specific agents
  skip_agents: []                       # override: skip specific agents
  max_concurrent_agents: 4

# Output
output:
  reports_dir: docs/audit/
  formats: [markdown, json]
```

---

## Output Reports

All reports are generated under `docs/audit/`:

```
docs/audit/
├── 01-inventory.md          # What's already there (system-design concepts implemented)
├── 02-gaps.md               # What's missing (concepts that should exist)
├── 03-misconfigurations.md  # What's broken (concepts that exist but are fragile)
├── swarm-execution-report.md # Which agents ran, timing, errors
└── classification.json      # Project classification metadata
```

### Example gaps report excerpt:

```markdown
## 🚨 Critical Gaps

| Concept | Priority | Recommendation |
|---------|----------|----------------|
| Circuit Breaker (F-04) | CRITICAL | Add pybreaker or tenacity around all external HTTP calls. Set failure_threshold=5, recovery_timeout=30s. |
| Rate Limiting (F-13) | CRITICAL | No rate limiting on payment endpoints. Add token-bucket rate limiter (100 req/min per user). |
| Idempotency Keys (F-09) | HIGH | Payment webhook handler lacks idempotency. Add idempotency key header check to prevent double-charges. |
```

---

## Project Structure

```
sdav1/
├── PHASES.md              # Project rules (follow before any code)
├── README.md              # This file
├── PRD.md                 # Product Requirements
├── TRD.md                 # Technical Requirements (architecture)
├── AGENTS.md              # Agent contract (how agents work)
├── TODO.md                # Implementation checklist
├── CONTRIBUTING.md        # How to add concepts, scanners, agents
├── SECURITY.md            # Threat model, security rules
├── config/
│   ├── sdat.config.yaml   # User configuration
│   └── swarm_agent_map.yaml # Agent dispatch rules
├── concepts/              # Knowledge base (system-design concepts)
│   ├── foundation/        # 20 foundation concepts (Tier 1, always-on)
│   ├── backend-web/       # Domain concepts (Tier 2, classification-driven)
│   ├── ml/                # ML/AI domain concepts
│   └── ... (24 domains total)
├── scanners/              # Language-specific static analyzers
├── classifier/            # Project type classifier (28 categories)
├── research_agent/        # Peer analysis + literature research
├── swarm/                 # Two-tier agent swarm
│   ├── orchestrator.py    # Entry point: classify → research → dispatch → merge → render
│   ├── merger.py          # Deduplicate + resolve conflicts across agents
│   └── agents/            # 20 F-agents + 24 D-agents + F-99
└── renderer/              # Report generator
```

---

## Agent Architecture

### Tier 1 — Foundation Agents (20, always-on)

F-01 Caching, F-02 HLD, F-03 LLD, F-04 Circuit Breaker, F-05 Retries, F-06 Connection Pooling, F-07 Message Queues, F-08 Fault Tolerance, F-09 Idempotency, F-10 CAP Consistency, F-11 Database Scaling, F-12 Consistent Hashing, F-13 Rate Limiting, F-14 Load Balancers, F-15 Proxies, F-16 Protocols, F-17 Client-Server, F-18 Latency/Bandwidth, F-19 Observability, F-20 Security Fundamentals

### Tier 2 — Domain Agents (24, classification-driven)

D-01 API Design, D-02 Billing, D-03 Data Layer, D-04 AI/LLM, D-05 Computer Vision, D-06 GNN, D-07 Sequential Models, D-08 Mobile, D-09 Blockchain, D-10 Security/Pentest, D-11 OS/Embedded, D-12 Bots, D-13 Database Internals, D-14 Agentic Automation, D-15 DevOps, D-16 Game Dev, D-17 Sensor/IoT, D-18 Networking, D-19 Multi-Agent Orchestrator, D-20 Personal LLM, D-21 Frontend, D-22 Backend, D-23 Workflow Automation, D-24 Infrastructure

---

## Contributing

See `CONTRIBUTING.md`. We welcome:
- New system-design concepts (PRs to `concepts/`)
- New language scanners (PRs to `scanners/`)
- New domain agents (PRs to `swarm/agents/`)
- Bug reports and feature requests

---

## Why two tiers?

**Tier 1 (Foundation):** These 20 concepts apply to *every* software project regardless of domain. A FastAPI backend, a Flutter game, an OS kernel — all need caching, all need security, all need observability. Running them always ensures baseline quality.

**Tier 2 (Domain):** Domain-specific concepts (e.g., gas optimization for Solidity, ECS patterns for games, SCADA protocols for IoT) are only relevant when the project matches that domain. Dynamic dispatch keeps audit time bounded.

---

*Built by Subhadip Paul. Designed for the system-design community.*
