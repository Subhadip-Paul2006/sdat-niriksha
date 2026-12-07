# SDAT Subagent Delegation Policy Specification

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **System Codename** | NIRĪKṢĀ (*तन्त्रविन्यास-निरीक्षा* — System Design Inspection) |
| **Purpose** | Authoritative specification of subagent delegation boundaries, lifecycle management, and workload isolation policies. |
| **Primary Responsibility** | Define delegation contracts, worker concurrency limits, and failure boundaries for subordinate specialized agents in the SDAT pipeline. |
| **Intended Consumers** | Swarm architects, subagent implementers, orchestration engineers, and security auditors. |
| **Scope** | `.sdat/subagents/`, `sdat/swarm/orchestrator.py`, `sdat/orchestrator.py`. |
| **Source References** | `AGENTS.md` (§1–§11), `sdat/swarm/orchestrator.py`, `sdat/orchestrator.py`. |
| **Relationships** | Coordinates with [`../swarm/coordination-protocol.md`](../swarm/coordination-protocol.md) and [`README.md`](README.md). |

---

## 1. Executive Summary & Delegation Philosophy

The SDAT subagent architecture enforces strict, deterministic delegation boundaries. All subagents operate under a strict **read-only** execution model when inspecting target repositories. No subagent is permitted to mutate target source code, execute arbitrary shell scripts, or perform uncontrolled recursive delegations.

### Core Delegation Invariants
1. **Bounded Concurrency:** Worker pools are strictly bounded by `--max-workers` (default: 4, ceiling: 16).
2. **Read-Only Target Safety:** Subagents access target files strictly via the Common Evidence Model (CEM) and AST parsers in read-only mode.
3. **Deterministic Fault Isolation:** Failures in any delegated subagent are isolated and recorded as `FAILED` in the registry without terminating the overall audit pipeline.
4. **No Unchecked Spawning:** Subagents cannot arbitrarily spawn new background subagents without registration in `AgentRegistry`.

---

## 2. Subagent Types and Roles

| Subagent Role | Primary Function | Input Evidence | Delegation Boundary |
|:---|:---|:---|:---|
| `ast-worker-agent` | Parse AST structures across multi-language targets | Raw source code files (read-only) | Emits structured AST nodes; no heuristic deduction |
| `signal-extractor-agent` | Extract raw facts into standardized `EvidenceFact`s | AST nodes, config files | Strict CEM normalization; zero hallucinations |
| `enrichment-worker-agent` | Generate plain-language architectural narratives | Grounded `EvidenceFact`s & decisions | Bounded LLM inference; deterministic fallback |
| `remediation-generator-agent` | Draft remediation guidance for detected gaps | Evaluated concept smells and gaps | Context-bounded suggestions; human-in-the-loop review |

---

## 3. Delegation Lifecycle & Error Handling

```mermaid
flowchart TD
    O["Orchestrator"] -->|"Delegate Task"| S["Specialist Subagent"]
    S -->|"Read-only Parse"| AST["AST / CEM Extractor"]
    AST -->|"Emit Facts"| M["Decision Merger"]
    S -.->|"Timeout / Error"| F["Isolated Failure Record"]
    F -->|"Report Warning"| M
```

1. **Task Dispatch:** The orchestrator packages `project_context` and dispatches tasks to subagents.
2. **Execution & Isolation:** Subagents execute in dedicated worker threads with timeout enforcement (default: 30s per concept).
3. **Synthesis:** Decisions are collected and delivered to `sdat/swarm/merger.py` for canonical deduplication.
