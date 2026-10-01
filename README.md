# SDAT — System Design Audit Tool

**Version:** 0.4.0 (Two-Tier Swarm + Research Edition + AI Gateway)
**Status:** 🔵 Active Development
**License:** MIT

An open-source, provider-agnostic, portable system-design auditor that rides along with any repository. SDAT scans codebases for distributed system patterns, evaluates architecture health across 28 domains, and produces evidence-grounded reports powered by **Archify**.

---

## The Core Philosophy: AI is Optional

SDAT is architected so that **auditing never requires an AI model**:

```
SDAT WITHOUT AI = FULLY FUNCTIONAL CORE AUDITING TOOL
SDAT WITH AI    = CORE AUDITING + AI-ENHANCED EXPERIENCE
```

- **Without AI:** Scanners perform deep AST and control-flow analysis, 44 specialist agents audit concepts, and the **Archify** reporting engine outputs structured markdown reports and architecture diagrams. 100% deterministic, private, and offline.
- **With AI:** An optional **AI Gateway** layer adds plain-language executive summaries, "Why This Matters" contextual analysis, an interactive conversational **Chatbot**, and multimodal architecture diagram understanding.

---

## What It Audits

SDAT analyzes repositories across 44 core system-design concepts:
- **Tier 1 (20 Foundation Agents — Always-On):** Caching, Circuit Breaker, Retries & Backoff, Connection Pooling, Message Queues, Rate Limiting, Idempotency, CAP Consistency, Database Scaling, Load Balancers, Proxies, Observability, Security Fundamentals, and more.
- **Tier 2 (24 Domain Agents — Classification-Driven):** Microservices, AI/LLM, RAG pipelines, Mobile, Web3/Blockchain, IoT/Sensors, Kernel/OS, DevOps, Game Dev, and more.

All reports are grounded in verified **`EvidenceFact`** citations (exact file paths, line ranges, and AST snippets).

---

## AI Gateway: Freedom of Choice (Local, Hosted, BYOK)

When AI enhancement is enabled, SDAT never locks you into a single vendor. Choose what fits your workflow:

1. **Local / Open-Source Models:** Run 100% locally on your machine via runtimes like **Ollama** or **llama.cpp**. Compatible with open model families such as **Qwen Coder**, **DeepSeek**, **GPT-OSS**, **Devstral**, **Gemma** (e.g. Gemma 4), **Phi**, and **GLM**.
2. **Hosted / Free-Access Providers:** Fast developer inference via endpoints like **Groq** or **NVIDIA**.
3. **Bring-Your-Own-Key (BYOK):** Direct commercial APIs including **Google Gemini**, **OpenAI**, **Anthropic**, **Kimi**, or any custom OpenAI-compatible endpoint.
4. **Continue Without AI:** Decline AI configuration with a single keystroke. Core auditing remains completely functional.

*(Note: Model families like Gemma or Qwen are supported options; no single model is ever mandatory.)*

---

## Interactive Capabilities (Optional AI Layer)

- **AI-Enhanced Archify Reports:** Executive summaries, simplified technical breakdowns, and risk prioritizations layered over deterministic findings.
- **SDAT Chatbot (`sdat chat`):** Ask grounded questions about your audit (*"Why did rate limiting fail?"*) or general architecture questions (*"Explain the circuit breaker pattern"*).
- **Multimodal Visual Inspection:** Upload system architecture diagrams or screenshots to compare your intended design against what SDAT discovered in code.
- **Guided Solution Phase (Coming in Final Stage):** Interactive, step-by-step proposals to resolve architectural smells with explicit human-in-the-loop approval.

---

## Quick Start

### 1. Add SDAT to your project:
```bash
git submodule add https://github.com/subhadip-paul/system-design-audit-tool .system-design-tool
cd .system-design-tool
```

### 2. Run the audit (Core Mode — Zero AI Required):
```bash
make audit TARGET=../
```

### 3. (Optional) Configure AI Enhancement:
```bash
sdat ai setup
# Choose: [1] Local, [2] Hosted/Free, [3] BYOK, or [4] Continue Without AI
```

Detailed installation, local model setup, and provider credential configuration are documented in [SETUP.md](file:///D:/system-design-tool/SETUP.md).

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
├── scanners/              # Language-specific AST & static analyzers
├── evidence/              # Evidence Aggregator & bundle correlation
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
