# SDAT / NIRĪKṢĀ Master Glossary & Architectural Lexicon

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **Codename** | NIRĪKṢĀ (*तन्त्रविन्यास-निरीक्षा* — System Design Inspection) |
| **Purpose** | Establish the authoritative vocabulary, domain taxonomy, acronym definitions, and architectural terms for SDAT / NIRĪKṢĀ. |
| **Single Responsibility** | Define every canonical domain term, agent tier, event type, decision status, and subsystem name across the SDAT platform. |
| **Intended Consumers** | All human contributors, system architects, technical writers, autonomous AI agents, and new team members. |
| **Scope** | Cross-cutting dictionary covering the entire SDAT codebase, specifications, and guardrails. |
| **Source References** | `PRD.md`, `TRD.md`, `AI_INSTRUCTIONS.md`, `AGENTS.md`, `sdat/models.py`, `sdat/events.py`. |
| **Related Documents** | [`.sdat/context/project-overview.md`](project-overview.md), [`.sdat/context/system-architecture.md`](system-architecture.md), [`.sdat/context/concept-taxonomy.md`](concept-taxonomy.md). |

---

## A

### Agent (Swarm Agent)
An autonomous, specialist evaluator module responsible for auditing a defined set of system-design concepts. In SDAT, agents are structured into Foundation (F-tier) and Domain (D-tier) groups. Every agent implements the input/output contract defined in `AGENTS.md`.

### AgentDescriptor
An immutable metadata dataclass registered in `sdat/swarm/registry.py` defining an agent's ID, class name, tier, concepts owned, supported languages, and execution flags.

### AI Gateway
The unified provider-agnostic abstraction layer located at `sdat/ai/gateway.py`. It routes requests to local models (via Ollama) or hosted cloud APIs (OpenAI, Anthropic, Gemini, OpenRouter, Groq) using a common interface while enforcing strict token limits, offline caching, and fail-open semantics.

