# SDAT AI Operating System — Master Navigation & Behavioral Compass

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **System Codename** | NIRĪKṢĀ (*तन्त्रविन्यास-निरीक्षा* — System Design Inspection) |
| **Purpose** | Authoritative entrypoint, behavioral compass, and navigation index for AI agents and human developers operating on SDAT. |
| **Primary Responsibility** | Establish unified project context, enforce architectural authority, and route consumers to modular specifications across `.sdat/` without inlining voluminous texts. |
| **Intended Consumers** | Autonomous coding agents (Claude Code, Antigravity, Gemini, Copilot), specialist swarm auditors, core developers, and security auditors. |
| **Scope** | Entire SDAT repository, including scanners, swarm engine, knowledge packs, CLI, and documentation. |
| **Source References** | `AI_INSTRUCTIONS.md` (Rules 1–34), `AGENTS.md` (§1–§11), `SECURITY.md`, `README.md`, `PRD.md`, `TRD.md`, `docs/DOCUMENTATION_INDEX.md`. |
| **Relationships** | Authoritative root entrypoint linking to all 11 modular `.sdat/` subdirectories. |

---

## 1. Executive Overview & The NIRĪKṢĀ Philosophy

The **System Design Audit Tool (SDAT / NIRĪKṢĀ)** is an open-source, provider-agnostic, portable architecture auditor designed to bridge the chasm between high-level architectural theories and actual source-code implementation truth.

### The Guiding Axiom
> **"Names are clues. Behavior is evidence."**  
> *A programming language describes how software is written, never what the system does. A symbol name, filename, or decorative import does not prove an architectural concept is implemented. Proof requires verifiable, structural AST evidence and behavioral execution.*

### Core Invariants
1. **Deterministic Core Independence:** The core audit engine (AST scanners, Common Evidence Model, canonical rule engine, two-tier swarm merger, and deterministic reporting) is 100% functional offline with zero AI or network dependencies.
2. **AI as an Optional Plain-Language Enhancement:** Local LLMs (via Ollama) and cloud providers (Gemini, OpenRouter, Anthropic, OpenAI) serve strictly as an optional plain-language explanation and narrative layer. When unconfigured or unreachable, SDAT fails open and delivers deterministic audit verdicts.
3. **Absolute Read-Only Target Safety:** SDAT inspects target repositories in strict read-only mode. It never writes to, modifies, or executes host repository source code.
4. **Zero False-PASS Guarantee:** Runtime-dependent concepts (such as tail latency percentiles, hot partition skew, or connection exhaustion under burst load) cannot be proven from static source code alone. In the absence of live telemetry, SDAT reports `requires_external_evidence` or `insufficient_evidence`—never a misleading false `implemented`.

---

## 2. Document Ecosystem & Behavioral Authority

When reading, planning, executing, or auditing tasks in this repository, agents must adhere to the strict document authority hierarchy established in `AI_INSTRUCTIONS.md`:

```mermaid
flowchart TD
    subgraph AUTH["📋 Document Authority Hierarchy"]
        direction TB
        S["🔒 SECURITY.md<br/>Trust boundaries, threat model, read-only safety"]
        T["⚙️ TRD.md<br/>Technical requirements, CEM facts, scoring math"]
        P["📦 PRD.md<br/>Product requirements, user personas, capabilities"]
        PH["🗺️ PHASES.md<br/>Phased engineering milestones and execution order"]
        AI["🤖 AI_INSTRUCTIONS.md<br/>Highest behavioral authority for AI agents (Rules 1-34)"]
        OS["🧭 SDAT_AI.md & .sdat/<br/>Modular navigation compass and operational specifications"]
    end
    S --> T --> P --> PH --> AI --> OS
```

- When rules or constraints conflict, authority resolves in the exact order:  
  **`SECURITY.md` > `TRD.md` > `PRD.md` > `PHASES.md` > `AI_INSTRUCTIONS.md` > `SDAT_AI.md` / `.sdat/`**.
- Agents MUST treat violations of rules in `AI_INSTRUCTIONS.md` and `.sdat/guardrails/` as immediate **STOP conditions**, never as soft suggestions.

---

## 3. Directory Navigation & Modular Architecture (`.sdat/`)

SDAT organizes its operational guidelines, agent definitions, swarm coordination protocols, guardrails, and context into 11 single-responsibility directories under `.sdat/`:

