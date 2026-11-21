# System Design Concept Authoring Workflow Specification

| Metadata | Details |
| :--- | :--- |
| **Document Version** | 1.0.0 |
| **System Codename** | NIRĪKṢĀ (*तन्त्रविन्यास-निरीक्षा* — System Design Inspection) |
| **Purpose** | Authoritative developer workflow and standardization guide for researching, formulating, structuring, validating, and cataloging new system-design concepts in the SDAT Knowledge Base. |
| **Scope** | `concepts/`, `sdat/resources/concepts/`, `sdat/knowledge/models.py`, and `INDEX.yaml`. |
| **Intended Consumers** | System architects, software engineering researchers, domain specialists, and Knowledge Base curators. |
| **Source References** | `sdat/knowledge/models.py` (lines 1–250), `instructions/concept-authoring.md`, `concepts/CONTRIBUTING.md`. |
| **Relationships** | Coordinates with [`agent-authoring-workflow.md`](agent-authoring-workflow.md), [`../templates/concept-authoring-template.md`](../templates/concept-authoring-template.md), and [`../skills/concept-evaluation.md`](../skills/concept-evaluation.md). |

---

## 1. Executive Summary & Philosophy

In SDAT (NIRĪKṢĀ), a **concept** represents an objective, verifiable system-design principle or architectural invariant. Concepts establish the canonical ground truth against which software repositories are evaluated. A concept is not a subjective coding style preference or a language-specific syntax quirk; it is a fundamental design principle governing reliability, performance, fault-tolerance, scalability, or security.

### Guiding Axiom
> *"Names are clues. Behavior is evidence."*

Concepts define concrete structural indicators (presence signals, absence indicators, and code smells) so that AST scanners and agent evaluators can verify actual behavioral execution rather than merely matching symbol names or comments.

---

## 2. Step-by-Step Concept Authoring Workflow

```mermaid
flowchart TD
    S1["Step 1: Invariant Identification & Scope Definition"] --> S2["Step 2: Assign Identity, Domain & Owning Agent"]
    S2 --> S3["Step 3: Draft Concept Document via 7-Section Template"]
    S3 --> S4["Step 4: Formulate Multi-Language Code Patterns (>=3 Languages)"]
    S4 --> S5["Step 5: Define Scanner Signals & Smell Matrix"]
    S5 --> S6["Step 6: Register in Knowledge Base & INDEX.yaml"]
    S6 --> S7["Step 7: Verify with Automated Schema & Link Tests"]
```

### Step 1: Invariant Identification & Scope Definition

Before authoring a new concept:
1. Identify the fundamental architectural invariant (e.g. *Every distributed write must possess an idempotency key to prevent duplicate mutations during network retries*).
2. Characterize the failure mode that occurs when the concept is absent (e.g. double billing, duplicate message processing, data corruption).
3. Confirm that the concept is universally applicable across modern programming languages and frameworks rather than being isolated to a single proprietary library.

### Step 2: Assign Identity, Domain, and Owning Agent

1. Choose a hierarchical concept identifier: `{category}.{concept-slug}` (e.g. `foundation.circuit-breaker`, `backend.rate-limiting`, `streaming.idempotent-producer`).
2. Identify the target category from SDAT's 24 domain categories (`foundation`, `backend`, `frontend`, `data`, `security`, `streaming`, `ml`, etc.).
3. Assign single ownership to an existing agent (`F-XX` or `D-XX`). Every concept must have exactly one owning agent to guarantee deterministic conflict resolution in `sdat/swarm/merger.py`.

### Step 3: Draft Concept Document via the 7-Section Standard

Every concept document must be authored in Markdown matching `sdat/templates/concept-authoring-template.md` and containing the 7 canonical sections:

#### YAML Frontmatter
```yaml
---
id: foundation.circuit-breaker
name: Circuit Breaker Pattern
category: foundation
tier: 1
owning_agent: F-01
maturity: stable
languages:
  - python
  - typescript
  - go
  - java
tags:
  - fault-tolerance
  - resilience
  - distributed-systems
related:
  - foundation.retries
  - foundation.timeouts
  - backend.rate-limiting
---
```

