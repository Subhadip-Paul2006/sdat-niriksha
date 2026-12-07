# System Design Concept Authoring Guide

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **Codename** | NIRĪKṢĀ Phase 0 |
| **Purpose** | Establish canonical guidelines, YAML schema contracts, section hierarchies, and validation rules for authoring system-design concept definitions in SDAT. |
| **Single Responsibility** | Define how concept definitions are structured, written, classified, and linked to owning swarm agents and scanner rules. |
| **Intended Consumers** | System architects, knowledge engineers, agent developers, and autonomous agents authoring or updating concept definitions. |
| **Scope** | `concepts/**/*.md`, `concepts/INDEX.yaml`, `sdat/knowledge/`, and agent concept bindings. |
| **Source References** | `concepts/FOUNDATION_CONCEPT_PROMPT.md`, `docs/concept-coverage.md`, `AGENTS.md` §9, `AI_INSTRUCTIONS.md` Rule 31. |
| **Related Documents** | [`.sdat/context/concept-taxonomy.md`](../context/concept-taxonomy.md), [`.sdat/templates/concept-authoring-template.md`](../templates/concept-authoring-template.md), [`.sdat/guardrails/anti-hallucination.md`](../guardrails/anti-hallucination.md). |

---

## 1. The Concept Authoring Philosophy

In SDAT, a **System-Design Concept** is the single source of truth for an architectural pattern, discipline, or invariant. Concepts bridge high-level system theory and static code reality.

### Guiding Principles
1. **"Names are clues. Behavior is evidence."**  
   Never define a concept detection purely by function names, variable names, or decorative comments. A function called `retryPayment()` that executes a standard HTTP POST without loop, exception handling, or backoff is not an implementation of retries.
2. **Exhaustive Scope:**  
   Every concept document must be exhaustive. A specialist agent equipped solely with this concept file must be able to audit any target repository without guessing missing details or hallucinating standards.
3. **Traceability to Owning Agent:**  
   Every concept must be bound to exactly one owning agent (`F-XX` Foundation or `D-XX` Domain). Agents evaluate only concepts they own.

---

## 2. Concept File Location & Naming Conventions

All concept files are stored under `concepts/` in lowercase kebab-case:

- **Foundation Concepts:** `concepts/foundation/{concept-slug}.md` (e.g. `concepts/foundation/circuit-breaker.md`)
- **Domain Concepts:** `concepts/domains/{domain-slug}/{concept-slug}.md` (e.g. `concepts/domains/backend-web/api-versioning.md`)

The filename must match the concept slug used in the concept ID.

---

## 3. Canonical YAML Frontmatter Schema

Every concept file MUST begin with a strict YAML frontmatter block enclosed in triple dashes (`---`):

```yaml
---
id: foundation.{concept-slug}         # Canonical identifier (e.g. foundation.circuit-breaker)
category: foundation                  # Category matching taxonomy (foundation | backend | frontend | ...)
owning_agent: F-03                    # Owning agent ID (F-01..F-20, D-01..D-24, F-99)
maturity: draft                       # Lifecycle state: draft | stable | mature
languages: [any]                      # Target languages: [any] or list: [python, typescript, go]
tags:                                 # Searchable taxonomy keywords (minimum 3 required)
  - resilience
  - fault-tolerance
  - circuit-breaker
related:                              # Cross-referenced concept IDs (minimum 2 required)
  - foundation.retries
  - foundation.rate-limiting
---
```

### Frontmatter Field Specifications
- **`id` (required, string):** Hierarchical identifier in format `{category}.{concept-slug}` or `core.{concept-slug}`.
- **`category` (required, string):** Must align with `concepts/INDEX.yaml` and `sdat.knowledge.models`.
- **`owning_agent` (required, string):** Must match a registered agent in `sdat/swarm/registry.py`.
- **`maturity` (required, enum):**
  - `draft`: Newly proposed concept; rules and scanners under development.
  - `stable`: Fully specified with validated AST patterns and unit tests.
  - `mature`: Battle-tested in production across multiple enterprise codebases.
- **`languages` (required, list[str]):** `[any]` for universal architectural invariants; specific array if language-bounded.
- **`tags` (required, list[str]):** Minimum 3 relevant keywords.
- **`related` (required, list[str]):** Minimum 2 related concept IDs.