```
.sdat/
├── instructions/      # Core engineering principles, coding standards, and governance
├── agents/            # Specialist agent catalogs and individual agent contracts
├── subagents/         # Subordinate worker definitions and delegation policies
├── swarm/             # Two-tier swarm coordination, merger resolution, and blackboard
├── skills/            # Modular capabilities (AST scanning, fact extraction, Archify)
├── hooks/             # Lifecycle event specifications (SPECIFICATION ONLY; non-executable)
├── guardrails/        # Non-negotiable safety rules, secret hygiene, anti-hallucination
├── commands/          # Operational CLI runbooks, testing, linting, and release commands
├── workflows/         # End-to-end operational procedures (audit, authoring, regression)
├── templates/         # Schemas and templates for inputs, outputs, CEM, and reports
└── context/           # Shared architectural context, 24-domain taxonomy, glossary
```

### Master Directory Routing Table

| Directory | Primary Responsibility | Key Files |
| :--- | :--- | :--- |
| [`.sdat/instructions/`](.sdat/instructions/) | Project-wide engineering principles, coding standards, configuration specifications, and documentation maintenance. | [`development-principles.md`](.sdat/instructions/development-principles.md), [`coding-standards.md`](.sdat/instructions/coding-standards.md), [`ai-governance.md`](.sdat/instructions/ai-governance.md), [`scanner-integrity.md`](.sdat/instructions/scanner-integrity.md), [`configuration-spec.md`](.sdat/instructions/configuration-spec.md), [`concept-authoring.md`](.sdat/instructions/concept-authoring.md), [`documentation-maintenance.md`](.sdat/instructions/documentation-maintenance.md) |
| [`.sdat/guardrails/`](.sdat/guardrails/) | Hard safety boundaries, read-only guarantees, secret leak prevention, anti-hallucination, mandatory AI optionality, git push prohibition, and solution phase deferral. | [`safety-boundaries.md`](.sdat/guardrails/safety-boundaries.md), [`secret-hygiene.md`](.sdat/guardrails/secret-hygiene.md), [`anti-hallucination.md`](.sdat/guardrails/anti-hallucination.md), [`ai-optionality.md`](.sdat/guardrails/ai-optionality.md), [`git-push-restriction.md`](.sdat/guardrails/git-push-restriction.md), [`solution-phase-guardrail.md`](.sdat/guardrails/solution-phase-guardrail.md) |
| [`.sdat/context/`](.sdat/context/) | Shared architectural references, 6-stage lifecycle, 24-domain taxonomy, Common Evidence Model (CEM), 4-tier scoring mathematics, and master glossary. | [`project-overview.md`](.sdat/context/project-overview.md), [`system-architecture.md`](.sdat/context/system-architecture.md), [`concept-taxonomy.md`](.sdat/context/concept-taxonomy.md), [`evidence-model.md`](.sdat/context/evidence-model.md), [`scoring-model.md`](.sdat/context/scoring-model.md), [`glossary.md`](.sdat/context/glossary.md) |
| [`.sdat/swarm/`](.sdat/swarm/) | Two-tier swarm coordination, merger resolution algorithms, immutable blackboard evidence sharing, and execution timeout management. | [`coordination-protocol.md`](.sdat/swarm/coordination-protocol.md), [`merger-resolution.md`](.sdat/swarm/merger-resolution.md), [`evidence-sharing.md`](.sdat/swarm/evidence-sharing.md), [`lifecycle-and-timeouts.md`](.sdat/swarm/lifecycle-and-timeouts.md) |
| [`.sdat/agents/`](.sdat/agents/) | Master agent catalog mapping 58 canonical agents (Foundation F-01..F-20, Domain D-01..D-24, Fallback F-99) to active filesystem configurations. | [`README.md`](.sdat/agents/README.md), individual specialist agent contracts |
| [`.sdat/subagents/`](.sdat/subagents/) | Delegation policies and specifications for specialized worker agents handling AST parsing, signal extraction, enrichment, and remediation. | [`delegation-policy.md`](.sdat/subagents/delegation-policy.md), [`ast-worker-agent.md`](.sdat/subagents/ast-worker-agent.md), [`signal-extractor-agent.md`](.sdat/subagents/signal-extractor-agent.md), [`enrichment-worker-agent.md`](.sdat/subagents/enrichment-worker-agent.md), [`remediation-generator-agent.md`](.sdat/subagents/remediation-generator-agent.md) |
| [`.sdat/skills/`](.sdat/skills/) | Modular, reusable capabilities: AST scanning across 8 languages, typed evidence extraction, concept evaluation, AI enrichment, and Archify integration. | [`ast-scanning.md`](.sdat/skills/ast-scanning.md), [`evidence-extraction.md`](.sdat/skills/evidence-extraction.md), [`concept-evaluation.md`](.sdat/skills/concept-evaluation.md), [`ai-enrichment.md`](.sdat/skills/ai-enrichment.md), [`archify-integration.md`](.sdat/skills/archify-integration.md), [`report-rendering.md`](.sdat/skills/report-rendering.md) |
| [`.sdat/hooks/`](.sdat/hooks/) | Architectural event hook specifications (*SPECIFICATION ONLY — strictly non-executable in this phase*). | [`README.md`](.sdat/hooks/README.md), [`pre-scan-hook.md`](.sdat/hooks/pre-scan-hook.md), [`post-scan-hook.md`](.sdat/hooks/post-scan-hook.md), [`pre-swarm-hook.md`](.sdat/hooks/pre-swarm-hook.md), [`post-swarm-hook.md`](.sdat/hooks/post-swarm-hook.md), [`post-report-hook.md`](.sdat/hooks/post-report-hook.md) |
| [`.sdat/commands/`](.sdat/commands/) | Canonical operational command runbooks for CLI usage, regression testing with pytest, ruff linting, benchmarks, and release packaging. | [`cli-reference.md`](.sdat/commands/cli-reference.md), [`testing-commands.md`](.sdat/commands/testing-commands.md), [`lint-and-typecheck-commands.md`](.sdat/commands/lint-and-typecheck-commands.md), [`benchmark-commands.md`](.sdat/commands/benchmark-commands.md), [`release-commands.md`](.sdat/commands/release-commands.md) |
| [`.sdat/workflows/`](.sdat/workflows/) | Standardized operational workflows: 6-stage audit lifecycle, agent authoring, concept authoring, regression testing, release, and AI enrichment. | [`audit-workflow.md`](.sdat/workflows/audit-workflow.md), [`agent-authoring-workflow.md`](.sdat/workflows/agent-authoring-workflow.md), [`concept-authoring-workflow.md`](.sdat/workflows/concept-authoring-workflow.md), [`regression-testing-workflow.md`](.sdat/workflows/regression-testing-workflow.md), [`release-workflow.md`](.sdat/workflows/release-workflow.md), [`ai-enhancement-workflow.md`](.sdat/workflows/ai-enhancement-workflow.md) |
| [`.sdat/templates/`](.sdat/templates/) | Canonical schemas and templates: agent input/output JSON contracts, CEM fact schemas, concept templates, remediation cards, and config templates. | [`agent-input-contract.json`](.sdat/templates/agent-input-contract.json), [`agent-output-contract.json`](.sdat/templates/agent-output-contract.json), [`evidence-fact-contract.json`](.sdat/templates/evidence-fact-contract.json), [`concept-authoring-template.md`](.sdat/templates/concept-authoring-template.md), [`remediation-card-template.md`](.sdat/templates/remediation-card-template.md), [`audit-report-template.md`](.sdat/templates/audit-report-template.md), [`sdat-config-template.yaml`](.sdat/templates/sdat-config-template.yaml) |

