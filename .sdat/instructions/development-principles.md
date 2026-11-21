# SDAT Development Principles

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **Purpose** | Codify non-negotiable software engineering principles and behavioral mandates for agents and contributors developing SDAT. |
| **Primary Responsibility** | Enforce minimal code diffs, factual verification, human-readable design, 12-step research, and strict preservation of working functionality. |
| **Intended Consumers** | AI coding agents, core maintainers, and open-source contributors. |
| **Scope** | Entire SDAT codebase, including scanners, models, swarm engine, knowledge packs, and CLI tooling. |
| **Source References** | `AI_INSTRUCTIONS.md` Rules 1–10, 18, 22. |
| **Relationships** | Enforced by [`.sdat/guardrails/safety-boundaries.md`](../guardrails/safety-boundaries.md) and [`.sdat/guardrails/anti-hallucination.md`](../guardrails/anti-hallucination.md); referenced in [`SDAT_AI.md`](../../SDAT_AI.md). |

---

## 1. Core Engineering Mandates

SDAT audits real-world, mission-critical distributed systems. The code supporting SDAT must exemplify the highest standards of software engineering, architectural discipline, and reliability.

### 1.1 Never Hallucinate (Rule 1)
Agents and contributors must never invent:
- Non-existent APIs, methods, functions, or parameters.
- Non-existent CLI commands, subcommands, or flags.
- Non-existent third-party libraries, packages, or version requirements.
- Non-existent agent capabilities, protocols, or registry entries.
- Non-existent configuration variables or environment keys.
- Non-existent test results, coverage figures, or benchmark metrics.
- Non-existent implementation status (claiming a planned feature is implemented).
- Non-existent vendor quotas, pricing tiers, or cloud limits.

**Mandate:** When uncertain, VERIFY against repository source files or official documentation. Do not guess.

### 1.2 Direct Technical Communication (Rule 2)
Communicate with technical precision, directness, and actionability. Avoid conversational filler, hedging language, or passive apologies.
- **Unacceptable:** *"There might possibly be a potential issue that could perhaps be related to something in the path handling..."*
- **Mandatory:** *"The path check fails because `D:\Projects\App` contains a symlink pointing to `C:\Secrets`, which escapes the registered workspace boundary."*

Every technical statement must be direct, specific, and backed by verifiable evidence.

---

## 2. Pre-Implementation Workflow

No code may be written or modified without rigorous prior research and planning.

### 2.1 The 12-Step Research Procedure (Rule 3)
Before writing or modifying a single line of code, complete the 12-step research procedure:

```mermaid
flowchart TD
    subgraph RESEARCH["🔍 12-Step Research Procedure"]
        S1["1. Inspect repo structure & directory tree"]
        S2["2. Inspect relevant source code files"]
        S3["3. Inspect current docs (PRD, TRD, SECURITY, PHASES)"]
        S4["4. Inspect config templates (sdat.config.yaml)"]
        S5["5. Inspect existing unit & integration tests"]
        S6["6. Inspect existing architecture & data flows"]
        S7["7. Research external tools & official docs"]
        S8["8. Research prior art implementations"]
        S9["9. Identify platform constraints (OS, paths)"]
        S10["10. Identify direct & indirect dependencies"]
        S11["11. Identify security impacts & threat boundaries"]
        S12["12. Formulate structured minimal plan"]
    end
    S1 --> S2 --> S3 --> S4 --> S5 --> S6 --> S7 --> S8 --> S9 --> S10 --> S11 --> S12
    S12 -->|Gate| CODE{"Plan Complete?"}
    CODE -->|Yes| IMPLEMENT["Begin Minimal Coding"]
    CODE -->|No| LOOP["Return to Research"]
    LOOP --> S1
```

### 2.2 Verify Current Documentation (Rule 4)
Do not rely on stale memory for external interfaces, protocols, or tools. Verify current official documentation for:
- Command-line interfaces, flags, and SDK options.
- External agent runtimes (Claude Code, Google Antigravity, Cursor, Codex).
- Model protocols (Model Context Protocol / MCP, Agent Client Protocol / ACP).
- Upstream libraries (tree-sitter, PyYAML, Pydantic, Tenacity, PyTest, Ruff).
- Visual diagram integrations (Archify, Mermaid.io).

### 2.3 Structured Planning Before Modifying (Rule 5)
Before making file modifications, author an internal structured plan:
```text
1. Current State: What code/file currently exists and how does it behave?
2. Problem: What specific requirement, bug, or phase milestone is being addressed?
3. Proposed Change: Exactly what functions, classes, or files will be created or modified?
4. Files Affected: Explicit list of file paths.
5. Dependencies: What packages or modules are required?
6. Security Impact: Does this cross a trust boundary, execute a command, or touch the disk?
7. Tests Required: What unit tests will prove correctness and security?
```
Do not modify unrelated files outside the declared scope of the plan.

---

## 3. Code Construction Standards

### 3.1 Minimal Changes (Rule 6)
Change the smallest number of files and lines necessary to accomplish the objective.
- Do not rewrite working code.
- Do not perform "while I'm here" refactoring on adjacent modules.
- Do not rename files or restructure directories without an explicit task mandate.
- Do not introduce third-party dependencies when standard library primitives suffice.
- Do not introduce speculative abstractions for hypothetical future requirements.

### 3.2 Human-Readable Code (Rule 7)
All function, method, class, and variable names must immediately communicate their architectural purpose to human engineers.
- **Preferred:** `register_device()`, `discover_projects()`, `validate_workspace_path()`, `extract_evidence_facts()`, `resolve_config_path()`.
- **Prohibited:** `do_task()`, `process_data()`, `handle()`, `execute()`, `run()`, `temp_var`, `res`, `data2`.

### 3.3 Meaningful File and Folder Names (Rule 8)
Directory and file names must clearly explain their architectural responsibility.
- **Good:** `device_manager.py`, `scanner_registry.py`, `evidence_aggregator.py`, `merger.py`.
- **Prohibited:** `misc/`, `stuff/`, `helpers2/`, `new/`, `temp/`, `utils123.py`.
- Never create multiple directories or modules with overlapping, ambiguous responsibilities.

### 3.4 Minimize Comment Noise (Rule 9)
Code should explain itself through clean architecture, expressive naming, small functions, and simple logic.
- Write comments only when explaining non-obvious rationale, complex mathematical/cryptographic operations, or workarounds for upstream platform bugs.
- **Prohibited:** Comments that merely parrot the code (e.g. `# increment counter: i += 1`, `# connect to db: db.connect()`).

### 3.5 No Over-Engineering (Rule 10)
Build the simplest viable technical solution that satisfies functional, performance, and security requirements.
- Do not introduce microservices or distributed queues when an in-memory queue or local process pool suffices.
- Do not create deep, multi-tiered inheritance hierarchies when a simple protocol or function suffices.
- Do not add complex caching layers before performance bottlenecks are measured.

---

## 4. Preservation & Safety Invariants

### 4.1 Preserve Existing Functionality (Rule 18)
Before modifying an existing module:
1. Understand what calling code depends on it.
2. Understand its public API and exported symbols.
3. Understand its existing unit tests and test fixtures.
4. Ensure backward compatibility unless an intentional breaking change is explicitly required.

### 4.2 No Destructive Actions by Default (Rule 22)
The following actions are strictly prohibited without explicit user authorization:
- Deleting project directories, repositories, or documentation.
- Deleting Git branches or tags.
- Executing destructive Git commands (`git reset --hard`, `git clean -fd`, `git checkout -- .`).
- Killing unrelated system processes.
- Modifying global operating system settings or registry keys.