#### Section 1: Overview
A 3–6 sentence description explaining the concept's architectural role, the problem it solves, and the catastrophic failure modes prevented by its correct implementation (e.g. cascading failures, thread exhaustion).

#### Section 2: Core Principles
3–7 non-negotiable architectural axioms that define correct operation (e.g. state transition transitions between CLOSED, OPEN, and HALF-OPEN; distinct failure rate thresholds; automatic recovery cooldown).

#### Section 3: Sub-Concepts & Dimensions
Detailed breakdown of architectural trade-offs:
- State Machine Transitions (CLOSED $\rightarrow$ OPEN on threshold trip; OPEN $\rightarrow$ HALF-OPEN after timeout; HALF-OPEN $\rightarrow$ CLOSED on trial successes).
- Failure Threshold Metrics (consecutive error counts vs. sliding error rate percentages).
- Fallback Strategies (graceful degradation, cache fallback, default value return).

#### Section 4: Implementation Patterns (Multi-Language)
Idiomatic, production-grade code implementations in at least three languages:
- **Python:** Using resilience libraries such as `pybreaker` or `tenacity`.
- **TypeScript/JavaScript:** Using `opossum` or `cockatiel`.
- **Go / Java:** Using `sony/gobreaker` or `Resilience4j`.

#### Section 5: Smells Checklist
A structured tabular inventory of antipatterns, severity classifications, and direct code indicators:

| Smell | Severity | Code Indicator | Failure Mode |
|:---|:---:|:---|:---|
| Direct external HTTP call without circuit wrapper | CRITICAL | Naked `requests.get()` or `fetch()` call | Upstream outage blocks all worker threads |
| Infinite retry loop without breaker trip | HIGH | `while True:` around network socket | Retry storm on failing upstream dependency |
| Circuit breaker without fallback mechanism | MEDIUM | Breaker throws unhandled raw exception | Total user-facing outage instead of degraded response |

#### Section 6: Scanner Signals Specification
Concrete structural AST patterns that guide language scanners and evidence aggregators:
- **Presence Signals (Positive):** Import of circuit breaker libraries, decorator annotations (`@circuit_breaker`), client wrapping invocations.
- **Absence Signals (Negative):** Network client instantiation and call execution without surrounding resilience wrappers (`ABSENT_PATTERN`).
- **Misconfiguration Signals (Weakness):** Breaker threshold set to 0 or $\ge 100$, reset timeout set to 0, missing failure exception filters.

#### Section 7: Remediation Templates
Actionable, copy-pasteable remediation guidance containing:
- Root cause diagnosis explanation.
- Safe, production-tested default configuration parameters.
- Concrete before-and-after code transformations.

### Step 4: Register Concept in Knowledge Base

1. Place the authored Markdown file under the canonical directory structure:
   `concepts/<category>/<concept-slug>.md` (e.g. `concepts/foundation/circuit-breaker.md`).
2. Update the master Knowledge Base catalog in `concepts/INDEX.yaml`:
   ```yaml
   concepts:
     - id: foundation.circuit-breaker
       name: Circuit Breaker Pattern
       category: foundation
       path: foundation/circuit-breaker.md
       owning_agent: F-01
       tier: 1
   ```
3. Update the agent descriptor's `concepts_owned` list in `sdat/resources/config/agents/<agent>/agent.yaml`.

---

## 3. Concept Quality & Acceptance Checklist

- [ ] Filename is lowercase and hyphenated (`<concept-slug>.md`).
- [ ] Contains complete YAML frontmatter with `id`, `name`, `category`, `tier`, `owning_agent`, `maturity`, `languages`, `tags`, and `related`.
- [ ] Exactly all 7 mandatory sections present with correct Markdown heading levels (H2).
- [ ] Production-ready code snippets provided in at least 3 distinct programming languages.
- [ ] Smells checklist contains clear severity rankings (`CRITICAL`, `HIGH`, `MEDIUM`, `LOW`, `INFO`).
- [ ] Scanner signals specify AST-level evidence (imports, calls, configs) rather than superficial naming matches.
- [ ] Owning agent matches a registered agent in `sdat/swarm/registry.py`.
- [ ] Concept registered in `concepts/INDEX.yaml`.
- [ ] Zero forbidden placeholder tokens (no unresolved todo, tbd, or insertion markers).