---

## 4. Swarm Architecture & Agent Coordination

SDAT audits codebases using a deterministic **Two-Tier Swarm Model** (`AGENTS.md`):

```mermaid
flowchart TD
    subgraph INPUT["Project Context & Evidence"]
        CEM["Common Evidence Model (CEM)<br/>Typed EvidenceFacts from AST"]
        PROFILE["ProjectProfile & Classifications"]
    end

    subgraph SWARM["Two-Tier Swarm Execution"]
        direction TB
        subgraph TIER1["Tier 1: Foundation Agents (Always-On)"]
            F01["F-01 Caching"]
            F04["F-04 Circuit Breaker"]
            F05["F-05 Retries & Jitter"]
            F06["F-06 Connection Pooling"]
            F_MORE["F-02..F-20 Core Invariants"]
        end

        subgraph TIER2["Tier 2: Domain Specialists (Classification-Driven)"]
            D01["D-01 Backend Architect"]
            D10["D-10 Database Architect"]
            D21["D-21 Frontend Architect"]
            D22["D-22 DevOps & CI/CD"]
            D_MORE["D-02..D-24 Domain Specialists"]
        end

        subgraph FALLBACK["Tier 3: Fallback"]
            F99["F-99 General System Design Agent"]
        end
    end

    subgraph MERGE["Deterministic Merger (merger.py)"]
        RULE1["1. Owning Agent Precedence"]
        RULE2["2. Confidence Tie-Breaking"]
        RULE3["3. Deduplication & Conflict Warning"]
    end

    CEM & PROFILE --> TIER1 & TIER2
    TIER1 & TIER2 --> MERGE
    FALLBACK --> MERGE
    MERGE --> UNIFIED["Unified Audit Verdicts (Decisions)"]
```