---

## 4. Mandatory Document Body Structure

Concept files must strictly follow this ordered structure. If a section does not apply, write `"N/A for this concept"` and state the architectural justification.

### 4.1 Overview
- 3 to 6 sentences defining the concept and explaining why it exists in distributed system design.
- Target audience: A developer encountering this pattern for the first time should grasp its purpose immediately.

### 4.2 Core Principles
- 3 to 7 fundamental, non-negotiable rules that are universally true for this concept.
- *Example for Caching:*
  - "Cached data must have a TTL or invalidation strategy — cached data without expiry is stale data."
  - "Cache keys must be namespaced to prevent collisions across heterogeneous entities."
  - "Caching is a performance optimization, not an authoritative data store."

### 4.3 Sub-Concepts
- Exhaustive breakdown of every sub-component and architectural variation.
- For each sub-concept, provide:
  - Technical definition
  - Primary system design trade-offs
  - Failure modes if omitted

### 4.4 Implementation Patterns (Multi-Language)
- Concrete, idiomatic code examples demonstrating correct implementation in at least 3 major languages (Python, TypeScript, Go, Java, or Rust).
- Must include actual library usage (e.g., `tenacity`, `resilience4j`, `pybreaker`, `redis-py`).

### 4.5 Smells Checklist
- A curated checklist of dangerous antipatterns and misconfigurations.
- Must include:
  - High-risk antipattern description
  - Severity classification (`critical`, `high`, `medium`, `low`)
  - Observable code indicator

### 4.6 Scanner Signals Specification
Defines the concrete AST and configuration facts that scanners search for:
- **Positive Signals (Presence):** AST imports, calls, decorators, or config keys indicating implementation (e.g. `import pybreaker`, `pybreaker.CircuitBreaker(...)`).
- **Negative Signals (Absence):** Explicit lack of required safeguards (e.g. raw `requests.get` without fallback or timeout).
- **Misconfiguration Signals (Weakness):** Incorrect parameter values (e.g. `failure_threshold: 1000`, missing `recovery_timeout`, retry without jitter).

### 4.7 Remediation Templates
- Actionable, drop-in remediation guides for agents emitting findings.
- Must provide:
  - Concise diagnostic explanation
  - Recommended replacement pattern with safe configuration defaults
  - Verbatim code template demonstrating the fix

---

## 5. Concept Status Classification Taxonomy

Concepts within SDAT are classified into six execution states:

| Classification | Meaning | Scanner Rule Status | Swarm Execution Status |
| :--- | :--- | :--- | :--- |
| **`COMPLETE — VERIFIED`** | End-to-end AST extractors, canonical rules, agent evaluators, and dedicated test suite assertions exist. | Implemented | Active in Swarm |
| **`IMPLEMENTED — VERIFICATION REQUIRED`** | AST extractors and agent dispatch exist, but broader integration tests are required. | Implemented | Active in Swarm |
| **`PARTIAL`** | Basic presence detection exists (e.g. library import), but deep behavioral analysis is pending. | Partial | Scoped evaluation |
| **`REGISTERED BUT NOT EXECUTED`** | Registered in knowledge registry for taxonomy completeness; agent evaluation not yet wired. | None | Inactive |
| **`REQUIRES EXTERNAL EVIDENCE`** | Invariant depends on live runtime telemetry (P99 latency, connection pool saturation, cache hit ratio); static AST scanning cannot prove. | N/A | Emits `requires_external_evidence` |
| **`SPECIFICATION ONLY`** | Knowledge base specification and smell catalog exist, but automated scanners are not yet built. | None | Inactive |

---

## 6. Verification & Step-by-Step Addition Workflow

When adding a new concept to SDAT:
1. Create the concept Markdown file under `concepts/{category}/{slug}.md`.
2. Add the concept entry to `concepts/INDEX.yaml` with matching `owning_agent`.
3. Update the owning agent's `agent.yaml` (`concepts_owned` list) and `agent.md`.
4. Register the concept in `sdat/knowledge/registry.py` if adding a canonical rule.
5. Create test fixtures under `tests/test_fixtures/` representing implemented, missing, and misconfigured cases.
6. Run `pytest -q` to confirm zero regressions and verify detection assertions.