### Archify
An open-source visualization and repository architecture analysis engine ([github.com/tt-a1i/archify](https://github.com/tt-a1i/archify)). SDAT integrates with Archify to render visual architecture diagrams and markdown graphs from parsed audit reports.

### AuditEvent
One of 12 strongly-typed, immutable dataclasses in `sdat/events.py` emitted during audit execution (e.g. `TargetValidatedEvent`, `ScannerStartEvent`, `EvidenceAggregationEvent`, `SwarmDispatchEvent`, `AuditCompleteEvent`) for truthful progress reporting without artificial delays.

---

## C

### Canonical Evidence Model (CEM)
The language-agnostic, typed observation framework in SDAT (`sdat/models.py`). CEM decouples syntactic code parsing from architectural evaluation: AST scanners extract concept-agnostic `EvidenceFact`s, while swarm agents evaluate concepts against those facts.

### Circuit Breaker
A resilience design pattern that prevents cascading failures by stopping calls to a failing remote dependency once a threshold of failures is reached, executing a fallback path until the dependency recovers (`core.circuit-breaker`).

### Concept (System Design Concept)
A single, well-defined architectural pattern, safeguard, or discipline (e.g. caching with TTL, exponential retry backoff, API versioning) documented under `concepts/` and evaluated by an assigned owning agent.

---

## D

### Decision
An immutable evaluated verdict emitted by a swarm agent for a specific concept. Contains `status`, `confidence`, `evidence` citations, `misconfiguration` diagnostic, `gaps`, and actionable `recommendation` (`sdat/models.py`).

### DecisionStatus
The authoritative enumeration of evaluated concept states:
- `IMPLEMENTED`: Concept is correctly implemented with verified structural evidence.
- `MISSING`: Concept is absent and required safeguards should be introduced.
- `MISCONFIGURED`: Concept exists but suffers from dangerous antipatterns or missing parameters.
- `UNKNOWN`: Insufficient structural facts to determine status.
- `REQUIRES_EXTERNAL_EVIDENCE`: Invariant fundamentally depends on live runtime telemetry (e.g. P99 latency, connection pool load) which cannot be proven statically.
- `INSUFFICIENT_EVIDENCE`: Weak or ambiguous hints observed without definitive proof.

### DimensionScore
An explainable mathematical score (0.0 to 100.0) calculated by `UniversalScoringEngine` aggregating evaluated rules within a specific architectural dimension (e.g. Resilience, API Design, Security).

### Domain Agent (D-Tier)
A Tier 2 specialist agent (`D-01` through `D-24`) that evaluates domain-specific system design rules activated dynamically based on the target project's `ProjectProfile` (e.g., `D-01 API Design Agent`, `D-21 DevOps Agent`).

### DomainScore
The composite weighted score (0.0 to 100.0) representing the architectural health of an entire workload domain (e.g., Backend, Frontend, Distributed Systems).

---

## E

### EvidenceFact
The atomic, concept-agnostic observation dataclass extracted by AST scanners (`sdat/models.py`). Captures `kind` (import, call, decorator, config), `subject`, `file_path`, `line_range`, `snippet` (<= 200 chars), `call_target`, and `extraction_confidence`.

### EvidenceKind
The canonical enumeration of structural, behavioral, config, data, and architectural facts extracted from source code (`sdat/models.py`).

### EvidenceSourceType
Enumeration classifying the provenance of evidence: `STATIC_CODE`, `CONFIGURATION`, `DECLARED_ARCHITECTURE`, or `RUNTIME_TELEMETRY`.

---

## F

### Fail-Open
An architectural resilience invariant where the failure or unavailability of an optional enhancement layer (such as an external LLM API) never blocks or aborts core execution. SDAT logs a warning and falls open to deterministic rule reporting.

### Foundation Agent (F-Tier)
A Tier 1 bedrock agent (`F-01` through `F-20`, `F-99`) that audits universal, cross-cutting system design invariants applicable to all systems regardless of workload classification.

---

## K

### KnowledgePack
A cohesive collection of domain-specific system-design concepts, AST rules, and evaluation logic (`sdat/knowledge/models.py`) executed by specialist swarm agents.

---

## M

### Merger (`sdat/merger.py`)
The consolidation subsystem that ingests raw decisions from all concurrently running swarm agents, resolves overlapping claims using concept ownership and architectural confidence tie-breaking, and outputs canonical `decisions.json`.

---

## N

### NIRĪKṢĀ (*तन्त्रविन्यास-निरीक्षा*)
The Sanskrit codename for SDAT, meaning "System Design Inspection." Rooted in the guiding axiom: *"Names are clues. Behavior is evidence."*

---

## P

### Priority
Severity classification for evaluated defects: `CRITICAL` (5 pt penalty, blocks CI), `HIGH` (2 pt penalty), `MEDIUM` (technical debt), `LOW` (informational improvement), and `INFO` (cleanly implemented).

### ProjectProfile
The immutable workload classification result generated in Stage 1 (`sdat/classifier/`), identifying detected programming languages, frameworks, primary workload types, and applicable rule packs.

---

## R

### Requires External Evidence
A decision status indicating that an architectural invariant fundamentally requires runtime operational metrics (e.g., P99 tail latency, cache hit/miss ratio, memory saturation) that cannot be determined from static source code alone.

### Research Agent
An optional subsystem in SDAT that queries allowlisted external domains (e.g. arXiv, public GitHub metadata) to gather peer design patterns and architectural baselines. Peer findings provide external context, never proof of target implementation.

---

## S

### Scanner
A language-specific static AST analysis worker (`sdat/scanners/`) that inspects source files across 7 supported languages to extract typed `EvidenceFact`s into the Canonical Evidence Model.

### Signal
A legacy observation format linking code patterns to concept IDs, preserved via the `SignalBridge` for backward compatibility with v0.3 agents.

### Swarm
The two-tier multi-agent architecture in SDAT where Foundation and Domain agents evaluate system design concepts concurrently over an immutable blackboard context.

---

## T

### Two-Tier Swarm Model
The organizational model separating always-on bedrock foundation auditors (Tier 1: F-01..F-20) from classification-driven domain specialists (Tier 2: D-01..D-24).

---

## U

### Universal Scoring Engine
The 4-tier explainable scoring calculator in `sdat/knowledge/scoring.py` that computes dimension scores, domain scores, and penalized composite application health scores without arbitrary hardcoded constants.

---

## Z

### Zero False-PASS Guarantee
The strict guarantee that SDAT will never report an architectural invariant as `implemented` unless verifiable, structural AST evidence exists. Runtime-dependent invariants default to `requires_external_evidence`.

### Zero-AI Baseline
The architectural invariant ensuring that the SDAT core audit tool is 100% functional offline with zero AI or external network dependencies.