### Agent Dispatch Lifecycle
1. **Tier 1 — Foundation Agents (F-01 through F-20):** Always dispatched regardless of project type. They audit bedrock distributed systems concerns (caching, timeouts, circuit breakers, retries, connection pools, secrets, TLS).
2. **Tier 2 — Domain Specialists (D-01 through D-24):** Activated selectively based on deterministic classification in `ProjectProfile` (e.g. `backend-web`, `blockchain-web3`, `ml-nlp`).
3. **Fallback Agent (F-99):** Evaluates any orphan concepts in the Knowledge Base not claimed by Foundation or Domain agents.
4. **Merger Conflict Resolution:** When two agents evaluate the same concept:
   - Prefer the agent that **owns** the concept per `owning_agent` in the Knowledge Base.
   - If tied, prefer the decision with the higher architectural `confidence`.
   - Log a conflict warning for manual review; never crash or emit duplicate rows.

---

## 5. Non-Negotiable Guardrails for Agents

Every AI agent operating in the SDAT repository must strictly comply with the policies defined in `.sdat/guardrails/`:

1. **Safety Boundaries (`safety-boundaries.md`):**  
   Target repositories are strictly read-only. Drive roots (`C:\`, `/`) are forbidden. Subprocess commands are tokenized (`shlex.split`) with `shell=False`.
2. **Secret Hygiene (`secret-hygiene.md`):**  
   Never read, stage, commit, or print credentials (`.env`, `*.key`, `*.pem`, API keys). Resolve secrets from environment variables only.
3. **Anti-Hallucination (`anti-hallucination.md`):**  
   Every claim requires structural proof (`file_path`, `line_range`, verbatim code `snippet`). Architectural confidence floor is 0.3. Identifier names alone are weak hints, never architectural proof.
4. **AI Optionality (`ai-optionality.md`):**  
   SDAT must remain 100% operational offline without any configured LLM. AI is strictly a plain-language enrichment adapter.
5. **Git Push Restriction (`git-push-restriction.md`):**  
   Automated `git push`, remote branch deletion, PR creation, or tag creation is **strictly prohibited**. Human developers retain 100% remote authority.
6. **Solution Phase Deferral (`solution-phase-guardrail.md`):**  
   The interactive code remediation "Solution Phase" is strictly reserved for the final implementation phase and requires explicit human consent before any file modification.

---

## 6. Development & Operational Workflows

For instructions on routine engineering activities, consult the dedicated workflow runbooks:
- **Audit Execution:** Follow [`.sdat/workflows/audit-workflow.md`](.sdat/workflows/audit-workflow.md) for running `sdat audit`.
- **Specialist Agent Authoring:** Follow [`.sdat/workflows/agent-authoring-workflow.md`](.sdat/workflows/agent-authoring-workflow.md) and [`AGENTS.md`](AGENTS.md).
- **Concept Authoring:** Follow [`.sdat/instructions/concept-authoring.md`](.sdat/instructions/concept-authoring.md) and [`.sdat/templates/concept-authoring-template.md`](.sdat/templates/concept-authoring-template.md).
- **Regression Testing:** Follow [`.sdat/workflows/regression-testing-workflow.md`](.sdat/workflows/regression-testing-workflow.md) and execute `pytest`.
- **CLI Commands Reference:** Consult [`.sdat/commands/cli-reference.md`](.sdat/commands/cli-reference.md).

---

## 7. Integrity & Verification Notice

All instructions, specifications, and contracts in this operating system are grounded in actual repository code and verified contracts.
- **Do not invent non-existent CLI flags, agents, or APIs.**
- **Do not delete, modify, truncate, or overwrite existing repository documentation or code.**
- **Always verify changes using `pytest`, `ruff check`, and `git status`.**
